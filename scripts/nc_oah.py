#!/usr/bin/env python3
"""Decisions of North Carolina's administrative law judges, for #/code/state-agency/ncoah (docs/app-agency-text.js).

Source: the Office of Administrative Hearings' archive of decisions published before 2017 (www.oah.nc.gov/administrative-law-judge-decisions):
one page a kind of case and year, a table of cases and, for those it published, the decision as a Word file or PDF. The site's
robots.txt closes none of it. Decisions of a state's judges are government edicts, free to reuse. Cases listed without a published
decision (most are child support matters) are left out.

    python scripts/nc_oah.py --fetch [--minutes 240]   # the lists and the files into data/raw/agency/ncoah/
    python scripts/nc_oah.py [--check]                 # data/raw/agency/ncoah-out/ (needs poppler, LibreOffice, tesseract); --check: report only
    python scripts/nc_oah.py --upload                  # to R2, agency/ncoah/
Runs by hand on GitHub (.github/workflows/nc-oah.yml). An id is the docket number, e.g. 05-abc-0209. Files as scripts/build_bia.py describes.
"""
import collections, datetime, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

import lxml.html

import wv_grievances as wv
from build_bia import Links, parse, squash, supreme, upload
from build_state_regs import Statutes
from ny_tax_appeals import before
from wv_grievances import cut, shape, text, tidy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ncoah')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'ncoah-out')
SITE = 'https://www.oah.nc.gov'
wv.RAW = RAW   # read_all() there reads the scans of this folder


