"""The Law Revision Counsel's own tables for acts of Congress (uscode.house.gov), read by scripts/build_acts.py:

  the Popular Name Tool   every name an act goes by -> data/acts/popular-names.json, committed:
                          {release, rows: [[name, law id, part slug, act section, date, Stat. cite, Code section]]}
  Table III               every section of every law since 1789 -> where it went in the Code, with its status; one page a law
                          (23,000), cached in data/raw/uscode/table3.jsonl, one JSON line a law, so a run picks up where the last
                          one stopped
  the classification tables   the same for the laws newer than Table III, one page a session of Congress

    python scripts/usc_tables.py --names              the names (one request)
    python scripts/usc_tables.py --table3 [minutes]   Table III pages not yet in the cache, about three a second, then the
                                                      classification tables of the newest session
    python scripts/usc_tables.py --build              data/raw/uscode/acts-t3/<b>.js: window.USC_T3["<b>"] = {law id: {l, d, s, r}}, 256
                                                      files, b = fnv1a(law id) % 256 as in build_acts.py; r = [[act section, Stat.
                                                      page, Code title, Code sections, status]]

robots.txt closes the site only to one named crawler. A 401, 403 or 429 stops the run. Tests: tests/test_usc_tables.py."""
from concurrent.futures import ThreadPoolExecutor
import collections, gzip, html, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import usc_credits as U

HOST = 'https://uscode.house.gov/'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build script)'}
NAMES = os.path.join(ROOT, 'data', 'acts', 'popular-names.json')
RAW = os.path.join(ROOT, 'data', 'raw', 'uscode')
CACHE = os.path.join(RAW, 'table3.jsonl')
OUT = os.path.join(RAW, 'acts-t3')
NB = 256
MONTHS = 'Jan. Feb. Mar. Apr. May June July Aug. Sept. Oct. Nov. Dec.'.split()


class Refused(Exception):
    pass


def get(path):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(HOST + path, headers=UA), timeout=90) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                raise Refused(f'{e.code} at {path}')
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(5 * (n + 1))
    raise OSError(f'no answer for {path}')


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).replace('\u2013', '-').strip()


def law_id(cite, date):
    """'92-318' -> pl-92-318; '1946:324' with its date -> 1946-06-11-ch324; '1871:Pub. R. 3' -> res-1871-02-21-3."""
    m = re.fullmatch(r'(\d+)-(\d+)', cite)
    if m and int(m.group(1)) < 1000:
        return f'pl-{m.group(1)}-{m.group(2)}'
    m = re.fullmatch(r'(\d{4}):(\d+[A-Za-z]?)', cite)
    if m and date:
        return f'{date}-ch{m.group(2).lower()}'
    m = re.fullmatch(r'(\d{4}):(?:Pub\. R\.|J\. Res\. No\.) (\d+)', cite)
    if m and date:
        return f'res-{date}-{m.group(2)}'
    return None


def label(law):
    m = re.match(r'pl-(\d+)-(\d+)$', law)
    if m:
        return f'Pub. L. {m.group(1)}\u2013{m.group(2)}'
    m = re.match(r'(?:res-)?(\d{4})-(\d\d)-(\d\d)-(?:ch)?(\w+)$', law)
    d = f'{MONTHS[int(m.group(2)) - 1]} {int(m.group(3))}, {m.group(1)}'
    return f'Joint Res. of {d}, No. {m.group(4)}' if law.startswith('res-') else f'Act of {d}, ch. {m.group(4)}'


