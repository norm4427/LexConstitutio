"""Link each Supreme Court case to the federal court of appeals decision it reviewed, and import the decisions the circuit
section does not hold yet (PLANS/scotus-lower-courts.md).

Sources, all on disk, no API calls: the Supreme Court Database (which cases came from a court of appeals, the disposition),
the Court's own opinion text (Caselaw Access Project volumes for U.S. 1-572, the site's opinion shards after that), and
CourtListener's quarterly bulk dumps (citations, opinion clusters, opinions; Free Law Project, data CC0, opinions public domain).

  python scripts/scotus_lower.py --candidates   reporter cites of the decision below in each opinion -> data/raw/lowercourts/candidates.json
  python scripts/scotus_lower.py --clusters     CourtListener metadata for candidates not in clusters.jsonl -> data/raw/lowercourts/clusters_extra.jsonl
  python scripts/scotus_lower.py --match        strict check (same circuit, filed before the decision, shared party name)
                                                -> data/raw/lowercourts/links.json, sample.md (50 random links for hand checking)
  python scripts/scotus_lower.py --import       opinion text of linked decisions not on file (one pass over the 55 GB opinions dump,
                                                about 2.5 hours; run detached) -> appended to data/raw/circuits/op/ and clusters.jsonl
  python scripts/scotus_lower.py --dockets      the Court's docket pages (2001 Term on, and pending cases): lower court, its case numbers,
                                                decision date -> data/raw/lowercourts/dockets.json (cached pages in dockets/, 1.2 s apart)
  python scripts/scotus_lower.py --dmatch       match those case numbers to the circuit index -> docket_links.json (wins over the cite match)
  python scripts/scotus_lower.py --publish      docs/data/sc-lower.js (Supreme Court case -> decision below, with the disposition)
Then: build_circuits.py --flag --shards --index --upload (the index marks reviewed decisions), stamp.sh, fix_text.py.
Run from the repo root.
"""
import argparse, bz2, collections, csv, glob, gzip, io, json, os, random, re, sys, time

OUT = 'data/raw/lowercourts'
CIRC = 'data/raw/circuits'
RAW = 'data/raw/cl-bulk'
DATE = '2026-09-30'
SCDB = ['data/raw/scdb/csv/SCDB_Legacy_07_justiceCentered_Citation.csv', 'data/raw/scdb/csv/SCDB_2026_01_justiceCentered_Citation.csv']
CA = {8: 'cafc', 32: 'cadc', **{20 + i: f'ca{i}' for i in range(1, 12)}}
DISP = {2: 'affirmed', 3: 'reversed', 4: 'reversed and remanded', 5: 'vacated and remanded', 6: 'affirmed in part, reversed in part',
        7: 'affirmed in part, reversed in part, and remanded', 8: 'vacated', 9: 'dismissed', 10: 'question certified', 1: 'motion granted'}
TEXT_FIELDS = ('html_with_citations', 'html_lawbox', 'html_columbia', 'html_anon_2020', 'xml_harvard', 'html', 'plain_text')
csv.field_size_limit(2 ** 31 - 1)


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def rows(table):
    f = io.TextIOWrapper(bz2.open(os.path.join(RAW, f'{table}-{DATE}.csv.bz2'), 'rb'), encoding='utf-8', errors='replace', newline='')
    return csv.DictReader(f, escapechar='\\', doublequote=False)


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def jdump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(path + '.tmp', path)


# ---------------------------------------------------------------- Supreme Court side

def scdb_cases():
    """One record per SCDB case whose source is a federal court of appeals."""
    out = {}
    for fn in SCDB:
        with open(fn, encoding='latin-1', newline='') as f:
            for r in csv.DictReader(f):
                if r['caseId'] in out:
                    continue
                try:
                    src = int(float(r['caseSource'] or 0))
                except ValueError:
                    continue
                if src not in CA:
                    continue
                m, d, y = (r['dateDecision'] or '1/1/1900').split('/')
                try:
                    disp = int(float(r['caseDisposition'] or 0))
                except ValueError:
                    disp = 0
                out[r['caseId']] = {'id': r['caseId'], 'term': int(r['term']), 'court': CA[src], 'us': r['usCite'].strip(),
                                    'docket': r['docket'].strip(), 'name': r['caseName'], 'dec': f'{y}-{int(m):02d}-{int(d):02d}', 'disp': disp}
    return out


