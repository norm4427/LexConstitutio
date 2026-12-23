"""Links between the Code of Federal Regulations, the U.S. Code and the courts' decisions (storyboard: administrative
law, item 3). Two link sets, each written both ways.

1. Statutes <-> regulations (--statutes). The U.S. Code reader already lists, for each Code section, the CFR parts
   that name it as their authority (the Parallel Table of Authorities and Rules, scripts/build_usc_regs.py ->
   r2:statutes/usc/data/r<title>.js). This turns that table around, so each CFR part lists the Code sections it is
   issued under. Read from the R2 mirror (or docs/data/usc/ when it was built locally). The table expands ranges
   ("7401 et seq." becomes every section of the range), so a part shows its sections grouped by Code title, with the
   first few listed and a count of the rest.
     docs/data/cfr/auth/<cfr title>.json   {"ed": "2025", "p": {part: [["42", ["7401", "7402", ...]], ...]}}

2. Decisions -> regulations (--cases). Supreme Court opinions on the site (the opinion mirror on R2, plus
   docs/data/op/) decided 1936 or later (the CFR's first edition is 1938; Federal Register cites start 1936) are
   scanned for CFR citations: "40 CFR 50.1", "40 C.F.R. § 52.21(b)(1)", "29 C. F. R. pt. 1910", "40 CFR Part 50",
   "§§ 50.1, 50.2" after a full cite. A citation counts only when its title and part exist in today's CFR outline,
   and a section is kept only when today's part has it (an old cite to a renumbered section keeps the part only).
   Circuit decisions are added on the PC, where data/raw/circuits/op/*.jsonl holds their text (as in
   scripts/build_usc_cites.py); the cloud run skips them.
     docs/data/cfr/cites/<cfr title>.json  {"p": {part: [[court, case id, date, name, cite, mentions, [sections],
                                           opinion bits (1 majority, 2 concurrence, 4 dissent), sentence]]}}
     docs/data/cfr/cites/bycase.json       {case id: [[title, part, mentions, [sections]], ...]}  (the other way)
     docs/data/cfr/bycase/<xx>.json        the same in 256 small files, read by the decision's own page

    python scripts/build_cfr_links.py --statutes --cases
    python scripts/build_cfr_links.py --cases --circuits     # on the PC, with data/raw/circuits/op
Opinion files are cached under data/raw/cfr_links/ (gzip), so a rerun reads only new decisions.
"""
import argparse, collections, concurrent.futures as cf, glob, gzip, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
RAW = os.path.join(ROOT, 'data', 'raw', 'cfr_links')
OUT = os.path.join(ROOT, 'docs', 'data', 'cfr')
STAT = 'https://statutes.lexconstitutio.com/'
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}
FIRST_YEAR = 1936
OP_BIT = {'majority': 1, 'lead': 1, 'combined': 1, 'per_curiam': 1, 'percuriam': 1, 'concurrence': 2, 'concurring': 2,
          'dissent': 4, 'dissenting': 4}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                b = r.read()
                return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(3 * (i + 1))


def cached(name, fetch):
    path = os.path.join(RAW, name + '.gz')
    if os.path.exists(path):
        with gzip.open(path, 'rb') as f:
            return f.read()
    data = fetch()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(path + '.tmp', path)
    return data


def js_obj(raw):
    """'window.X = window.X || {}; window.X["k"] = {...};' or 'window.X = {...};' -> the object."""
    s = raw.decode('utf-8') if isinstance(raw, bytes) else raw
    m = list(re.finditer(r'(?:\]|\w)\s*=\s*(?=[\[{])', s))[-1]
    return json.loads(s[m.end():].strip().rstrip(';'))


