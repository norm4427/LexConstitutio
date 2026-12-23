#!/usr/bin/env python3
"""Good-law status for court of appeals decisions: site-data/ccit/<court>.js and docs/data/ccit-flags.js.

For each decision of the federal courts of appeals on the site (docs/data/circuit-index), the later decisions of the courts of
appeals on the site that cite it, how deeply they discuss it, and how they treat it, read from their own words. Nothing is
editorial: every flag names the later decision and quotes it verbatim.

Signals, strongest first
  1. Supreme Court review (circuit-index "rv", from scripts/scotus_lower.py): reversed or vacated by the Supreme Court -> red;
     reversed in part -> red striped (in part). The same status is carried to the other opinions of the same appeal (same
     court and docket number, within a year of the reviewed opinion and before the Supreme Court decided): an amended
     opinion, the panel opinion behind an order denying rehearing, or the panel opinion an en banc court replaced, which the
     review link often misses (labelled "... (same appeal)").
  2. Subsequent history written by a later court of appeals into its citation of the case, e.g.
     "Smith v. Jones, 123 F.3d 456 (9th Cir. 1997), overruled on other grounds by Doe v. Roe, 456 F.3d 789 (9th Cir. 2006) (en banc)".
     overruled / abrogated by -> red; "on other grounds", "in part" -> red striped; vacated or withdrawn -> red;
     superseded by statute -> orange. The history must follow the case's own citation and parenthetical at the top level of the
     citation sentence (not inside another case's parenthetical), so it describes this case and no other.
  3. Treatment sentences of a later majority opinion (classify() of build_citator.py, the same rules as the Supreme Court citator:
     one cited case in the sentence, no negation, hypothetical or party-argument cue): overruling language -> orange ("possible
     overruling language"; only (2) or an en banc court of the same circuit makes it red), limited -> orange, questioned -> yellow,
     declined to follow / disagreed with by another circuit -> yellow, followed or reaffirmed -> green.
Unpublished (F. App'x) and published decisions both count as citing decisions; only decisions on the site are read.
A reporter cite shared by two index entries is ambiguous and dropped, except when the entries are one decision listed twice
(same court and docket number, e.g. an opinion and its amended version): the cite then resolves to one of them and every
entry of the decision gets the same record. Opinions of the same appeal never count as citing each other.

Phases
  python scripts/build_circuit_citator.py --fetch [--limit N] [--workers 16]
      reads every opinion not yet cached from the public R2 mirror (circuit/op/<court>/<year>/<id>.js; public-domain federal
      opinions) and appends its mentions to data/raw/citator_circuit/mentions.jsonl.gz (resumable; only new opinions are read).
  python scripts/build_circuit_citator.py --fetch --rescan
      reads every opinion again into mentions.rescan.jsonl.gz (resumable) and, once all are read without failures, puts it
      in place of mentions.jsonl.gz. Needed once after a change to which cites resolve (Dec 2026: cites shared by one
      decision listed twice); the build keeps using the old cache until the rescan is complete.
  python scripts/build_circuit_citator.py            builds site-data/ccit/ and docs/data/ccit-flags.js from the cache.
  python scripts/build_circuit_citator.py --sample K prints K random flagged cases with their reasons, for spot checks.
"""
import argparse, collections, copy, gzip, zlib, json, os, random, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_citator as bc  # noqa: E402  (sentence_at, classify, trim, clean)
from treatment_aim import aimed  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IX = os.path.join(ROOT, 'docs', 'data', 'circuit-index')
RAW = os.path.join(ROOT, 'data', 'raw', 'citator_circuit')
CACHE = os.path.join(RAW, 'mentions.jsonl.gz')
RESCAN = os.path.join(RAW, 'mentions.rescan.jsonl.gz')
OUT = os.path.join(ROOT, 'site-data', 'ccit')
FLAGS = os.path.join(ROOT, 'docs', 'data', 'ccit-flags.js')
R2 = 'https://opinions.lexconstitutio.com/circuit/op/'
MAXROWS = 15
MAJ = {'majority', 'percuriam', 'plurality', 'combined', 'lead', ''}

