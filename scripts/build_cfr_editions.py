"""Annual editions of the Code of Federal Regulations, 1996 to today (storyboard: administrative law, item 2).

Source: GovInfo's CFR bulk data (www.govinfo.gov/bulkdata/CFR, Office of the Federal Register and GPO; public domain,
no key). Each year has one folder per title and one XML file per printed volume. This script reads only the first few
kilobytes of each volume (an HTTP range request): the title page names the parts the volume holds ("Parts 50 to 51")
and the date it is "revised as of". Nothing else is downloaded; the reader links each part to GovInfo's own PDF, XML
and details pages for that year.

Staggered revision dates: titles 1-16 are revised as of January 1, 17-27 as of April 1, 28-41 as of July 1 and 42-50
as of October 1. A volume nobody amended in a year is reissued with its old date ("As of July 1, 2019" in the 2020
edition); the reader calls that a reprint of the earlier text. GovInfo's 1996 edition covers only some titles.

Output (small, committed): docs/data/cfr/editions/<title>.json
    {"t": "40", "built": "2026-12-19", "y": {"2020": [[vol, "Parts 50 to 51", [[50, 51]], "2019-07-01"], ...]}}
  ranges: [[first part, last part]] as numbers (99999 = "to End"); empty when the title page names no part numbers
  (the reader then lists the volume under the title). docs/data/cfr/editions/index.json lists the years per title.

    python scripts/build_cfr_editions.py              # all years and titles (about 7,500 small requests, cached)
    python scripts/build_cfr_editions.py --years 2024 2025 --titles 40
    python scripts/build_cfr_editions.py --offline    # rebuild from the cache (data/raw/cfr_editions/)
"""
import argparse, concurrent.futures as cf, datetime as dt, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'cfr_editions')
OUT = os.path.join(ROOT, 'docs', 'data', 'cfr', 'editions')
BULK = 'https://www.govinfo.gov/bulkdata'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
FIRST_YEAR = 1996
END = 99999
MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


def get(url, rng=None, tries=4):
    h = dict(UA)
    if rng:
        h['Range'] = f'bytes=0-{rng - 1}'
    if 'json' in url:
        h['Accept'] = 'application/json'
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                return r.read(rng) if rng else r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(3 * (i + 1))


def cached(path, fetch):
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return f.read()
    data = fetch()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(path + '.tmp', path)
    return data


def listing(*parts):
    """GovInfo's bulk-data folder listing as [(name, link)]."""
    rel = '/'.join(parts)
    raw = cached(os.path.join(RAW, 'list', rel.replace('/', '_') + '.json'), lambda: get(f'{BULK}/json/CFR/{rel}'))
    return [(f['name'], f.get('link', '')) for f in json.loads(raw).get('files', [])]


