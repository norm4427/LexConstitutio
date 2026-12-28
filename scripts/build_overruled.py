"""Build docs/data/overruled.js: every Supreme Court decision the Court has overruled (in whole or in part) and the decision
that overruled it, matched to the site's case records and checked against the opinion text where it is cached.

Sources (facts only; both credited on the page):
  1. Constitution Annotated, "Table of Supreme Court Decisions Overruled by Subsequent Decisions" (Congressional Research
     Service; a U.S. government work, public domain). constitution.congress.gov refuses scripts (403), so the table is read
     from the 2022 GPO edition of the Constitution Annotated on GovInfo, which scripts/conan_fetch.sh already downloads
     (data/raw/conan/g42.pdf = GPO-CONAN-2022-42.pdf; text via `pdftotext -raw -f 11 -l 24 g42.pdf g42_overruled.txt`).
     It lists constitutional decisions only, up to June 2022.
  2. Wikipedia, "List of overruled United States Supreme Court decisions" (CC BY-SA 4.0; wikitext cached by build_games.py in
     data/raw/games/overruled.json). Facts only (names, citations, topic headings, "in part"), linked and credited.
  3. A later Supreme Court opinion's own words, for the few overrulings and repudiations neither table records
     (scripts/overruled_opinion.json: Collector v. Hubbard, overruled in part by Pollock as Eisner v. Macomber states;
     Lochner v. New York, repudiated in Ferguson v. Skrupa). Each quotation is checked against the majority text in
     docs/data/op; these pairs carry source letter 'o', the opinion that says it ('via') and the quotation ('q').
Cross-check: the Supreme Court Database's precedentAlteration flag (cases coded as formally altering precedent).

Matching is strict: U.S. Reports citation first, then docket number plus year (slip opinions), then the parties' first
words plus year (decision year within one). Unmatched sides stay in the list as text.
Verification: the overruling opinion (Caselaw Access Project text for U.S. Reports volumes 150-572 and S. Ct. 134-140,
else the AI-brief opinion cache or slip opinion text) must mention the overruled case, by its cite or the first party's
name, within 400 characters of overrul*/overturn*/abrogat*/disapprov*/repudiat*/"no longer ...". v: 2 verified, 1 text
read but no mention found, 0 no text cached. Run from the repo root after build_stats.py:
    python scripts/build_overruled.py
"""
import collections, glob, gzip, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CONAN_PDF = 'data/raw/conan/g42.pdf'
CONAN_TXT = 'data/raw/conan/g42_overruled.txt'
WIKI = 'data/raw/games/overruled.json'
STATED = 'scripts/overruled_opinion.json'
OUT = 'docs/data/overruled.js'
NOTE = re.compile(r'\((in part|per curiam|plurality opinion|[^()]*(?:concurring|dissenting)[^()]*)\)', re.I)
RAWCITE = re.compile(r'\d+ U\.S\.(?: \(\d+ [A-Z][a-z]+\.?\))? \d+(?:, \d+)?(?: \d{4})? \(\d{4}\)')
CITE = re.compile(r'(\d{1,3}) U\.?\s?S\.?(?: \(\d+ [A-Z][a-z]+\.?\))? (\d{1,4})')


def norm_cite(s):
    m = CITE.search(s or '')
    return f'{m.group(1)} U.S. {m.group(2)}' if m else None


def clean(s):
    return re.sub(r'^(?:\d{4}\s+)+', '', re.sub(r'\s+', ' ', re.sub(r"''+|\[\[|\]\]", '', s or '')).replace('�', '’').strip(' ,;'))