REP = r"F\. ?(?:2d|3d|4th)|F\. ?App(?:'|’)x|Fed\. ?Appx\.?"
FULL = re.compile(r"\b(\d{1,4}) (" + REP + r") (\d{1,5})\b")
SHORT = re.compile(r"\b(\d{1,4}) (" + REP + r") at (\d{1,5})\b")
ANYCITE = re.compile(r"\b\d{1,4} (?:" + REP + r"|U\. ?S\.|S\. ?Ct\.|F\. ?Supp\. ?(?:2d|3d)?) \d{1,5}\b")
# subsequent history right after a citation: ", overruled on other grounds by", ", abrogated by", ", vacated", ", rev'd" ...
HIST = re.compile(r"\s*,\s*((?:overruled|abrogated|disapproved|superseded|vacated|withdrawn|reversed|rev['’]d|vac['’]d|amended|aff['’]d|modified)\b)", re.I)
BROAD = re.compile(r"overrul|abrogat|vacat|withdrawn|supersed|rev['’]d|reversed|disapprov|question|doubt|limit|declin|disagree|reject|"
                   r"no longer|undermin|irreconcilable|call\w* into|vitality|criticiz|distinguish|follow|reaffirm|adher|consistent with|accord", re.I)
EN_BANC = re.compile(r"\ben banc\b", re.I)
SHORTANY = re.compile(r"\b\d{1,4} (?:" + REP + r"|U\. ?S\.|S\. ?Ct\.|F\. ?Supp\. ?(?:2d|3d)?) at \d{1,5}\b")
OTHER_HIST = re.compile(r",\s*(?:overruled|abrogated|superseded|disapproved|rev['’]d|vacated)\b[^;]{0,80}?\bby\b", re.I)
# the same court saying it overrules the case itself ("X is hereby abrogated", "we overrule X"): only a court sitting en banc can
STRONG = re.compile(r"\b(?:we (?:now |hereby |today |therefore |expressly )?(?:overrule|abrogate)|(?:is|are) (?:hereby |now |therefore )?(?:overruled|abrogated)(?! (?:on other grounds )?by))\b", re.I)


def n_cites(sent):
    """Distinct cases cited in a sentence, full and short forms (a sentence about several cases is ambiguous)."""
    return len({x.group(0) for x in ANYCITE.finditer(sent)}) + len({x.group(0).split(' at ')[0] for x in SHORTANY.finditer(sent)})


def hist_label(h):
    """The later court's own words for the history, shortened: 'abrogated on other grounds by Kingsley' -> 'Abrogated on other grounds'."""
    h = re.sub(r"(?<=[a-z]) \d{1,2} (?=[a-z])", " ", h)   # line numbers left in some opinions' text
    w = re.split(r",|;|\bby\b|\bsub nom\b|\bas (?:recognized|stated|noted|explained)\b|\bon (?:denial|grant) of\b|\(|\d", h, maxsplit=1)[0].strip()
    for a, b in (("rev['’]d", 'reversed'), ("aff['’]d", 'affirmed'), ("vac['’]d", 'vacated'), ("reh['’]g", 'rehearing'), ("mod['’]d", 'modified')):
        w = re.sub(a, b, w, flags=re.I)
    w = re.sub(r'\s+', ' ', w).strip(' .')
    return (w[:1].upper() + w[1:])[:60]


def key(vol, rep, page):
    k = re.sub(r"[\s.'’]", '', rep).lower()
    return f"{int(vol)}|{ {'fedappx': 'fappx'}.get(k, k) }|{int(page)}"


def docket_key(e):
    """The docket numbers of an entry, normalized ("No. 08-3034, 08-3030" -> ('08-3030', '08-3034')); () when it has none."""
    return tuple(sorted(set(re.findall(r'\d{2,4}-\d{2,6}', e.get('no') or ''))))


def appeal_of(ents):
    """{entry id: (court, docket numbers)} for entries with a docket number: entries that share one are the same appeal."""
    return {i: (c, docket_key(e)) for i, (c, _, e) in ents.items() if docket_key(e)}


def load_index():
    """{entry id: (court, year, entry)} and {cite key: id} for every decision with a reporter citation."""
    ents, cites, holders = {}, {}, collections.defaultdict(list)
    for name in sorted(os.listdir(IX)):
        if not name.endswith('.js'):
            continue
        s = open(os.path.join(IX, name), encoding='utf-8').read()
        m = re.search(r'window\.CIRCUIT_IX\["([^"]+)"\]=', s)
        if not m:
            continue
        arr, _ = json.JSONDecoder().raw_decode(s[m.end():])
        court, year = m.group(1).rsplit('-', 1)
        for e in arr:
            ents[str(e['i'])] = (court, year, e)
            mm = re.match(r'^(\d{1,4}) (.+?) (\d{1,5})$', (e.get('c') or '').strip())
            if mm and re.fullmatch(REP, mm.group(2)):
                holders[key(*mm.groups())].append(str(e['i']))
    for k, ids in holders.items():
        ids = sorted(set(ids))
        if len(ids) == 1:
            cites[k] = ids[0]
            continue
        # a shared cite is ambiguous and dropped, unless it is one decision listed twice (same court and docket number):
        # then it resolves to the entry the Supreme Court reviewed, else the latest (the amended opinion)
        app = {(ents[i][0], docket_key(ents[i][2])) for i in ids}
        if len(app) == 1 and next(iter(app))[1]:
            cites[k] = max(ids, key=lambda i: (bool(ents[i][2].get('rv')), ents[i][2].get('d') or '', i))
    return ents, cites