def site_ids():
    """SCDB case -> site case id: by U.S. cite, else by term + docket."""
    cases = load_js('docs/data/scotus.js')['cases']
    by_us, by_td = {}, {}
    for c in cases:
        if c.get('cit'):
            by_us.setdefault(c['cit'].replace('U. S.', 'U.S.'), []).append(c['id'])
        by_td.setdefault((str(c.get('t')), c.get('d')), []).append(c['id'])
    return by_us, by_td


def site_id(r, by_us, by_td):
    v = by_us.get(r['us'])
    if v and len(v) == 1:
        return v[0]
    v = by_td.get((str(r['term']), r['docket']))
    if v and len(v) == 1:
        return v[0]
    return None


def para_text(p):
    return p[0] if isinstance(p, list) else (p.get('t') if isinstance(p, dict) else str(p))


class SCText:
    def __init__(self):
        self.cap = {}
        for fn in glob.glob('data/raw/cap/text/us-*.json.gz'):
            for c in json.load(gzip.open(fn, 'rt', encoding='utf-8')):
                maj = [o for o in c.get('ops', []) if o.get('type') == 'majority'] or c.get('ops', [])[:1]
                self.cap.setdefault(c['cite'], '\n'.join(o.get('text', '') for o in maj))
        self.files = {}
        for dd in ['docs/data/op', 'data/raw/op_r2']:
            for fn in glob.glob(dd + '/*.js'):
                self.files.setdefault(os.path.basename(fn)[:-3], fn)

    def get(self, r, sid):
        if r['us'] in self.cap:
            return self.cap[r['us']]
        fn = (self.files.get(sid.replace('/', '_')) if sid else None) or self.files.get(f"{r['term']}_{r['docket']}") or self.files.get(f"scdb_{r['id']}")
        if not fn:
            return None
        t = open(fn, encoding='utf-8').read()
        ops = json.loads(t[t.index(']=') + 2:].rstrip().rstrip(';')).get('ops', [])
        maj = [o for o in ops if o.get('k') in ('majority', 'per curiam', 'percuriam')] or [o for o in ops if o.get('k') != 'syllabus'][:1]
        return '\n'.join(para_text(p) for o in maj for p in o.get('p', []))


# ---------------------------------------------------------------- cites of the decision below

REP = r"F\.\s?(?:2d|3d|4th)|F\.\s?App'x|Fed\.\s?Appx|F\."
FC = re.compile(rf"\b(\d{{1,4}}) ({REP}) (\d{{1,5}})\b(?:,\s*\d+(?:[-–]\d+)?)?(?:,\s*n\.\s*\d+)?\s*(\([^)]{{0,40}}\))?")
NUMS = ['1st', '2d', '3d', '4th', '5th', '6th', '7th', '8th', '9th', '10th', '11th']
PAR = {f'ca{i + 1}': re.compile(rf"CA\s?{i + 1}\b|C\.\s?C\.\s?A\.\s?{i + 1}\b|C\.\s?A\.\s?{i + 1}\b|\b{n} Cir", re.I) for i, n in enumerate(NUMS)}
PAR['cadc'] = re.compile(r"CADC|C\.\s?A\.\s?D\.\s?C|D\.\s?C\. Cir|App\.\s?D\.\s?C", re.I)
PAR['cafc'] = re.compile(r"CAFC|C\.\s?A\.\s?Fed|Fed\. Cir", re.I)
OTHER = re.compile(r"CA\s?\d|C\.\s?A\.|Cir\.|CADC|CAFC|D\.\s?C\.|App\.|N\.\s?Y|Cal|Tex|Pa\b|Ill|Ohio|Mass|Fla|Conn|Md|Va\b|Ga\b|Mich|Wis|Minn|Mo\b|N\.\s?J|Del|Ky|Tenn|La\b|Ala|Miss|Ark|Okla|Kan|Neb|Iowa|Colo|Ariz|Nev|Ore|Wash|Idaho|Mont|Utah|Wyo|Haw|Alaska|Me\b|Vt|N\.\s?H|R\.\s?I|S\.\s?C|N\.\s?C|W\.\s?Va|N\.\s?D|S\.\s?D|N\.\s?M|Ct\. Cl|Cust|Ct\. Int|Tax|Bkrtcy|Bankr", re.I)
BELOW = re.compile(r"Court of Appeals|Circuit|affirm|revers|vacat|en banc|panel|held below|decision below|judgment below|granted certiorari", re.I)