def load_local_js(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    if re.match(r'\s*window\.\w+\s*=\s*window\.\w+\s*\|\|', s):   # 'window.X = window.X || {}; window.X["k"] = [...]' (circuit-index)
        return js_obj(s)
    i = s.index('{') if s.find('{') >= 0 and (s.find('[') < 0 or s.find('{') < s.find('[')) else s.index('[')
    return json.loads(s[i:s.rstrip().rstrip(';').rindex(s[i] == '{' and '}' or ']') + 1])


# ------------------------------------------------------------------ CFR outline (what exists today)
def cfr_outline():
    titles = js_obj(cached('cfr/titles.js', lambda: get(STAT + 'cfr/data/titles.js')))['titles']
    parts = {}
    for t in titles:
        o = js_obj(cached(f'cfr/t{t["t"]}.js', lambda t=t: get(STAT + f'cfr/data/t{t["t"]}.js')))
        parts[t['t']] = {r[0] for g in o for r in g[2] if r[3] == 0}
    return parts


def part_sections(t, p):
    try:
        m = js_obj(cached(f'cfr/part/{t}/{p}.js', lambda: get(STAT + f'cfr/part/{t}/{urllib.request.quote(p)}.js')))
    except urllib.error.HTTPError:
        return set()
    return {s[0] for s in m.get('s', [])}


# ------------------------------------------------------------------ 1. statutes <-> regulations
def statutes():
    T = js_obj(cached('usc/titles.js', lambda: get(STAT + 'usc/data/titles.js')))['titles']
    rev = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    ed = ''
    for x in T:
        t = x['t']
        if not re.fullmatch(r'\d+a?', t):
            continue
        loc = os.path.join(ROOT, 'docs', 'data', 'usc', f'r{t}.js')
        try:
            raw = open(loc, 'rb').read() if os.path.exists(loc) else cached(f'usc/r{t}.js', lambda t=t: get(STAT + f'usc/data/r{t}.js'))
        except urllib.error.HTTPError:
            continue      # titles with no regulations have no file
        s = raw.decode('utf-8')
        m = re.search(r'_ed=("[^"]*")', s)
        if m:
            ed = json.loads(m.group(1))
        table = json.loads(s[s.index(f'window.USC_R[{json.dumps(t)}]=') + len(f'window.USC_R[{json.dumps(t)}]='):].rstrip().rstrip(';'))
        for sec, val in table.items():
            sec = sec.strip()
            for grp in val.split(';'):
                if ':' not in grp:
                    continue
                ct, ps = grp.split(':', 1)
                for p in ps.split(','):
                    p = p.strip()
                    if p:
                        rev[ct.strip()][p][t].append(sec)
    os.makedirs(os.path.join(OUT, 'auth'), exist_ok=True)
    n = 0
    for ct, parts in rev.items():
        out = {p: sorted(([t, secs] for t, secs in ts.items()), key=lambda x: (int(re.match(r'\d+', x[0]).group()), x[0]))
               for p, ts in parts.items()}
        n += len(out)
        with open(os.path.join(OUT, 'auth', f'{ct}.json'), 'w', encoding='utf-8') as f:
            json.dump({'ed': ed, 'p': dict(sorted(out.items(), key=lambda x: (int(re.match(r'\d*', x[0]).group() or 0), x[0])))},
                      f, ensure_ascii=False, separators=(',', ':'))
    print(f'statutes: {n} CFR parts in {len(rev)} titles name their U.S. Code authority (table of {ed})')


# ------------------------------------------------------------------ 2. decisions -> regulations
CFR = re.compile(r'\b([1-9]|[1-4]\d|50)\s*C\.?\s?F\.?\s?R\.?\s*(?:§§?|[Pp]arts?|[Pp]ts?\.|[Ss]ecs?\.|[Ss]ections?)?\s*'
                 r'(\d{1,4}[A-Za-z]?)(?:\.(\d+[A-Za-z]?(?:[.-]\d+[A-Za-z]?)*))?')
MORE = re.compile(r'(?:\([\w.]+\))*(?:\s*(?:,|and|&|through|to|-|–)\s*(?:§\s*)?(\d{1,4}[A-Za-z]?)\.(\d+[A-Za-z]?(?:[.-]\d+[A-Za-z]?)*))')
ABBR = re.compile(r'(?:\b(?:U\.S\.C|C\.F\.R|CFR|v|Inc|Co|Corp|No|Nos|Stat|Cir|App|Supp|F|Fed|Reg|R|e\.g|i\.e|cf|Id|id|Jr|Sr|St|Mr|Ms|'
                  r'Dr|Ct|al|Pub|L|Rev|Art|art|Const|amend|ch|cl|seq|pp?|n|nn|S|U|C|A|J|pt|pts|sec|secs)\.)$')


def sentence(text, a, b):
    lo = max(0, a - 320)
    start = lo
    for m in re.finditer(r'[.!?][”"’)]?\s+(?=[“"(A-Z])', text[lo:a]):
        if not ABBR.search(text[lo:lo + m.start() + 1][-12:]):
            start = lo + m.end()
    end = min(len(text), b + 260)
    for m in re.finditer(r'[.!?][”"’)]?(?=\s+[“"(A-Z]|\s*$)', text[b:end]):
        if not ABBR.search(text[:b + m.start() + 1][-12:]):
            end = b + m.end()
            break
    s = ' '.join(text[start:end].split())
    if len(s) > 460:
        s = ('… ' if a - start > 230 else '') + ' '.join(text[max(start, a - 230):min(end, b + 200)].split()) + ' …'
    return s


def scan(text, parts):
    """-> {"40/50": [mentions, {sections}, (start, end) of first cite]} for parts that exist today"""
    hits = {}
    for m in CFR.finditer(text):
        t, p, s = m.group(1), m.group(2), m.group(3)
        if t == '35' or p not in parts.get(t, ()):
            continue
        h = hits.setdefault(f'{t}/{p}', [0, set(), (m.start(), m.end())])
        h[0] += 1
        if s:
            h[1].add(f'{p}.{s}')
        pos = m.end()
        while True:      # "§§ 50.1, 50.2 and 50.6"
            mm = MORE.match(text, pos)
            if not mm:
                break
            p2, s2 = mm.group(1), mm.group(2)
            if p2 in parts.get(t, ()):
                h2 = hits.setdefault(f'{t}/{p2}', [0, set(), (m.start(), mm.end())])
                if p2 != p:
                    h2[0] += 1
                h2[1].add(f'{p2}.{s2}')
            pos = mm.end()
    return hits


def bit(kind):
    kind = (kind or '').lower()
    return next((v for k, v in OP_BIT.items() if k in kind), 1)


def para_text(para):
    return para if isinstance(para, str) else ' '.join(x for x in para if isinstance(x, str))


def opinion_texts(o):
    out = []
    for op in o.get('ops', []):
        ps = [para_text(p) for p in op.get('p', [])]
        for fn in op.get('fn') or []:
            if isinstance(fn, list) and len(fn) > 1 and isinstance(fn[1], list):
                ps += [para_text(p) for p in fn[1]]
        out.append((op.get('k') or '', re.sub(r'<[^>]+>', ' ', '\n'.join(ps))))
    return out


def decision(texts, parts):
    whole = {}
    for kind, text in texts:
        b = bit(kind)
        for k, (n, secs, span) in scan(text, parts).items():
            w = whole.setdefault(k, [0, set(), 0, None, 9])
            w[0] += n
            w[1] |= secs
            w[2] |= b
            if w[3] is None or (b == 1 and w[4] != 1):
                w[3], w[4] = sentence(text, *span), b
    return whole


def year_of(cid):
    a, b = cid.split('/', 1)
    if a == 'scdb':
        return int(b[:4])
    m = re.match(r'(\d{4})(?:-(\d{4}))?$', a)
    return int(m.group(2) or m.group(1)) if m else 0


def load_opinion(cid, base):
    loc = os.path.join(ROOT, 'docs', 'data', 'op', cid.replace('/', '_') + '.js')
    raw = open(loc, 'rb').read() if os.path.exists(loc) else cached('op/' + cid.replace('/', '_') + '.js', lambda: get(base + cid.replace('/', '_') + '.js'))
    s = raw.decode('utf-8')
    return json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))


