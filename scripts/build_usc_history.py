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
      pool: [[style, text], ...] every different paragraph once (style: indent digit, "h" heading, "t" table row),
      v: [{y: [first year, last year], ct: [first currentthrough, last currentthrough], h: heading, p: [index into pool],
           src: source credit, st: "" or "repealed"/"omitted"/"transferred", k, ku: the earlier number it was printed under, and the last year it was}],
      laws: [[pl, date, stat, provision]] every public law (or older chapter) its source credits name, oldest first,
      am: {"104-186": ["1996—Subsec. (b). Pub. L. 104–186 struck out ..."]} what each law did, from the Amendments notes,
      from: "42/1973" when the section was renumbered from another (its older editions are folded in)}
  docs/data/usc/hist-index.js             window.USC_HIST_INDEX = {eds: [[year, currentthrough]], t: {"42": ["1983", ...]}}
  docs/data/usc/h<t>.js                   window.USC_H["42"] = ["1983", ...]  the same list for one title, for section pages
  data/raw/usc-history/pl-map.json        {"laws": {"104-186": {"date", "stat": [...], "secs": ["2/2a", ...]}},
                                           "secs": {"2/2a": ["104-186", ...]}}  (older chapter laws keyed "1929-06-18 ch. 28")
"""
import concurrent.futures, gzip, html, http.client, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'usc-history')
HTMLDIR = os.path.join(RAW, 'html')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'hist')
INDEX = os.path.join(ROOT, 'docs', 'data', 'usc', 'hist-index.js')
UA = 'Mozilla/5.0 (compatible; LexConstitutio statute history builder)'
FIRST_YEAR = 1994
PAUSE = 0.4
ALL_TITLES = [str(t) for t in range(1, 55) if t != 53]      # 53 is reserved; the title appendices are not on GovInfo as HTML

# sections the cloud pilot fetches one by one (titles 2 and 3 come whole): constitutional litigation and civil rights,
# federal jurisdiction and habeas, speech online, records, criminal civil-rights law, the Voting Rights Act (renumbered
# from Title 42 to Title 52 in 2014, which the build follows through the Codification note)
PILOT_TITLES = ['2', '3']
PILOT_SECTIONS = ('42:1971 42:1973 42:1973c 52:10101 52:10301 52:10304 42:1981 42:1982 42:1983 42:1985 42:1986 42:1988 '
                  '42:1997e 42:2000a 42:2000bb 42:2000bb-1 42:2000cc 42:2000d 42:2000e-2 18:241 18:242 18:922 18:924 '
                  '18:1001 18:2383 18:2385 28:1254 28:1257 28:1291 28:1331 28:1343 28:1346 28:1361 28:2201 28:2241 28:2244 '
                  '28:2254 28:2255 28:2283 5:552 5:553 5:702 5:706 47:230 8:1182 8:1252 50:1541').split()


# ------------------------------------------------------------------ download
def fetch(url, tries=4):
    """(status, body). GovInfo sends an address it does not have to /error, which counts as a 404 here. A timeout, a cut
    connection or a 5xx answer is tried again and finally returned as 0 or the code: never as "not published"."""
    code = 0
    for i in range(tries):
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read()
                if r.headers.get('Content-Encoding') == 'gzip':
                    body = gzip.decompress(body)
                if urllib.parse.urlparse(r.url).path == '/error':
                    return 404, b''
                return r.status, body
        except urllib.error.HTTPError as e:
            code = e.code
            if code < 500:
                return code, e.read()
        except (OSError, EOFError, http.client.HTTPException):      # timeouts and cut connections
            code = 0
        time.sleep(5 * (i + 1))
    return code, b''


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
    if titles == ['all']:
        titles = ALL_TITLES
    absent_path = os.path.join(RAW, 'absent.json')
    absent = {}
    if os.path.exists(absent_path):
        with open(absent_path) as f:
            absent = json.load(f)
    n, failed = 0, []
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
            parsed = os.path.join(RAW, 'parsed', str(y), os.path.basename(path)[:-4] + f'.v{PARSED}.json.gz')
            if os.path.exists(path + '.gz') or os.path.exists(path) or os.path.exists(parsed) or (key in absent and y < time.gmtime().tm_year - 1):
                continue
            code, body = fetch(url)
            n += 1
            stop_if_blocked(code, url)
            if code == 200 and b'documentid:' in body:
                with open(path + '.part', 'wb') as f:
                    f.write(gzip.compress(body, 6, mtime=0))
                os.replace(path + '.part', path + '.gz')
            elif code in (400, 404) or (code == 200 and b'Link Service Error' in body):
                absent[key] = code
                with open(absent_path, 'w') as f:
                    json.dump(absent, f, indent=0, sort_keys=True)
            else:
                failed.append(key)
                print(f'  {key}: HTTP {code}, left for the next run', flush=True)
            time.sleep(PAUSE)
        print(f'{y}: done ({n} requests so far)', flush=True)
    if failed:
        sys.exit(f'{len(failed)} files not downloaded, run --download again: ' + ', '.join(failed))


# ------------------------------------------------------------------ parse
DOC = re.compile(r'<!-- documentid:(\S+)\s[^>]*?currentthrough:(\d{8})[^>]*-->')
FOOTMARK = re.compile(r'<sup>\s*<a\b[^>]*>.*?</a>\s*</sup>', re.S)      # footnote numbers shift from edition to edition
FIELD = re.compile(r'<!-- field-start:([a-z-]+) -->(.*?)<!-- field-end:\1 -->', re.S)
PARA = re.compile(r'<(p|h[3-6])\b(?:[^>]*?\bclass="([^"]*)")?[^>]*>(.*?)</\1>', re.S)
# paragraphs, table rows, and the cells of the tables that editions before 2016 or so set as <div class="...-left">,
# "...-center", "...-right"
BLOCK = re.compile(PARA.pattern + r'|<(tr|caption)\b[^>]*>(.*?)</\4>|<div class="[^"]*-(left|center|right)">(.*?)</div>', re.S)
CELL = re.compile(r'<t([dh])\b[^>]*>(.*?)</t\1>', re.S)
TAG = re.compile(r'<[^>]+>')


def clean(s):
    s = TAG.sub('', FOOTMARK.sub('', s).replace('<br />', ' ').replace('<br/>', ' '))
    s = html.unescape(s).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


ACCENTS = {'1': '\u0301', '2': '\u0300', '3': '\u0302', '4': '\u0308', '6': '\u0303', '8': '\u0304'}


def untypeset(s):
    """Editions before 2013 or so carry some of the printer's typesetting codes: an accent after its letter ("attache",
    a stray byte, "AE1" for "attaché"), highlight marks ("7E") and table rules. Applied when parsed files are loaded."""
    if '\ufffd' not in s and '\x07' not in s:
        return s
    s = re.sub('\ufffdAE([123468])', lambda m: ACCENTS[m.group(1)], s)
    s = re.sub('\x07G\\d\ufffd?|\ufffd(?:7E|0A|AE)?|\x07', '', s)
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s)).strip()


def norm(s):
    """Comparison key: editions differ in quote marks, dashes and spacing that are not changes in the law, and from the
    2013 edition the Law Revision Counsel stopped printing "of this section" after a subsection reference (editorial)."""
    s = re.sub(r' of this (?:section|subsection|paragraph)\b', '', s)
    s = s.replace('½', '1/2').replace('¼', '1/4').replace('¾', '3/4')
    s = s.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'").replace('—', '-').replace('–', '-')
    return re.sub(r'\s+', ' ', re.sub(r'\s*([,;:.)])', r'\1', s)).strip().lower()


def loose(s):
    """norm() without "of this chapter" and the like after a named part ("title XVIII of this chapter"), which the 2013
    edition also stopped printing: used only when no new law is in the source credit."""
    return re.sub(r' of this (?:chapter|subchapter|part|subpart|subparagraph|clause)\b', '', s)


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
    """'2_2a' -> ['2a']; '28_[1392' (repealed) -> ['1392']; '2_3,_4' -> ['3', '4']; '2_44_to_46' -> ['44 to 46', '44', '46'];
    '42_729_to_729a,_731' -> ['729 to 729a', '729', '729a', '731']; structural '2_-ch1' -> []."""
    k = html.unescape(docid).replace('–', '-').split('_', 1)[1] if '_' in docid else ''
    if not k or k.startswith('-'):
        return []
    ok = lambda x: re.match(r'^\d[0-9A-Za-z.\-]*$', x)       # GovInfo sometimes marks a stray heading ('2_&nbsp;')
    out = []
    for x in (y.strip('_[]') for y in k.split(',')):
        if '_to_' in x:
            a, b = x.split('_to_', 1)
            if ok(a) and ok(b):
                out += [f'{a} to {b}', a, b]
        elif ok(x):
            out.append(x)
    return out


def sort_key(k):
    """The Code's own order: 78 < 78a < 78z < 78aa < 78aa-1 < 79."""
    return [(0, int(x), '') if x.isdigit() else (1, len(x), x.lower()) for x in re.findall(r'\d+|[A-Za-z]+', k)]