def norm_rep(r):
    r = r.replace(' ', '')
    return "F.App'x" if r in ('Fed.Appx', "F.App'x") else r


def ckey(v, r, p):
    return f'{v} {norm_rep(r)} {p}'


def candidates(txt, court, term):
    out = []
    head = txt[:max(6000, len(txt) // 3)]
    for m in FC.finditer(head):
        v, rep, pg, par = m.group(1), m.group(2), m.group(3), m.group(4) or ''
        yr = re.search(r'(1[89]\d\d|20\d\d)', par)
        yr = int(yr.group(1)) if yr else None
        s = 0.0
        if PAR[court].search(par):
            s += 3
        elif par and OTHER.search(par):
            continue                                  # names another court (district court, state court, another circuit)
        if yr is not None and not (term - 6 <= yr <= term + 1):
            continue
        if yr is not None:
            s += 1
        if BELOW.search(head[max(0, m.start() - 250):m.start()]):
            s += 2
        s -= m.start() / 20000
        k = ckey(v, rep, pg)
        if k not in {c[1] for c in out}:
            out.append((round(s, 3), k))
    return [k for _, k in sorted(out, reverse=True)[:8]]


def cl_cites():
    """CourtListener citations table: federal reporter cite -> cluster id, and cluster id -> all its cites."""
    by_cite, by_cl = {}, collections.defaultdict(list)
    for r in rows('citations'):
        rep = r['reporter']
        c = f"{r['volume']} {rep} {r['page']}"
        if rep in ('F.', 'F.2d', 'F.3d', 'F.4th', "F. App'x", 'F. Appx'):
            by_cite[ckey(r['volume'], rep, r['page'])] = r['cluster_id']
        by_cl[r['cluster_id']].append(c)
    return by_cite, by_cl


def do_candidates():
    cases = scdb_cases()
    by_us, by_td = site_ids()
    text = SCText()
    log('candidates:', len(cases), 'Supreme Court cases from a court of appeals; reading CourtListener citations')
    by_cite, _ = cl_cites()
    out, st = [], collections.Counter()
    for r in cases.values():
        sid = site_id(r, by_us, by_td)
        t = text.get(r, sid)
        rec = dict(r, sid=sid, cands=[])
        if t is None:
            st['no text'] += 1
        else:
            rec['cands'] = [[k, by_cite.get(k)] for k in candidates(t, r['court'], r['term'])]
            st['with candidates' if rec['cands'] else 'no cite'] += 1
        out.append(rec)
    jdump(out, os.path.join(OUT, 'candidates.json'))
    log('candidates:', dict(st))


# ---------------------------------------------------------------- CourtListener metadata

def held_clusters():
    out = {}
    for line in open(os.path.join(CIRC, 'clusters.jsonl'), encoding='utf-8'):
        c = json.loads(line)
        out[c['id']] = c
    return out


def do_clusters():
    cand = json.load(open(os.path.join(OUT, 'candidates.json'), encoding='utf-8'))
    held = held_clusters()
    want = {cid for r in cand for _, cid in r['cands'] if cid and cid not in held}
    log('clusters:', len(want), 'candidate clusters not in clusters.jsonl; reading dockets.jsonl and citations')
    dk = {}
    for line in open(os.path.join(CIRC, 'dockets.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        dk[d['id']] = d
    _, by_cl = cl_cites()
    n = kept = 0
    p = os.path.join(OUT, 'clusters_extra.jsonl')
    with open(p + '.part', 'w', encoding='utf-8') as w:
        for r in rows('opinion-clusters'):
            n += 1
            if r.get('id') not in want:
                continue
            d = dk.get(r.get('docket_id'))
            if not d:                                    # not a court of appeals docket
                continue
            c = {k: r.get(k) for k in ('id', 'date_filed', 'case_name', 'case_name_short', 'case_name_full', 'judges', 'disposition',
                                       'syllabus', 'summary', 'posture', 'history', 'citation_count', 'scdb_id', 'slug', 'attorneys')}
            c['court'], c['docket'], c['docket_number'] = d['court_id'], d['id'], d['docket_number']
            c['appeal_from'] = d.get('appeal_from_str') or ''
            c['panel'], c['argued'] = d.get('panel_str') or '', d.get('date_argued') or ''
            c['cites'] = by_cl.get(r.get('id'), [])
            c['precedential_status'] = r.get('precedential_status')
            w.write(json.dumps(c, ensure_ascii=False) + '\n')
            kept += 1
            if n % 2000000 == 0:
                log('clusters', n, kept)
    os.replace(p + '.part', p)
    log('clusters: read', n, 'kept', kept)


# ---------------------------------------------------------------- the strict check

STOP = set('united states america usa in re ex rel the of and for inc co corp et al llc ltd company companies county city state '
           'commissioner secretary director attorney general warden petitioner petitioners respondent respondents appellant '
           'appellee plaintiff defendant board department dept national american corporation association assn incorporated '
           'district school town village township government federal people commonwealth matter estate trust bank '
           # titles and agency words shared by unrelated cases (two NLRB cases, two postmasters)
           'postmaster superintendent administrator collector sheriff governor mayor chief judge officer labor relations trade '
           'commission power securities exchange internal revenue service immigration naturalization communications social '
           'security health human services education agriculture interior treasury justice transportation energy defense army '
           'navy force homeland railroad railway insurance motor life mutual international union local workers employees '
           'authority administration bureau office agency council committee university college hospital medical center '
           'pacific atlantic southern northern eastern western central general first york california texas florida'.split())


def toks(n):
    return {w for w in re.findall(r'[a-z]{3,}', (n or '').lower().replace('’', "'")) if w not in STOP}


def all_clusters():
    out = held_clusters()
    p = os.path.join(OUT, 'clusters_extra.jsonl')
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            c = json.loads(line)
            out.setdefault(c['id'], c)
    return out


def check(r, c):
    """Why a candidate fails, or '' if it passes."""
    if c['court'] != r['court']:
        return 'court'
    df = (c.get('date_filed') or '')[:10]
    if not df or df > r['dec']:
        return 'date'
    if int(df[:4]) < r['term'] - 7:
        return 'old'
    names = ' '.join(c.get(k) or '' for k in ('case_name', 'case_name_full', 'case_name_short'))
    if not toks(names) & toks(r['name']):
        return 'name'
    return ''


def do_match(n_sample=50, seed=7):
    cand = json.load(open(os.path.join(OUT, 'candidates.json'), encoding='utf-8'))
    cl = all_clusters()
    links, st, near = {}, collections.Counter(), []
    for r in cand:
        era = 'pre-1950' if r['term'] < 1950 else '1950-2010' if r['term'] < 2011 else '2011+'
        st[era, 'cases'] += 1
        if not r['sid']:
            st[era, 'no site case'] += 1
            continue
        why, ok = [], []
        for k, cid in r['cands']:
            c = cl.get(cid) if cid else None
            if not c:
                why.append('nocl')
                continue
            w = check(r, c)
            if not w:
                ok.append((k, cid, c))
            why.append(w or 'ok')
        if ok:
            # several passing cites are usually earlier rounds of the same litigation (a panel before the en banc court, the
            # first appeal before the second): the decision under review is the latest one filed before the Court decided
            k, cid, c = max(ok, key=lambda x: x[2]['date_filed'])
            links[r['sid']] = {'scdb': r['id'], 'term': r['term'], 'cl': cid, 'court': c['court'], 'year': c['date_filed'][:4], 'cite': k,
                               'name': c['case_name'], 'date': c['date_filed'][:10], 'disp': r['disp'], 'sc_name': r['name'],
                               'pub': c.get('precedential_status', 'Published'), 'alts': len(ok) - 1}
            st[era, 'linked'] += 1
            st[era, 'linked, picked latest of several'] += len(ok) > 1
        else:
            st[era, 'no link'] += 1
            if 'name' in why:
                near.append((r, [(k, cid, (cl.get(cid) or {}).get('case_name')) for k, cid in r['cands']]))
    jdump(links, os.path.join(OUT, 'links.json'))
    for k in sorted(st):
        log('match:', k, st[k])
    random.seed(seed)
    by_era = collections.defaultdict(list)
    for sid, l in links.items():
        t = l['term']
        by_era['pre-1950' if t < 1950 else '2011+' if t >= 2011 else '1950-2010'].append((sid, l))
    lines = ['# Supreme Court -> decision below: hand-check sample', '', f'Generated {time.strftime("%Y-%m-%d %H:%M")}. '
             f'{len(links)} links. Check that the circuit decision is the one the Court reviewed.', '']
    for era in ('pre-1950', '1950-2010', '2011+'):
        pool = by_era.get(era, [])
        lines += [f'## {era} ({len(pool)} links)', '']
        for sid, l in random.sample(pool, min(len(pool), n_sample // 3 + 1)):
            lines.append(f"- [ ] {sid} ({l['term']}{', latest of ' + str(l['alts'] + 1) if l['alts'] else ''}) **{l['sc_name'][:70]}** -> {l['court']} {l['date']} *{l['name'][:70]}*, {l['cite']} ({DISP.get(l['disp'], '?')})")
        lines.append('')
    lines += ['## Rejected on party name only (sample of 25)', '']
    for r, cs in random.sample(near, min(25, len(near))):
        lines.append(f"- {r['sid']} **{r['name'][:60]}** ({r['court']}): " + '; '.join(f'{k} = {n}' for k, _, n in cs[:3]))
    open(os.path.join(OUT, 'sample.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    log('match: sample at', os.path.join(OUT, 'sample.md'))


# ---------------------------------------------------------------- import

def do_import():
    links = json.load(open(os.path.join(OUT, 'links.json'), encoding='utf-8'))
    held = held_clusters()
    extra = {}
    for line in open(os.path.join(OUT, 'clusters_extra.jsonl'), encoding='utf-8'):
        c = json.loads(line)
        extra[c['id']] = c
    want = {l['cl'] for l in links.values() if l['cl'] not in held and l['cl'] in extra}
    done_p = os.path.join(OUT, 'IMPORT_DONE')
    if os.path.exists(done_p):
        return log('import: already done', open(done_p).read().strip())
    log('import:', len(want), 'decisions to bring in from the opinions dump')
    os.makedirs(os.path.join(OUT, 'op'), exist_ok=True)
    files, n, kept = {}, 0, 0
    try:
        for r in rows('opinions'):
            n += 1
            cid = r.get('cluster_id')
            if cid in want:
                c = extra[cid]
                fld = next((f for f in TEXT_FIELDS if (r.get(f) or '').strip()), None)
                o = {'id': r.get('id'), 'cluster': cid, 'type': r.get('type'), 'author': r.get('author_str'),
                     'author_id': r.get('author_id'), 'per_curiam': r.get('per_curiam'), 'joined': r.get('joined_by_str'),
                     'url': r.get('download_url'), 'fmt': fld, 'text': r.get(fld) if fld else ''}
                key = f"{c['court']}-{c['date_filed'][:4]}"
                if key not in files:
                    files[key] = open(os.path.join(OUT, 'op', key + '.jsonl.part'), 'w', encoding='utf-8')
                files[key].write(json.dumps(o, ensure_ascii=False) + '\n')
                kept += 1
            if n % 1000000 == 0:
                log('import: opinions', n, 'kept', kept)
    finally:
        for f in files.values():
            f.close()
    # merge into the circuit pipeline's own files: opinion rows appended per court-year, cluster rows appended to clusters.jsonl
    got = set()
    for key in files:
        part = os.path.join(OUT, 'op', key + '.jsonl.part')
        dst = os.path.join(CIRC, 'op', key + '.jsonl')
        lines = open(part, encoding='utf-8').read()
        got |= {json.loads(x)['cluster'] for x in lines.splitlines() if x}
        with open(dst, 'a', encoding='utf-8') as f:
            f.write(lines)
        os.replace(part, part[:-5])
    with open(os.path.join(CIRC, 'clusters.jsonl'), 'a', encoding='utf-8') as f:
        for cid in sorted(got):
            c = dict(extra[cid])
            c.pop('precedential_status', None)
            c['reviewed'] = 1
            f.write(json.dumps(c, ensure_ascii=False) + '\n')
    open(done_p, 'w').write(f'read {n} kept {kept} decisions {len(got)}\n')
    log('import done: read', n, 'opinions, kept', kept, 'for', len(got), 'decisions')



# ---------------------------------------------------------------- Supreme Court docket pages (lower court + its case numbers)
# The Court's own docket page names the lower court, its case numbers and the decision date ("Lower Ct: United States Court of
# Appeals for the Eleventh Circuit / Case Numbers: (23-12475, 23-11037) / Decision Date: November 7, 2024"). That covers cases
# the Supreme Court Database does not have yet (recent decisions, pending cases) and decisions below that the Court's opinion
# cites only by appendix. Docket pages exist from the 2001 Term on. supremecourt.gov robots.txt asks for a 1 s crawl delay.

DK = os.path.join(OUT, 'dockets')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'
CIRC_NAME = {**{f'{o} Circuit': f'ca{i + 1}' for i, o in enumerate(['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh'])},
             'District of Columbia Circuit': 'cadc', 'D.C. Circuit': 'cadc', 'Federal Circuit': 'cafc'}
MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])}


def dk_norm(x):
    """'23-12475', '15-1234-cv', 'No. 13-071778' -> {'23-12475', '15-1234', '13-71778'}"""
    out = {f'{a}-{int(b)}' for a, b in re.findall(r'(?<!\d)(\d{2})-(\d{1,6})(?!\d)', x or '')}
    for m in re.finditer(r'(?<!\d)(\d{2})-(\d{1,6})((?:/\d{1,6})+)', x or ''):     # "02-5251/5284/5288"
        out |= {f'{m.group(1)}-{int(b)}' for b in m.group(3).split('/') if b}
    return out


def sc_targets():
    sc = load_js('docs/data/scotus.js')['cases']
    out = {}
    for c in sc:
        if re.fullmatch(r'\d{2}-\d{1,5}', c.get('d') or '') and str(c.get('t', '0'))[:4].isdigit() and int(str(c['t'])[:4]) >= 2001:
            out[c['id']] = {'d': c['d'], 'dec': c.get('dec') or '', 'pending': False}
    for c in load_js('docs/data/docket.js')['cases']:
        if re.fullmatch(r'\d{2}-\d{1,5}', c.get('d') or '') and c['id'] not in out:
            out[c['id']] = {'d': c['d'], 'dec': '', 'pending': True, 'granted': c.get('granted') or ''}
    return out


def fetch_docket(dk):
    import urllib.request, urllib.error
    p = os.path.join(DK, dk + '.html')
    if os.path.exists(p) and os.path.getsize(p) > 2000:
        return open(p, encoding='utf-8', errors='replace').read()
    for url in (f'https://www.supremecourt.gov/docket/docketfiles/html/public/{dk}.html',
                f'https://www.supremecourt.gov/search.aspx?filename=/docketfiles/{dk}.htm'):
        for attempt in range(4):
            try:
                time.sleep(1.2)
                h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read().decode('utf-8', 'replace')
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    h = ''
                    break
                if e.code == 403:
                    raise SystemExit('403 from supremecourt.gov: stopping (never bypass a block)')
                time.sleep(10 * (attempt + 1))
            except Exception:
                time.sleep(10 * (attempt + 1))
        else:
            raise SystemExit(f'network errors fetching {url}; rerun later (cached pages are kept)')
        if 'Lower Ct' in h or 'Docketed:' in h:
            os.makedirs(DK, exist_ok=True)
            open(p, 'w', encoding='utf-8').write(h)
            return h
    return ''


def parse_docket(h):
    t = re.sub(r'\s+', ' ', html_unescape(re.sub(r'<[^>]+>', ' ', h)))
    m = re.search(r'Lower Ct:\s*(.*?)\s+Case (?:Numbers|Nos?\.):\s*\(([^)]*)\)(?:\s+Decision Date:\s*(\w+) (\d{1,2}), (\d{4}))?', t)
    if not m:
        return None
    court = next((v for k, v in CIRC_NAME.items() if f'Court of Appeals for the {k}' in m.group(1)), None)
    date = f'{m.group(5)}-{MONTHS.get(m.group(3), 0):02d}-{int(m.group(4)):02d}' if m.group(5) and m.group(3) in MONTHS else ''
    return {'lower': m.group(1).strip()[:120], 'court': court, 'nos': sorted(dk_norm(m.group(2))), 'date': date}


def html_unescape(s):
    import html
    return html.unescape(s)


def do_dockets():
    T = sc_targets()
    out_p = os.path.join(OUT, 'dockets.json')
    have = json.load(open(out_p, encoding='utf-8')) if os.path.exists(out_p) else {}
    todo = [sid for sid in T if sid not in have or (T[sid]['pending'] and not have[sid])]
    log('dockets:', len(T), 'Supreme Court cases from the 2001 Term on (with pending);', len(todo), 'to read')
    for i, sid in enumerate(todo):
        h = fetch_docket(T[sid]['d'])
        have[sid] = parse_docket(h) if h else None
        if (i + 1) % 50 == 0:
            jdump(have, out_p)
            log('dockets:', i + 1, '/', len(todo))
    jdump(have, out_p)
    st = collections.Counter('no page' if v is None else 'court of appeals' if v.get('court') else 'other court' for v in have.values())
    log('dockets:', dict(st))


def index_by_docket():
    """(court, normalised docket number) -> [(date, court-year key, id)] from the site's circuit index."""
    idx = collections.defaultdict(list)
    for f in glob.glob('docs/data/circuit-index/*.js'):
        s = open(f, encoding='utf-8').read()
        key = re.search(r'CIRCUIT_IX\["([^"]+)"\]=', s).group(1)
        court = key.rsplit('-', 1)[0]
        for e in json.loads(s[s.index(']=', s.index('CIRCUIT_IX[')) + 2:].rstrip().rstrip(';')):
            for n in dk_norm(e.get('no')):
                idx[court, n].append((e.get('d') or '', key, str(e['i'])))
    return idx


def do_dmatch():
    T = sc_targets()
    D = json.load(open(os.path.join(OUT, 'dockets.json'), encoding='utf-8'))
    idx = index_by_docket()
    links, st = {}, collections.Counter()
    for sid, v in D.items():
        if sid not in T or not v or not v.get('court'):
            continue
        st['court of appeals'] += 1
        cands = {}
        for n in v['nos']:
            for d, key, cid in idx.get((v['court'], n), []):
                cands[cid] = (d, key, cid)
        if not cands:
            st['not in the index'] += 1
            continue
        # the decision below: filed on the docket's decision date, else the latest one filed before it (or before the Court ruled)
        lim = v['date'] or T[sid]['dec'] or '9999'
        exact = [c for c in cands.values() if c[0] == v['date']]
        before = sorted(c for c in cands.values() if c[0] <= lim)
        pick = exact or before[-1:]
        if not pick:
            st['only later decisions'] += 1
            continue
        d, key, cid = max(pick)
        st['linked (date matches)' if exact else 'linked (latest before)'] += 1
        # every decision filed that day under the docket's case numbers (consolidated appeals) is marked as reviewed
        same = sorted({c[2] for c in cands.values() if c[0] == d})
        links[sid] = {'key': key, 'cl': cid, 'also': [c for c in same if c != cid], 'pending': T[sid]['pending'], 'date': d, 'exact': bool(exact)}
    jdump(links, os.path.join(OUT, 'docket_links.json'))
    log('dmatch:', dict(st))


# ---------------------------------------------------------------- publish

def do_publish():
    links = json.load(open(os.path.join(OUT, 'links.json'), encoding='utf-8'))
    shards = set()
    for p in glob.glob(os.path.join(CIRC, 'meta', '*.json')):
        k = os.path.basename(p)[:-5]
        shards |= {(k, cid) for cid in json.load(open(p, encoding='utf-8'))}
    out, miss = {}, 0
    for sid, l in sorted(links.items()):
        key = f"{l['court']}-{l['year']}"
        if (key, l['cl']) not in shards:
            miss += 1
            continue
        out[sid] = [key, int(l['cl']), l['cite'], l['disp']]
    dl_p = os.path.join(OUT, 'docket_links.json')
    dlinks = json.load(open(dl_p, encoding='utf-8')) if os.path.exists(dl_p) else {}
    disp_of = {sid: l['disp'] for sid, l in links.items()}
    reviewed = {l['cl']: [sid, l['disp']] for sid, l in links.items()}
    nd = nchg = 0
    for sid, l in dlinks.items():
        disp = 'p' if l['pending'] else disp_of.get(sid, 0)
        if sid in out and str(out[sid][1]) != l['cl']:
            nchg += 1
        cite = out[sid][2] if sid in out and str(out[sid][1]) == l['cl'] else ''
        if sid not in out:
            nd += 1
        out[sid] = [l['key'], int(l['cl']), cite, disp]
        for cid in [l['cl']] + l['also']:
            reviewed[cid] = [sid, disp]
    log(f'publish: docket pages add {nd} links and change {nchg}')
    s = 'window.SC_LOWER=' + json.dumps({'disp': {str(k): v for k, v in DISP.items()}, 'c': out}, ensure_ascii=False, separators=(',', ':')) + ';'
    open('docs/data/sc-lower.js', 'w', encoding='utf-8', newline='').write(s)
    json.dump(reviewed, open(os.path.join(OUT, 'reviewed.json'), 'w', encoding='utf-8'))
    log(f'publish: {len(out)} Supreme Court cases linked ({miss} links wait for their decision to be built), {len(s) / 1e3:.0f} KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('candidates', 'clusters', 'match', 'import', 'dockets', 'dmatch', 'publish'):
        ap.add_argument('--' + x, action='store_true')
    a = ap.parse_args()
    if a.candidates:
        do_candidates()
    if a.clusters:
        do_clusters()
    if a.match:
        do_match()
    if getattr(a, 'import'):
        do_import()
    if a.dockets:
        do_dockets()
    if a.dmatch:
        do_dmatch()
    if a.publish:
        do_publish()
    log('finished scotus_lower')


if __name__ == '__main__':
    main()