def parse_conan():
    if not os.path.exists(CONAN_TXT):
        subprocess.run(['pdftotext', '-raw', '-f', '11', '-l', '24', CONAN_PDF, CONAN_TXT], check=True)
    lines = [l.strip() for l in open(CONAN_TXT, encoding='utf-8', errors='replace').read().replace('\f', '\n').split('\n')]
    skip = {'', 'Overruling', 'Decision', 'Year of', 'Decision(s)', 'Overruled', 'Year(s) of', 'continues', 'Appendix and Resources',
            'TABLE OF SUPREME COURT DECISIONS', 'OVERRULED BY SUBSEQUENT DECISION', 'TABLE OF OVERRULED DECISIONS', 'APPENDIX AND RESOURCES'}
    lines = [l for l in lines if l not in skip and not re.fullmatch(r'Appx\.\d+(\.\d+)?', l)]
    # a page number such as 2437 looks like a year: drop 4-digit numbers above 2022
    lines = [l for l in lines if not (re.fullmatch(r'\d{4}', l) and int(l) > 2022)]
    rows, mode, name, over = [], 'name', [], []
    for l in lines:
        if mode == 'name':
            if not RAWCITE.search(' '.join(name)) and not re.search(r'No\. [\w-]+ \(U\.S\. [^)]*\)\s*$', ' '.join(name)):
                l = re.sub(r'^(?:\d{4}\s+)+', '', l)
                if l:
                    name.append(l)
                continue
            m = re.match(r'^(\d{4}) (.+)$', l)
            if m:
                mode, over = 'over', [m.group(2)]
            elif not re.fullmatch(r'(?:\d{4}\s*)+', l):
                name.append(l)
        else:
            if re.fullmatch(r'(?:\d{4}\s*)+', l):
                rows.append((' '.join(name), ' '.join(over)))
                mode, name, over = 'name', [], []
            else:
                over.append(l)
    pairs = []
    for ng, ov in rows:
        m = re.search(r'(No\. [\w-]+ \(U\.S\. ([A-Z][a-z]+\.?) (\d+), (\d{4})\)|\d+ U\.S\.(?: \(\d+ [A-Z][a-z]+\.?\))? \d+(?:, \d+)?(?: \d{4})? \((\d{4})\))(?:\s*\([^()]*\))*\s*$', ng)
        if not m:
            print('  conan: cannot read overruling cell:', ng[:80])
            continue
        gname = clean(ng[:m.start()])
        ginfo = {'name': gname}
        dm = re.match(r'No\. ([\w-]+) \(U\.S\. ([A-Z][a-z]+)\.? (\d+), (\d{4})\)', m.group(1))
        if dm:
            ginfo.update(docket=dm.group(1), year=int(dm.group(4)))
        else:
            ginfo.update(cite=norm_cite(m.group(1)), year=int(m.group(5)))
        for ent in re.split(r';\s*(?=[A-Z])', ov):
            em = re.search(r'(\d+ U\.S\.(?: \(\d+ [A-Z][a-z]+\.?\))? \d+(?:, \d+)?(?: \d{4})?) \((\d{4})\)', ent)
            if not em:
                print('  conan: cannot read overruled entry:', ent[:80])
                continue
            nm = NOTE.findall(ent[em.end():]) + NOTE.findall(ent[:em.start()])
            pairs.append({'g': ginfo, 'o': {'name': clean(ent[:em.start()].split('(in part)')[0]), 'cite': norm_cite(em.group(1)), 'year': int(em.group(2))},
                          'part': any(n.lower() == 'in part' for n in nm)})
    return pairs


def parse_wiki():
    text = json.load(open(WIKI, encoding='utf-8'))
    topic = ''
    out = []
    for blk in re.split(r'\n(?=[;=]|\|-)', text):
        h = re.match(r'[;=]+\s*(.+?)\s*=*\s*$', blk.split('\n')[0])
        if h and not blk.startswith('|-'):
            topic = re.sub(r"''", '', h.group(1).strip('= '))
            continue
        cells = [c for c in re.split(r'\n\|', blk) if '[[' in c]
        if len(cells) >= 2 and not topic.startswith(('See also', 'References')):
            a, b = cells[0], cells[1]
            def parse(c):
                l = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", c)
                y = re.search(r'\((\d{4})\)', c)
                return {'name': clean((l.group(2) or l.group(1)) if l else ''), 'cite': norm_cite(c), 'year': int(y.group(1)) if y else None,
                        'part': bool(re.search(r'in part', c, re.I))}
            o, g = parse(a), parse(b)
            if o['name'] and g['name']:
                out.append({'o': o, 'g': g, 'part': o['part'], 'topic': topic})
    return out


def sitecases():
    t = open('docs/data/scotus.js', encoding='utf-8').read()
    cs = json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))['cases']
    term, area = {}, {}
    for f in glob.glob('docs/data/stcases-*.js'):
        t = open(f, encoding='utf-8').read()
        for r in json.loads(t[t.index('=') + 1:].rstrip().rstrip(';')):
            if r[1]:
                term[r[1]], area[r[1]] = r[0], r[11]
    return cs, term, area