def paras(d):
    for o in d.get('ops') or []:
        k = (o.get('k') or '').lower()
        txt = [p[0] if isinstance(p, list) else p for p in o.get('p') or []]
        for f in o.get('fn') or []:
            for p in (f[1] if isinstance(f, list) and len(f) > 1 and isinstance(f[1], list) else []):
                txt.append(p[0] if isinstance(p, list) else p)
        yield k, '\n\n'.join(t for t in txt if isinstance(t, str))


def balanced_end(t, i):
    """Index just past the balanced parenthetical starting at t[i] == '(' (or i when there is none)."""
    if i >= len(t) or t[i] != '(':
        return i
    depth = 0
    for j in range(i, min(len(t), i + 900)):
        if t[j] == '(':
            depth += 1
        elif t[j] == ')':
            depth -= 1
            if depth == 0:
                return j + 1
    return i


def depth_at(t, a, lo):
    """Parenthesis depth at offset a, counted from lo (the start of the sentence)."""
    d = 0
    for ch in t[lo:a]:
        if ch == '(':
            d += 1
        elif ch == ')':
            d = max(0, d - 1)
    return d


def history_after(t, b, s0, s1):
    """Subsequent history that follows the citation ending at b: skip ", 789" pins, the court-and-year parenthetical and any
    explanatory parentheticals, then read ", overruled by ...". Returns the history text or ''. Citations inside another
    case's parenthetical are skipped by the caller (depth check)."""
    j = b
    m = re.match(r"(?:\s*(?:,|&|and|n\.)\s*\d{1,5}(?:\s*[-–]\s*\d{1,5})?(?: n\.\s*\d+)?)*", t[j:j + 60])
    j += m.end() if m else 0
    for _ in range(4):
        k = j + len(t[j:j + 3]) - len(t[j:j + 3].lstrip())
        if k < len(t) and t[k] == '(':
            e = balanced_end(t, k)
            if e == k:
                break
            j = e
        else:
            break
    m = HIST.match(t, j, min(len(t), j + 40))
    if not m:
        return ''
    # the history runs to the end of this citation: the next ";" or closing parenthesis at this level, or the sentence end
    k, dep, end = m.start(1), 0, min(len(t), s1, m.start(1) + 400)
    while k < end:
        ch = t[k]
        if ch == '(':
            dep += 1
        elif ch == ')':
            if dep == 0:
                break
            dep -= 1
        elif ch == ';' and dep == 0:
            break
        k += 1
    return bc.clean(t[m.start(1):k]).rstrip(' .,')


def mentions(text, cites, self_id, by_vol):
    """[(cited id, kind ('f' full / 's' short), start, end)] for one text."""
    out, seen = [], set()
    for m in FULL.finditer(text):
        i = cites.get(key(*m.groups()))
        if i and i != self_id:
            out.append((i, 'f', m.start(), m.end()))
            seen.add((int(m.group(1)), key(m.group(1), m.group(2), 0).split('|')[1]))
    if seen:
        for m in SHORT.finditer(text):
            v, r = int(m.group(1)), key(m.group(1), m.group(2), 0).split('|')[1]
            cand = [x for x in by_vol.get((v, r), []) if x[0] <= int(m.group(3)) <= x[0] + 80]
            if cand:
                p, i = max(cand)
                if i != self_id and any(o[0] == i for o in out if o[2] < m.start()):
                    out.append((i, 's', m.start(), m.end()))
    return sorted(out, key=lambda x: x[2])


def read_opinion(d, cites, self_id, by_vol):
    """{cited id: [depth, [[kind, label, hist, sentence, majority], ...]]} for one citing opinion."""
    res = {}
    for k, text in paras(d):
        maj = k in MAJ or 'majority' in k or 'curiam' in k
        ms = mentions(text, cites, self_id, by_vol)
        for i, kind, a, b in ms:
            r = res.setdefault(i, [0, []])
            s0, s1 = bc.sentence_at(text, a, b)
            r[0] += 1
            hist = history_after(text, b, s0, s1) if kind == 'f' and depth_at(text, a, s0) == 0 else ''
            sent = text[s0:s1]
            if hist or BROAD.search(sent):
                n_targets = len({x.group(0) for x in ANYCITE.finditer(sent)})
                label = bc.classify(sent, a - s0, max(1, n_targets)) if maj else 'c'
                r[1].append([kind, label, hist, bc.clean(sent)[:1200], int(maj), a - s0])
    # one sentence per (cited, sentence) is enough
    for r in res.values():
        u, seen = [], set()
        for x in r[1]:
            if x[3] not in seen:
                seen.add(x[3]); u.append(x)
        r[1] = u[:12]
    return res


