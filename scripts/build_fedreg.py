"""Federal Register for the site (#/code/fedreg and the CFR part pages): presidential documents and significant rules.

Source: the Federal Register API (www.federalregister.gov/api/v1, Office of the Federal Register; public domain, no key).
Two collections, 1994 (the API's first full year) to today:
  - presidential documents: executive orders, proclamations, memoranda, notices, determinations and other documents,
    with the Federal Register's disposition notes (revokes / revoked by / amends ...) turned into links between orders;
  - significant rules: final rules (RULE) and proposed rules (PRORULE) that the Federal Register marks significant under
    Executive Order 12866, with their agencies, CFR parts, effective date and comment deadline. A proposed rule is
    not law; the page and the CFR part pages say so.

Raw API pages are cached under data/raw/fedreg/api/ (past years are kept; the current and previous year are fetched again
each run). Output, data/raw/fedreg/out/, is uploaded gzip-encoded to r2:statutes/fedreg/ and read as <script> files by
docs/app-fedreg.js and docs/app-cfr.js (no CORS rule needed):
    index.js          window.FR_INDEX = {built, first, last, pres: {year: count}, rules: {year: [final, proposed]},
                      presidents: [[id, name, first, last]], types: {...}, eo: [[year, first EO, last EO]], agencies: [...]}
    pres/<year>.js    window.FR_PRES[year] = [[doc, type, number, title, signed, published, citation, president, rel]]
    rules/<year>.js   window.FR_RULES[year] = [[doc, R|P, title, [agency ids], published, effective, comments close,
                      citation, "t:part t:part", RIN]]
    cfr/<title>.js    window.FR_CFR[title] = {part: [[doc, R|P, published, effective, title, citation]]}

    python scripts/build_fedreg.py               # fetch what is new, build, upload
    python scripts/build_fedreg.py --no-upload   # build only (check data/raw/fedreg/out)
    python scripts/build_fedreg.py --offline     # build from the cache only
"""
import argparse, datetime as dt, gzip, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'fedreg')
CACHE, OUT, STAGE = (os.path.join(RAW, x) for x in ('api', 'out', 'gz'))
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
API = 'https://www.federalregister.gov/api/v1/documents.json'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
FIRST_YEAR = 1994
PER_PAGE = 1000
LIMIT = 1900          # the API stops paging after a few thousand results: split any query bigger than this

PRES_FIELDS = ['document_number', 'subtype', 'executive_order_number', 'proclamation_number', 'presidential_document_number',
               'title', 'signing_date', 'publication_date', 'citation', 'president', 'disposition_notes', 'executive_order_notes']
RULE_FIELDS = ['document_number', 'type', 'title', 'agencies', 'publication_date', 'effective_on', 'comments_close_on',
               'citation', 'cfr_references', 'regulation_id_numbers']
SUBTYPE = {'Executive Order': 'eo', 'Proclamation': 'proc', 'Memorandum': 'memo', 'Notice': 'notice',
           'Determination': 'det', 'Presidential Order': 'order', 'Administrative Order': 'order', 'Other': 'other'}
TYPES = {'eo': 'Executive order', 'proc': 'Proclamation', 'memo': 'Memorandum', 'notice': 'Notice',
         'det': 'Determination', 'order': 'Presidential order', 'other': 'Other document'}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(5 * (i + 1))


def query(conditions, fields, page=1):
    q = [('per_page', PER_PAGE), ('page', page), ('order', 'oldest')]
    q += [('fields[]', f) for f in fields]
    for k, v in conditions:
        q.append((f'conditions{k}', v))
    return API + '?' + urllib.parse.urlencode(q)


