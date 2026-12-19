"""Statute history: every annual edition of the U.S. Code on GovInfo (1994 edition onward), one version per change.

GovInfo publishes each annual edition of the Code (prepared by the Office of the Law Revision Counsel) as HTML, one file
per title, with comment markers around every section (documentid, currentthrough) and every field (head, statute,
sourcecredit, notes). This script keeps the text of each section in every edition, folds identical editions together,
and writes one file per section with its distinct versions, the date range each one covers and the public laws that
enacted or amended it. It also writes the public-law-to-section map that scripts/build_leg_history.py starts from.

    python scripts/build_usc_history.py --download [--titles 2,3] [--sections 42:1983,18:242] [--years 1994-2025]
    python scripts/build_usc_history.py --build      # parse what was downloaded -> section files + pl-map.json
    python scripts/build_usc_history.py --upload     # gzip and copy data/raw/uscode/hist to r2:statutes/usc/hist/
    python scripts/build_usc_history.py --pilot      # the cloud pilot: titles 2 and 3 plus PILOT_SECTIONS

Downloads (public-domain government works; robots.txt allows /content and /link):
  whole titles    https://www.govinfo.gov/content/pkg/USCODE-<year>-title<t>/html/USCODE-<year>-title<t>.htm
  single sections https://www.govinfo.gov/link/uscode/<t>/<section>?year=<year>&link-type=html (a 400 means the section
                  is not in that edition)
  saved to data/raw/usc-history/html/<year>/t<t>.htm and .../<year>/s<t>-<section>.htm; data/raw/usc-history/absent.json
  remembers sections an edition lacks, so a rerun does not ask again (except for the two newest editions, which GovInfo
  fills in title by title). One request at a time with a pause between them;
  any 403 or 429 stops the run (report it, do not retry around it).

Outputs
  data/raw/uscode/hist/<t>/<section>.js   window.USC_HIST["42/1983"] = {
      t, k, ed: [[year, currentthrough], ...]  editions that print the section (with the date each is current through),
      v: [{y: [first year, last year], ct: [first currentthrough, last currentthrough], h: heading, p: [[style, text]],
           src: source credit, st: "" or "repealed"/"omitted"/"transferred", k: section number if printed under another}],
      laws: [[pl, date, stat, provision]] every public law (or older chapter) its source credits name, oldest first,
      am: {"104-186": ["1996—Subsec. (b). Pub. L. 104–186 struck out ..."]} what each law did, from the Amendments notes,
      from: "42/1973" when the section was renumbered from another (its older editions are folded in)}
  docs/data/usc/hist-index.js             window.USC_HIST_INDEX = {eds: [[year, currentthrough]], t: {"42": ["1983", ...]}}
  data/raw/usc-history/pl-map.json        {"laws": {"104-186": {"date", "stat": [...], "secs": ["2/2a", ...]}},
                                           "secs": {"2/2a": ["104-186", ...]}}  (older chapter laws keyed "1929-06-18 ch. 28")
"""
import gzip, html, json, os, re, subprocess, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'usc-history')
HTMLDIR = os.path.join(RAW, 'html')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'hist')
INDEX = os.path.join(ROOT, 'docs', 'data', 'usc', 'hist-index.js')
UA = 'Mozilla/5.0 (compatible; LexConstitutio statute history builder)'
FIRST_YEAR = 1994
PAUSE = 0.4

# sections the cloud pilot fetches one by one (titles 2 and 3 come whole): constitutional litigation and civil rights,
# federal jurisdiction and habeas, speech online, records, criminal civil-rights law, the Voting Rights Act (renumbered
# from Title 42 to Title 52 in 2014, which the build follows through the Codification note)
PILOT_TITLES = ['2', '3']
PILOT_SECTIONS = ('42:1971 42:1973 42:1973c 52:10101 52:10301 52:10304 42:1981 42:1982 42:1983 42:1985 42:1986 42:1988 '
                  '42:1997e 42:2000a 42:2000bb 42:2000bb-1 42:2000cc 42:2000d 42:2000e-2 18:241 18:242 18:922 18:924 '
                  '18:1001 18:2383 18:2385 28:1254 28:1257 28:1291 28:1331 28:1343 28:1346 28:1361 28:2201 28:2241 28:2244 '
                  '28:2254 28:2255 28:2283 5:552 5:553 5:702 5:706 47:230 8:1182 8:1252 50:1541').split()