def read_cache(state=None, path=CACHE):
    """Cached opinions, one dict per line. The file is a series of complete gzip members, one per batch; a member cut off
    by a stopped run is skipped (state['bad'] is set) and its opinions are read again by the next --fetch."""
    if not os.path.exists(path):
        return
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        try:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass
        except (EOFError, OSError, ValueError, __import__('zlib').error):
            if state is not None:
                state['bad'] = True


def write_batch(lines, path=CACHE):
    with open(path, 'ab') as f:
        f.write(gzip.compress(''.join(lines).encode('utf-8')))


def fetch(args):
    ents, cites = load_index()
    os.makedirs(RAW, exist_ok=True)
    path = RESCAN if args.rescan else CACHE
    st = {}
    rows = list(read_cache(st, path))
    if st.get('bad'):     # rewrite the readable part, so batches appended after a cut-off member stay readable
        tmp = path + '.tmp'
        with open(tmp, 'wb') as f:
            f.write(gzip.compress(''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows).encode('utf-8')))
        os.replace(tmp, path)
        print(f'cache repaired: {len(rows)} opinions kept', flush=True)
    done = {r['i'] for r in rows}
    del rows
    todo = [i for i in ents if i not in done and re.fullmatch(r'\d+', i)]
    todo.sort(key=lambda i: ents[i][2].get('d') or '', reverse=True)
    if args.limit:
        todo = todo[:args.limit]
    print(f'{len(ents)} decisions, {len(cites)} citable, {len(done)} cached, {len(todo)} to read', flush=True)
    t0, n, miss, fails, buf = time.time(), 0, 0, 0, []
    import multiprocessing as mp
    jobs = [(i, f'{R2}{ents[i][0]}/{ents[i][1]}/{i}.js') for i in todo]
    with mp.Pool(args.workers, initializer=init_worker, initargs=(cites,)) as pool:
        for i, res in pool.imap_unordered(fetch_one, jobs, chunksize=8):
            if res == 'fail':
                fails += 1
                continue
            buf.append(json.dumps({'i': i, 'm': res}, ensure_ascii=False, separators=(',', ':')) + '\n')
            n += 1
            miss += res is None
            if len(buf) >= 500:
                write_batch(buf, path)
                buf = []
            if n % 2000 == 0:
                print(f'{n}/{len(todo)} read ({miss} without text), {n / (time.time() - t0):.1f}/s', flush=True)
    if buf:
        write_batch(buf, path)
    if args.rescan and (fails or args.limit):
        print('rescan not complete yet: run --fetch --rescan again; the build still uses mentions.jsonl.gz', flush=True)
    elif not fails:
        if args.rescan:
            os.replace(RESCAN, CACHE)      # complete: the rescan becomes the cache
            print('rescan complete: mentions.jsonl.gz replaced', flush=True)
        open(os.path.join(RAW, 'FULL'), 'w').write(time.strftime('%Y-%m-%d %H:%M'))
    print(f'done: {n} read, {miss} without text, {fails} failed (read again next run)', flush=True)


W = {}


def init_worker(cites):
    W['cites'], W['by_vol'] = cites, vol_index(cites)