def tag(xml, name):
    m = re.search(rf'<{name}>(.*?)</{name}>', xml, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def iso(text):
    """'As of July 1, 2019' / 'Revised as of January 1, 2004' -> '2019-07-01' ('' if none)."""
    m = re.search(r'([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2}),\s*(\d{4})', text or '')
    if not m or m.group(1).lower() not in MONTHS:
        return ''
    return f'{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'


def num(s):
    m = re.match(r'\d+', s)
    return int(m.group()) if m else None


def ranges(label, title=''):
    """'Parts 50 to 51' -> [[50, 51]]; 'Parts 1200 to End' -> [[1200, 99999]]; 'Part 52 (§§ 52.01 to 52.1018)' -> [[52, 52]];
    '§§ 1.0-1 to 1.60' (title 26) -> [[1, 1]]; 'Chapter 1 (Parts 1 to 51)' -> [[1, 51]]. Chapters without part numbers:
    title 41 numbers its parts by chapter ("102-118" is in chapter 102), title 48 gives chapter N parts N00 to N99.
    Anything else ('Chapter I', no label) -> [] (a one-volume title is handled by the caller)."""
    s = (label or '').replace('\u2013', '-').replace('\u2014', '-').replace('\u2009', ' ')
    s = re.sub(r'\s+', ' ', s)
    out = []

    def spans(text):
        for a, b in re.findall(r'(\d+[A-Za-z]?)(?:\s*(?:to|-|through)\s*(\d+[A-Za-z]?|end))?', text, re.I):
            lo = num(a)
            hi = END if b.lower() == 'end' else num(b) if b else lo
            if lo is not None and hi is not None and hi >= lo:
                yield [lo, hi]
    m = re.search(r'\bParts?\b(.*)', s, re.I)
    if m:
        body = m.group(1) if re.match(r'\s*Parts?\b', s, re.I) is None else re.sub(r'\([^)]*\)', ' ', m.group(1))
        out = list(spans(body.split(')')[0]))
    elif re.match(r'\s*Chapters?\b', s, re.I) and title in ('41', '48'):
        for lo, hi in spans(re.sub(r'^\s*Chapters?', '', s, flags=re.I)):
            if title == '48':
                lo, hi = (1 if lo == 1 else lo * 100), (END if hi == END else hi * 100 + 99)
            out.append([lo, hi])
    else:
        secs = re.findall(r'(\d+)\.\d', s)
        if secs:
            ps = sorted({int(x) for x in secs})
            out.append([ps[0], ps[-1]])
    return out


def volume(year, title, name, link):
    """Read one volume's title page -> [vol, parts label, ranges, revised as of ISO] or None."""
    vol = int(re.search(r'vol(\d+)', name).group(1))
    base = os.path.join(RAW, 'heads', str(year), name.replace('.xml', ''))
    url = link or f'{BULK}/CFR/{year}/title-{title}/{name}'
    head = ''
    for size in (4000, 24000):
        try:
            path = base + ('.txt' if size == 4000 else f'.{size}.txt')
            head = cached(path, lambda: get(url, rng=size)).decode('utf-8', 'replace')
        except urllib.error.HTTPError:
            return None
        if '</TITLEPG>' in head or '<PARTS>' in head:
            break
    label = tag(head, 'PARTS')
    rev = iso(tag(head, 'DATE')) or iso(tag(head, 'REVISED'))
    return [vol, label, ranges(label, title), rev]


def build(years, titles, offline=False, workers=8):
    global get
    if offline:
        def get(*a, **k):
            raise urllib.error.HTTPError(a[0], 404, 'offline', None, None)
    by_title = {}
    jobs = []
    for y in years:
        try:
            tl = listing(str(y))
        except urllib.error.HTTPError:
            continue
        for name, _ in tl:
            m = re.fullmatch(r'title-(\d+)', name)
            if not m or (titles and m.group(1) not in titles):
                continue
            t = m.group(1)
            try:
                files = listing(str(y), name)
            except urllib.error.HTTPError:
                continue
            for fn, link in files:
                if re.fullmatch(rf'CFR-{y}-title{t}-vol\d+\.xml', fn):
                    jobs.append((y, t, fn, link))
    print(f'{len(jobs)} volumes in {len(years)} years', flush=True)
    done = 0
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(volume, *j): j for j in jobs}
        for f in cf.as_completed(futs):
            y, t, fn, _ = futs[f]
            done += 1
            try:
                row = f.result()
            except Exception as e:  # noqa: BLE001 - report and keep going; the volume stays out
                print('  failed', fn, e, flush=True)
                continue
            if row:
                by_title.setdefault(t, {}).setdefault(str(y), []).append(row)
            if done % 500 == 0:
                print(f'  {done}/{len(jobs)}', flush=True)
    for t, ys in by_title.items():
        for y, vs in ys.items():
            if len(vs) == 1 and not vs[0][2]:
                vs[0][2] = [[0, END]]      # the whole title in one volume
    return by_title


def write(by_title):
    os.makedirs(OUT, exist_ok=True)
    today = dt.date.today().isoformat()
    index = {'built': today, 'source': 'https://www.govinfo.gov/bulkdata/CFR', 't': {}}
    for t, ys in sorted(by_title.items(), key=lambda x: int(x[0])):
        old = {}
        p = os.path.join(OUT, f'{t}.json')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                old = json.load(f).get('y', {})
        old.update({y: sorted(v) for y, v in ys.items()})
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'t': t, 'built': today, 'y': dict(sorted(old.items()))}, f, ensure_ascii=False, separators=(',', ':'))
        index['t'][t] = sorted(old)
    ip = os.path.join(OUT, 'index.json')
    if os.path.exists(ip):
        with open(ip, encoding='utf-8') as f:
            prev = json.load(f).get('t', {})
        for t, ys in prev.items():
            if t not in index['t']:
                index['t'][t] = ys
    index['t'] = dict(sorted(index['t'].items(), key=lambda x: int(x[0])))
    with open(ip, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--years', nargs='*', type=int)
    ap.add_argument('--titles', nargs='*')
    ap.add_argument('--offline', action='store_true')
    a = ap.parse_args()
    years = a.years or list(range(FIRST_YEAR, dt.date.today().year + 1))
    res = build(years, set(a.titles or []), a.offline)
    write(res)
    n = sum(len(v) for ys in res.values() for v in ys.values())
    print(f'{n} volumes in {len(res)} titles -> {os.path.relpath(OUT, ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