# ------------------------------------------------------------------ download
def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def stop_if_blocked(code, url):
    if code in (403, 429):
        sys.exit(f'Stopped: GovInfo answered {code} for {url}. Do not retry around a block; report it.')


def years_arg():
    a = next((x.split('=', 1)[1] for x in sys.argv if x.startswith('--years=')), None)
    if a is None and '--years' in sys.argv:
        a = sys.argv[sys.argv.index('--years') + 1]
    if not a:
        return list(range(FIRST_YEAR, time.gmtime().tm_year))
    lo, _, hi = a.partition('-')
    return list(range(int(lo), int(hi or lo) + 1))


def list_arg(name):
    for i, x in enumerate(sys.argv):
        if x.startswith(name + '='):
            return [y for y in x.split('=', 1)[1].split(',') if y]
        if x == name and i + 1 < len(sys.argv):
            return [y for y in sys.argv[i + 1].split(',') if y]
    return []


def download(titles, sections, years):
    absent_path = os.path.join(RAW, 'absent.json')
    absent = {}
    if os.path.exists(absent_path):
        with open(absent_path) as f:
            absent = json.load(f)
    n = 0
    for y in years:
        d = os.path.join(HTMLDIR, str(y))
        os.makedirs(d, exist_ok=True)
        jobs = [(f'title {t}', os.path.join(d, f't{t}.htm'),
                 f'https://www.govinfo.gov/content/pkg/USCODE-{y}-title{t}/html/USCODE-{y}-title{t}.htm') for t in titles]
        jobs += [(f'{s}', os.path.join(d, 's' + s.replace(':', '-') + '.htm'),
                  'https://www.govinfo.gov/link/uscode/{}/{}?year={}&link-type=html'.format(*s.split(':'), y)) for s in sections]
        for label, path, url in jobs:
            key = f'{y} {label}'
            # GovInfo publishes a new edition title by title over a year or more, so a missing recent edition is asked again
            if os.path.exists(path) or (key in absent and y < time.gmtime().tm_year - 1):
                continue
            code, body = fetch(url)
            n += 1
            stop_if_blocked(code, url)
            if code == 200 and b'documentid:' in body:
                with open(path, 'wb') as f:
                    f.write(body)
            elif code in (400, 404) or (code == 200 and b'Link Service Error' in body):
                absent[key] = code
                with open(absent_path, 'w') as f:
                    json.dump(absent, f, indent=0, sort_keys=True)
            else:
                print(f'  {key}: HTTP {code}, skipped for now')
            time.sleep(PAUSE)
        print(f'{y}: done ({n} requests so far)', flush=True)


# ------------------------------------------------------------------ parse
DOC = re.compile(r'<!-- documentid:(\S+)\s[^>]*?currentthrough:(\d{8})[^>]*-->')
FIELD = re.compile(r'<!-- field-start:([a-z-]+) -->(.*?)<!-- field-end:\1 -->', re.S)
PARA = re.compile(r'<(p|h[3-6])\b(?:[^>]*?\bclass="([^"]*)")?[^>]*>(.*?)</\1>', re.S)
TAG = re.compile(r'<[^>]+>')


def clean(s):
    s = TAG.sub('', s.replace('<br />', ' ').replace('<br/>', ' '))
    s = html.unescape(s).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def norm(s):
    """Comparison key: editions differ in quote marks, dashes and spacing that are not changes in the law, and from the
    2013 edition the Law Revision Counsel stopped printing "of this section" after a subsection reference (editorial)."""
    s = re.sub(r' of this (?:section|subsection|paragraph)\b', '', s)
    s = s.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'").replace('—', '-').replace('–', '-')
    return re.sub(r'\s+', ' ', re.sub(r'\s*([,;:.)])', r'\1', s)).strip().lower()


def style(cls, tag):
    if tag != 'p':
        return 'h'
    m = re.search(r'statutory-body-(\d)em', cls or '')
    if m:
        return m.group(1)
    if 'head' in (cls or ''):
        return 'h'
    return '0'