def supreme_court(parts, workers=12):
    ix = load_local_js(os.path.join(ROOT, 'docs', 'data', 'op-index.js'))
    cases = {c['id']: c for c in load_local_js(os.path.join(ROOT, 'docs', 'data', 'scotus.js'))['cases']}
    ids = [i for i in dict.fromkeys(ix.get('ids', []) + ix.get('r2', [])) if year_of(i) >= FIRST_YEAR and i in cases]
    print(f'Supreme Court: {len(ids)} opinions from {FIRST_YEAR} on', flush=True)
    res, bad = {}, 0

    def one(cid):
        return cid, decision(opinion_texts(load_opinion(cid, ix['base'])), parts)
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(one, c) for c in ids])):
            try:
                cid, h = f.result()
            except Exception as e:  # noqa: BLE001 - a missing file leaves that case out; counted below
                bad += 1
                continue
            if h:
                res[cid] = h
            if i % 500 == 0:
                print(f'  {i}/{len(ids)} read, {len(res)} cite the CFR', flush=True)
    print(f'Supreme Court: {len(res)} decisions cite the CFR ({bad} opinions could not be read)', flush=True)
    rows = []
    for cid, h in res.items():
        c = cases[cid]
        for k, v in h.items():
            rows.append((k, ['sc', cid, c.get('dec') or '', c.get('n') or '', c.get('cit') or '', v[0], sorted(v[1]), v[2], v[3] or '']))
    return rows


def circuits(parts):
    files = sorted(glob.glob(os.path.join(ROOT, 'data', 'raw', 'circuits', 'op', '*.jsonl')))
    if not files:
        print('circuits: no data/raw/circuits/op here (PC only); skipped', flush=True)
        return []
    circ = {}
    for p in glob.glob(os.path.join(ROOT, 'docs', 'data', 'circuit-index', '*.js')):
        court = os.path.basename(p).split('-')[0]
        for e in load_local_js(p):
            if str(e.get('i', '')).isdigit():
                circ[int(e['i'])] = (court, e.get('d') or '', e.get('n') or '', e.get('c') or '')
    rows = []
    for path in files:
        by = collections.defaultdict(list)
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                cid = int(r.get('cluster') or 0)
                if cid in circ and (circ[cid][1] or '0')[:4] >= str(FIRST_YEAR):
                    by[cid].append((r.get('type') or '', re.sub(r'<[^>]+>', ' ', r.get('text') or '')))
        for cid, texts in by.items():
            c = circ[cid]
            for k, v in decision(texts, parts).items():
                rows.append((k, [c[0], str(cid), c[1], c[2], c[3], v[0], sorted(v[1]), v[2], v[3] or '']))
    print(f'circuits: {len(set(r[1][1] for r in rows))} decisions cite the CFR', flush=True)
    return rows