def op_majority_text(cid):
    """Majority text of a decision from the site's opinion reader file (docs/data/op/<id>.js), whitespace normalised."""
    p = f"docs/data/op/{(cid or '').replace('/', '_')}.js"
    if not cid or not os.path.exists(p):
        return ''
    s = open(p, encoding='utf-8').read()
    d, _ = json.JSONDecoder().raw_decode(s[re.search(r'\]=', s).end():])
    return re.sub(r'\s+', ' ', ' '.join(par[0] for o in d['ops'] if o.get('k') == 'majority' for par in o['p'] if par and isinstance(par[0], str)))


def stated_treatment(cs, term, area, chief):
    """Pairs and repudiations from scripts/overruled_opinion.json: treatment a later opinion states in its own words that
    neither source table records. Returns (pairs, rep) in the shapes of the output file; a quotation that is not in the
    opinion's majority text stops the build."""
    by_cit = collections.defaultdict(list)
    for c in cs:
        for k in () if c.get('sp') else (c.get('cit'), c.get('citUS')):
            if k:
                by_cit[norm_cite(k) or k].append(c)
    cyear = lambda c: int(c['dec'][:4]) if c.get('dec') else (int(c['y']) if c.get('y') else None)

    def ref(cite):
        lst = sorted(by_cit.get(cite, []), key=lambda c: (not c.get('ds'), c['id'].startswith('scdb/')))
        assert lst, ('no site record for', cite)
        return [lst[0]['id'], lst[0]['n'], cite, cyear(lst[0])]
    pairs, rep = [], []
    for it in json.load(open(STATED, encoding='utf-8'))['items']:
        src = ref(it['src'])
        txt = op_majority_text(src[0])
        for piece in it['q'].split(' … '):
            assert piece.strip(' .') in txt, ('quote not found in the opinion text', it['src'], piece[:60])
        o = ref(it['o'])
        if it['kind'] == 'pair':
            g = ref(it['g'])
            y = term.get(g[0]) or g[3]
            pairs.append({'o': o, 'g': g, 'p': it['part'], 'v': 2, 's': 'o', 't': it.get('t', ''), 'a': area.get(o[0]) or area.get(g[0]) or 0,
                          'y': y, 'c': chief.get(y) or chief.get((y or 0) - 1) or '', 'via': src, 'q': it['q']})
        else:
            rep.append({'c': o, 'k': it['k'], 'q': it['q'], 'by': [ref(b) for b in it['by']], 'p': it['part'], 's': src})
    return pairs, rep


def nkey(n):
    n = re.sub(r"[‘’�]", "'", n or '')
    m = re.match(r"^(?:The )?([A-Z][\w'.&-]*)[^v]*? v\. (?:The )?([A-Z][\w'.&-]*)", n)
    return (m.group(1) + '|' + m.group(2)).lower() if m else n.lower()