def keys_of(docid, t):
    """'2_2a' -> ['2a']; '2_3,_4' -> ['3', '4']; '2_44_to_46' -> ['44 to 46', '44', '46']; structural '2_-ch1' -> []."""
    k = docid.split('_', 1)[1] if '_' in docid else ''
    if not k or k.startswith('-'):
        return []
    ok = lambda x: re.match(r'^\d[0-9A-Za-z.\-]*$', x)       # GovInfo sometimes marks a stray heading ('2_&nbsp;')
    if '_to_' in k:
        a, b = k.split('_to_', 1)
        return [f'{a} to {b}', a, b] if ok(a) and ok(b) else []
    return [x for x in (y.strip('_') for y in k.split(',_')) if ok(x)]


def parse_file(path, t):
    with open(path, encoding='utf-8', errors='replace') as f:
        s = f.read()
    marks = list(DOC.finditer(s))
    out = []
    for i, m in enumerate(marks):
        body = s[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(s)]
        keys = keys_of(m.group(1), t)
        if not keys:
            continue
        f = {}
        for fm in FIELD.finditer(body):
            f.setdefault(fm.group(1), fm.group(2))
        head = f.get('head') or f.get('repealedhead') or f.get('omittedhead') or ''
        h = clean(head)
        h = re.sub(r'^§§?\s*[\w.,\- ]+?\.\s+', '', h)
        paras = []
        for pm in PARA.finditer(f.get('statute', '')):
            txt = clean(pm.group(3))
            if txt:
                paras.append([style(pm.group(2), pm.group(1)), txt])
        st = ''
        if 'repealedhead' in f:
            st = 'repealed'
        elif 'omittedhead' in f:
            st = 'omitted'
        if not paras and 'repealsummary' in f:
            paras = [['0', clean(f['repealsummary'])]]
        if re.match(r'(?i)transferred\b', h):
            st = 'transferred'
        notes = f.get('notes', '')
        am = []
        for nm in re.finditer(r'<!-- field-start:amendment-note -->(.*?)<!-- field-end:amendment-note -->', notes, re.S):
            am += [clean(p.group(3)) for p in PARA.finditer(nm.group(1)) if 'note-body' in (p.group(2) or '')]
        cod = ' '.join(clean(nm.group(1)) for nm in re.finditer(r'<!-- field-start:codification-note -->(.*?)<!-- field-end:codification-note -->', notes, re.S))
        rec = {'ct': m.group(2), 'h': h, 'p': paras, 'src': clean(f.get('sourcecredit', '')), 'st': st, 'am': am, 'cod': cod}
        for k in keys:
            out.append((k, rec))
    return out


# ------------------------------------------------------------------ source credits -> laws
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May June July Aug Sept Oct Nov Dec'.split())}
MON.update({'Sep': 9, 'June': 6, 'July': 7})
DATE = r'(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept?|Oct|Nov|Dec)\.? (\d{1,2}), (\d{4})'
PL = re.compile(r'Pub\. L\. (\d{2,3})[–-](\d{1,4})')


def iso(mon, d, y):
    return f'{int(y):04d}-{MON[mon.rstrip(".")]:02d}-{int(d):02d}'


