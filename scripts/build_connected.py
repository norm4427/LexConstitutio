"""The "Connected" panel (docs/app-connected.js): what else on the site turns on a Supreme Court case, a section of the
U.S. Code, an act of Congress (from its sections) or a CFR part, joined across collections that did not know about each other.

Every link rests on something printed: a citation in the text, or a match already checked and shown elsewhere on the site.
Nothing is inferred from a shared topic.
  case   clauses that list it (constitution.js), circuit splits it resolved, will decide or anchors (splits.js, split-links.js),
         doctrine maps that use it (doctrine-evolution.js, argument-maps/), Your rights, 50-state surveys,
         CRS reports and Justice Department opinions that cite it
  usc    circuit splits whose question or sides cite it, clauses whose panel lists its act, CRS reports and Justice
         Department opinions that cite it
  cfr    splits, CRS reports and Justice Department opinions that cite the part
Justice Department opinions: Office of Legal Counsel volumes are read page by page (site-data/executive/). A page counts
for an indexed opinion only when its running head carries that opinion's title (or the pages on both sides do), because
the index does not list every opinion in a volume; a citation on any other page is listed by volume and page. CRS reports: their full text, cached by crs_legal.py in data/raw/crs/legal/
(fetched from everycrsreport.com when missing).

Output: docs/data/cx/case-<x>.js (16 files, by the first hex digit of the FNV-1a hash of the case id, as data/case/),
usc-<title>.js, cfr.js: window.CX_<name> = {id: {group: [[href, label, note], ...]}}.
docs/data/crs-cases.js: window.CRS_CASES = {report: [[case id, times cited], ...]}, for the report's page (app-crs.js).
Run from the repo root:  python scripts/build_connected.py [--check]
"""
import argparse, collections, glob, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_case_shards import bucket                       # noqa: E402

D = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(D, 'cx')
CRS = os.path.join(ROOT, 'data', 'raw', 'crs', 'legal')
EXEC = os.path.join(ROOT, 'site-data', 'executive')
# cases decided together in one opinion share a citation: the one the opinion is known by takes the links
LEAD = {'1956/582', '1971/70-85', '1977/76-5761', '1980/80-289', '1984/82-2157', '1989/89-453', '2005/05-5224', '2006/05-380',
        '2006/05-908', '2022/20-1199', '2022/21-86', '2022/21-1484', '2025/24-38'}
CAP = 40                    # rows kept per group on one record; the panel says how many there are

US = re.compile(r'\b(\d{1,3}) U\. ?S\. (\d{1,4})\b')
USC = re.compile(r'\b(\d{1,2}) U\. ?S\. ?C\. ?(?:A\. ?)?(?:(?:§§?|[Ss]ections?|[Ss]ecs?\.) ?)?(\d+[a-zA-Z]{0,3}(?:-\d+[a-z]{0,2})?)(?![\w§])')
CFR = re.compile(r'\b(\d{1,2}) C\. ?F\. ?R\. ?(?:(?:§§?|[Pp]arts?|[Pp]t\.) ?)?(\d{1,4})(?=[.,;:) ]|$)')


def load(name):
    s = open(os.path.join(D, name + '.js'), encoding='utf-8').read()
    m = re.search(r'=\s*(?=[\[{])(?!\{\};)', s)
    return json.JSONDecoder().raw_decode(s, m.end())[0]


def executive(key):
    s = open(os.path.join(EXEC, key + '.js'), encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s, s.index(']=') + 2)[0]


def refs(text, by_cite):
    """(kind, id) for every case, Code section and CFR part a text cites"""
    text = text.replace('–', '-').replace('‑', '-')
    out = collections.Counter()
    for v, p in US.findall(text):
        cid = by_cite.get((int(v), int(p)))
        if cid:
            out['case', cid] += 1
    for t, k in USC.findall(text):
        if 1 <= int(t) <= 54:
            out['usc', f'{int(t)}/{k}'] += 1
    for t, p in CFR.findall(text):
        if 1 <= int(t) <= 50:
            out['cfr', f'{int(t)}/{p}'] += 1
    return out


letters = lambda s: re.sub(r'[^a-z]', '', s.lower())


def heads(pages, rows):
    """page number -> index row, for pages whose running head names an indexed opinion"""
    out, titles = {}, sorted((int(r['id'].rsplit('-', 1)[1]), letters(r['title'])[:24], r) for r in rows if r['id'].rsplit('-', 1)[1].isdigit())
    for n, page in enumerate(pages, 1):
        head = letters(page['text'][:260])
        prior = [x for x in titles if x[0] <= n]
        if not prior:
            continue
        start, t, row = prior[-1]
        if n == start or (len(t) >= 12 and t in head):
            out[n] = row
    # left-hand pages carry the volume's name instead of the title: they belong to the opinion on both sides of them
    for n in range(2, len(pages)):
        a, b = out.get(n - 1), out.get(n + 1)
        if n not in out and a and a is b and re.match(r'opinions?o?f?', letters(pages[n - 1]['text'][:60])):
            out[n] = a
    return out