def blocks(s):
    """The statute's paragraphs and table rows, in order: [[style, text]]; a row's cells are joined with ' | '."""
    out = []
    row = None
    for m in BLOCK.finditer(s):
        if m.group(6):
            txt = clean(m.group(7))
            if m.group(6) == 'left' or row is None:
                row = ['t', txt]
                out.append(row)
            elif txt:
                row[1] = f'{row[1]} | {txt}' if row[1] else txt
            continue
        row = None
        if m.group(4) == 'tr':
            out.append(['t', ' | '.join(x for x in (clean(c.group(2)) for c in CELL.finditer(m.group(5))) if x)])
        elif m.group(4):
            out.append(['t', clean(m.group(5))])
        else:
            out.append([style(m.group(2), m.group(1)), clean(m.group(3))])
    return [x for x in out if x[1]]


def about(paras, k):
    """The paragraphs of a combined entry (§§ 5010 to 5026) that describe section k, or all of them if none names it."""
    own = [p for p in paras if re.match(r'Sections? ' + re.escape(k.replace('-', '–')) + r'\b(?![–-])', p[1])]
    return own or paras


def parse_text(s, t):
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
        h = clean(f.get('head') or f.get('repealedhead') or f.get('omittedhead') or '')
        if h.startswith('['):
            h = h[1:].rstrip(']').strip()
        h = re.sub(r'^§§?\s*[\w.,\-– ]+?\.\s+', '', h)
        notes = f.get('notes', '')
        cods = [clean(p.group(3)) for nm in re.finditer(r'<!-- field-start:codification-note -->(.*?)<!-- field-end:codification-note -->', notes, re.S)
                for p in PARA.finditer(nm.group(1)) if 'note-body' in (p.group(2) or '')]
        paras = blocks(f.get('statute', ''))
        st = ''
        if 'repealedhead' in f:
            st = 'repealed'
        elif 'omittedhead' in f:
            st = 'omitted'
        elif not paras:
            w = re.match(r'(?i)(repealed|omitted|transferred|renumbered|vacant|reserved)\b', h)
            st = w.group(1).lower() if w else ''
        if st and not paras:
            paras = [['0', x] for x in ([clean(p.group(3)) for p in PARA.finditer(f.get('repealsummary', ''))] or cods) if x]
        am = []
        for nm in re.finditer(r'<!-- field-start:amendment-note -->(.*?)<!-- field-end:amendment-note -->', notes, re.S):
            am += [clean(p.group(3)) for p in PARA.finditer(nm.group(1)) if 'note-body' in (p.group(2) or '')]
        rec = {'ct': m.group(2), 'h': h, 'p': paras, 'src': clean(f.get('sourcecredit', '')), 'st': st, 'am': am, 'cod': ' '.join(cods)}
        for k in keys:
            out.append((k, dict(rec, p=about(paras, k)) if st and len(keys) > 1 else rec))
    return out