# ------------------------------------------------------------------------------------------------ popular names
def read_names(page):
    """The Popular Name Tool page -> rows. "See X" and "Renamed X" entries take X's law; a name for a Code section that was
    never an act of its own ("Privacy Act": Title 5, section 552a) has the law 'code:5/552a'."""
    rows, point, by, later = [], '', collections.defaultdict(list), []
    for m in re.finditer(r"<div id='[^']*' class='popular-name-table-entry' release-point='([^']*)'.*?</div>", page, re.S):
        point = m.group(1)
        ps = re.findall(r"<p class='([\w-]+)'([^>]*)>(.*?)</p>", m.group(0), re.S)
        name = next((text(b) for c, _, b in ps if c == 'popular-name'), '')
        if not name or not re.search(r'[A-Za-z]{2}', name) or '___' in name:
            continue
        mine = []
        for c, attrs, body in ps:
            a = dict(re.findall(r"([\w-]+)='([^']*)'", attrs))
            t = text(body)
            if a.get('content-type') == 'cite':
                law = law_id(a.get('t3searchkey', ''), a.get('datekey', ''))
                code = re.search(r'\((\d+[A-Z]?) U\.S\.C\. ([\w\-]+)', t)
                if not law:
                    k = re.match(r'Title (\d+), section (\w[\w-]*)', t)
                    if k:
                        mine.append([name, f'code:{k.group(1)}/{k.group(2)}', '', '', '', '', f'{k.group(1)}/{k.group(2)}'])
                    continue
                # "as added Pub. L. ..." names the law that put the words there; the first cite is the act itself
                own = re.split(r', as (?:added|amended)\b', t)[0].replace('Sec. ', '\u00a7 ')
                parts, sec = U.parts_of(re.sub(r'\(\d+[A-Z]? U\.S\.C\..*', '', own))
                parts = [p for p in parts if not (p.startswith('ch. ') and law.endswith('-ch' + p[4:].lower()))]   # "ch. 540" is the law itself
                stat = re.search(r'(\d+[A-Z]? Stat\. \d+)', t)
                mine.append([name, law, U.part_slug(parts), sec, a.get('datekey', ''), stat.group(1) if stat else '', f'{code.group(1).lower()}/{code.group(2)}' if code else ''])
            elif a.get('content-type') in ('see', 'renamed'):
                later.append((name, re.sub(r'^(?:See|Renamed)\s+', '', t)))
        by[name.lower()] += mine
        rows += mine
    for name, other in later:
        hit = by.get(other.lower()) or []
        if len(hit) == 1 and not by.get(name.lower()):   # one act and no other: anything else is left out
            rows.append([name] + hit[0][1:])
    out, seen = [], set()
    for r in rows:
        if (r[0].lower(), r[1], r[2]) not in seen:
            seen.add((r[0].lower(), r[1], r[2]))
            out.append(r)
    return {'release': point, 'rows': out}