def crs_text(path):
    from bs4 import BeautifulSoup
    f = os.path.join(CRS, os.path.basename(path))
    if not os.path.exists(f):
        os.makedirs(CRS, exist_ok=True)
        time.sleep(.4)
        with urllib.request.urlopen('https://www.everycrsreport.com/' + path, timeout=60) as r, open(f, 'wb') as h:
            h.write(r.read())
    soup = BeautifulSoup(open(f, 'rb').read(), 'lxml', from_encoding='utf8')
    for s in soup.find_all('sup'):
        s.replace_with(' ')
    return ' '.join(soup.get_text(' ').split())


class Graph:
    def __init__(self):
        self.g = collections.defaultdict(lambda: collections.defaultdict(dict))

    def add(self, kind, key, group, href, label, note='', rank=0):
        rows = self.g[kind, key][group]
        if href not in rows or rows[href][0] < rank:
            rows[href] = (rank, label, note)

    def rows(self, kind, key):
        out = {}
        for group, rows in self.g[kind, key].items():
            r = sorted(rows.items(), key=lambda x: (-x[1][0], x[1][1]))
            out[group] = [[h, label] + ([note] if note else []) for h, (_, label, note) in r[:CAP]]
            if len(r) > CAP:
                out['n_' + group] = len(r)
        return out


def build():
    G = Graph()
    by_cite, names = {}, {}
    clash, lead = set(), {}
    for f in glob.glob(os.path.join(D, 'case', '*.js')):
        s = open(f, encoding='utf-8').read()
        for cid, c in json.JSONDecoder().raw_decode(s, s.index('={') + 1)[0].items():
            names[cid] = c['n']
            m = re.match(r'(\d+) U\.S\. (\d+)$', c.get('cit') or '')
            if m and not c.get('sp'):
                k = int(m[1]), int(m[2])
                if k in by_cite:
                    clash.add(k)
                by_cite[k] = cid
                if cid in LEAD:
                    lead[k] = cid
    for k in clash:              # orders printed on one page: a citation can't say which is meant
        if k in lead:
            by_cite[k] = lead[k]
        else:
            del by_cite[k]

    # clauses: the Annotated Constitution's own case and statute lists
    X, CON, ST = load('clause-xwalk')['c'], load('constitution'), load('statutes')['statutes']
    st_sec = {}
    for s in ST:
        m = re.search(r'/uscode/(\d+)/([\w-]+)$', (s.get('link') or {}).get('url') or '')
        if m:
            st_sec[s['id']] = f'{m[1]}/{m[2]}'
    clause = lambda i: ('#/corner/constitution?c=' + i, X[i][1], X[i][2])
    for c in CON['clauses']:
        if c['id'] not in X:
            continue
        for n, cid in enumerate(c.get('cases') or []):
            G.add('case', cid, 'clause', *clause(c['id']), rank=100 - n)
        for u in c.get('usc') or []:
            if u['id'] in st_sec:
                G.add('usc', st_sec[u['id']], 'clause', *clause(c['id']))

    # doctrine maps
    dname = {d[0]: d[1] for d in load('doctrines-index')['d']}
    ids = lambda o: set(re.findall(r'"((?:\d{4}|\d{4}-\d{4}|scdb)/[^"?#]{1,40})"', json.dumps(o))) & names.keys()
    for did, d in load('doctrine-evolution')['d'].items():
        for cid in ids(d):
            G.add('case', cid, 'map', f'#/doctrines/{did}?by=evolution', dname[did], 'How the test changed', 2)
    for f in glob.glob(os.path.join(D, 'argument-maps', '*.js')):
        did, A = os.path.basename(f)[:-3], load('argument-maps/' + os.path.basename(f)[:-3])
        for m in A['maps']:
            G.add('case', m['c'], 'map', f'#/doctrines/{did}?by=arguments&map={m["id"]}', dname.get(did, did), 'Argument map: ' + m['t'], 3)

    for g in load('rights')['groups']:
        for q in g['qs']:
            for c in q['cases']:
                G.add('case', c['id'], 'rights', '#/rights?q=' + q['slug'], q['q'])
    for iid, i in load('state-issues')['issues'].items():
        for r in i.get('sc') or []:
            G.add('case', r[0], 'states', '#/states/' + iid, i['n'], 'What each state\'s law says')

    # circuit splits
    L = load('split-links')
    for s in load('splits')['s']:
        sid, href, q = s['id'], '#/split/' + s['id'], s['q']
        sides = ' to '.join(str(len(x['c'])) for x in s['sides'])
        for cid in s.get('sc') or []:
            G.add('case', cid, 'split', href, q, 'Resolved by this decision' if (s.get('how') or {}).get(cid) == 'r' else 'Linked to this case', 3)
        for p in s.get('pd') or []:
            G.add('case', p[0], 'split', href, q, 'Before the Court in this case', 3)
        x = L['s'].get(sid)
        state = 'Resolved by the Supreme Court' if x and x[5] else f'Unresolved, {sides}'
        for did, cases in (L['cited'].get(sid) or {}).items():
            for cid in cases:
                G.add('case', cid, 'split', href, q, f'Lower courts cite this case and disagree. {state}', 1)
        text = q + ' ' + ' '.join(p['p'] for p in s['sides'])
        secs = collections.Counter({k: 2 for (kind, k) in refs(text, by_cite) if kind == 'usc'})
        for (kind, k) in refs(text, by_cite):
            if kind == 'cfr':
                G.add('cfr', k, 'split', href, q, state)
        for a in (x[7] if x and len(x) > 7 else []):
            k = L['acts'][a][1]
            if k:
                G.add('usc', k, 'split', href, q, state)
        for k in secs:
            G.add('usc', k, 'split', href, q, state, 2)

    # Congressional Research Service reports, by the citations in their text
    G.cited = {}
    for r in load('crs-legal')['reports']:
        found = refs(crs_text(r['path']), by_cite)
        G.cited[r['id']] = [[k, n] for (kind, k), n in sorted(found.items(), key=lambda x: (-x[1], x[0])) if kind == 'case']
        for (kind, k), n in found.items():
            G.add(kind, k, 'crs', '#/library/crs/' + r['id'], r['title'], f'{r["id"]}, {r["date"][:4]}' + (f'; cites it {n} times' if n > 2 else ''), n)

    # Justice Department opinions
    I = executive('index')
    vols = collections.defaultdict(list)
    for r in I['rows']:
        vols[r['book']].append(r)
    seen = kept = 0
    loose = {}
    volume = lambda b: 'supplemental volume' if b == 'olc-supp' else 'vol. ' + b[4:]
    for book, rows in vols.items():
        found = collections.defaultdict(collections.Counter)      # opinion -> refs
        first = {}
        chunks = glob.glob(os.path.join(EXEC, book + '-pages-*.js'))
        if chunks:
            pages = [p for i in range(len(chunks)) for p in executive(f'{book}-pages-{i}')['pages']]
            H = heads(pages, rows)
            for n, page in enumerate(pages, 1):
                R = refs(page['text'], by_cite)
                seen += len(R)
                if n in H:
                    kept += len(R)
                    found[H[n]['id']].update(R)
                    for k in R:
                        first.setdefault((H[n]['id'], k), n)
                    continue
                # an opinion the index doesn't list: name the volume and page, once for each run of pages
                for (kind, k), c in R.items():
                    if n - loose.get((book, kind, k), -9) > 6:
                        G.add(kind, k, 'doj', f'#/executive/{rows[0]["id"]}?page={n}', f'Opinions of the Office of Legal Counsel, {volume(book)}, PDF page {n}', '', c)
                    loose[book, kind, k] = n
        else:
            V = executive(book)
            for r in rows:
                if r['id'] in V:
                    found[r['id']].update(refs(' '.join(V[r['id']]['text']), by_cite))
        what = 'Attorney General' if book.startswith('ag-') else 'Office of Legal Counsel'
        for r in rows:
            for (kind, k), n in found[r['id']].items():
                pg = first.get((r['id'], (kind, k)))
                href = f'#/executive/{r["id"]}' + (f'?page={pg}' if pg else '')
                G.add(kind, k, 'doj', href, r['title'], f'{what}, {r["date"][:4]}', n * 100 + int(r['date'][:4]) - 1700)
    print(f'Justice Department volumes: {kept} of {seen} page citations tied to an indexed opinion')
    return G, names


