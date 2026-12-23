"""Decisions of the West Virginia Public Employees Grievance Board (#/code/state-agency/wvgb, docs/app-agency-text.js).

    python scripts/wv_grievances.py --fetch [--minutes 300]   # the Board's own database, then each decision's PDF
    python scripts/wv_grievances.py [--check]                 # build the reader files (needs pdftohtml); --check: report only
    python scripts/wv_grievances.py --upload                  # send them to r2:opinions/agency/wvgb/ (needs boto3 and the R2_* keys)

The Board offers its whole database as a download (Boardlaw.zip, an Access file, 1985 to June 2023, read with mdbtools). Later
decisions come from the Board's search form, by date, one page each. The synopsis, topics, outcome and court review are the
Board's own words. Decisions that are pictures of typed pages are read by software (tesseract).
Files, data/raw/agency/wvgb/: b.csv, new.json, pdf/<year>-<docket>.pdf. Output, data/raw/agency/wvgb-out/: the files
scripts/build_bia.py describes; tx/<id>.json also has "later": [court review]. An id is <year>-<docket number>.
"""
import collections, csv, datetime, html, json, multiprocessing, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile

import build_bia
from build_bia import Links, parse, squash, supreme, title, upload, words
from build_state_regs import Statutes
from eab_decisions import ocr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'wvgb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'wvgb-out')
ZIP = 'https://pegb.wv.gov/Online_Services/Documents/Boardlaw.zip'
FORM = 'https://apps.wv.gov/sharepointsearch/pegb/'
FIELDS = {'First Name': 'First_Name', 'Last Name': 'Last_Name', 'Decision Date': 'Decision_Date', 'Docket Number': 'Docket_No', 'Respondent': 'Respondent', 'Topics': 'Topics',
          'Outcome': 'Outcome', 'Circuit Court': 'Circuit_Court', 'Intermediate Court of Appeals': 'Intermediate', 'Supreme Court': 'Supreme_Court', 'Synopsis': 'Synopsis',
          'ALJ': 'ALJ', 'Employment Type': '', 'Job Title': '', 'Primary Issues': '', 'Statutes': '', 'Related Cases': '', 'Keywords': ''}
flat = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def day(s):
    m = re.match(r'(\d\d?)/(\d\d?)/(\d{2,4})', s)
    y = int(m.group(3))
    return f'{y if y > 99 else 1900 + y if y > 50 else 2000 + y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}'


def slug(no):
    return re.sub(r'[^0-9A-Z]+', '-', no.upper()).strip('-')


