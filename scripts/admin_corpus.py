"""The federal and state administrative-law records on the site, read back from where the site serves them, as one corpus for
scripts/build_admin_search.py (search) and scripts/build_admin_cites.py (who cites what). It reads what other builds
publish and changes none of it.

  agency   decisions with text: Immigration, federal employment, workplace safety, environment, patents
           (R2 opinions/agency/<set>/, fetch_bia.py, mspb_decisions.py, oshrc_decisions.py, eab_decisions.py, ptab_decisions.py)
           and of state boards (wv_grievances.py, ny_tax_appeals.py, ca_perb.py, nc_oah.py)
  gao      Comptroller General decisions, with GovInfo's digest (R2 statutes/agency/gao/)
  nlrb     labor board decisions, names and case numbers only (R2 opinions/agency/nlrb/)
  cfr      every section of the Code of Federal Regulations (R2 statutes/cfr/)
  regs     every section of the state codes on the site (R2 opinions/regs/<st>/)
  rules    every final and proposed rule in the Federal Register since 1994: title, summary, pages, CFR parts, RIN and docket
           (Federal Register API, fetched here; past years are kept, this year and last are asked for again)
  pres     presidential documents since 1994 (R2 statutes/fedreg/pres/)
  guidance agency guidance announced in the Federal Register (docs/data/guidance/)

    python scripts/admin_corpus.py [agency gao nlrb cfr regs rules pres]    # download what is missing into data/raw/admin/
Files already downloaded are kept unless the published date of their collection has changed.
"""
import collections, concurrent.futures, gzip, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'admin')
OPS, STAT = 'https://opinions.lexconstitutio.com/', 'https://statutes.lexconstitutio.com/'
API = 'https://www.federalregister.gov/api/v1/documents.json'
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}
SETS = ['bia', 'mspb', 'oshrc', 'eab', 'ptab']
# ncoah (North Carolina) joins once its rebuild without home addresses has been checked
STATE_SETS = ['wvgb', 'nytax', 'caperb']       # state boards, in the same files; one not on R2 yet is left out
# 'ncoah' (North Carolina) waits: its files still need a clean re-scan for private people's home addresses (Dec 23, 2026)
FIRST = 1994
FR_FIELDS = ['document_number', 'type', 'title', 'abstract', 'action', 'publication_date', 'effective_on', 'citation', 'start_page',
             'end_page', 'agencies', 'cfr_references', 'regulation_id_numbers', 'docket_ids', 'significant']


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                b = r.read()
                return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if i == tries - 1:
                raise
        time.sleep(2 * (i + 1))


def path(rel):
    return os.path.join(RAW, *rel.split('/'))