def cases(with_circuits):
    parts = cfr_outline()
    rows = supreme_court(parts) + (circuits(parts) if with_circuits else [])
    secs = {}
    for k, r in rows:     # keep a section only if today's part has it
        if r[6]:
            if k not in secs:
                secs[k] = part_sections(*k.split('/', 1))
            r[6] = [s for s in r[6] if s in secs[k]][:12]
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    bycase = collections.defaultdict(list)
    for k, r in rows:
        t, p = k.split('/', 1)
        per[t][p].append(r)
        bycase[r[1] if r[0] == 'sc' else f'{r[0]}/{r[1]}'].append([t, p, r[5], r[6]])
    d = os.path.join(OUT, 'cites')
    os.makedirs(d, exist_ok=True)
    for t, ps in per.items():
        for p in ps:
            ps[p].sort(key=lambda r: (r[0] != 'sc', -r[5], r[2]), reverse=False)
        with open(os.path.join(d, f'{t}.json'), 'w', encoding='utf-8') as f:
            json.dump({'p': dict(sorted(ps.items(), key=lambda x: (int(re.match(r'\d*', x[0]).group() or 0), x[0])))},
                      f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(d, 'bycase.json'), 'w', encoding='utf-8') as f:
        json.dump({c: sorted(v, key=lambda x: -x[2]) for c, v in sorted(bycase.items())}, f, ensure_ascii=False, separators=(',', ':'))
    write_bycase(bycase)
    with open(os.path.join(d, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump({'t': {t: len(ps) for t, ps in sorted(per.items(), key=lambda x: int(x[0]))},
                   'courts': sorted({r[0] for _, r in rows}), 'from': FIRST_YEAR}, f, separators=(',', ':'))
    print(f'cases: {len(rows)} decision-part links, {sum(len(p) for p in per.values())} parts, {len(bycase)} decisions')


def write_bycase(bycase):
    """docs/data/cfr/bycase/<xx>.json, what a decision's page reads: the same rows in 256 files, picked by the FNV-1a hash of
    the case id as in app.js caseShard."""
    d = os.path.join(OUT, 'bycase')
    os.makedirs(d, exist_ok=True)
    shards = {f'{n:02x}': {} for n in range(256)}
    for c, v in sorted(bycase.items()):
        h = 0x811c9dc5
        for ch in c:
            h = ((h ^ ord(ch)) * 0x01000193) & 0xffffffff
        shards[f'{h % 256:02x}'][c] = sorted(v, key=lambda x: -x[2])
    for k, m in shards.items():
        with open(os.path.join(d, k + '.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False, separators=(',', ':'))


def upload_cites():
    """docs/data/cfr/cites/*.json (gitignored; about 10 MB with the circuits) -> r2:opinions/cfr/cites/ (the opinions bucket has the CORS rule fetch() needs), gzip-encoded."""
    import subprocess
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import r2_opinions_sync as R
    src = os.path.join(ROOT, 'docs', 'data', 'cfr', 'cites')
    dst = os.path.join(R.STAGE, 'cfr-cites')
    os.makedirs(dst, exist_ok=True)
    n = 0
    for fn in os.listdir(src):
        if fn.endswith('.json'):
            with open(os.path.join(src, fn), 'rb') as f, gzip.GzipFile(os.path.join(dst, fn), 'wb', mtime=0) as g:
                g.write(f.read())
            n += 1
    print(f'{n} files gzipped', flush=True)
    subprocess.run([R.RCLONE, 'copy', dst, 'r2:opinions/cfr/cites/', '--include', '*.json', '--checksum', *R.FLAGS,
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/json; charset=utf-8'], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--statutes', action='store_true')
    ap.add_argument('--cases', action='store_true')
    ap.add_argument('--circuits', action='store_true', help='also scan circuit decisions (needs data/raw/circuits/op)')
    ap.add_argument('--upload', action='store_true', help='only upload docs/data/cfr/cites/ to the R2 mirror (opinions/cfr/cites/)')
    a = ap.parse_args()
    if a.upload:
        return upload_cites()
    if not (a.statutes or a.cases):
        a.statutes = a.cases = True
    if a.statutes:
        statutes()
    if a.cases:
        cases(a.circuits)


if __name__ == '__main__':
    sys.exit(main())