def parse_file(path, t):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rt', encoding='utf-8', errors='replace') as f:
        return parse_text(f.read(), t)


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


PARSED = 4      # raise when parse_text changes, so cached editions are read again


def parse_one(job):
    """One downloaded file -> data/raw/usc-history/parsed/<year>/<name>.json.gz, unless it is there already."""
    y, fn = job
    m = re.match(r'(t|s)(\w+?)(?:-(.+))?\.htm(?:\.gz)?$', fn)
    if not m:
        return
    out = os.path.join(RAW, 'parsed', y, f'{m.group(1)}{m.group(2)}{"-" + m.group(3) if m.group(3) else ""}.v{PARSED}.json.gz')
    if os.path.exists(out):
        return
    recs = parse_file(os.path.join(HTMLDIR, y, fn), m.group(2))
    if m.group(1) == 's':
        recs = [(k, r) for k, r in recs if k == m.group(3)]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with gzip.open(out + '.part', 'wt', encoding='utf-8', compresslevel=5) as f:
        json.dump(recs, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


def parsed_files():
    """{title: [(year, path)]}, whole titles before single-section files of the same year."""
    out, base = {}, os.path.join(RAW, 'parsed')
    for y in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for fn in sorted(os.listdir(os.path.join(base, y)), key=lambda x: (x[0] != 't', x)):
            m = re.match(r'[ts](\w+?)(?:-.+)?\.v(\d+)\.json\.gz$', fn)
            if m and int(m.group(2)) == PARSED:
                out.setdefault(m.group(1), []).append((int(y), os.path.join(base, y, fn)))
    return out


def join_recs(a, b):
    """Two sections printed under one number (28 U.S.C. 1932): one record with both, the second under its own heading."""
    return dict(a, p=a['p'] + [['h', b['h']]] + b['p'], src=(a['src'] + ' ' + b['src']).strip(), am=a['am'] + b['am'], cod=(a['cod'] + ' ' + b['cod']).strip())


def load_title(files, only=None):
    """{section: {year: rec}} of one title. Equal strings are kept once (most text repeats in every edition). An entry
    for a run of sections ("§§ 5010 to 5026. Repealed") also counts for the sections inside the run that other editions
    print and this one does not."""
    data, runs, same = {}, [], {}

    def one(x):
        if x not in same:
            same[x] = untypeset(x)
        return same[x]
    for y, path in files:
        whole = {}
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            for k, r in json.load(f):
                if ' to ' in k:
                    runs.append((y, k.split(' to '), r))
                    continue
                if only is not None and k not in only:
                    continue
                r = {'ct': one(r['ct']), 'h': one(r['h']), 'p': [[one(a), one(b)] for a, b in r['p']], 'src': one(r['src']),
                     'st': r['st'], 'am': [one(x) for x in r['am']], 'cod': one(r['cod'])}
                if k not in whole:
                    whole[k] = r
                elif whole[k]['st'] and not r['st']:
                    whole[k] = r
                elif not r['st']:
                    whole[k] = join_recs(whole[k], r)
        for k, r in whole.items():
            data.setdefault(k, {}).setdefault(y, r)
    order = {k: sort_key(k) for k in data}
    for y, (a, b), r in runs:
        lo, hi = sort_key(a), sort_key(b)
        for k, sk in order.items():
            if lo < sk < hi and y not in data[k]:
                data[k][y] = dict(r, p=about(r['p'], k)) if r['st'] else r
    return data


def versions(by_year, memo=None):
    memo = {} if memo is None else memo

    def nm(x):
        if x not in memo:
            memo[x] = norm(x).replace(' ', ''), norm(loose(x)).replace(' ', '')
        return memo[x]
    vs = []
    for y in sorted(by_year):
        r = by_year[y]
        # where a repealed or moved section stood there is only a note, reworded now and then; the status is the version
        # [as printed, loosely]: loosely, a table is its words, since its layout and row breaks changed over the editions
        sig = r['st'] or [''.join([nm(r['h'])[0], '|'] + [nm(p[1])[0] for p in r['p']]),
                          ''.join([nm(r['h'])[1], '|'] + [nm(p[1])[1] for p in r['p'] if p[0] != 't']
                                  + sorted(w for p in r['p'] if p[0] == 't' for w in re.findall(r'[\w.,%$]+', norm(p[1]))))]
        v = vs[-1] if vs else None
        if v and not r['st'] and not v['st'] and sig != v['_sig'] and sig[1] == v['_sig'][1]:
            if not {L[0] for L in laws_from_credit(r['src'])} - {L[0] for L in laws_from_credit(v['src'])}:
                v['_sig'] = sig
        if v and v['_sig'] == sig:
            v['y'][1], v['ct'][1] = y, r['ct']
            v.update(h=r['h'], p=r['p'], src=r['src'])     # display the newest printing of an unchanged text
        else:
            vs.append({'_sig': sig, 'y': [y, y], 'ct': [r['ct'], r['ct']], 'h': r['h'], 'p': r['p'], 'src': r['src'], 'st': r['st']})
    return vs


FORMER = re.compile(r'formerly classified to section (\S+?)(?: of (?:Title (\d+)\b|this title))(?!, Appendix)', re.I)


def former(rec, t):
    """Every (title, section) the Codification note says this section was printed as before."""
    return [(m.group(2) or t, m.group(1).rstrip('.,').replace('–', '-')) for m in FORMER.finditer(rec['cod'])]


def same_section(old, new):
    """The old and the new printing share most of their words: a renumbered section, not another one under a reused number."""
    a, b = (set(re.findall(r'[a-z]{4,}', ' '.join(p[1] for p in r['p']).lower())) for r in (old, new))
    return bool(a and b) and len(a & b) >= 0.6 * min(len(a), len(b))


def with_earlier(by_year, olds):
    """Put the editions of the old number (olds: [(title, section, {year: rec})]) in front, if they end where the new
    number starts: (by_year, 'title/section' or None)."""
    first = min(y for y in by_year if not by_year[y]['st'])
    for ot, ok, old in olds:
        live = {y: r for y, r in old.items() if not r['st']}
        if not live or min(by_year) < first or not 0 < first - max(live) <= 2 or not same_section(live[max(live)], by_year[first]):
            continue
        return {**{y: dict(r, k=f'{ot} U.S.C. {ok}') for y, r in live.items()}, **by_year}, f'{ot}/{ok}'
    return by_year, None


def build_title(job):
    """Write the section files of one title; returns (title, sections, {law: [date, stat, sections]}, {year: ct}, counts)."""
    t, files = job
    data = load_title(files[t])
    want = {}
    for k, by_year in data.items():
        live = [y for y in by_year if not by_year[y]['st']]
        if live:
            for ot, ok in former(by_year[max(live)], t):
                if (ot, ok) != (t, k):
                    want.setdefault(ot, set()).add(ok)
    old = {ot: data if ot == t else load_title(files[ot], ks) for ot, ks in want.items() if ot in files}
    laws_out, eds, memo, index, stats = {}, {}, {}, [], {'versions': 0, 'moved': 0, 'nolaw': 0}
    for k, by_year in sorted(data.items(), key=lambda x: (sort_key(x[0]), x[0])):
        frm = None
        for y, r in by_year.items():
            eds[y] = max(eds.get(y, ''), r['ct'])
        live = [y for y in by_year if not by_year[y]['st']]
        if live:
            by_year, frm = with_earlier(by_year, [(ot, ok, old[ot][ok]) for ot, ok in former(by_year[max(live)], t)
                                                  if (ot, ok) != (t, k) and ok in old.get(ot, {})])
        obj = section(t, k, by_year, frm, memo)
        write_js(os.path.join(OUT, t, file_key(k) + '.js'), 'USC_HIST', f'{t}/{k}', obj)
        index.append(k)
        stats['versions'] += len(obj['v'])
        stats['moved'] += bool(frm)
        for L in obj['laws']:
            e = laws_out.setdefault(L[0], {'date': L[1], 'stat': [], 'secs': []})
            if L[2] and L[2] not in e['stat']:
                e['stat'].append(L[2])
            e['secs'].append(f'{t}/{k}')
    return t, index, laws_out, eds, stats


def section(t, k, by_year, frm=None, memo=None):
    """The object one section file holds."""
    vs = versions(by_year, memo)
    laws, seen = [], set()
    for y in sorted(by_year):
        r = by_year[y]
        found = laws_from_credit(r['src'])
        if r['st']:     # "Repealed. Pub. L. 104–186, ..., 110 Stat. 1724" in the heading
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
    pool, at = [], {}
    for v in vs:
        v.pop('_sig')
        if 'k' in by_year[v['y'][0]]:
            v['k'] = by_year[v['y'][0]]['k']
            v['ku'] = max(y for y in by_year if v['y'][0] <= y <= v['y'][1] and 'k' in by_year[y])
        ids = []
        for p in v['p']:          # most paragraphs are the same in every version: each is stored once
            if tuple(p) not in at:
                at[tuple(p)] = len(pool)
                pool.append(p)
            ids.append(at[tuple(p)])
        v['p'] = ids
    obj = {'t': t, 'k': k, 'ed': [[y, by_year[y]['ct']] for y in sorted(by_year)], 'pool': pool, 'v': vs, 'laws': laws, 'am': am}
    if frm:
        obj['from'] = frm
    return obj


def build():
    jobs = [(y, fn) for y in sorted(os.listdir(HTMLDIR)) for fn in sorted(os.listdir(os.path.join(HTMLDIR, y)))] if os.path.isdir(HTMLDIR) else []
    workers = min(4, os.cpu_count() or 1)
    with concurrent.futures.ProcessPoolExecutor(workers) as ex:
        list(ex.map(parse_one, jobs, chunksize=2))
        files = parsed_files()
        if not files:
            sys.exit('Nothing downloaded yet: run --download (or --pilot) first.')
        print(f'{sum(map(len, files.values()))} parsed files, {len(files)} titles', flush=True)
        big = sorted(files, key=lambda t: -sum(os.path.getsize(p) for _, p in files[t]))
        done = {}
        for r in ex.map(build_title, [(t, files) for t in big]):
            done[r[0]] = r
            print(f'  title {r[0]}: {len(r[1])} sections, {r[4]["versions"]} versions, {r[4]["moved"]} followed to an earlier number', flush=True)
    pl_laws, pl_secs, index, eds = {}, {}, {}, {}
    for t in sorted(done, key=sort_key):
        _, index[t], laws, ed, _ = done[t]
        for y, ct in ed.items():
            eds[y] = max(eds.get(y, ''), ct)
        for lid, e in laws.items():
            x = pl_laws.setdefault(lid, {'date': e['date'], 'stat': [], 'secs': []})
            x['date'] = x['date'] or e['date']
            x['stat'] += [c for c in e['stat'] if c not in x['stat']]
            x['secs'] += e['secs']
            for sid in e['secs']:
                pl_secs.setdefault(sid, []).append(lid)
    head = [[y, eds[y]] for y in sorted(eds)]
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_HIST_INDEX=' + json.dumps({'eds': head, 't': index}, ensure_ascii=False, separators=(',', ':')) + ';')
    for t, ks in index.items():          # what a section page loads: its own title only
        write_js(os.path.join(os.path.dirname(INDEX), f'h{t}.js'), 'USC_H', t, ks)
    with open(os.path.join(RAW, 'pl-map.json'), 'w', encoding='utf-8') as f:
        json.dump({'laws': pl_laws, 'secs': pl_secs}, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print(f'{sum(map(len, index.values()))} section files in {OUT}; {sum(r[4]["versions"] for r in done.values())} versions; '
          f'{len(pl_laws)} laws in pl-map.json; editions {min(eds)}–{max(eds)}')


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