def fetch_range(base, fields, lo, hi, fetch=get):
    """All results for base conditions with publication dates lo..hi (ISO), split until each query is small enough."""
    cond = base + [('[publication_date][gte]', lo), ('[publication_date][lte]', hi)]
    first = json.loads(fetch(query(cond, fields)))
    count = first.get('count') or 0
    if count > LIMIT and lo != hi:
        a, b = dt.date.fromisoformat(lo), dt.date.fromisoformat(hi)
        mid = a + (b - a) // 2
        return fetch_range(base, fields, lo, mid.isoformat(), fetch) + fetch_range(base, fields, (mid + dt.timedelta(days=1)).isoformat(), hi, fetch)
    rows = list(first.get('results') or [])
    pages = first.get('total_pages') or 1
    for p in range(2, pages + 1):
        rows += json.loads(fetch(query(cond, fields, p))).get('results') or []
    if count and len(rows) < count:
        raise RuntimeError(f'{lo}..{hi}: the API reported {count} documents but returned {len(rows)}')
    return rows


def year_rows(kind, year, refresh, fetch=get):
    """Cached results for one collection and year."""
    path = os.path.join(CACHE, kind, f'{year}.json')
    if os.path.exists(path) and not refresh:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    if kind == 'pres':
        base, fields = [('[type][]', 'PRESDOCU')], PRES_FIELDS
    else:
        base, fields = [('[type][]', 'RULE'), ('[type][]', 'PRORULE'), ('[significant]', '1')], RULE_FIELDS
    hi = min(dt.date(year, 12, 31), dt.date.today())
    rows = fetch_range(base, fields, f'{year}-01-01', hi.isoformat(), fetch)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False)
    os.replace(tmp, path)
    return rows


def clean(s):
    return re.sub(r'\s+', ' ', (s or '').replace('\u00a0', ' ')).strip()


# "Revokes: EO 13767, January 25, 2017; EO 13768, January 25, 2017\nSee: EO 14010" / "Revoked by: EO 14148, January 20, 2025"
KEY = re.compile(r'\b(Revokes in part|Revokes|Revoked in part by|Revoked by|Amends|Amended by|Supersedes in part|Supersedes|'
                 r'Superseded in part by|Superseded by|Supplements|Supplemented by|Continues|Continued by|Extends|Extended by|'
                 r'See also|See)\s*:', re.I)
EONUM = re.compile(r'\b(?:EO|E\.\s?O\.|Executive Order)\s*(?:No\.\s*)?(\d{4,5})\b', re.I)
CANON = {'revokes': 'revokes', 'revokes in part': 'revokes-part', 'revoked by': 'revoked', 'revoked in part by': 'revoked-part',
         'amends': 'amends', 'amended by': 'amended', 'supersedes': 'supersedes', 'supersedes in part': 'supersedes-part',
         'superseded by': 'superseded', 'superseded in part by': 'superseded-part', 'supplements': 'supplements',
         'supplemented by': 'supplemented', 'continues': 'continues', 'continued by': 'continued', 'extends': 'extends',
         'extended by': 'extended', 'see': 'see', 'see also': 'see'}
INVERSE = {'revokes': 'revoked', 'revoked': 'revokes', 'revokes-part': 'revoked-part', 'revoked-part': 'revokes-part',
           'amends': 'amended', 'amended': 'amends', 'supersedes': 'superseded', 'superseded': 'supersedes',
           'supersedes-part': 'superseded-part', 'superseded-part': 'supersedes-part', 'supplements': 'supplemented',
           'supplemented': 'supplements', 'continues': 'continued', 'continued': 'continues', 'extends': 'extended',
           'extended': 'extends', 'see': 'see'}
# Display order: what happened to this order first, then what it did to others, "see" last.
REL_ORDER = ['revoked', 'revoked-part', 'superseded', 'superseded-part', 'amended', 'supplemented', 'continued', 'extended',
             'revokes', 'revokes-part', 'supersedes', 'supersedes-part', 'amends', 'supplements', 'continues', 'extends', 'see']


def relations(notes):
    """[(relation, EO number)] from the disposition notes of an executive order: each EO named after a keyword belongs to it."""
    s, out = clean(notes), []
    keys = list(KEY.finditer(s))
    for i, m in enumerate(keys):
        rel = CANON.get(re.sub(r'\s+', ' ', m.group(1).lower()))
        seg = s[m.end():keys[i + 1].start() if i + 1 < len(keys) else len(s)]
        for n in EONUM.findall(seg):
            if rel and (rel, int(n)) not in out:
                out.append((rel, int(n)))
    return out