def laws_from_credit(src):
    """'(June 18, 1929, ch. 28, §22, 46 Stat. 26; Pub. L. 104–186, title II, §201, Aug. 20, 1996, 110 Stat. 1724.)'
    -> [['1929-06-18 ch. 28', '1929-06-18', '46 Stat. 26', '§22'], ['104-186', '1996-08-20', '110 Stat. 1724', 'title II, §201']]"""
    out = []
    for part in re.split(r';\s*', src.strip('() .')):
        dm = re.search(DATE, part)
        date = iso(*dm.groups()) if dm else ''
        stat = re.search(r'(\d+) Stat\. ([\d\w-]+)', part)
        stat = f'{stat.group(1)} Stat. {stat.group(2)}' if stat else ''
        pms = list(PL.finditer(part))
        if pms:
            # each law's own date is the first date after it ("..., as added Pub. L. 104–104, title V, §509, Feb. 8, 1996"),
            # else the latest date before it ("as added Feb. 8, 1996, Pub. L. 104–104, ...")
            for n, pm in enumerate(pms):
                end = pms[n + 1].start() if n + 1 < len(pms) else len(part)
                after = re.compile(DATE).search(part, pm.end(), end)
                before = [d for d in re.finditer(DATE, part[:pm.start()])]
                dm = after or (max(before, key=lambda d: iso(*d.groups())) if before else None)
                st = re.compile(r'(\d+) Stat\. ([\d\w-]+)').search(part, pm.end(), end) or (re.search(r'(\d+) Stat\. ([\d\w-]+)', part) if len(pms) == 1 else None)
                prov = re.sub(r',?\s*\d+ Stat\. [\w-]+', '', part[pm.end(): after.start() if after else end])
                prov = re.sub(r'^,\s*|,\s*$', '', prov.strip()).strip()
                out.append([f'{pm.group(1)}-{pm.group(2)}', iso(*dm.groups()) if dm else '', f'{st.group(1)} Stat. {st.group(2)}' if st else '', prov])
            continue
        cm = re.search(r'ch\. (\d+[A-Z]?)', part)
        if dm and cm:
            prov = re.sub(r'^,\s*|,\s*$', '', part[cm.end(): stat and part.find(stat.split()[0] + ' Stat') or len(part)]).strip(' ,')
            out.append([f'{date} ch. {cm.group(1)}', date, stat, prov])
        elif part.startswith('R.S.'):
            out.append([part.split(',')[0], '1874-06-22', '', ''])   # Revised Statutes, enacted June 22, 1874
    return out


def am_by_law(notes):
    """Amendments notes -> {pl: [note, ...]}: each note names the laws it describes."""
    d = {}
    for n in notes:
        for pm in PL.finditer(n):
            lst = d.setdefault(f'{pm.group(1)}-{pm.group(2)}', [])
            if n not in lst:
                lst.append(n)
    return d


# ------------------------------------------------------------------ build
def write_js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';')


def file_key(k):
    # same encoding as build_usc_cites.cite_path: keep the logical key in the payload, make the file name portable
    return k.replace('~', '~~').replace(':', '~3A').replace(' ', '_')


def collect():
    """{(t, k): {year: rec}} from every downloaded edition; whole titles win over single-section files."""
    data = {}
    eds = {}
    for y in sorted(os.listdir(HTMLDIR)) if os.path.isdir(HTMLDIR) else []:
        d = os.path.join(HTMLDIR, y)
        for fn in sorted(os.listdir(d), key=lambda x: (x[0] != 't', x)):
            m = re.match(r'(t|s)(\w+?)(?:-(.+))?\.htm$', fn)
            if not m:
                continue
            t = m.group(2)
            for k, rec in parse_file(os.path.join(d, fn), t):
                if m.group(1) == 's' and k != m.group(3):
                    continue
                data.setdefault((t, k), {}).setdefault(int(y), rec)
                eds.setdefault(int(y), set()).add(rec['ct'])
    return data, {y: max(v) for y, v in eds.items()}


def versions(by_year):
    vs = []
    for y in sorted(by_year):
        r = by_year[y]
        sig = norm(r['h']) + '|' + '|'.join(norm(p[1]) for p in r['p']) + '|' + r['st']
        if vs and vs[-1]['_sig'] == sig:
            v = vs[-1]
            v['y'][1], v['ct'][1] = y, r['ct']
            v.update(h=r['h'], p=r['p'], src=r['src'])     # display the newest printing of an unchanged text
        else:
            vs.append({'_sig': sig, 'y': [y, y], 'ct': [r['ct'], r['ct']], 'h': r['h'], 'p': r['p'], 'src': r['src'], 'st': r['st']})
    return vs


FORMER = re.compile(r'(?:formerly classified to|was formerly classified to|transferred to this title from) section (\S+?) of (?:Title (\d+)|this title)', re.I)