def save(rel, data):
    p = path(rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.part', 'wb') as f:
        f.write(data)
    os.replace(p + '.part', p)


def js(text):
    """the value a data file assigns: window.X=window.X||{};window.X[1]={...};  or  (window.X = window.X || {})[1] = {...}"""
    for m in re.finditer(r'=\s*(?=[\[{"])', text):
        try:
            v, end = json.JSONDecoder().raw_decode(text, m.end())
        except ValueError:
            continue
        if not text[end:].strip(' ;\r\n'):
            return v
    raise ValueError('no data in the file')


def read(rel):
    with open(path(rel), encoding='utf-8') as f:
        s = f.read()
    return json.loads(s) if rel.endswith('.json') else js(s)


def pull(jobs, label, workers=24):
    """[(url, rel)]: fetch the ones not here yet; a file the site doesn't have is reported, never skipped in silence"""
    todo = [(u, r) for u, r in jobs if not os.path.exists(path(r))]
    bad = []

    def one(j):
        try:
            save(j[1], get(j[0]))
        except Exception as e:
            bad.append((j[1], repr(e)[:80]))
    t = time.time()
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        for i, _ in enumerate(ex.map(one, todo)):
            if i and i % 5000 == 0:
                print(f'  {label}: {i} of {len(todo)}', flush=True)
    print(f'{label}: {len(jobs)} files, {len(todo)} fetched in {time.time() - t:.0f}s, {len(bad)} failed {bad[:3]}', flush=True)
    if len(bad) > len(jobs) * 0.005:
        sys.exit(f'{label}: too many files are missing')


def fresh(rel, stamp):
    """forget a collection's files when its published date changed"""
    import shutil
    p = path(rel + '/STAMP')
    old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
    if old != stamp and os.path.isdir(path(rel)):
        shutil.rmtree(path(rel))
    save(rel + '/STAMP', stamp.encode())


# ---------------------------------------------------------------- downloads
def fetch_agency():
    import shutil
    for s in SETS + STATE_SETS:
        try:
            I = json.loads(get(f'{OPS}agency/{s}/index.json'))
        except urllib.error.HTTPError as e:
            if s in SETS or e.code != 404:
                raise
            shutil.rmtree(path('agency/' + s), ignore_errors=True)
            print(s, 'is not published yet')
            continue
        # a set still filling in keeps its date and gains texts
        fresh('agency/' + s, f'{I["got"]} {I["total"]} {I["texts"]}' if s in STATE_SETS else I['got'])
        save(f'agency/{s}/index.json', json.dumps(I).encode())
        vols = volumes(s)
        pull([(f'{OPS}agency/{s}/v/{v}.json?d={I["got"]}', f'agency/{s}/v/{v}.json') for v in vols] +
             [(f'{OPS}agency/{s}/names.json?d={I["got"]}', f'agency/{s}/names.json')], s + ' lists')
        ids = [r[0] for v in vols for r in read(f'agency/{s}/v/{v}.json') if r[9]]
        pull([(f'{OPS}agency/{s}/tx/{urllib.parse.quote(i)}.json?d={I["got"]}', f'agency/{s}/tx/{i}.json') for i in ids], s + ' texts')


def fetch_nlrb():
    I = json.loads(get(OPS + 'agency/nlrb/index.json'))
    fresh('agency/nlrb', I['got'])
    save('agency/nlrb/index.json', json.dumps(I).encode())
    pull([(f'{OPS}agency/nlrb/find.json?d={I["got"]}', 'agency/nlrb/find.json')], 'nlrb')


def fetch_gao():
    b = get(STAT + 'agency/index.js')
    I = js(b.decode('utf-8'))
    fresh('agency/gao', I['built'])
    save('agency/gao/index.js', b)
    pull([(f'{STAT}agency/gao/{y}.js', f'agency/gao/{y}.js') for y in I['gao']['years']], 'gao')


def fetch_cfr():
    b = get(STAT + 'cfr/data/titles.js')
    fresh('cfr', b.decode('utf-8'))
    save('cfr/titles.js', b)
    T = read('cfr/titles.js')['titles']
    pull([(f'{STAT}cfr/data/t{t["t"]}.js', f'cfr/t{t["t"]}.js') for t in T], 'cfr outlines')
    parts = [(t['t'], r[0]) for t in T for g in read(f'cfr/t{t["t"]}.js') for r in g[2] if r[3] == 0]
    q = urllib.parse.quote
    pull([(f'{STAT}cfr/part/{t}/{q(p)}.js', f'cfr/part/{t}/{p}.js') for t, p in parts], 'cfr parts')
    have = [(t, p, read(f'cfr/part/{t}/{p}.js')['n']) for t, p in parts if os.path.exists(path(f'cfr/part/{t}/{p}.js'))]
    pull([(f'{STAT}cfr/text/{t}/{q(p)}.{i}.js', f'cfr/text/{t}/{p}.{i}.js') for t, p, n in have for i in range(n)], 'cfr text')


def state_index():
    with open(os.path.join(ROOT, 'docs', 'data', 'state-regs.json'), encoding='utf-8') as f:
        return json.load(f)


def regfile(c):
    return c.replace(':', '-')


def fetch_regs():
    q = urllib.parse.quote
    for st, I in state_index().items():
        fresh('regs/' + st, I['got'])
        pull([(f'{OPS}regs/{st}/toc.json?d={I["got"]}', f'regs/{st}/toc.json')], st)
        ch = [r[0] for g in read(f'regs/{st}/toc.json') for r in g[1] if r[2]]
        pull([(f'{OPS}regs/{st}/ch/{q(regfile(c), safe="")}.json?d={I["got"]}', f'regs/{st}/ch/{regfile(c)}.json') for c in ch], st + ' chapters')
        have = [(c, read(f'regs/{st}/ch/{regfile(c)}.json')['n']) for c in ch if os.path.exists(path(f'regs/{st}/ch/{regfile(c)}.json'))]
        pull([(f'{OPS}regs/{st}/tx/{q(regfile(c), safe="")}.{i}.json?d={I["got"]}', f'regs/{st}/tx/{regfile(c)}.{i}.json') for c, n in have for i in range(n)], st + ' text')


def fetch_rules():
    """a month at a time (the API stops paging after 2,000), one request after another"""
    now = time.gmtime()
    for y in range(FIRST, now.tm_year + 1):
        rel = f'fr/{y}.json'
        if os.path.exists(path(rel)) and y < now.tm_year - 1:
            continue
        rows = []
        for m in range(1, 13):
            if (y, m) > (now.tm_year, now.tm_mon):
                break
            for kind in ('RULE', 'PRORULE'):
                q = [('per_page', 1000), ('order', 'oldest'), ('conditions[type][]', kind), ('conditions[publication_date][gte]', f'{y}-{m:02d}-01'),
                     ('conditions[publication_date][lte]', f'{y}-{m:02d}-31' if m in (1, 3, 5, 7, 8, 10, 12) else f'{y}-{m:02d}-30' if m != 2 else f'{y}-02-{29 if y % 4 == 0 else 28}')]
                q += [('fields[]', f) for f in FR_FIELDS]
                J = json.loads(get(API + '?' + urllib.parse.urlencode(q)))
                got = J.get('results') or []
                if J.get('count', 0) > len(got):
                    sys.exit(f'{y}-{m} {kind}: {J["count"]} documents, {len(got)} returned')
                rows += got
                time.sleep(0.3)
        rows.sort(key=lambda d: (d['publication_date'], d['start_page'] or 0))
        save(rel, json.dumps(rows, separators=(',', ':')).encode())
        print(f'federal register {y}: {len(rows)} rules and proposed rules', flush=True)


def fetch_pres():
    b = get(STAT + 'fedreg/index.js')
    I = js(b.decode('utf-8'))
    fresh('pres', I['built'])
    save('pres/index.js', b)
    pull([(f'{STAT}fedreg/pres/{y}.js', f'pres/{y}.js') for y in I['pres']], 'presidential documents')


# ---------------------------------------------------------------- reading
def flat(ps):
    """a paragraph stored as strings and links -> its plain text"""
    return ''.join(p if isinstance(p, str) else p[1] for p in ps)


def sets():
    """the sets with text that are here"""
    return SETS + [s for s in STATE_SETS if os.path.exists(path(f'agency/{s}/index.json'))]


def volumes(s):
    return ['all'] if s == 'ptab' else [v[0] for v in read(f'agency/{s}/index.json')['vols']]


def agency_docs(s, vol=None):
    """(row of the volume's list, text file or None) for each decision of a set, or of one volume"""
    for v in [vol] if vol else volumes(s):
        for r in read(f'agency/{s}/v/{v}.json'):
            f = f'agency/{s}/tx/{r[0]}.json'
            yield r, (read(f) if r[9] and os.path.exists(path(f)) else None)


def cfr_parts():
    """[(title, part, heading)] of the parts in force"""
    return [(x['t'], r[0], r[1]) for x in read('cfr/titles.js')['titles'] for g in read(f'cfr/t{x["t"]}.js') for r in g[2]
            if not r[3] and os.path.exists(path(f'cfr/part/{x["t"]}/{r[0]}.js'))]


def cfr_sections(parts):
    """(title, part, part heading, section or '' for the text before the first one, heading, [paragraphs])"""
    for t, p, ph in parts:
        M, rows = read(f'cfr/part/{t}/{p}.js'), []
        for i in range(M['n']):
            if os.path.exists(path(f'cfr/text/{t}/{p}.{i}.js')):
                rows += read(f'cfr/text/{t}/{p}.{i}.js')
        heads = {s[0]: s[1] for s in M['s']}
        rx = re.compile(r'^§+\s*(' + re.escape(p) + r'\.[\w.\-–]*\w)')
        cur, body, note = '', [], False
        for k, v in rows:
            m = k == 'h' and isinstance(v, str) and rx.match(v)
            if m and m.group(1) in heads:
                if cur or body:
                    yield t, p, ph, cur, heads.get(cur, ''), body
                cur, body, note = m.group(1), [], False
                continue
            txt = v if isinstance(v, str) else ' '.join(flat(c) if isinstance(c, list) else str(c) for c in v) if isinstance(v, list) else ''
            if k == 'h' and re.match(r'(Authority|Source|Editorial Note|Effective Date Note|Cross Reference)s?:?$', txt.strip()):
                note = True
                continue
            if note and k == 'p':
                note = False
                continue
            if txt and not re.match(r'\[.*\bFR \d', txt):
                body.append(txt)
        if cur or body:
            yield t, p, ph, cur, heads.get(cur, ''), body


def reg_sections(only=None):
    """(state, chapter, chapter heading, section, heading, page of the chapter, [paragraphs])"""
    for st in [only] if only else state_index():
        for g in read(f'regs/{st}/toc.json'):
            for r in g[1]:
                f = f'regs/{st}/ch/{regfile(r[0])}.json'
                if not r[2] or not os.path.exists(path(f)):
                    continue
                M = read(f)
                meta = {x[0]: x for x in M['s']}
                for i in range(M['n']):
                    fx = f'regs/{st}/tx/{regfile(r[0])}.{i}.json'
                    if not os.path.exists(path(fx)):
                        continue
                    for sec, auth, body, notes in read(fx):
                        m = meta.get(sec)
                        if m and m[3]:
                            continue
                        paras = [flat(x[1]) if x[0] == 'p' else x[1] if x[0] == 'h' else ' '.join(c[0] if isinstance(c, list) else str(c) for c in x[1]) if x[0] == 'row' else '' for x in body]
                        yield st, r[0], M['h'], sec, m[1] if m else '', i, [p if isinstance(p, str) else flat(p) for p in paras if p]


def rules():
    for y in range(FIRST, time.gmtime().tm_year + 1):
        if os.path.exists(path(f'fr/{y}.json')):
            yield from read(f'fr/{y}.json')


def guidance():
    d = os.path.join(ROOT, 'docs', 'data', 'guidance')
    with open(os.path.join(d, 'index.js'), encoding='utf-8') as f:
        I = js(f.read())
    text = {}
    for y in {r[3][:4] for r in I['rows']}:
        with open(os.path.join(d, y + '.js'), encoding='utf-8') as f:
            text.update(js(f.read()))
    return I, text


if __name__ == '__main__':
    want = sys.argv[1:] or ['agency', 'nlrb', 'gao', 'cfr', 'regs', 'pres', 'rules']
    for w in want:
        globals()['fetch_' + w]()