def pres_row(d):
    sub = SUBTYPE.get(clean(d.get('subtype')), 'other')
    num = d.get('executive_order_number') or d.get('proclamation_number') or d.get('presidential_document_number') or ''
    num = str(num).strip()
    if sub == 'eo' and not re.fullmatch(r'\d+', num):
        num = ''
    pres = (d.get('president') or {}).get('identifier') or ''
    notes = clean(d.get('disposition_notes') or d.get('executive_order_notes'))
    return [d['document_number'], sub, num, clean(d.get('title')), d.get('signing_date') or '', d.get('publication_date') or '',
            d.get('citation') or '', pres, relations(notes) if sub == 'eo' else []]


def rule_row(d, agency_ids):
    ids = []
    for a in d.get('agencies') or []:
        key = a.get('slug') or clean(a.get('raw_name') or a.get('name')).lower()
        if not key:
            continue
        if key not in agency_ids:
            agency_ids[key] = [len(agency_ids), clean(a.get('name') or a.get('raw_name')), a.get('parent_id') is not None]
        if agency_ids[key][0] not in ids:
            ids.append(agency_ids[key][0])
    refs = []
    for c in d.get('cfr_references') or []:
        t, p = str(c.get('title') or '').strip(), str(c.get('part') or '').strip()
        if re.fullmatch(r'\d{1,2}', t) and re.fullmatch(r'[0-9A-Za-z][0-9A-Za-z.\-]*', p) and f'{t}:{p}' not in refs:
            refs.append(f'{t}:{p}')
    kind = 'P' if d.get('type') in ('Proposed Rule', 'PRORULE') else 'R'
    return [d['document_number'], kind, clean(d.get('title')), ids, d.get('publication_date') or '', d.get('effective_on') or '',
            (d.get('comments_close_on') or '') if kind == 'P' else '', d.get('citation') or '', ' '.join(refs),
            ' '.join(d.get('regulation_id_numbers') or [])]


def build(pres_by_year, rules_by_year, built):
    """Turn the API rows into the site's files: {relative path: (var, key, obj)}."""
    files = {}
    # presidential documents, with the EO relations made two-way
    rows = {y: [pres_row(d) for d in docs] for y, docs in pres_by_year.items()}
    eo_at = {}
    for y, rs in rows.items():
        for r in rs:
            if r[1] == 'eo' and r[2]:
                eo_at[int(r[2])] = r
    for r in list(eo_at.values()):
        for rel, n in r[8]:
            other = eo_at.get(n)
            back = (INVERSE.get(rel), int(r[2]))
            if other and back[0] and back not in other[8] and not any(x[1] == back[1] for x in other[8]):
                other[8].append(back)
    presidents, eo_ranges, counts = {}, [], {}
    for y in sorted(rows):
        rs = sorted(rows[y], key=lambda r: (r[5], r[4], r[0]))
        for r in rs:
            r[8] = [[a, b] for a, b in sorted(r[8], key=lambda x: (REL_ORDER.index(x[0]) if x[0] in REL_ORDER else 99, x[1]))]
            if r[7]:
                p = presidents.setdefault(r[7], [r[7], '', r[5][:4], r[5][:4]])
                p[2], p[3] = min(p[2], r[5][:4]), max(p[3], r[5][:4])
        eos = [int(r[2]) for r in rs if r[1] == 'eo' and r[2]]
        if eos:
            eo_ranges.append([y, min(eos), max(eos)])
        counts[y] = len(rs)
        files[f'pres/{y}.js'] = ('FR_PRES', str(y), rs)
    names = {}
    for docs in pres_by_year.values():
        for d in docs:
            p = d.get('president') or {}
            if p.get('identifier'):
                names[p['identifier']] = clean(p.get('name'))
    pres_list = sorted(([k, names.get(k, k), a, b] for k, _, a, b in presidents.values()), key=lambda x: x[2])
    # significant rules, and the CFR parts they name
    agency_ids, rule_counts, by_cfr = {}, {}, {}
    for y in sorted(rules_by_year):
        rs = sorted((rule_row(d, agency_ids) for d in rules_by_year[y]), key=lambda r: (r[4], r[0]))
        rule_counts[y] = [sum(r[1] == 'R' for r in rs), sum(r[1] == 'P' for r in rs)]
        files[f'rules/{y}.js'] = ('FR_RULES', str(y), rs)
        for r in rs:
            for ref in r[8].split():
                t, p = ref.split(':', 1)
                by_cfr.setdefault(t, {}).setdefault(p, []).append([r[0], r[1], r[4], r[5], r[2], r[7]])
    for t, parts in by_cfr.items():
        for p in parts:
            parts[p].sort(key=lambda x: x[2], reverse=True)
        files[f'cfr/{t}.js'] = ('FR_CFR', t, parts)
    agencies = [None] * len(agency_ids)
    for slug, (i, name, sub) in agency_ids.items():
        agencies[i] = [slug, name, 1 if sub else 0]
    years = sorted(set(rows) | set(rules_by_year))
    files['index.js'] = ('FR_INDEX', None, {
        'built': built, 'first': years[0] if years else None, 'last': years[-1] if years else None,
        'pres': counts, 'rules': rule_counts, 'presidents': pres_list, 'types': TYPES, 'eo': eo_ranges, 'agencies': agencies,
        'cfr': sorted(by_cfr, key=int)})
    return files