def build():
    data, eds = collect()
    if not data:
        sys.exit('Nothing downloaded yet: run --download (or --pilot) first.')
    pl_laws, pl_secs = {}, {}
    index = {}
    written = 0
    for (t, k), by_year in sorted(data.items()):
        if ' to ' in k:
            continue
        frm = None
        newest = by_year[max(by_year)]
        for fm in FORMER.finditer(newest['cod']):
            ot, ok = fm.group(2) or t, fm.group(1).rstrip('.,')
            old = data.get((ot, ok))
            if old and (ot, ok) != (t, k):
                first = min(by_year)
                earlier = {y: dict(r, k=f'{ot} U.S.C. {ok}') for y, r in old.items() if y < first and not r['st']}
                if earlier:
                    by_year = {**earlier, **by_year}
                    frm = f'{ot}/{ok}'
                    break
        vs = versions(by_year)
        laws, seen = [], set()
        for y in sorted(by_year):
            r = by_year[y]
            found = laws_from_credit(r['src'])
            if r['st'] in ('repealed', 'transferred', 'omitted'):     # "Repealed. Pub. L. 104–186, ..., 110 Stat. 1724" in the heading
                found += [L[:3] + [(L[3] + ' ' if L[3] else '') + '(' + r['st'] + ')'] for L in laws_from_credit(r['h'].split('.', 1)[-1])]
            for L in found:
                if L[0] not in seen:
                    seen.add(L[0])
                    laws.append(L)
        laws.sort(key=lambda L: L[1] or '9999')
        am, seen_am = {}, set()
        for y in sorted(by_year, reverse=True):          # the newest wording of each note; older printings of it are skipped
            for pl, notes in am_by_law(by_year[y]['am']).items():
                for n in notes:
                    if (pl, norm(n)) not in seen_am:
                        seen_am.add((pl, norm(n)))
                        am.setdefault(pl, []).append(n)
        for v in vs:
            v.pop('_sig')
            if 'k' in by_year[v['y'][0]]:
                v['k'] = by_year[v['y'][0]]['k']
        sid = f'{t}/{k}'
        obj = {'t': t, 'k': k, 'ed': [[y, by_year[y]['ct']] for y in sorted(by_year)], 'v': vs, 'laws': laws, 'am': am}
        if frm:
            obj['from'] = frm
        write_js(os.path.join(OUT, t, file_key(k) + '.js'), 'USC_HIST', sid, obj)
        written += 1
        index.setdefault(t, []).append(k)
        for L in laws:
            e = pl_laws.setdefault(L[0], {'date': L[1], 'stat': [], 'secs': []})
            if L[2] and L[2] not in e['stat']:
                e['stat'].append(L[2])
            if sid not in e['secs']:
                e['secs'].append(sid)
            pl_secs.setdefault(sid, []).append(L[0])
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_HIST_INDEX=' + json.dumps({'eds': [[y, eds[y]] for y in sorted(eds)], 't': index},
                                                      ensure_ascii=False, separators=(',', ':')) + ';')
    os.makedirs(RAW, exist_ok=True)
    with open(os.path.join(RAW, 'pl-map.json'), 'w', encoding='utf-8') as f:
        json.dump({'laws': pl_laws, 'secs': pl_secs}, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    nv = sum(1 for (t, k) in data if ' to ' not in k)
    print(f'{written} section files in {OUT}; {len(pl_laws)} laws in pl-map.json; editions {min(eds)}–{max(eds)}; {nv} sections')


def upload():
    """gzip data/raw/uscode/hist (and hist-index.js) and copy to r2:statutes/usc/hist/ the way r2_statutes_sync.py does."""
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    import r2_statutes_sync as R
    stage = os.path.join(ROOT, 'data', 'raw', 'uscode', 'gz', 'hist')
    n = 0
    for d, _, files in os.walk(OUT):
        for fn in files:
            a = os.path.join(d, fn)
            b = os.path.join(stage, os.path.relpath(a, OUT))
            if os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(a, 'rb') as f, open(b, 'wb') as g:
                g.write(gzip.compress(f.read(), 9, mtime=0))
            n += 1
    print(f'gzipped {n} files')
    subprocess.run([R.RCLONE, 'copy', stage, R.REMOTE + 'hist/', '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8', '--checksum', '-v'], check=True)
    print('hist-index.js goes up with the rest of docs/data/usc: python scripts/r2_statutes_sync.py data')


if __name__ == '__main__':
    if '--pilot' in sys.argv:
        download(PILOT_TITLES, PILOT_SECTIONS, years_arg())
        build()
    else:
        if '--download' in sys.argv:
            download(list_arg('--titles'), list_arg('--sections'), years_arg())
        if '--build' in sys.argv:
            build()
        if '--upload' in sys.argv:
            upload()
        if not any(a in sys.argv for a in ('--download', '--build', '--upload')):
            print(__doc__)