def get(url):
    for wait in (20, 60, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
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


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'src'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)

    def page(url, name):   # the archive is closed, so a list is asked for once
        p = os.path.join(RAW, 'ls', name + '.html')
        if not os.path.exists(p):
            d = get(url)
            if b'</html>' not in d:
                return ''
            with open(p, 'wb') as f:
                f.write(d)
        with open(p, encoding='utf-8', errors='replace') as f:
            return f.read()
    pages, n = [], 0
    while True:
        t = page(f'{SITE}/administrative-law-judge-decisions?page={n}', f'_{n}')
        pages += re.findall(r'href="(/[a-z0-9-]+-decisions?-(?:19|20)\d\d[^"]*)"', t)
        n += 1
        if f'?page={n}"' not in t or n > 40:
            break
    pages = list(dict.fromkeys(pages))
    print(len(pages), 'lists', flush=True)
    if len(pages) < 300:
        raise SystemExit('fewer lists than expected: stopping')
    for p in pages:
        page(SITE + p, p[1:])
    rows, n = listed(), 0
    print(len(rows), 'published decisions', flush=True)
    for r in rows:
        q = os.path.join(RAW, 'src', r['id'])
        if os.path.exists(q):
            continue
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = get(r['url'])   # an empty file stands for one that is missing
        if d[:4] not in (b'%PDF', b'\xd0\xcf\x11\xe0', b'PK\x03\x04', b'{\\rt', b'\xffWPC'):
            print('NOT A DOCUMENT', r['id'], r['url'], d[:40], flush=True)
            d = b''
        with open(q, 'wb') as f:
            f.write(d)
        n += 1
        if n % 100 == 0:
            print(n, r['id'], flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


DAYS = {'918/2015': '9/18/2015'}   # slips of the lists


def near(a, docs):
    """A few cells point to the files' old host; the page's own list of documents has the same file under the site's address."""
    if 'files.nc.gov' not in a:
        return a
    key = lambda x: re.sub(r'\D', '', re.sub(r'\.\w+$', '', urllib.parse.unquote(re.sub(r'/(?:open|download)$', '', x)).rsplit('/', 1)[1]))
    return next((x.replace('/open', '/download') for x in docs if key(x) == key(a)), '')


def listed():
    """The published decisions of every list."""
    out, seen = {}, {}
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        if f[0] == '_':
            continue
        d = lxml.html.parse(os.path.join(RAW, 'ls', f), lxml.html.HTMLParser(encoding='utf-8')).getroot()
        kind = re.sub(r'^\s*[A-Z]{3}\s*-\s*|\s*Decisions?\s*\d{4}.*$', '', html.unescape(squash((d.xpath('//h1') or d.xpath('//title'))[0].text_content())))
        docs = [x for x in d.xpath('//li//a/@href') if x.startswith('/documents/')]
        for tr in d.xpath('//table//tr'):
            links = [near(x, docs) for x in dict.fromkeys(tr.xpath('.//a/@href')) if '/documents/' in x]
            c = [squash(x.text_content().replace('\xa0', ' ')) for x in tr.xpath('./*')]
            if not links:
                continue
            days = re.findall(r'(\d\d?)/(\d\d?)/?(\d{4}|\d\d)(?!\d)\s*(?:\(([^)]*)\))?', DAYS.get(c[3], c[3])) if len(c) > 7 else []
            yy, code, num = (re.findall(x, y) for x, y in zip((r'\d{2,4}', r'[A-Z]{3}', r'\d+'), c[:3]))
            if not days or not yy or not code or not num or not all(links):
                print('left out:', f, c, links, flush=True)
                continue
            nos = [f'{(yy[i:] or yy[-1:])[0][-2:]} {(code[i:] or code[-1:])[0]} {x}' for i, x in enumerate(num)]
            for (mm, dd, y, note), a in zip(days, links):
                url = urllib.parse.quote(urllib.parse.unquote(urllib.parse.urljoin(SITE, a)), safe=':/')
                y = int(y) % 100 + 2000
                if url in seen:   # one decision for several cases, or listed again in a later year
                    seen[url]['nos'] += [x for x in nos if x not in seen[url]['nos']]
                    continue
                k = re.sub(r'[^0-9a-z]+', '-', nos[0].lower()).strip('-')
                while k in out:
                    k += '.2'
                judge = c[7] if re.fullmatch(r"[A-Z][a-zA-Z'’.\- ]*[a-z][a-zA-Z'’.\- ]*", c[7]) else ''
                out[k] = seen[url] = {'id': k, 'nos': list(nos), 'day': f'{y}-{int(mm):02d}-{int(dd):02d}', 'y': y, 'one': c[4], 'two': c[6], 'judge': judge, 'kind': kind, 'url': url,
                                      'note': next((v for w, v in (('remand', 'On remand'), ('amended', 'Amended'), ('part', 'Partial decision')) if w in note.lower()), '')}
    return sorted(out.values(), key=lambda r: (r['day'], r['id']))


def party(s):
    s = re.sub(r'\bN\. ?C\.? (?=[A-Z])', 'N.C. ', tidy(s)).strip(' ,;')
    return re.sub(r'\b(?:T/A|t/a|D/B/A|d/b/a|T/a|D/b/a)\b', lambda m: m.group().lower(), s)


caption = lambda r: ' v. '.join(x for x in (party(r['one']), party(r['two'])) if x)
cite = lambda r: ', '.join(r['nos'][:3]) + (' and others' if len(r['nos']) > 3 else '')


# ---------------------------------------------------------------- text
def as_pdf():
    """src/<id> (Word or PDF) -> pdf/<id>.pdf"""
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    todo = []
    for k in sorted(os.listdir(os.path.join(RAW, 'src'))):
        s, q = os.path.join(RAW, 'src', k), os.path.join(RAW, 'pdf', k + '.pdf')
        if os.path.exists(q) or not os.path.getsize(s):
            continue
        with open(s, 'rb') as f:
            head = f.read(4)
        if head == b'%PDF':
            os.link(s, q)
        else:
            todo.append((k, s, q, {b'PK\x03\x04': '.docx', b'{\\rt': '.rtf', b'\xffWPC': '.wpd'}.get(head, '.doc')))
    for n in range(0, len(todo), 40):
        with tempfile.TemporaryDirectory() as d:
            for i, (k, s, q, ext) in enumerate(todo[n:n + 40]):
                os.symlink(os.path.abspath(s), os.path.join(d, f'{i}{ext}'))
            try:
                subprocess.run(['soffice', f'-env:UserInstallation=file://{d}/p', '--headless', '--convert-to', 'pdf', '--outdir', d + '/o'] +
                               [os.path.join(d, f'{i}{x[3]}') for i, x in enumerate(todo[n:n + 40])], capture_output=True, timeout=900)
            except subprocess.TimeoutExpired:
                print('LibreOffice took too long', flush=True)
            for i, (k, s, q, ext) in enumerate(todo[n:n + 40]):
                p = os.path.join(d, 'o', f'{i}.pdf')
                if os.path.exists(p):
                    with open(p, 'rb') as a, open(q, 'wb') as b:
                        b.write(a.read())
                else:
                    print('cannot convert', k, ext, flush=True)
        print('converted', min(n + 40, len(todo)), 'of', len(todo), flush=True)


FIRST = re.compile(r"(?:THIS|This|THE|The|ON|On|UPON|Upon|IN|In|NOW|A|AN|An|BASED|Based|BEFORE|Before|PURSUANT|Pursuant|Administrative Law Judge|Petitioners?|Respondents?|It|Having|Following|After|After|Following)\b(?=.*[a-z])")
CAPTION = re.compile(r'STATE OF NORTH|COUNTY|IN THE OFFICE|ADMINISTRATIVE HEARINGS|^[\W\d]*$|\)|^v(?:s|\.|$)|Petitioners?[.,]?$|Respondents?[.,]?$|\d\d [A-Z]{3} \d{3,5}|_{8}|^(?:[A-Z&.,]+ ?){1,9}$')
NUMBER = re.compile(r'(?:FILE NO\.? ?)?\b\d\d ?[A-Z]{3} ?\d{3,5}\b')


def plainer(items):
    """Joins the pieces of each line, tells headings from centred sentences, joins sentences broken before a capital, and begins the
    numbered part after "finds the following facts:" on its own line, where shape() splits it."""
    out = []
    for how, runs, page in items:
        if how == 'row':
            out.append([how, runs, page])
            continue
        new = []
        for t, i in runs:
            t = re.sub(r'\s+', ' ', t)
            if new and new[-1][1] == i:
                new[-1] = (re.sub(r' {2,}', ' ', new[-1][0] + t), i)
            else:
                new.append((t, i))
        t = text(new)
        if how == 'h' and len(re.findall(r'\b[a-z]{2,}', t)) > 5:
            how = 'p'
        last = text(out[-1][1]) if out and out[-1][0] == 'p' else ''
        if how == 'p' and len(last) > 100 and re.search(r'[a-z,]$', last) and re.match(r'[A-Z][a-z]+ [a-z]', t):
            out[-1] = ['p', out[-1][1] + [(' ', False)] + new, out[-1][2]]
            continue
        m = re.search(r':\s+(?=1\. ?[A-Z])', ''.join(t for t, _ in new))
        out += [[how, before(new, m.end()), page], [how, cut(new, m.end()), page]] if m else [[how, new, page]]
    return out


def body(items):
    """Without the caption. -> (items, the issue)"""
    start = 0
    for n, x in enumerate(items[:30]):
        t = ' '.join(x[1]) if x[0] == 'row' else text(x[1])
        if x[0] != 'row' and (len(t) > 60 and FIRST.match(t) or len(t) > 260) and not CAPTION.search(t[:60]):
            start = n
            break
        if re.fullmatch(r'(?:APPEARANCES?|ISSUES?|FINDINGS? OF FACT|STATEMENT OF .*|PROCEDURAL .*|BACKGROUND)[:.]?', t):
            start = n
            break
    items = shape(plainer(items[start:]), False)
    out = []
    for how, runs, page in items:
        t = text(runs)
        if re.fullmatch(r'[\W_]*|(?:Page )?\d{1,3}', t):
            continue
        out.append(['p' if how == 'h' and len(re.findall(r'[a-z]{2,}', t)) > 5 else how, runs, page])
    issue, on = [], False
    for how, runs, _ in out[:60]:
        t = text(runs)
        m = re.match(r'(?:THE )?ISSUES?(?: PRESENTED| TO BE (?:RESOLVED|DECIDED))?[:.]?\s*(?=$|[A-Z1(])', t)
        if m and not on and (t.isupper() or m.end() > 6):
            on, t = True, t[m.end():]
            if t:
                issue.append(t)
        elif on and (re.match(r"[A-Z][A-Z ,'’&/-]{7,}(?:$|[:.]|\s[A-Z][a-z])", t) or how == 'h' or re.match(r'(?:Based|BASED|Upon|Exhibits?|Witness|For Pet)', t)):
            break
        elif on:
            issue.append(t)
    s = squash(' '.join(issue))
    return out, s if len(s) <= 700 else s[:s.rfind(' ', 0, 700)] + ' …'


GS = re.compile(r"((?:N\. ?C\. ?|North Carolina )?(?:G\. ?S\.|Gen(?:eral|\.) ?Stat(?:utes?|s?\.))(?: ?(?:§§?|[Ss]ections?|[Ss]ecs?\.))? ?)(\d+[A-Z]?-\d+[A-Z]?(?:\.\d+[A-Z]?)?)(?![\w-])")


class Dockets(Links):
    """Links "09 OSP 1234" to that decision, and General Statutes sections to the site's copy."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'\b(\d\d) ?([A-Z]{3} ?\d{3,5})\b', 2005)
        self.by = {}
        for r in rows:
            for no in r['nos']:
                self.by.setdefault(self.norm(no), r['id'])
        self.codes = Statutes('nc')

    norm = staticmethod(lambda s: re.sub(r'(?<=[A-Z])0+', '', re.sub(r'[^0-9A-Z]', '', s.upper())))

    def place(self, a, b):
        return self.by.get(self.norm(a + b))

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark(runs, year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in GS.finditer(p):
                k = self.codes.key(m.group(2))
                if k:
                    out += [p[at:m.start()], ['c:' + k, m.group()]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


def one(r):
    q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
    if not os.path.exists(q):
        return r['id'], None
    old = os.path.exists(q[:-4] + '.ocr.pdf')
    try:
        items, notes, scanned = parse(q[:-4] + '.ocr.pdf' if old else q, 1, old)
        items, issue = body(items)
    except Exception as e:
        print('cannot read', r['id'], type(e).__name__, str(e)[:100], flush=True)
        return r['id'], None
    return r['id'], (items, notes, issue, old or bool(scanned)) if sum(len(text(i[1])) for i in items) > 400 else None


def main():
    check, rows = '--check' in sys.argv, listed()
    as_pdf()
    if not check:
        wv.read_all()
    L, texts, by = Dockets(rows), {}, collections.defaultdict(list)
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 8))
    for r in rows:
        if not got[r['id']]:
            continue
        items, notes, r['issue'], scan = got[r['id']]
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 3 if scan else 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(bool(r.get('issue')) for r in rows), 'with the issue;', sum(t['scan'] > 0 for t in texts.values()), 'read from pictures;',
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:' in json.dumps(t['p']) for t in texts.values()), 'link to the General Statutes')
    if check:
        return rows, texts
    if len(rows) < 1500 or len(texts) < .5 * len(rows):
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
        write(f'v/{y}.json', [[r['id'], caption(r), '', y, r['note'], r['url'], [r['kind'] + (f" · Judge {r['judge']}" if r['judge'] else ''), r.get('issue') or ''], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', cite(r)] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [caption(r), '', r['y'], cite(r)] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/ncoah/')
    else:
        main()