def write(files, out=OUT):
    for rel, (var, key, obj) in files.items():
        path = os.path.join(out, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            if key is None:
                f.write(f'window.{var} = {body};\n')
            else:
                f.write(f'window.{var} = window.{var} || {{}}; window.{var}[{json.dumps(key)}] = {body};\n')


def upload(out=OUT, stage=STAGE, remote='r2:statutes/fedreg/'):
    n = 0
    for d, _, names in os.walk(out):
        for fn in names:
            a = os.path.join(d, fn)
            b = os.path.join(stage, os.path.relpath(a, out))
            with open(a, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            if os.path.exists(b):
                with open(b, 'rb') as f:
                    if f.read() == data:
                        continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(b, 'wb') as f:
                f.write(data)
            n += 1
    print(f'{n} files changed', flush=True)
    subprocess.run([RCLONE, 'copy', stage, remote, '--include', '*.js', '--checksum', '--s3-no-check-bucket',
                    '--transfers', '16', '--checkers', '16',
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--no-upload', action='store_true')
    ap.add_argument('--offline', action='store_true', help='build from the cached API pages only')
    ap.add_argument('--since', type=int, default=FIRST_YEAR, help=f'first year (default {FIRST_YEAR})')
    ap.add_argument('--refresh-all', action='store_true', help='fetch every year again, not only the last two')
    args = ap.parse_args()
    today = dt.date.today()
    pres, rules = {}, {}
    for y in range(args.since, today.year + 1):
        refresh = not args.offline and (args.refresh_all or y >= today.year - 1)
        for kind, store in (('pres', pres), ('rules', rules)):
            path = os.path.join(CACHE, kind, f'{y}.json')
            if args.offline and not os.path.exists(path):
                continue
            store[y] = year_rows(kind, y, refresh)
        print(f'{y}: {len(pres.get(y, []))} presidential documents, {len(rules.get(y, []))} significant rules', flush=True)
    files = build(pres, rules, today.isoformat())
    write(files)
    idx = files['index.js'][2]
    print(f"{sum(idx['pres'].values())} presidential documents ({sum(b - a + 1 for _, a, b in idx['eo'])} executive orders), "
          f"{sum(a for a, _ in idx['rules'].values())} significant final rules, {sum(b for _, b in idx['rules'].values())} proposed; "
          f"{len(idx['cfr'])} CFR titles named; {len(files)} files in {OUT}")
    if not args.no_upload:
        upload()


if __name__ == '__main__':
    main()