def names():
    d = read_names(get('popularnames/popularnames.html').decode('utf-8'))
    if len(d['rows']) < 12000:
        sys.exit(f'only {len(d["rows"])} names read: the page has changed; nothing written')
    with open(NAMES, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{"release":' + json.dumps(d['release']) + ',"rows":[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in d['rows']) + '\n]}\n')
    print(f'{len(d["rows"])} names of {len({r[1] for r in d["rows"]})} laws, release {d["release"]}')


# ------------------------------------------------------------------------------------------------ Table III
def read_law(cite, page):
    """One law's Table III page -> {c, d, v, r} or None when the page has no table."""
    i = page.find('<table class="table3act"')
    if i < 0:
        return None
    t = page[i:page.index('</table>', i)]
    cap = t[:t.index('</caption>')]
    m = re.search(r'class="textdate">(.*?)<a class="t3top', cap, re.S)
    dm = re.match(r'([A-Z][a-z]+)\.? (\d+), (\d{4})', text(m.group(1)) if m else '')
    date = U.iso(dm.group(1), dm.group(2), dm.group(3)) if dm else ''
    v = re.search(r'(\d+[A-Z]?) Stat\.', text(cap))
    rows = []
    for tr in re.findall(r'<tr class="table3row.*?</tr>', t, re.S):
        c = {k: text(b) for k, b in re.findall(r'<td class="(\w+)"[^>]*>(.*?)</td>', tr, re.S)}
        rows.append([c.get('actsection', ''), c.get('statutesatlargepage', ''), c.get('unitedstatescodetitle', ''), c.get('unitedstatescodesection', ''), c.get('unitedstatescodestatus', '')])
    return {'c': cite, 'd': date, 'v': v.group(1) if v else '', 'r': rows}


def cached():
    out = {}
    if os.path.exists(CACHE):
        for line in open(CACHE, encoding='utf-8'):
            if line.endswith('\n'):
                x = json.loads(line)
                out[x['c']] = x
    return out


def table3(minutes):
    stop, have = time.time() + 60 * minutes, cached()
    todo = [x for x in json.loads(get('table3/table3_lookup.json.gz')) if x['citation'] not in have]
    todo.sort(key=lambda x: (':' in x['citation'], x['citation']))   # public laws first
    print(f'{len(have)} laws in the cache, {len(todo)} to fetch', flush=True)
    os.makedirs(RAW, exist_ok=True)

    def one(x):
        if time.time() > stop:
            return None
        p = get('table3/' + x['filename'])
        time.sleep(0.4)
        return read_law(x['citation'], p.decode('utf-8')) if p else None
    n = 0
    with open(CACHE, 'a', encoding='utf-8', newline='\n') as f, ThreadPoolExecutor(2) as ex:
        for i in range(0, len(todo), 200):
            for r in ex.map(one, todo[i:i + 200]):
                if r:
                    f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
                    n += 1
            f.flush()
            if time.time() > stop:
                break
            if i % 2000 == 0:
                print(f'  {n} fetched', flush=True)
    print(f'{n} laws fetched, {len(todo) - n} left', flush=True)


def read_classified(page):
    """A session's classification table in public law order -> {'119-100': [[act section, Stat. page, title, section, status]]}."""
    out = collections.defaultdict(list)
    for line in page.splitlines():
        t = html.unescape(re.sub(r'<[^>]+>', '', line)).rstrip()
        m = re.match(r'(\d+[A-Z]?)\s+(\S+(?: prec)?)\s+(.*?)\s*\b(\d+-\d+)\s+(.*?)\s{2,}(\d+(?:[-,]\s?\d+)*)$', t)
        if not m:
            continue
        what = m.group(3).split()
        note = ' nt' if 'nt' in what else ''
        out[m.group(4)].append([m.group(5).strip(), m.group(6), m.group(1), m.group(2) + note, ' '.join(w for w in what if w != 'nt')])
    return dict(out)


def newest():
    """The newest session's laws, for those Table III doesn't have yet."""
    idx = get('classification/tables.html').decode('utf-8')
    pages = re.findall(r'href="(tbl(\d+)pl_\w+\.html)"', idx)
    out = {}
    for p, congress in pages:
        page = get('classification/' + p).decode('utf-8')
        for cite, rows in read_classified(page).items():
            out.setdefault(cite, []).extend(rows)
        time.sleep(1)
    return out


# ------------------------------------------------------------------------------------------------ build
def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h = ((h ^ b) * 0x01000193) & 0xffffffff
    return h


def laws():
    """{law id: {l, d, s, r}} of every law in the cache, and the newest ones from the classification tables."""
    dates, begins = {}, {}
    if os.path.exists(NAMES):
        for r in json.load(open(NAMES, encoding='utf-8'))['rows']:
            if r[4]:
                dates.setdefault(r[1], (r[4], r[5]))
            if r[5] and not r[2] and not r[3]:      # a name of the whole law: where the law begins
                begins.setdefault(r[1], r[5])
    out = {}
    for x in cached().values():
        law = law_id(x['c'], x['d'])
        if not law or not x['r']:
            continue
        pg = re.match(r'\d+[A-Z]?', x['r'][0][1])
        out[law] = {'l': label(law), 'd': x['d'], 's': begins.get(law) or (f'{x["v"]} Stat. {pg.group(0)}' if x['v'] and pg else ''), 'r': x['r']}
    p = os.path.join(RAW, 'table3-new.json')
    if os.path.exists(p):
        for cite, rows in json.load(open(p, encoding='utf-8')).items():
            law = f'pl-{cite}'
            if law not in out:
                d, s = dates.get(law, ('', ''))
                out[law] = {'l': label(law), 'd': d, 's': s, 'r': rows}
    return out


def major_laws():
    """{Major statutes page id: law id} (docs/data/statutes.js): by public law number, or for an older act by its place in
    the Statutes at Large, when the Popular Name Tool has one law that begins there. Names alone mislead: its "Hatch Act"
    is the farm law of 1887, not the one of 1939."""
    s = open(os.path.join(ROOT, 'docs', 'data', 'statutes.js'), encoding='utf-8').read()
    by = collections.defaultdict(set)
    if os.path.exists(NAMES):
        for r in json.load(open(NAMES, encoding='utf-8'))['rows']:
            if r[5] and not r[2] and not r[3]:
                by[r[5]].add(r[1])
    out = {}
    for x in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['statutes']:
        m = re.fullmatch(r'(?:Pub\. L\. )?(\d+)\s*[-\u2013\u2212]\s*(\d+)', (x.get('publaw') or '').strip())
        st = re.search(r'\b\d+ Stat\. \d+', x.get('stat') or '')
        if m and int(m.group(1)) >= 85:
            out[x['id']] = f'pl-{m.group(1)}-{m.group(2)}'
        elif st and len(by[st.group(0)]) == 1:
            out[x['id']] = next(iter(by[st.group(0)]))
    return out


def build():
    L, B = laws(), collections.defaultdict(dict)
    for sid, law in major_laws().items():
        if law in L:
            L[law].setdefault('mj', sid)
    for law, x in sorted(L.items()):
        B[fnv(law) % NB][law] = x
    os.makedirs(OUT, exist_ok=True)
    for b in range(NB):
        with open(os.path.join(OUT, f'{b}.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'window.USC_T3=window.USC_T3||{{}};window.USC_T3["{b}"]={json.dumps(B[b], ensure_ascii=False, separators=(",", ":"))};')
    print(f'{len(L)} laws, {sum(len(x["r"]) for x in L.values())} rows in {NB} files')


def main():
    a = sys.argv[1:]
    try:
        if '--names' in a:
            names()
        if '--table3' in a:
            i = a.index('--table3') + 1
            table3(float(a[i]) if i < len(a) and a[i].replace('.', '').isdigit() else 60)
            with open(os.path.join(RAW, 'table3-new.json'), 'w', encoding='utf-8') as f:
                json.dump(newest(), f, ensure_ascii=False)
    except Refused as e:
        sys.exit(f'refused: {e}. Stopped; what was fetched is kept.')
    if '--build' in a:
        build()


if __name__ == '__main__':
    main()