def main():
    cs, term, area = sitecases()
    by_cit = collections.defaultdict(list)
    by_dk = collections.defaultdict(list)
    by_key = collections.defaultdict(list)
    for c in cs:
        for k in () if c.get('sp') else (c.get('cit'), c.get('citUS')):
            if k:
                by_cit[norm_cite(k) or k].append(c)
        if c.get('d'):
            by_dk[c['d'].strip().lower()].append(c)
        by_key[nkey(c['n'])].append(c)
    cyear = lambda c: int(c['dec'][:4]) if c.get('dec') else (int(c['y']) if c.get('y') else None)

    def pick(lst):
        # several records for one decision (SCDB copy and a full record): prefer the one with a summary
        lst = sorted(lst, key=lambda c: (not c.get('ds'), c['id'].startswith('scdb/')))
        return lst[0] if lst else None

    # Wikipedia short names that no rule would match (docket numbers as on the site)
    ALIAS = {'Janus v. AFSCME': ('16-1466', 2018), 'National Republican Senatorial Committee v. FEC': ('24-621', 2026)}

    def find(info):
        """(case record or None, how it matched: 'cite', 'docket' or 'name')"""
        if info['name'] in ALIAS and not info.get('docket'):
            info = dict(info, docket=ALIAS[info['name']][0], year=ALIAS[info['name']][1])
        if info.get('cite') and by_cit.get(info['cite']):
            return pick(by_cit[info['cite']]), 'cite'
        if info.get('docket'):
            h = [x for x in by_dk.get(info['docket'].lower(), []) if cyear(x) in (info.get('year'), (info.get('year') or 0) - 1, (info.get('year') or 0) + 1)]
            if h:
                return pick(h), 'docket'
        if info.get('year'):
            h = [x for x in by_key.get(nkey(info['name']), []) if cyear(x) is not None and abs(cyear(x) - info['year']) <= 1]
            if h:
                return pick(h), 'name'
        return None, None

    conan, wiki = parse_conan(), parse_wiki()
    print(f'Constitution Annotated rows: {len(conan)}; Wikipedia rows: {len(wiki)}')
    merged = {}
    # (overruled name key, overruling key) and (overruled key, overruling name key) -> merged key, so the same pair from both
    # sources merges when one source's citation is off by a page (Minturn v. Maynard: Wikipedia 58 U.S. 476, CA 58 U.S. 477)
    alias = {}
    for src, rows in (('c', conan), ('w', wiki)):
        for r in rows:
            o, g = dict(r['o']), dict(r['g'])
            (oc, ho), (gc, hg) = find(o), find(g)
            # both sides on one record: a same-name decision (Reid v. Covert 1956 and its 1957 rehearing) was matched by name
            # only; the side matched by name alone is the wrong record, so it stays text
            if oc and gc and oc['id'] == gc['id']:
                if ho == 'name':
                    oc = None
                if hg == 'name':
                    gc = None
                if oc and gc:
                    print('  same record on both sides, left as text:', o['name'], g['name'])
                    oc = gc = None
            ko = oc['id'] if oc else (o.get('cite') or nkey(o['name']))
            kg = gc['id'] if gc else (g.get('cite') or g.get('docket') or nkey(g['name']))
            a1, a2 = ('o', nkey(o['name']), kg), ('g', ko, nkey(g['name']))
            key = (ko, kg)
            if key not in merged:
                key = alias.get(a1) if a1 in alias and not (oc and merged[alias[a1]]['oc']) else \
                      alias.get(a2) if a2 in alias and not (gc and merged[alias[a2]]['gc']) else key
            e = merged.setdefault(key, {'o': o, 'g': g, 'oc': oc, 'gc': gc, 's': '', 'part': False, 'topic': ''})
            alias.setdefault(a1, key)
            alias.setdefault(a2, key)
            if oc and not e['oc']:
                e['o'], e['oc'] = o, oc
            if gc and not e['gc']:
                e['g'], e['gc'] = g, gc
            if src not in e['s']:
                e['s'] += src
            e['part'] = e['part'] or r['part']
            e['topic'] = e['topic'] or r.get('topic', '')
            for k in ('cite', 'year'):
                if not e['g'].get(k) and g.get(k):
                    e['g'][k] = g[k]
    pairs = list(merged.values())

    # opinion text
    capdir = 'data/raw/cap/text'
    texts = {}

    def load_vol(vol):
        p = f'{capdir}/us-{vol}.json.gz'
        if not os.path.exists(p):
            return
        for e in json.load(gzip.open(p, 'rt', encoding='utf-8')):
            if e.get('cite'):
                texts.setdefault(norm_cite(e['cite']) or e['cite'], []).append(e)

    def majority(ops):
        m = [o for o in ops if o['type'] == 'majority']
        return m or [o for o in ops if 'dissent' not in o['type']]

    def opinion_text(c, info):
        cite = (c or {}).get('cit') and norm_cite(c['cit']) or info.get('cite')
        parts = []
        if cite:
            vol = int(cite.split()[0])
            if 150 <= vol <= 572 and vol not in loaded:
                load_vol(vol)
                loaded.add(vol)
            for e in texts.get(cite, []):
                parts += [o['text'] for o in majority(e['ops'])]
        if not parts and c and cyear(c) and 2014 <= cyear(c) <= 2020:
            if not scx:
                for v in range(134, 141):
                    q = f'{capdir}/s-ct-{v}.json.gz'
                    if os.path.exists(q):
                        for e in json.load(gzip.open(q, 'rt', encoding='utf-8')):
                            scx[(nkey(e['name']), int(e['date'][:4]))] = e
            for dy in (0, 1, -1):
                e = scx.get((nkey(c['n']), cyear(c) + dy))
                if e:
                    parts += [o['text'] for o in majority(e['ops'])]
                    break
        if not parts and c:
            for d in ('data/raw/aibriefs/op', 'data/raw/slip', 'data/raw/opinions'):
                p = f"{d}/{c['id'].replace('/', '_')}.txt"
                if os.path.exists(p):
                    parts.append(open(p, encoding='utf-8', errors='replace').read())
                    break
        return re.sub(r'\s+', ' ', ' '.join(parts))
    loaded, scx = set(), {}
    GEN = {'united', 'state', 'states', 'in', 'ex', 'the', 'people', 'commonwealth', 'matter', 'estate', 'city', 'county', 'board', 'department', 'commissioner'}
    VERB = re.compile(r'overrul|overturn|abrogat|disapprov|repudiat|no longer (?:good|control|bind|follow|be followed|stand|authorit|\w+ (?:good|controlling))|wrongly decided|cannot stand', re.I)
    NOTVERB = re.compile(r"overrul\w*\s+(?:the |an? |his |her |their |its )?(?:\w+[’']s |\w+ )?(?:objection|motion|demurrer|exception|request)", re.I)
    HEDGE = re.compile(r"argue|urge|asks? |asked|invit|contend|suggest|declin|refus|need not|\bnot\b|n[o’']t |no (?:need|occasion|reason)|neither|whether|should|would|could|might|if we|dissent|doubt|criticiz", re.I)

    def says_overruled(win):
        win = NOTVERB.sub('', win)
        return any(not HEDGE.search(win[max(0, m.start() - 70): m.start()]) for m in VERB.finditer(win))
    for p in pairs:
        txt = opinion_text(p['gc'], p['g'])
        p['v'] = 0
        if len(txt) > 3000:
            p['v'] = 1
            oc = (p['oc'] or {}).get('cit') or p['o'].get('cite')
            pats = []
            if oc:
                v, pg = norm_cite(oc).split()[0], norm_cite(oc).split()[2]
                pats.append(re.escape(v) + r' U\. ?S\. ' + re.escape(pg))
            name = clean(p['o']['name']).replace('’', "'")
            m = re.match(r'(.+?) v\. (.+)', name)
            words = [w for w in re.findall(r"[A-Z][\w'.&-]+", m.group(1))] if m else re.findall(r"[A-Z][\w'.&-]+", name)
            words = [w for w in words if w.lower().rstrip('.') not in GEN]
            if not words and m:
                words = [w for w in re.findall(r"[A-Z][\w'.&-]+", m.group(2)) if w.lower().rstrip('.') not in GEN]
            if words:
                pats.append(re.escape(words[0]) + r'(?![\w-])')
            for pat in pats:
                for mm in re.finditer(pat, txt):
                    win = txt[max(0, mm.start() - 400): mm.end() + 400] if pat is pats[0] and oc else txt[max(0, mm.start() - 300): mm.end() + 300]
                    if says_overruled(win):
                        p['v'] = 2
                        break
                if p['v'] == 2:
                    break

    # SCDB cross-check
    import build_precedents as bp
    alt = bp.scdb_alteration([{'id': c['id'], 'cit': c.get('cit'), 'n': c['n']} for c in cs])
    named = {p['gc']['id'] for p in pairs if p['gc']}
    listed_not_flagged = sorted({p['gc']['id'] for p in pairs if p['gc'] and p['gc']['id'] not in alt})
    flagged_unnamed = sorted(alt - named)
    both = sorted(named & alt)

    def rec(info, c):
        site = next((u for u in (norm_cite((c or {}).get(k) or '') for k in ('citUS', 'cit')) if u), '')   # the site's U.S. cite; Wikipedia's list has slips
        r = [c['id'] if c else None, info['name'], site or info.get('cite') or '',
             (cyear(c) if c else None) or info.get('year')]
        return r
    stt = open('docs/data/stats.js', encoding='utf-8').read()
    stt = json.loads(stt[stt.index('=') + 1:].rstrip().rstrip(';'))
    chief = {t['t']: t['chief'] for t in stt['terms']}
    outp = []
    for p in pairs:
        o, g = rec(p['o'], p['oc']), rec(p['g'], p['gc'])
        outp.append({'o': o, 'g': g, 'p': 1 if p['part'] else 0, 'v': p['v'], 's': p['s'], 't': p['topic'],
                     'a': area.get((p['oc'] or {}).get('id')) or area.get((p['gc'] or {}).get('id')) or 0,
                     'y': term.get((p['gc'] or {}).get('id')) or g[3]})
        outp[-1]['c'] = chief.get(outp[-1]['y']) or chief.get((outp[-1]['y'] or 0) - 1) or ''
    st_pairs, st_rep = stated_treatment(cs, term, area, chief)
    have = {(p['o'][0], p['g'][0]) for p in outp}
    outp += [p for p in st_pairs if (p['o'][0], p['g'][0]) not in have]
    outp.sort(key=lambda x: (-(x['g'][3] or 0), x['g'][1]))
    # case id -> pair indexes, and scdb-flagged ids with no named precedent
    # decisions the Constitution Annotated itself calls repudiated / abandoned / no longer good law (not formally overruled)
    rep = []
    overruled_ids = {p['o'][0] for p in outp if p['o'][0]}
    for it in json.load(open('scripts/repudiated_ca.json', encoding='utf-8'))['items']:
        txt = re.sub(r'\s+', ' ', open(f"data/raw/conan/{it['g']}.txt", encoding='utf-8', errors='replace').read())
        assert it['q'] in txt, ('quote not found in the Constitution Annotated text', it['cite'])
        c = pick(by_cit.get(it['cite'], []))
        if not c or c['id'] in overruled_ids:
            print('  repudiated: skipped', it['cite'], bool(c))
            continue
        by = []
        for b in it['by']:
            bc = pick(by_cit.get(b, []))
            by.append([bc['id'] if bc else None, bc['n'] if bc else b, b, cyear(bc) if bc else None])
        rep.append({'c': [c['id'], c['n'], it['cite'], cyear(c)], 'k': it['k'], 'q': it['q'], 'by': by, 'p': it['part'], 'g': it['g']})
    rep += [r for r in st_rep if r['c'][0] not in overruled_ids]
    rep.sort(key=lambda r: r['c'][3] or 0)
    print(f'repudiated per Constitution Annotated (not in the overruled table): {len(rep)}')
    data = {'rep': rep, 'pairs': outp, 'flag': flagged_unnamed, 'areas': stt['areas'], 'cross': {'both': len(both), 'flagged': len(flagged_unnamed), 'notflag': len(listed_not_flagged), 'unmatched': sum(1 for p in pairs if not (p['oc'] and p['gc']))}, 'gen': __import__('time').strftime('%Y-%m-%d')}
    open(OUT, 'w', encoding='utf-8').write('window.OVERRULED=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')

    f = lambda pred: sum(1 for p in pairs if pred(p))
    print(f"pairs: {len(pairs)} (Constitution Annotated {f(lambda p: 'c' in p['s'])}, Wikipedia {f(lambda p: 'w' in p['s'])}, "
          f"both {f(lambda p: p['s'] == 'cw' or p['s'] == 'wc')}, CA only {f(lambda p: p['s'] == 'c')}, Wikipedia only {f(lambda p: p['s'] == 'w')})")
    print(f"partial: {f(lambda p: p['part'])}; overruled matched to site {f(lambda p: p['oc'])}, overruling matched {f(lambda p: p['gc'])}, both {f(lambda p: p['oc'] and p['gc'])}")
    print(f"verified (2) {f(lambda p: p['v'] == 2)}, text but no mention (1) {f(lambda p: p['v'] == 1)}, no text (0) {f(lambda p: p['v'] == 0)}")
    print(f'overruling cases: {len(named)}; SCDB flagged {len(alt)}: in both {len(both)}, flagged with no named precedent {len(flagged_unnamed)}; listed not flagged {len(listed_not_flagged)}')
    json.dump({'both': both, 'flagged_unnamed': flagged_unnamed, 'listed_not_flagged': listed_not_flagged,
               'unmatched': [[p['o']['name'], p['g']['name']] for p in pairs if not (p['oc'] and p['gc'])],
               'v1': [[p['o']['name'], p['g']['name']] for p in pairs if p['v'] == 1], 'v0': [[p['o']['name'], p['g']['name']] for p in pairs if p['v'] == 0]},
              open('data/raw/overruled_report.json', 'w', encoding='utf-8'), indent=0, ensure_ascii=False)


if __name__ == '__main__':
    main()