def get(url):
    """The text at url (R2 serves gzip), or None on 404."""
    import urllib.error, urllib.request
    req = urllib.request.Request(url, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'LexConstitutio-citator'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8')
    except urllib.error.HTTPError as ex:
        if ex.code == 404:
            return None
        raise


def vol_index(cites):
    by_vol = collections.defaultdict(list)
    for k, i in cites.items():
        v, r, p = k.split('|')
        by_vol[(int(v), r)].append((int(p), i))
    return by_vol


def fetch_one(job):
    i, url = job
    for attempt in range(5):
        try:
            s = get(url)
            if s is None:
                return i, None
            d = json.loads(s[s.index('={') + 1:].rstrip().rstrip(';'))
            return i, read_opinion(d, W['cites'], i, W['by_vol'])
        except Exception as ex:   # retry network errors; never record a timeout as missing
            if attempt == 4:
                print('fail', i, ex, flush=True)
                return i, 'fail'
            time.sleep(5 * (attempt + 1) ** 2)   # r2.dev rate-limits bursts (429): back off


# ---------------------------------------------------------------- build
HKIND = [  # (status letter, partial?, label) from the subsequent-history phrase
    (re.compile(r"^(?:overruled|abrogated|disapproved)\b(?=.*\b(?:on other grounds|in part|to the extent|as stated|on another ground)\b)", re.I), 'r', 1, 'Overruled in part'),
    (re.compile(r"^(?:overruled|abrogated)\b", re.I), 'r', 0, 'Overruled'),
    (re.compile(r"^disapproved\b", re.I), 'o', 0, 'Disapproved'),
    (re.compile(r"^(?:vacated|vac['’]d|withdrawn|superseded)\b(?=.*\b(?:reh['’]g|rehearing) en banc\b)", re.I), 'r', 0, 'Vacated for rehearing en banc'),
    (re.compile(r"^(?:superseded)\b(?=.*\b(?:statute|rule|regulation|C\.F\.R|U\.S\.C|U\.S\.S\.G|Guidelines|Fed\. ?Reg|amendment|Congress|Act)\b)", re.I), 'o', 0, 'Superseded by statute or rule'),
    (re.compile(r"^(?:rev['’]d|reversed|vacated|vac['’]d)\b(?=.*\b(?:on other grounds|in part)\b)|^aff['’]d in part\b(?=.*\b(?:rev['’]d|reversed|vacated|vac['’]d)\b)", re.I), 'r', 1, 'Reversed or vacated in part'),
    (re.compile(r"^(?:rev['’]d|reversed)\b", re.I), 'r', 0, 'Reversed'),
    (re.compile(r"^(?:vacated|vac['’]d)\b", re.I), 'r', 0, 'Vacated'),
    (re.compile(r"^aff['’]d\b(?!.*\bin part\b)", re.I), 'g', 0, 'Affirmed'),
]
SC_DISP = {3: ('r', 0, 'Reversed by the Supreme Court'), 4: ('r', 0, 'Reversed by the Supreme Court'),
           5: ('r', 0, 'Vacated by the Supreme Court'), 8: ('r', 0, 'Vacated by the Supreme Court'),
           6: ('r', 1, 'Reversed in part by the Supreme Court'), 7: ('r', 1, 'Reversed in part by the Supreme Court'),
           2: ('g', 0, 'Affirmed by the Supreme Court')}
RANK = {'r': 4, 'o': 3, 'y': 2, 'g': 1, '': 0}
SAME_APPEAL_DAYS = 366


def same_appeal_review(ents, appeal, sc_dates):
    """{entry id: (rv, reviewed entry id)} for entries without their own Supreme Court review link whose appeal (same court
    and docket number) has an opinion the Supreme Court reversed or vacated: within SAME_APPEAL_DAYS of that opinion and
    before the Supreme Court's decision (so a later opinion on remand never inherits it)."""
    from datetime import date
    def day(x):
        try:
            return date.fromisoformat((x or '')[:10])
        except ValueError:
            return None
    fam = collections.defaultdict(list)
    for i, a in appeal.items():
        fam[a].append(i)
    out = {}
    for ids in fam.values():
        if len(ids) < 2:
            continue
        for i in sorted(ids):
            rv = ents[i][2].get('rv')
            if not rv or rv[1] not in SC_DISP or SC_DISP[rv[1]][0] != 'r':
                continue
            di, ds = day(ents[i][2].get('d')), day(sc_dates.get(rv[0]))
            if not di or not ds:
                continue
            for j in ids:
                dj = day(ents[j][2].get('d'))
                if j == i or ents[j][2].get('rv') or not dj or dj >= ds or abs((dj - di).days) > SAME_APPEAL_DAYS:
                    continue
                if j not in out or SC_DISP[rv[1]][1] < SC_DISP[out[j][0][1]][1]:   # in full beats in part
                    out[j] = (rv, i)
    return out
DECLINE = re.compile(r"\b(?:we |I )?(?:respectfully )?(?:disagree with|decline to (?:follow|adopt|extend)|part ways with|are not persuaded by|reject the (?:reasoning|approach|holding) (?:of|in))\b", re.I)


ACTIVE = re.compile(r"^\S+\s+(?:of|the|a|an|our|its|his|her|their|this|that|these|those|any|prior|earlier|[a-z]+ing)\b", re.I)


def hist_kind(h):
    h = re.sub(r"(?<=[a-z]) \d{1,2} (?=[a-z])", " ", h)
    if ACTIVE.match(h):
        return None      # "X, 718 F.3d 138, abrogated the ... requirement": the case did the abrogating, it is not history
    for rx, st, part, lab in HKIND:
        if rx.search(h):
            return st, part, lab
    return None


def by_ref(hist, cites, usc, by_vol=None):
    """The decision a history note names ("overruled by Doe v. Roe, 456 F.3d 789"): ['c', circuit id] or ['s', Supreme Court id]."""
    # "abrogated on other grounds, as recognized in X": X only reports it, it is not the deciding decision
    hist = re.split(r"\b(?:as (?:recognized|stated|noted|explained|discussed)|recognized (?:in|by))\b", hist, maxsplit=1, flags=re.I)[0]
    m = FULL.search(hist)
    if m and cites.get(key(*m.groups())):
        return ['c', cites[key(*m.groups())]]
    m = SHORT.search(hist)
    if m and by_vol is not None:
        v, r = int(m.group(1)), key(m.group(1), m.group(2), 0).split('|')[1]
        cand = [x for x in by_vol.get((v, r), []) if x[0] <= int(m.group(3)) <= x[0] + 80]
        if len(cand) == 1 or (cand and max(cand)[0] > sorted(cand)[-2][0]):
            return ['c', max(cand)[1]]
    m = re.search(r'\b(\d{1,3}) U\. ?S\. (\d{1,4})\b', hist)
    if m and usc.get(f'{int(m.group(1))} U.S. {int(m.group(2))}'):
        return ['s', usc[f'{int(m.group(1))} U.S. {int(m.group(2))}']]
    return None


def build(args):
    ents, cites = load_index()
    sc, usc = {}, {}
    s = open(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), encoding='utf-8').read()
    S, _ = json.JSONDecoder().raw_decode(s[s.index('=') + 1:])
    for c in S['cases']:
        sc[c['id']] = c
        if c.get('cit') and not c.get('sp'):
            usc[re.sub(r'\s+', ' ', c['cit']).strip()] = c['id']
    by_vol = vol_index(cites)
    appeal = appeal_of(ents)
    inherit = same_appeal_review(ents, appeal, {k: c.get('dec') for k, c in sc.items()})
    # an entry whose own cite resolves to another entry of the same appeal is that decision listed twice: it gets its record
    twin = {}
    for i, (_, _, e) in ents.items():
        mm = re.match(r'^(\d{1,4}) (.+?) (\d{1,5})$', (e.get('c') or '').strip())
        if mm and re.fullmatch(REP, mm.group(2)):
            j = cites.get(key(*mm.groups()))
            if j and j != i:
                twin[i] = j
    vpath = os.path.join(RAW, 'llm_verdicts.json')
    verdicts = json.load(open(vpath, encoding='utf-8')) if os.path.exists(vpath) else {}
    checked = json.load(open(os.path.join(ROOT, 'data', 'treatment_checked.json'), encoding='utf-8'))['pairs']   # signals read by hand
    kept = json.load(open(os.path.join(ROOT, 'data', 'circuit_verdicts.json'), encoding='utf-8'))['pairs']      # signals already shown
    from fix_circuit_courts import SAME
    now = lambda p: '|'.join(SAME[i][2] if i in SAME else i for i in p.split('|'))      # a pair read before its second copies were joined
    checked, kept = {now(p): v for p, v in checked.items()}, {now(p): v for p, v in kept.items()}
    cited = collections.defaultdict(dict)   # cited id -> citing id -> [depth, items]
    for r in read_cache():
        for cid, v in (r['m'] or {}).items():
            cited[cid][r['i']] = v
    recs, stat, kinds, cands = {}, collections.Counter(), collections.Counter(), []
    for cid in set(cited) | {i for i, (_, _, e) in ents.items() if e.get('rv')} | set(inherit):
        if cid not in ents:
            continue
        court, year, e = ents[cid]
        d0 = e.get('d') or ''
        rows, reasons = [], []
        for gid, (dep, items) in cited.get(cid, {}).items():
            if gid not in ents:
                continue
            gc, gy, ge = ents[gid]
            if (ge.get('d') or '') < d0:
                continue                           # an earlier decision citing a later cite: amended opinions, not treatment
            if cid in appeal and appeal.get(gid) == appeal[cid]:
                continue                           # an opinion of the same appeal (amended opinion, order on rehearing)
            lab = None
            for kind, _l, hist, sent, maj, pos in items:
                hk = hist_kind(hist) if hist else None
                if hk:
                    reasons.append((hk[0], hk[1], hist_label(hist) or hk[2], gid, sent, pos, 'h', by_ref(hist, cites, usc), hist))
                    lab = lab or [hk[0], hist_label(hist) or hk[2]]
                    continue
                if not maj:
                    continue
                n_t = n_cites(sent)
                l = bc.classify(sent, pos, n_t)
                if l in 'olq' and OTHER_HIST.search(sent):
                    l = 'c'          # the overruling words are another citation's history note, or name this case as the overruler
                sm = STRONG.search(sent) if l == 'o' and gc == court else None
                if sm and abs(sm.start() - pos) < 200 and not re.search(r"\b(?:until|unless|if|when|whether|before|bound|may|might|can|could|would|should|only|once)\b", sent[max(0, sm.start() - 90):sm.start()], re.I) \
                        and '(' not in re.sub(r"\([^()]{0,40}\d{4}\)|\(en banc\)", '', sent[min(pos, sm.start()):max(pos, sm.start())]) and not re.search(r"[“\"]", sent[max(0, sm.start() - 120):sm.start()]):
                    part = int(bool(re.search(r"\b(?:to the extent|insofar as|in part|that holding|our holding|the statement|statements?|dict(?:um|a)|portion|as well)\b", sent, re.I)))
                    lab_s = 'Overruled in part by the same court' if part else 'Overruled by the same court'
                    reasons.append(('r', part, lab_s, gid, sent, pos, 's', ['c', gid], ''))
                    lab = lab or ['r', lab_s]
                    continue
                vk = f'{cid}|{gid}|{zlib.crc32(sent.encode()):08x}'
                if l in 'olq':
                    cands.append({'vk': vk, 'case': e.get('n'), 'cite': e.get('c'), 'label': l, 'sent': sent, 'pos': pos})
                elif gc != court and n_t == 1:
                    dm = DECLINE.search(sent)
                    if dm and abs(dm.start() - pos) < 220 and not bc.NEGATE.search(sent[max(0, dm.start() - 30):dm.start()]) \
                            and not bc.HYPO.search(sent[max(0, dm.start() - 100):dm.start()]):
                        cands.append({'vk': vk, 'case': e.get('n'), 'cite': e.get('c'), 'label': 'x', 'sent': sent, 'pos': pos})
                v = verdicts.get(vk)
                shown = next((t for t, q in kept.get(f'{cid}|{gid}', []) if q in sent), None) if not v else None
                pair = checked.get(f'{cid}|{gid}')
                if shown or v and v.get('ok') and (aimed(e.get('n'), e.get('c'), sent, 'o' if v.get('t') in ('overruled', 'limited') else 'y') if pair is None else pair):          # confirmed by the local model (local_llm_ccit.py): a "possible" signal, never red
                    t = shown or v.get('t')
                    st_a, lab_a = {'overruled': ('o', 'Possible overruling language'), 'limited': ('o', 'Possibly limited'),
                                   'questioned': ('y', 'Questioned'), 'declined': ('y', 'Declined to follow')}.get(t, (None, None))
                    if st_a:
                        reasons.append((st_a, 0, lab_a, gid, sent, pos, 'a', None, ''))
                        lab = lab or [st_a, lab_a]
            rows.append([gid, dep, lab])
        rv = e.get('rv')
        if rv and rv[1] in SC_DISP and sc.get(rv[0]):
            st, part, labl = SC_DISP[rv[1]]
            reasons.append((st, part, labl, '', '', 0, 'v', ['s', rv[0]], ''))
        if rv and rv[1] in SC_DISP:
            reasons = [r for r in reasons if not (r[6] == 'h' and re.match(r"(?:rev|vac|aff)", r[8], re.I))]
        elif cid in inherit and sc.get(inherit[cid][0][0]):
            st, part, labl = SC_DISP[inherit[cid][0][1]]
            reasons.append((st, part, labl + ' (same appeal)', '', '', 0, 'v', ['s', inherit[cid][0][0]], ''))
            kinds['same appeal'] += 1
        if not rows and not reasons:
            continue
        st = max((r[0] for r in reasons), key=lambda x: RANK[x], default='')
        date = lambda g: (ents[g][2].get('d') or '') if g in ents else ''
        # strongest first; within a status, Supreme Court review, then history notes, earliest first (the decision that did it)
        reasons.sort(key=lambda r: (-RANK[r[0]], {'v': 0, 'h': 1, 's': 2, 'a': 3}[r[6]], r[1], not r[7], date(r[3]), r[3], r[4]))
        top, seen = [], set()
        for r in reasons:
            lab = r[2].lower()
            k = (lab, tuple(r[7][:2]) if r[7] else 'none')    # one entry per label and deciding decision
            if k in seen or (not r[7] and any(x[0] == lab for x in seen)):
                continue
            seen.add(k)
            kinds[r[6] + r[0]] += 1
            meta = lambda g: [g, ents[g][0], ents[g][2].get('d') or '', ents[g][2].get('n') or '', ents[g][2].get('c') or ''] if g in ents else None
            by = r[7]
            if by and by[0] == 'c':
                by = ['c'] + (meta(by[1]) or [by[1]])
            top.append([r[0], r[1], r[2], meta(r[3]) if r[3] else None, bc.trim(r[4], r[5] + (120 if r[6] == 'h' else 0)) if r[4] else '', r[6], by])
            if len(top) == 5:
                break
        partial = int(st == 'r' and all(x[1] for x in top if x[0] == 'r'))
        neg = sum(1 for x in rows if x[2] and x[2][0] != 'g')
        rows.sort(key=lambda x: (date(x[0]), x[0]), reverse=True)
        rows.sort(key=lambda x: (not x[2], -RANK[x[2][0]] if x[2] else 0, -x[1]))
        out_rows = []
        for gid, dep, lab in rows[:MAXROWS]:
            gc, gy, ge = ents[gid]
            nm = ge.get('n') or ''
            out_rows.append([gid, gc, ge.get('d') or '', nm if len(nm) <= 80 else nm[:78].rstrip() + '…', ge.get('c') or '', dep] + (lab if lab else []))
        recs[cid] = {'s': st, 'p': partial, 'n': len(rows), 'ng': neg, 'f': top, 'l': out_rows}
        stat[st + ('p' if partial else '') or '-'] += 1
    for i, j in twin.items():        # one decision listed twice: the twin shows the record of the entry the cite resolves to
        if j in recs and (i not in recs or (RANK[recs[j]['s']], recs[j]['n']) > (RANK[recs[i]['s']], recs[i]['n'])):
            recs[i] = copy.deepcopy(recs[j])
            stat['twin'] += 1
    old = sum(open(os.path.join(OUT, f), encoding='utf-8').read().count('"ng":') for f in os.listdir(OUT)) if os.path.isdir(OUT) else 0
    if len(recs) < 0.9 * old:       # a missing or cut-off cache must never replace the published records with fewer
        sys.exit(f'only {len(recs)} decisions with a record, {old} published: nothing written; run --fetch to the end first')
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    per = collections.defaultdict(dict)
    for cid, r in recs.items():
        per[f'{ents[cid][0]}-{ents[cid][1]}'][cid] = r
    for k, d in per.items():
        # citing decisions are listed once per file in "_" ({id: [court, date, name, cite]}); rows keep [id, mentions, status?, label?]
        tab = {}
        for r in d.values():
            rows = []
            for x in r['l']:
                tab[x[0]] = x[1:5]
                rows.append([x[0]] + x[5:])
            r['l'] = rows
        d['_'] = tab
        with open(os.path.join(OUT, k + '.js'), 'w', encoding='utf-8') as f:
            f.write('window.CCIT=window.CCIT||{};window.CCIT_G=window.CCIT_G||{};(function(d){Object.assign(window.CCIT_G,d._);delete d._;Object.assign(window.CCIT,d);})('
                    + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ');')
    flags = {k: [] for k in ('r', 'rp', 'o', 'y')}   # y: only from local-model-confirmed sentences
    for cid, r in recs.items():
        if r['s'] in ('r', 'o', 'y'):
            flags['rp' if r['s'] == 'r' and r['p'] else r['s']].append(cid)
    with open(FLAGS, 'w', encoding='utf-8') as f:
        f.write('window.CCIT_FLAGS=' + json.dumps({k: sorted(v) for k, v in flags.items()}, separators=(',', ':')) + ';')
    with open(os.path.join(RAW, 'candidates.jsonl'), 'w', encoding='utf-8') as f:
        for c in cands:
            f.write(json.dumps(c, ensure_ascii=False) + '\n')
    print(f'{len(recs)} decisions with later citations or review; status {dict(stat)}; reasons {dict(kinds)}; '
          f'{len(cands)} sentence candidates for the local-model check (not shown)')
    if args.sample:
        pool = [c for c, r in recs.items() if any(x[0] in args.kinds and x[5] in args.src for x in r['f'])]
        random.seed(args.seed)
        for cid in random.sample(pool, min(args.sample, len(pool))):
            c, y, e = ents[cid]
            print(f"\n== {e['n']}, {e.get('c')} ({c} {y})  status {recs[cid]['s']}{' (in part)' if recs[cid]['p'] else ''}")
            for x in recs[cid]['f']:
                g = x[3] or ['', 'Supreme Court', '', '', '']
                print(f"  [{x[0]}{'p' if x[1] else ''}/{x[5]}] {x[2]} by {x[6]} :: in {g[3]} {g[4]} :: {x[4][:420]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--rescan', action='store_true', help='with --fetch: read every opinion again (after a change to cite resolution)')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--sample', type=int, default=0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--kinds', default='roy')
    ap.add_argument('--src', default='vhs')
    a = ap.parse_args()
    fetch(a) if a.fetch else build(a)


if __name__ == '__main__':
    main()