def write(G):
    files = collections.defaultdict(dict)
    for kind, key in list(G.g):
        name = f'case-{bucket(key)[0]}' if kind == 'case' else f'usc-{key.split("/")[0]}' if kind == 'usc' else kind
        files[name][key] = G.rows(kind, key)
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, '*.js')):
        if os.path.basename(f)[:-3] not in files:
            os.remove(f)
    for name, recs in files.items():
        body = json.dumps(dict(sorted(recs.items())), ensure_ascii=False, separators=(',', ':'))
        with open(os.path.join(OUT, name + '.js'), 'w', encoding='utf-8', newline='') as h:
            h.write(f'window.CX_{name.replace("-", "_")}={body};\n')
    # the other way round, for the report's own page: the Supreme Court cases it cites, most cited first
    with open(os.path.join(D, 'crs-cases.js'), 'w', encoding='utf-8', newline='') as h:
        h.write('window.CRS_CASES=' + json.dumps(G.cited, separators=(',', ':')) + ';\n')
    return files


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='print samples, write nothing')
    a = ap.parse_args()
    G, names = build()
    n = collections.Counter((k[0], g) for k, v in G.g.items() for g in v)
    for k, v in sorted(n.items()):
        print(*k, v, 'records,', sum(len(G.g[x][k[1]]) for x in G.g if x[0] == k[0] and k[1] in G.g[x]), 'links')
    if a.check:
        for k in [('case', '1975/75-62'), ('case', '1963/39'), ('usc', '42/1983'), ('usc', '18/3553'), ('cfr', '28/35')]:
            print(k, json.dumps(G.rows(*k), ensure_ascii=False)[:1500])
    else:
        F = write(G)
        print(len(F), 'files,', sum(os.path.getsize(f) for f in glob.glob(os.path.join(OUT, '*.js'))) // 1024, 'KB')
