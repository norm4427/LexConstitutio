"""State appellate case law, one-state pilot (PLANS/duet-state-cases.md): the Supreme Court of Illinois's constitutional
decisions from the Caselaw Access Project (static.case.law, Harvard Law School Library; CC0 metadata, public-domain opinions),
in the circuit-case format: index entries per decade, a case page with the opinion in the site's reader, the Supreme Court
cases and Illinois decisions it cites, and the later Illinois Supreme Court decisions that cite it.

  python scripts/build_state_cases.py --fetch il      CAP volume zips (Ill. 1-415, Ill. 2d 1-243) -> data/raw/statecourts/cap/il/<rep>-<vol>.json.gz
                                                      (about 640 zips, ~1 GB downloaded, zips not kept; resumable, 3 at a time)
  python scripts/build_state_cases.py --flag il       constitutional filter -> data/raw/statecourts/il/flags.json
  python scripts/build_state_cases.py --sample il 60  random flagged / unflagged decisions with snippets -> data/raw/statecourts/il/flag_sample.md
  python scripts/build_state_cases.py --shards il     opinion reader shards for flagged decisions -> data/raw/statecourts/shards/il/<year>/<id>.js
  python scripts/build_state_cases.py --index il      docs/data/state-courts.js, docs/data/state-court-index/il-<decade>.js,
                                                      docs/data/state-court-cite/il-<decade>.js (cited-by lists)
  python scripts/build_state_cases.py --upload        gzip the shards to r2:opinions/state/op/ (r2_opinions_sync.py state; PC only)
  python scripts/build_state_cases.py --all il        fetch, flag, shards, index

Only the opinions are used: CAP's head matter (syllabus, headnotes, counsel) is left out, so no reporter's or West editorial
material reaches the site. Run from the repo root. Coverage ends where CAP's bound volumes end (Ill. 2d to 2011); later
decisions use Illinois's public-domain citations (2011 IL 1xxxxx) and come from CourtListener on the PC (see the plan).
"""
import argparse, collections, glob, gzip, io, json, os, random, re, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = 'data/raw/statecourts'
DOCS = 'docs/data'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
CAP = 'https://static.case.law'
SRC = 'Caselaw Access Project (Harvard Law School Library); opinions public domain'
RULES = 2                     # bump when the filter changes

STATES = {
    'il': {'name': 'Illinois', 'court': 'Supreme Court of Illinois', 'short': 'Illinois Supreme Court', 'bb': 'Ill.',
           'cap_court': 'Illinois Supreme Court', 'reporters': ['ill', 'ill-2d']},
}


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def get(url, timeout=300):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def atomic_write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(path + '.tmp', path)


# ---------------------------------------------------------------- fetch

def cap_dir(st):
    return os.path.join(ROOT, 'cap', st)


def volumes(rep):
    """Volume folders CAP holds for a reporter (some numbers are missing from the scan)."""
    p = os.path.join(ROOT, 'cap', f'{rep}-volumes.json')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(get(f'{CAP}/{rep}/VolumesMetadata.json'))
    vs = json.load(open(p, encoding='utf-8'))
    return sorted((v['volume_folder'] for v in vs), key=lambda x: (len(x), x))