def listed():
    """Every decision: the database file first, then what the search form added or shows differently."""
    with open(os.path.join(RAW, 'b.csv'), encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r['url'] = r['Links'].split('#')[1] if '#' in r['Links'] else ''
    p = os.path.join(RAW, 'new.json')
    new = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    out = {}
    for r in rows + list(new.values()):
        for k in FIELDS.values():   # the search page leaves out a field that is empty
            r.setdefault(k, '')
        r['day'], r['no'] = day(r['Decision_Date']), squash(r['Docket_No'])
        r['y'] = int(r['day'][:4])
        r['url'] = urllib.parse.quote(urllib.parse.unquote(r['url'].strip()), safe=':/')
        k = f"{r['y']}-{slug(r['no'])}"
        if k in out and out[k]['url'].lower() != r['url'].lower():   # two decisions under one docket number
            k += '.2'
        r['id'] = k
        out[k] = r
    return sorted(out.values(), key=lambda r: (r['day'], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 300)
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    jar = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())

    def get(url, data=None):
        for wait in (20, 60, 0):
            try:
                with jar.open(urllib.request.Request(url, data, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=90) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code in (404, 500):
                    print('no answer', e.code, url, flush=True)
                    return b''
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
            except OSError:
                if not wait:
                    raise
                time.sleep(wait)
            finally:
                time.sleep(1.5)
    b = os.path.join(RAW, 'b.csv')
    if not os.path.exists(b):
        with open(os.path.join(RAW, 'b.zip'), 'wb') as f:
            f.write(get(ZIP))
        with zipfile.ZipFile(os.path.join(RAW, 'b.zip')) as z:
            with open(os.path.join(RAW, 'b.accdb'), 'wb') as f:
                f.write(z.read('Boardlaw.accdb'))
        text = subprocess.run(['mdb-export', '-D', '%m/%d/%Y', '-T', '%m/%d/%Y', os.path.join(RAW, 'b.accdb'), 'Boardlaw'], check=True, capture_output=True).stdout
        with open(b, 'wb') as f:
            f.write(text)
        os.remove(os.path.join(RAW, 'b.accdb'))
    p = os.path.join(RAW, 'new.json')
    new = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    get(FORM)   # the form keeps its results in a cookie session
    today = datetime.date.today()
    since = today - datetime.timedelta(days=200) if new else datetime.date(2023, 5, 1)   # courts review recent ones
    while since <= today:
        till = min(since + datetime.timedelta(days=60), today)
        s = get(FORM, urllib.parse.urlencode({'DocketNum': '', 'FirstName': '', 'LastName': '', 'StartDateRange': since.isoformat(), 'EndDateRange': till.isoformat()}).encode()).decode('utf-8', 'replace')
        if 'No results found' in s:
            since = till + datetime.timedelta(days=1)
            continue
        if 'Decision Date' not in s:
            raise SystemExit('the search form answered with something else; stopping')
        found = {}
        for n in range(1, int((re.search(r'Page \d+ of (\d+)', s) or [0, 1])[1]) + 1):   # ten to a page
            if n > 1:
                s = get(f'{FORM}Home/Results?Page={n}').decode('utf-8', 'replace')
            found.update((m.group(1), m.group(2)) for m in re.finditer(r'details\?Id=(\d+)(?:(?!</tr>).)*?href="(https://pegb\.wv\.gov/[^"]+)"', s, re.S))
        print(since, till, len(found), 'decisions', flush=True)
        for i, url in found.items():
            d = get(FORM + 'Home/details?Id=' + i).decode('utf-8', 'replace')
            r = details(d)
            if r.get('Docket_No') and r.get('Decision_Date'):
                new[i] = {**r, 'url': html.unescape(url)}
            else:
                print('no details', i, flush=True)
        since = till + datetime.timedelta(days=1)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, indent=0)
    rows, n = listed(), 0
    print(len(rows), 'listed', flush=True)
    for r in reversed(rows):
        q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
        if os.path.exists(q) or not r['url'].startswith('https://pegb.wv.gov/'):
            continue
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = get(r['url'])
        if d[:1024].find(b'%PDF') < 0:   # remembered as missing until the cache is thrown away
            print('NO PDF', r['id'], r['url'], flush=True)
            d = b''
        with open(q, 'wb') as f:
            f.write(d)
        n += 1
        if n % 100 == 0:
            print(n, r['id'], flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(today.isoformat())


def details(s):
    """The labelled fields of a decision's page in the search."""
    lines = [flat(x) for x in re.split(r'</?t[dr][^>]*>', s[s.find('Database Search Result Details'):s.find('Back to Results')])]
    out, key = {}, None
    for x in lines[1:]:
        if x in FIELDS:
            key = FIELDS[x]
        elif x and key:
            out[key] = (out.get(key, '') + ' ' + x).strip()
    return out


def read_all():
    """Read the pictures of typed pages into <name>.ocr.pdf."""
    d = os.path.join(RAW, 'pdf')
    paths = [os.path.join(d, x) for x in sorted(os.listdir(d)) if x.endswith('.pdf') and not x.endswith('.ocr.pdf') and os.path.getsize(os.path.join(d, x))]
    with multiprocessing.Pool() as pool:
        print(sum(pool.imap_unordered(safe, paths[::-1])), 'decisions read by software', flush=True)   # newest first


STOP = time.time() + 60 * float(os.environ.get('OCR_MINUTES') or 1e6)   # the rest are read by the next run


def safe(p):
    if time.time() > STOP:
        return 0
    try:
        return ocr(p)
    except subprocess.CalledProcessError as e:
        print('cannot read', p, str(e)[:120], flush=True)
        return 0


# ---------------------------------------------------------------- text
# Decisions of 1995 to 2009 were printed from web pages: the page address and title are on every sheet
JUNK = re.compile(r'^(file://|Converted W\. ?Va\. Grievance Board Decision)|\.html?\[\d+/\d+/\d{4} ')
plain_read = build_bia.read
build_bia.read = lambda p: [[L for L in pg if not JUNK.search(words(L))] for pg in plain_read(p)]
text = lambda runs: squash(''.join(t for t, _ in runs))
START = re.compile(r'(?:FINAL |AMENDED |DEFAULT |REMEDY |DISMISSAL |CORRECTED |RECOMMENDED )*(?:D\s*E\s*C\s*I\s*S\s*I\s*[O0]\s*N|O\s*R\s*D\s*E\s*R)(?: (?:ON|OF|GRANTING|DENYING) [A-Z ]{3,40})?$')


# the heading between a caption and the text, in capitals, e.g. "... Respondent. D E C I S I O N Grievant is employed"
INSIDE = re.compile(r"(?:^|\s)((?:D ?E ?C ?I ?S ?I ?[O0] ?N|(?:DISMISSAL|DEFAULT) ORDER|ORDER (?:DENYING|GRANTING) DEFAULT))\s+(?=[A-Z][a-z]|[“\"(])")


def cut(runs, n):
    """The runs of a paragraph without its first n characters."""
    out = []
    for t, i in runs:
        if n < len(t):
            out.append((t[n:], i))
        n = max(0, n - len(t))
    return out


def shape(items, caption=True):
    """Leave out the letterhead and the caption, join sentences the page layout broke, and start numbered findings on their own line."""
    for n, x in enumerate(items[:16] if caption else []):
        if x[0] != 'row' and START.match(text(x[1])):
            items = items[n:]
            break
    else:   # the word is inside a paragraph with the caption
        for n, x in enumerate(items[:16] if caption else []):
            m = x[0] != 'row' and INSIDE.search(text(x[1]))
            if m:
                items = [['h', [(m.group(1), False)], x[2]], ['p', cut(x[1], m.end()), x[2]]] + list(items[n + 1:])
                break
    out = []
    for how, runs, page in items:
        if how == 'row':
            runs, how = [(' '.join(runs), False)], 'p'
        t = text(runs)
        m = re.match(r'-?\d{1,2}-?\s+(?=[a-z])', t)   # a page number read into the sentence that runs over the page
        if m and out:
            runs = cut(runs, m.end())
            t = text(runs)
        if not t or re.fullmatch(r'[_\W]+|-?\s?\d{1,2}\s?-?', t):
            continue
        if how == 'h' and len(re.findall(r'\b[a-z]{2,}', t)) >= 6:
            how = 'p'
        if out and (t[0].islower() or re.match(r'\([A-Za-z]{2}', t)) and text(out[-1][1])[-1:] not in '.:;?!”"':
            out[-1] = ['p' if out[-1][0] == 'h' else out[-1][0], list(out[-1][1]) + [(' ', False)] + list(runs), out[-1][2]]
            continue
        out.append([how, list(runs), page])
    res = []
    for how, runs, page in out:
        m = re.match(r'(\d{1,2})\. ', text(runs))
        if how == 'h' or not m:
            res.append([how, runs, page])
            continue
        want, cur = int(m.group(1)) + 1, []
        for t, i in runs:
            while True:
                k = re.search(r'(?<=[.”"\u2019)])\s+(?=%d\. +[A-Z“"\[])' % want, t)
                if not k:
                    break
                cur.append((t[:k.start()], i))
                res.append([how, cur, page])
                cur, t, want = [], t[k.end():], want + 1
            cur.append((t, i))
        res.append([how, cur, page])
    return res


CODE = re.compile(r"(W\. ?V[aA]\. ?C[oO][dD][eE],? ?(?:§§?|['’])? ?)(\d+[A-Z]?-\d+[A-Z]?-\d+[a-z]?)(?![\w-])")


class Dockets(Links):
    """Links a decision's "Docket No. 92-HHR-486" to that decision, and West Virginia Code sections to the site's copy."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'Docket Nos?\. ?(\d{2,4}-)([0-9A-Za-z]+(?:[-/][0-9A-Za-z]+)*)', 2005)
        self.by = {}
        for r in rows:
            self.by.setdefault(slug(r['no']), r['id'])
        self.codes = Statutes('wv')

    def place(self, a, b):
        return self.by.get(slug(a + b))

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark(runs, year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in CODE.finditer(p):
                k = self.codes.key(m.group(2))
                if k:
                    out += [p[at:m.start()], ['c:' + k, m.group()]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


def tidy(s):
    s = squash(s)
    return title(s) if s.isupper() else s


def sentence(s):
    s = squash(s).strip(' ;,.')
    return s[:1].upper() + s[1:].lower() if s.isupper() else s[:1].upper() + s[1:]


def caption(r):
    first, last = tidy(r['First_Name']), tidy(r['Last_Name'])
    who = f'{first} {last}' if '/' not in first + last else last
    who = re.sub(r',? et\.? ?al\.?$', ' and others', re.sub(r'\s+', ' ', who).strip(' ,'), flags=re.I)
    return f"{who} v. {re.sub(' ?/ ?', '/', tidy(r['Respondent']))}" if r['Respondent'].strip() else who


def one(r):
    q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
    if not os.path.exists(q) or not os.path.getsize(q):
        return r['id'], None
    old = os.path.exists(q[:-4] + '.ocr.pdf')
    try:
        items, notes, scanned = parse(q[:-4] + '.ocr.pdf' if old else q, 1, old or r['y'] < 1995)
    except Exception as e:
        print('cannot read', r['id'], type(e).__name__, str(e)[:100], flush=True)
        return r['id'], None
    items = shape(items)
    return (r['id'], None) if sum(len(text(i[1])) for i in items) < 500 else (r['id'], (items, notes, old or r['y'] < 1995 or bool(scanned)))


def main():
    check, rows = '--check' in sys.argv, listed()
    if not check:
        read_all()
    L, texts, by = Dockets(rows), {}, collections.defaultdict(list)
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    for r in rows:
        if not got[r['id']]:
            continue
        items, notes, scan = got[r['id']]
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        later = [f'{k}: {squash(r[f])}' for f, k in (('Circuit_Court', 'Circuit court'), ('Intermediate', 'Intermediate Court of Appeals'), ('Supreme_Court', 'Supreme Court of Appeals')) if (r.get(f) or '').strip()]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 3 if scan else 0, 'later': later}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(t['scan'] > 0 for t in texts.values()), 'read from pictures;', sum(len(t['cites']) for t in texts.values()),
          'links between decisions;', sum('["c:' in json.dumps(t['p']) for t in texts.values()), 'link to the Code;', sum(bool(t['later']) for t in texts.values()), 'with court review')
    if check:
        return rows, texts
    if len(rows) < 9000 or len(texts) < 500:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], caption(r), '', y, '', r['url'], [' · '.join(x for x in (sentence(r['Outcome']), sentence(r['Topics'])) if x) + '.', squash(r['Synopsis'])], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', 'No. ' + r['no']] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [caption(r), '', r['y'], 'No. ' + r['no']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/wvgb/')
    else:
        main()