def fetch_one(args):
    st, rep, vol = args
    cfg = STATES[st]
    path = os.path.join(cap_dir(st), f'{rep}-{vol}.json.gz')
    if os.path.exists(path):
        return rep, vol, 'cached'
    for attempt in range(4):
        try:
            z = zipfile.ZipFile(io.BytesIO(get(f'{CAP}/{rep}/{vol}.zip')))
            break
        except Exception as e:      # a timeout or reset is retried, never recorded as a skip
            if getattr(e, 'code', None) in (403, 404):
                return rep, vol, f'http {e.code}'
            time.sleep(15 * (attempt + 1))
    else:
        return rep, vol, 'failed'
    names = set(z.namelist())
    out = []
    for n in sorted(names):
        if not (n.startswith('json/') and n.endswith('.json')):
            continue
        d = json.loads(z.read(n))
        if (d.get('court') or {}).get('name') != cfg['cap_court']:
            continue
        cb = d.get('casebody') or {}
        h = 'html/' + n[5:-5] + '.html'
        out.append({
            'id': d.get('id'), 'file': d.get('file_name'), 'rep': rep, 'vol': vol,
            'cite': next((c['cite'] for c in d.get('citations') or [] if c.get('type') == 'official'), ''),
            'cites': [c['cite'] for c in d.get('citations') or []],
            'date': d.get('decision_date'), 'name': d.get('name_abbreviation'), 'full': d.get('name'),
            'docket': d.get('docket_number') or '', 'judges': cb.get('judges') or [],
            'ops': [{'type': o.get('type'), 'author': o.get('author'), 'text': o.get('text') or ''} for o in cb.get('opinions') or []],
            'to': [[c.get('cite'), c.get('case_paths') or [], c.get('opinion_index', 0)] for c in d.get('cites_to') or []],
            'ocr': (d.get('analysis') or {}).get('ocr_confidence'),
            'html': z.read(h).decode('utf-8') if h in names else '',
        })
    os.makedirs(cap_dir(st), exist_ok=True)
    with gzip.open(path + '.tmp', 'wt', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(path + '.tmp', path)
    time.sleep(0.5)
    return rep, vol, len(out)


def do_fetch(st):
    jobs = [(st, rep, v) for rep in STATES[st]['reporters'] for v in volumes(rep)]
    log('fetch:', len(jobs), 'volumes')
    n = got = 0
    bad = []
    with ThreadPoolExecutor(3) as ex:
        for rep, vol, r in ex.map(fetch_one, jobs):
            n += 1
            if isinstance(r, int):
                got += r
            elif r != 'cached':
                bad.append(f'{rep} {vol}: {r}')
            if n % 25 == 0 or n == len(jobs):
                log(f'fetch: {n}/{len(jobs)} volumes, {got} new decisions')
    for x in bad:
        log('not fetched:', x)
    log('fetch done;', len(bad), 'volumes not fetched')


def load_cases(st, html=False):
    """Every cached decision of the state's high court, oldest first; duplicates (same CAP id) dropped."""
    seen, out = set(), []
    for p in glob.glob(os.path.join(cap_dir(st), '*.json.gz')):
        for r in json.load(gzip.open(p, 'rt', encoding='utf-8')):
            if r['id'] in seen:
                continue
            seen.add(r['id'])
            if not html:
                r.pop('html', None)
            out.append(r)
    out.sort(key=lambda r: (r.get('date') or '', r['id']))
    return out

# ---------------------------------------------------------------- the constitutional filter

_BC = {}


def bc():
    """build_circuits (the federal filter, Supreme Court cite matching); imported late so --fetch needs no site data."""
    if 'm' not in _BC:
        import build_circuits
        _BC['m'] = build_circuits
    return _BC['m']


# The state's own constitution. Strong: a named reference to it. The federal tallies (U.S. Constitution, its clauses, the
# weak "unconstitutional" / "constitutional question" words) come from build_circuits.analyze.
RX_STCONST = {
    'il': re.compile(
        r"\bIll(?:inois|\.)? ?Const(?:itution|\.)?(?![a-z])"
        r"|\b[Cc]onstitution of (?:the State of )?Illinois\b"
        r"|\b[Cc]onstitution of (?:this|the) [Ss]tate\b"
        r"|\b[Ss]tate [Cc]onstitution\b"
        r"|\b(?:18(?:18|48|70)|1970) [Cc]onstitution\b"
        r"|\b[Cc]onstitution of 18(?:18|48|70)\b|\b[Cc]onstitution of 1970\b"
        r"|\bConst\. (?:of )?(?:18(?:18|48|70)|1970)\b"),
}
RX_ROM = re.compile(r"^[IVX]+$")
# "art. I, sec. 2" / "article II, section 6" / "Art. 4, § 22" within 90 characters after a reference to the state constitution
RX_STPROV = re.compile(r"\bart(?:icle|s?\.)? ?([IVX]{1,5}|\d{1,2})\b,? (?:of the [^,.;]{0,40}?,? )?(?:§|sec(?:tion|s?\.)?) ?(\d{1,3})\b", re.I)
# the older form: "section 2 of article 2 of the constitution"
RX_STPROV2 = re.compile(r"\bsec(?:tion|\.)? ?(\d{1,3}) of art(?:icle|\.)? ?([IVX]{1,5}|\d{1,2})\b", re.I)
RX_YEAR = re.compile(r"\b(1818|1848|1870|1970)\b")
# a provision cited to an unnamed "constitution" ("section 2 of article 2 of the constitution", "article IV, section 13, of our constitution")
RX_STCITE = re.compile(r"\b(?:sec(?:tion|\.)? ?\d{1,3} of art(?:icle|\.)? ?(?:[IVX]{1,5}|\d{1,2})|art(?:icle|\.)? ?(?:[IVX]{1,5}|\d{1,2}),? (?:§|sec(?:tion|\.)?) ?\d{1,3}),? of (?:the |our |this |said )?(?:[Ss]tate |present |new |old )?[Cc]onstitution\b")
# weak signals the federal list lacks in older state opinions (lowercase "the constitution", "constitutional guaranty")
RX_STWEAK = re.compile(r"\b(?:the|our) constitution\b(?! of the United States)|\bconstitutional (?:guarant(?:y|ies|ee|ees)|provisions?|requirements?|prohibitions?|mandates?|objections?|grounds?)\b|\b(?:in|is) (?:violation|contravention) of the constitution")
# the court sending a case on because it holds no constitutional question (Illinois's direct-appeal rule)
RX_STNEG = re.compile(r"\bno (?:fairly debatable )?constitutional question (?:is |was |being |has been )?(?:involved|presented|raised)|there being no constitutional question|does not (?:involve|present) a (?:fairly debatable )?constitutional question", re.I)


def st_analyze(st, t):
    """State-constitution tally: named references (and provisions cited to an unnamed "constitution"), the articles and
    sections they cite ('1970 1.2' = 1970 constitution, art. I, sec. 2), extra weak signals, and the no-constitutional-question
    transfer language."""
    n = 0
    prov = collections.Counter()
    hits = [m for m in RX_STCONST[st].finditer(t)] + [m for m in RX_STCITE.finditer(t)]
    for m in hits:
        n += 1
        win = t[max(0, m.start() - 90):m.end() + 90]
        y = RX_YEAR.search(t, m.start(), m.end() + 20)
        pre = y.group(1) + ' ' if y else ''
        for pm in RX_STPROV.finditer(win):
            a = pm.group(1).upper()
            a = str(bc().roman(a)) if RX_ROM.match(a) else a
            prov[f"{pre}{a}.{pm.group(2)}"] += 1
        for pm in RX_STPROV2.finditer(win):
            a = pm.group(2).upper()
            a = str(bc().roman(a)) if RX_ROM.match(a) else a
            prov[f"{pre}{a}.{pm.group(1)}"] += 1
    weak = len(RX_STWEAK.findall(t))
    neg = bool(RX_STNEG.search(t))
    return n, prov, weak, neg


def flag_case(st, r):
    """[constitutional 0/1, score, U.S. clause ids, site Supreme Court ids, state-constitution provisions, state refs, federal 0/1]
    Federal: build_circuits' rule as for the courts of appeals. State: a named reference to the state constitution plus enough
    other signals (score >= 2), or many weak signals (state opinions often say only "unconstitutional" and "the constitution").
    A decision that says it holds no constitutional question is kept only on strong evidence."""
    B = bc()
    t = B.clean_text('\n'.join(o['text'] for o in r['ops']))
    a = B.analyze(t)
    fed = B.finalize(a)
    n_st, prov, w_st, neg = st_analyze(st, t)
    weak = min(a['w'] + 0.5 * w_st, 2.5)
    st_score = round(n_st + weak, 1)
    yes = fed[0] or (n_st >= 1 and st_score >= B.THRESH) or weak >= 2.5
    if neg and n_st + a['s'] < 3:
        yes = False
    score = round(max(fed[1], st_score), 1)
    return [1 if yes else 0, score, fed[2], fed[3][:25], [k for k, _ in prov.most_common(8)], n_st, 1 if fed[0] and yes else 0]


def flag_worker(args):
    st, path = args
    out = {}
    for r in json.load(gzip.open(path, 'rt', encoding='utf-8')):
        r.pop('html', None)
        out[str(r['id'])] = flag_case(st, r)
    return out


def do_flag(st, workers=4):
    from multiprocessing import Pool
    paths = sorted(glob.glob(os.path.join(cap_dir(st), '*.json.gz')))
    flags = {}
    bc().load_sc()
    with Pool(workers) as p:
        for d in p.imap_unordered(flag_worker, [(st, x) for x in paths]):
            flags.update(d)
    out = os.path.join(ROOT, st, 'flags.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({'rules': RULES, 'c': flags}, open(out, 'w', encoding='utf-8'), separators=(',', ':'))
    n = len(flags)
    nc = sum(1 for v in flags.values() if v[0])
    nf = sum(1 for v in flags.values() if v[6])
    log(f'flag: {n} decisions, {nc} constitutional ({nf} pass the federal filter; {nc - nf} on state-constitution or general constitutional signals only)')


def load_flags(st):
    p = os.path.join(ROOT, st, 'flags.json')
    return json.load(open(p, encoding='utf-8'))['c'] if os.path.exists(p) else {}


def do_sample(st, n, seed=1):
    """Hand-check file: n flagged and n/2 unflagged-but-close decisions, with the passages that triggered the filter."""
    B = bc()
    flags = load_flags(st)
    cases = {str(r['id']): r for r in load_cases(st)}
    rnd = random.Random(seed)
    yes = [i for i, v in flags.items() if v[0]]
    near = [i for i, v in flags.items() if not v[0] and v[1] >= 1.0]
    pick = [('flagged', i) for i in rnd.sample(yes, min(n, len(yes)))] + [('not flagged, score >= 1', i) for i in rnd.sample(near, min(n // 2, len(near)))]
    lines = [f'# {STATES[st]["court"]}: constitutional filter sample (rules {RULES}, seed {seed})', '',
             'Mark each Y (turns on a constitutional question) or N. Flagged entries should be mostly Y; the others mostly N.', '']
    for lab, i in pick:
        r, v = cases[i], flags[i]
        t = B.clean_text('\n'.join(o['text'] for o in r['ops']))
        snips = B.analyze(t, snip=True).get('snips', [])
        for m in list(RX_STCONST[st].finditer(t))[:2]:
            snips.append(t[max(0, m.start() - 100):m.end() + 100])
        lines += [f'## [{lab}] {r["name"]}, {r["cite"]} ({r["date"]})  score {v[1]}, U.S. {v[2][:4]}, state {v[4][:4]}', '']
        lines += ['> ' + s.replace('\n', ' ') for s in snips[:4]] + ['', '- [ ] Y  - [ ] N', '']
    p = os.path.join(ROOT, st, 'flag_sample.md')
    atomic_write(p, '\n'.join(lines))
    log('sample:', len(pick), '->', p)


# ---------------------------------------------------------------- reader shards

RX_FEDCTX = re.compile(r"United States|U\. ?S\.|[Ff]ederal")


def state_links(paras):
    """The site's linker reads "Art. II, § 2" as the U.S. Constitution; in a state opinion that is usually the state's own.
    Article links ('k' to a1..a7 units) are kept only when the sentence around them names the federal constitution."""
    for p in paras:
        keep = []
        for c in p[4]:
            if c[2] == 'k' and re.match(r'^a\d', str(c[3])):
                ctx = p[0][max(0, c[0] - 160):c[1] + 60]
                if not RX_FEDCTX.search(ctx):
                    continue
            keep.append(c)
        p[4] = keep


def shard_path(st, year, cid):
    return os.path.join(ROOT, 'shards', st, str(year), f'{cid}.js')


def do_shards(st, force=False):
    import build_opinions as b
    lk = bc().get_linker()
    flags = load_flags(st)
    n = nbytes = skipped = 0
    for path in sorted(glob.glob(os.path.join(cap_dir(st), '*.json.gz'))):
        for r in json.load(gzip.open(path, 'rt', encoding='utf-8')):
            cid = str(r['id'])
            if not (flags.get(cid) or [0])[0]:
                continue
            year = (r.get('date') or '0000')[:4]
            out = shard_path(st, year, cid)
            if os.path.exists(out) and not force:
                continue
            if not r.get('html'):
                skipped += 1
                continue
            key = f's/{st}/{cid}'
            ops = b.parse_case(r['html'], {'id': key, 'dec': r.get('date') or ''}, lk)
            if not ops or sum(len(o['p']) for o in ops) < 2:
                skipped += 1
                continue
            for o in ops:
                state_links(o['p'])
                for f in o.get('fn') or []:
                    state_links(f[1])
            m = re.match(r'^\d+ [A-Za-z. 0-9]+? (\d+)$', r.get('cite') or '')
            d = {'v': 1, 'cite': r.get('cite') or '', 'first': m.group(1) if m else None, 'src': SRC, 'ops': ops}
            __import__('opinion_cleanup').clean_doc(d, 'scotus')
            s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(key) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
            atomic_write(out, s)
            n += 1
            nbytes += len(s.encode('utf-8'))
    log(f'shards: {n} written, {nbytes / 1e6:.1f} MB; {skipped} flagged decisions without usable opinion text')


def do_upload():
    import subprocess
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r2_opinions_sync.py'), 'state'], check=True)


# ---------------------------------------------------------------- site index

def short_name(n):
    n = re.sub(r'\s+', ' ', n or '').strip()
    return n if len(n) <= 140 else n[:137].rstrip(' ,') + '…'


RX_AUTHOR = re.compile(r"\b(Justice|Commissioner)[;,]?\s+\"?([A-Z][A-Za-z'’\-]+)", re.I)
RX_AUTHOR2 = re.compile(r"^([A-Z][A-Za-z'’\-]+),\s+(C\.\s*)?(?:J\.|Justice)")
RX_CHIEF = re.compile(r"\bCh\w{1,3}\s+Justice\b|\bC\.\s*J\.", re.I)


def author_of(r):
    """The lead opinion's author as 'Justice Name' / 'Chief Justice Name' / 'Per curiam' (OCR'd captions: "Mr. Chiee Justice")."""
    for o in r['ops']:
        if o.get('type') not in ('majority', 'per curiam', 'unanimous', 'plurality', None):
            continue
        a = re.sub(r'\s+', ' ', o.get('author') or '').strip()
        if re.search(r'per curiam', a, re.I) or o.get('type') == 'per curiam':
            return 'Per curiam'
        m = RX_AUTHOR.search(a)
        if m and m.group(2).lower() not in ('delivered', 'justice', 'chief'):
            role, name = m.group(1).title(), m.group(2)
        else:
            m = RX_AUTHOR2.match(a)
            if not m:
                return ''
            role, name = 'Justice', m.group(1)
        if name.isupper() or name.islower():
            name = name.title()
        if role == 'Justice' and RX_CHIEF.search(a):
            role = 'Chief Justice'
        return f'{role} {name}'
    return ''


OPK = {'majority': 'majority', 'concurrence': 'concurrence', 'dissent': 'dissent', 'per curiam': 'percuriam', 'plurality': 'plurality',
       'concurring-in-part-and-dissenting-in-part': 'part', 'dissenting-in-part': 'part', 'concurring-in-part': 'part', 'unanimous': 'majority'}


def decade(d):
    return (d or '0000')[:3] + '0'


def do_index(st):
    cfg = STATES[st]
    flags = load_flags(st)
    cases = load_cases(st)
    by_path = {f"/{r['rep']}/{r['vol']}/{r['file']}": str(r['id']) for r in cases}
    meta = {str(r['id']): r for r in cases}
    # citation network among the court's own decisions (CAP's resolved citations)
    cited_by = collections.defaultdict(collections.Counter)
    outs = {}
    for r in cases:
        cid = str(r['id'])
        o = []
        for cite, paths, _oi in r.get('to') or []:
            tgt = next((by_path[p] for p in paths if p in by_path), None)
            if tgt == cid:
                continue
            if tgt:
                cited_by[tgt][cid] += 1
            o.append([cite, tgt, paths[0] if paths else ''])
        outs[cid] = o
    ix = collections.defaultdict(list)
    cite_files = collections.defaultdict(dict)
    years = collections.defaultdict(lambda: [0, 0])
    for r in cases:
        cid = str(r['id'])
        y = (r.get('date') or '0000')[:4]
        f = flags.get(cid) or [0]
        years[y][0] += 1
        if not f[0]:
            continue
        years[y][1] += 1
        ops = list(dict.fromkeys(OPK.get(o.get('type'), 'other') for o in r['ops']))
        cb = cited_by.get(cid) or collections.Counter()
        e = {'i': cid, 'n': short_name(r['name']), 'c': r.get('cite') or '', 'd': r.get('date') or '', 'no': (r.get('docket') or '').replace('No. ', '').replace('Nos. ', '')[:40],
             'a': author_of(r), 'op': ops, 'p': f"{r['rep']}/{r['vol']}/{r['file']}"}
        if f[2]:
            e['k'] = f[2][:6]
        if f[4]:
            e['ik'] = f[4][:6]
        if f[3]:
            e['sc'] = f[3]
        if cb:
            e['cb'] = len(cb)
        if r.get('ocr') is not None and r['ocr'] < 0.6:
            e['ocr'] = round(r['ocr'], 2)
        ix[decade(r.get('date'))].append(e)
        later = sorted(cb.items(), key=lambda kv: (-(flags.get(kv[0]) or [0])[0], -kv[1], meta[kv[0]].get('date') or ''))
        out_l, seen = [], set()
        for cite, tgt, path in outs.get(cid, []):          # the court's own earlier decisions it cites
            if not tgt or tgt in seen:
                continue
            seen.add(tgt)
            t = meta[tgt]
            out_l.append(tgt)
        rec = {}
        if later:
            rec['n'] = len(later)
            rec['l'] = [[k, c] for k, c in later[:30]]
        if out_l:
            rec['o'] = out_l[:40]
            if len(out_l) > 40:
                rec['on'] = len(out_l)
        if rec:
            cf = cite_files[decade(r.get('date'))]
            cf[cid] = rec
            g = cf.setdefault('_g', {})       # [year, name, cite, constitutional] of every decision the lists name, once per file
            for k in [x[0] for x in rec.get('l', [])] + rec.get('o', []):
                if k not in g:
                    t = meta[k]
                    g[k] = [(t.get('date') or '')[:4], short_name(t['name']), t.get('cite') or '', (flags.get(k) or [0])[0]]
    d_ix = os.path.join(DOCS, 'state-court-index')
    d_ct = os.path.join(DOCS, 'state-court-cite')
    for d in (d_ix, d_ct):
        for old in glob.glob(os.path.join(d, f'{st}-*.js')):
            os.remove(old)
    size = 0
    for dec, ents in sorted(ix.items()):
        ents.sort(key=lambda e: (e['d'], e['i']), reverse=True)
        s = 'window.STATE_IX=window.STATE_IX||{};window.STATE_IX["' + f'{st}-{dec}' + '"]=' + json.dumps(ents, ensure_ascii=False, separators=(',', ':')) + ';'
        atomic_write(os.path.join(d_ix, f'{st}-{dec}.js'), s)
        size += len(s.encode('utf-8'))
    for dec, recs in sorted(cite_files.items()):
        s = 'window.STATE_CITE=window.STATE_CITE||{};window.STATE_CITE["' + f'{st}-{dec}' + '"]=' + json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + ';'
        atomic_write(os.path.join(d_ct, f'{st}-{dec}.js'), s)
        size += len(s.encode('utf-8'))
    # counts per decade and year for the landing pages; merged with other states already built
    p = os.path.join(DOCS, 'state-courts.js')
    cur = {}
    if os.path.exists(p):
        raw = open(p, encoding='utf-8').read()
        cur = json.loads(raw[raw.index('=') + 1:].rstrip().rstrip(';'))
    dec = collections.defaultdict(lambda: [0, 0])
    for y, (n, nc) in years.items():
        dec[decade(y)][0] += n
        dec[decade(y)][1] += nc
    allc = sum(v[0] for v in years.values())
    con = sum(v[1] for v in years.values())
    fed = sum(1 for v in flags.values() if v[0] and v[6])
    first = min((y for y, v in years.items() if v[0]), default='')
    last = max((y for y, v in years.items() if v[0]), default='')
    cur.setdefault('courts', {})[st] = {'name': cfg['court'], 'state': cfg['name'], 'bb': cfg['bb'], 'n': allc, 'nc': con, 'nf': fed,
                                        'from': first, 'to': last, 'dec': {k: v for k, v in sorted(dec.items())},
                                        'src': SRC, 'rep': cfg['reporters']}
    cur['updated'] = time.strftime('%Y-%m-%d')
    atomic_write(p, 'window.STATE_COURTS=' + json.dumps(cur, ensure_ascii=False, separators=(',', ':')) + ';')
    size += os.path.getsize(p)
    log(f'index: {con} constitutional decisions of {allc} ({fed} federal) in {len(ix)} decade files; site data {size / 1e6:.2f} MB')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--fetch', metavar='ST')
    ap.add_argument('--flag', metavar='ST')
    ap.add_argument('--sample', nargs=2, metavar=('ST', 'N'))
    ap.add_argument('--shards', metavar='ST')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--index', metavar='ST')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--all', metavar='ST')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    for v in (a.fetch, a.flag, a.shards, a.index, a.all, a.sample and a.sample[0]):
        if v and v not in STATES:
            ap.error(f'unknown state {v!r}; known: {", ".join(STATES)}')
    if a.fetch or a.all:
        do_fetch(a.fetch or a.all)
    if a.flag or a.all:
        do_flag(a.flag or a.all, a.workers)
    if a.sample:
        do_sample(a.sample[0], int(a.sample[1]))
    if a.shards or a.all:
        do_shards(a.shards or a.all, a.force)
    if a.index or a.all:
        do_index(a.index or a.all)
    if a.upload:
        do_upload()
    if not any([a.fetch, a.flag, a.sample, a.shards, a.index, a.upload, a.all]):
        ap.print_help()


if __name__ == '__main__':
    main()
