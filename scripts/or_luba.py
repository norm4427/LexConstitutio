#!/usr/bin/env python3
"""Decisions of Oregon's Land Use Board of Appeals (LUBA), for #/code/state-agency/orluba (docs/app-agency-text.js).

Source: the Board's lists of final opinions and orders, one page a year since 1979 (www.oregon.gov/luba/Pages/<year>-Opinions.aspx),
the PDFs they link, and its list of appellate court cases. robots.txt closes none of it, and the Board's own notice says the
site is "made available for public use". Decisions of a state tribunal are government edicts, free to reuse.

    python scripts/or_luba.py --fetch [--minutes 240]   # the lists, and the words of each new PDF with their places -> data/raw/agency/orluba/
    python scripts/or_luba.py [--check]                 # data/raw/agency/orluba-out/; --check: only read and count
    python scripts/or_luba.py --scan                    # stops when a decision may still print a private address
    python scripts/or_luba.py --upload                  # to R2, agency/orluba/
Runs weekly on GitHub (.github/workflows/or-luba.yml). Needs poppler and tesseract: 1979 to 1989 and most decisions since 2018 are
pictures of pages. The PDFs are not kept, only their words. An id is <year>-<LUBA number>, e.g. 1995-94-222.
"""
import collections, datetime, difflib, gzip, html, io, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

from build_bia import Links, squash, supreme, upload
from build_state_regs import Statutes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'orluba')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'orluba-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'or_luba_checked.txt')
SITE = 'https://www.oregon.gov'
COURTS = '/luba/Docs/Appellate%20Court%20Case%20List%20-%20PUBLIC.pdf'


def get(url):
    for wait in (20, 60, 300, 900, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b''
            raise SystemExit(f'{url}: refused ({e.code}); stopping')
        except OSError:
            if not wait:
                raise
            time.sleep(wait)
        finally:
            time.sleep(1)


# ---------------------------------------------------------------- the lists
LINK = re.compile(r'<a [^>]*href="([^"]*/luba/Docs/(?:Opinions|Orders)/[^"]+\.pdf)"[^>]*>(.*?)</a>(.*?)(?=<a [^>]*href=|</h\d>|</div>|</p>|</li>|<br)', re.S | re.I)
NOS = re.compile(r'\s*((?:19|20)?\d\d-\d{2,3}[A-Z]?(?:(?:\s*[/,&]\s*|\s+and\s+)(?:(?:19|20)?\d\d-)?\d{3}[A-Z]?(?!\d))*(?:,? et\.? ?(?:seq|al)\.?)?)\s*(.*)')
clean = lambda s: squash(re.sub(r'<[^>]+>', '', s).replace('\u200b', '').replace('\xa0', ' '))


KEEP = set('DLCD LCDC ODOT DEQ LLC LLP LP AAA TV USA II III IV PGE BPA ODFW OLCC DOT NE NW SE SW NAACP WPCA MRB LO JK DSL ODF AT&T GTE US NWDA UPRR'.split())


def named(s):
    """KUNZE v CLACKAMAS COUNTY -> Kunze v. Clackamas County"""
    s = re.sub(r'\b[vV]\s*[.,]\s*(?:e\.? |\.)?\s*(?=[A-Z0-9])|\bvs?\.? (?=[A-Z0-9])', 'v. ', s)
    a = re.findall(r"[A-Za-z]{3,}", s)
    if sum(x.isupper() or x[:2] in ('Mc', 'Le', 'De') and x[2:].isupper() for x in a) < .6 * len(a):
        return s

    def word(m):
        w = m.group()
        if w.upper() in KEEP or len(w) == 1 or w == 'v' or re.fullmatch('[BCDFGHJKLMNPQRSTVWXZ]{2,4}', w) and w not in ('MT', 'ST', 'CO', 'MR', 'DR', 'LTD'):
            return w
        if w in ('OF', 'AND', 'THE', 'FOR', 'IN', 'ON', 'BY', 'ET', 'AL', 'TO') and m.start():
            return w.lower()
        return re.sub(r"^(Mc|O'|O’)([a-z])", lambda k: k.group(1) + k.group(2).upper(), w[0] + w[1:].lower())
    return re.sub(r"[A-Za-z]+(?:['’][A-Za-z]+)?", word, s).replace('of the Dalles', 'of The Dalles')


def listed():
    out, seen = {}, {}
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        y = int(f[:4])
        with open(os.path.join(RAW, 'ls', f), encoding='utf-8', errors='replace') as g:
            page = html.unescape(g.read())
        page = re.sub(r'(<a [^>]*href="([^"]+)"[^>]*>[^<]*)</a>((?:<[^a][^>]*>)*)<a [^>]*href="\2"[^>]*>', r'\1\3', page)    # one link cut in two
        for a, t, after in LINK.findall(page):
            url = urllib.parse.quote(urllib.parse.unquote(urllib.parse.urljoin(SITE, a)), safe=':/')
            s = clean(t + ' ' + after)
            m = NOS.match(s)
            if url in seen:
                continue
            c = re.search(r',?\s*(\d{1,3}) Or LUBA (\d{1,4})\s*\((\d{4})\)', s)
            name = squash(re.sub(r'\(?\bUnpublished\)?|\((?:Final )?(?:Order|FO)[^)]*\)?$|,? \d* ?Or LUBA.*', '', m.group(2) if m else s)).strip(' ,;-–')
            name = named(name)
            if not m or not re.search('[A-Za-z]{3}', name):
                print('left out:', y, s[:90], url[-40:], flush=True)
                continue
            nos = re.sub(r'\s*(?:[/,&]|\band\b)\s*', '/', m.group(1))
            first = re.match(r'(?:19|20)?(\d\d-\d+)', nos).group(1)
            k = f"{y}-{first}"
            while k in out:   # a second opinion, or an order on fees, in the same case and year
                k += '.2'
            mm = re.search(r'/(\d\d)-(\d\d)/[^/]*$', url)
            out[k] = seen[url] = {'id': k, 'y': y, 'no': nos, 'name': name, 'rep': f'{c[1]} Or LUBA {c[2]}' if c else '', 'cy': c[3] if c else '', 'unpub': 'npublished' in s,
                                  'month': f'{y}-{mm[1]}' if mm and int(mm[1]) < 13 else '', 'url': url}
    return sorted(out.values(), key=lambda r: (r['y'], r['month'], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'words'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)
    this = datetime.date.today().year
    for y in range(1979, this + 1):
        p = os.path.join(RAW, 'ls', f'{y}.html')
        if not os.path.exists(p) or y >= this - 1:
            d = get(f'{SITE}/luba/Pages/{y}-Opinions.aspx')
            if b'/luba/Docs/Opinions/' not in d:
                print('no list for', y, flush=True)
                continue
            with open(p, 'wb') as f:
                f.write(d)
    d = get(SITE + COURTS)
    if d[:4] == b'%PDF':
        with open(os.path.join(RAW, 'courts.pdf'), 'wb') as f:
            f.write(d)
    rows = [r for r in listed()]
    todo = [r for r in rows if not os.path.exists(words_of(r['id']))]
    print(len(rows), 'decisions listed;', len(todo), 'to read', flush=True)
    if len(rows) < 6500:
        raise SystemExit('fewer decisions than expected: stopping')
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        wait = []
        for n, r in enumerate(todo):
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            b = get(r['url'])
            if b[:1024].find(b'%PDF') < 0:
                print('NO PDF', r['id'], r['url'], flush=True)
                continue
            p = os.path.join(tmp, r['id'] + '.pdf')
            with open(p, 'wb') as f:
                f.write(b)
            wait.append(pool.apply_async(keep, (p, words_of(r['id']))))
            wait = [w for w in wait if not w.ready()]
            while len(wait) > 24:     # do not run ahead of the reading
                time.sleep(1)
                wait = [w for w in wait if not w.ready()]
            if n % 100 == 99:
                print(n + 1, r['id'], flush=True)
        for w in wait:
            w.get()
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


words_of = lambda k: os.path.join(RAW, 'words', k + '.json.gz')


# ---------------------------------------------------------------- the words of a PDF, with their places (a page is 918 wide)
def keep(pdf, out):
    try:
        scan, pages = lift(pdf)
    except Exception as e:
        print('cannot read', os.path.basename(pdf), type(e).__name__, str(e)[:100], flush=True)
        return
    finally:
        if os.path.exists(pdf) and out.startswith(RAW):
            os.remove(pdf)
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump({'scan': scan, 'pages': pages}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


def lift(pdf, pages_=(), typed=False):
    """pages_: the first and last to read, of a volume; else all. typed: use the text a picture of a page carries.
    -> (1 if read from pictures, [[[line, left, top, right, height, size, style, words]]]) style: 1 italic, 2 bold"""
    span = ['-f', str(pages_[0]), '-l', str(pages_[1])] if pages_ else []
    pics = subprocess.run(['pdfimages', '-list', *(span or ['-l', '2']), pdf], capture_output=True).stdout.decode('utf-8', 'replace').splitlines()[2:]
    if not typed and any(int(c[3]) > 1000 and int(c[4]) > 1000 for c in (x.split() for x in pics) if len(c) > 5 and c[3].isdigit() and c[4].isdigit()):
        return 1, ocr(pdf, span)
    x = subprocess.run(['pdftohtml', '-xml', '-i', '-hidden', '-stdout', *span, pdf], capture_output=True, timeout=300).stdout.decode('utf-8', 'replace')
    if len(re.sub(r'<[^>]+>|\s', '', x)) < 200:
        return 1, ocr(pdf, span)
    sizes = {i: int(s) for i, s in re.findall(r'<fontspec id="(\d+)" size="(-?\d+)"', x)}
    pages = []
    for pg in re.findall(r'<page [^>]*>(.*?)</page>', x, re.S):
        items = []
        for top, left, w, h, f, t in re.findall(r'<text top="(-?\d+)" left="(-?\d+)" width="(-?\d+)" height="(-?\d+)" font="(\d+)">(.*?)</text>', pg, re.S):
            s = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ').replace('\xad', '-')
            s = re.sub(r'[\x80-\x9f]', lambda m: m.group().encode('latin-1').decode('cp1252', 'ignore'), s)
            if s.strip():
                items.append([0, int(left), int(top), int(left) + int(w), int(h), sizes.get(f, 0), ('<i>' in t) + 2 * ('<b>' in t), s])
        pages.append(items)
    return 0, pages


def upright(pdf, to, turn):
    from PIL import Image
    subprocess.run(['pdftoppm', '-r', '200', '-gray', pdf, to], check=True, capture_output=True, timeout=600)
    for f in os.listdir(os.path.dirname(to)):
        p = os.path.join(os.path.dirname(to), f)
        with Image.open(p) as im:
            im.rotate(-turn, expand=True).save(p)


def ocr(pdf, span=()):
    pages = []
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm', '-r', '200', '-gray', *span, pdf, os.path.join(d, 'p')], check=True, capture_output=True, timeout=600)
        names, turn = sorted(os.listdir(d)), 0
        for f in [] if span else names[:1]:
            t = subprocess.run(['tesseract', os.path.join(d, f), '-', '--psm', '0'], capture_output=True, timeout=300).stdout.decode('utf-8', 'replace')
            m, sure = re.search(r'Rotate: (\d+)', t), re.search(r'Orientation confidence: ([\d.]+)', t)
            turn = int(m[1]) if m and sure and float(sure[1]) > 4 else 0
        if turn:       # scanned sideways
            for f in names:
                os.remove(os.path.join(d, f))
            upright(pdf, os.path.join(d, 'p'), turn)
        for f in sorted(os.listdir(d)):
            t = subprocess.run(['tesseract', os.path.join(d, f), '-', '--psm', '6', 'tsv'], check=True, capture_output=True, timeout=300, env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout.decode('utf-8', 'replace')
            os.remove(os.path.join(d, f))
            rows, line, at, k = [x.split('\t') for x in t.split('\n')[1:]], None, 0, 0.54
            wide = next((int(c[8]) for c in rows if c[0] == '1'), 1700)
            k = 918 / wide
            items = []
            for c in rows:
                if len(c) < 12 or c[0] != '5' or not c[11].strip():
                    continue
                if (c[2], c[3], c[4]) != line:
                    line, at = (c[2], c[3], c[4]), at + 1
                left, top, w, h = (int(int(c[i]) * k) for i in (6, 7, 8, 9))
                items.append([at, left, top, left + w, h, 0, 0, c[11]])
            pages.append(items)
    return pages


# ---------------------------------------------------------------- lines and paragraphs
text = lambda runs: squash(''.join(t for t, _ in runs))


class Line:
    __slots__ = ('top', 'left', 'right', 'size', 'runs', 'number', 'style', 'text')


SUP = dict(zip('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹'))


def edges(rows, scan, low=112):
    """Where the text of these lines begins, without the numbers down the side."""
    if scan:
        return [i[1][1] for i in rows if len(i) > 6 and re.fullmatch(r'\W?\w{1,3}\W?', i[0][7]) and i[1][1] - i[0][3] > 6] + [i[0][1] for i in rows if len(i) > 6 and i[0][1] > low and not re.fullmatch(r'\W?\d{1,2}\W?', i[0][7])]
    return [i[1] for x in rows for i in x if len(i[7]) > 40 and i[1] > low]


def grouped(items, scan):
    rows = []
    if scan:
        by = collections.OrderedDict()
        for it in items:
            by.setdefault(it[0], []).append(it)
        return [sorted(x, key=lambda i: i[1]) for x in by.values()]
    big = collections.Counter(i[5] for i in items for _ in i[7]).most_common(1)
    small = [i for i in items if re.fullmatch(r'\s*\d{1,2}\s*', i[7]) and i[5] < big[0][0] - 3]     # raised numbers, joined to their line afterwards
    for it in sorted((i for i in items if i not in small), key=lambda i: (i[2] + i[4] / 2, i[1])):
        mid = it[2] + it[4] / 2
        if rows and abs(mid - rows[-1][0]) <= max(5, 0.45 * max(it[4], rows[-1][1])):
            rows[-1][2].append(it)
            if it[4] > rows[-1][1]:
                rows[-1][0], rows[-1][1] = mid, it[4]
        else:
            rows.append([mid, it[4], [it]])
    for it in small:
        near = [r for r in rows if any(abs(i[3] - it[1]) < 9 or abs(it[3] - i[1]) < 9 for i in r[2]) and abs(r[0] - it[2] - it[4] / 2) < 16]
        if near:
            min(near, key=lambda r: abs(r[0] - it[2] - it[4] / 2))[2].append(it)
        else:
            rows.append([it[2] + it[4] / 2, it[4], [it]])
    return [sorted(x[2], key=lambda i: i[1]) for x in sorted(rows, key=lambda r: r[0])]


def begins(pages, scan, low=112):
    """The left edge of the text on each page: the usual one of the decision, moved a little where a page was scanned askew."""
    bins = collections.Counter(round(g / 6) * 6 for rows in pages for g in edges(rows, scan, low))
    usual = min((k for k, v in bins.items() if v + bins[k + 6] >= max(2, .12 * sum(bins.values()))), default=132)
    if usual > 160 and low == 112:      # an order of one page, all of it indented
        usual = 132
    out = []
    for rows in pages:
        near = sorted(g for g in edges(rows, scan, low) if abs(g - usual) < 20)
        out.append(near[len(near) // 2] if len(near) > 1 else usual)
    return out


def lines(rows, scan, margin):
    """The lines of a page without the numbers down its left side; .number says whether a line had one."""
    out = []
    for its in rows:
        L = Line()
        side = [i for i in its if i[3] < margin - 5 and len(i[7].strip()) <= 4]
        its = [i for i in its if i not in side]
        L.number = any(re.search(r'\d', i[7]) for i in side)
        if scan and its and re.fullmatch(r'[^\w"“(*\[§]{1,2}', its[-1][7]) and len(its) > 1 and its[-1][1] - its[-2][3] > 12:   # specks of the scan
            its = its[:-1]
        if not its or scan and re.fullmatch(r'\W{0,3}|\W*[a-zA-Z]{1,2}\W*', ' '.join(i[7] for i in its)):
            continue
        L.size = max(its, key=lambda i: len(i[7]))[5]
        L.top, L.left, L.right = min(i[2] for i in its), its[0][1] - margin, max(i[3] for i in its)
        L.runs, end = [], None
        for i in its:
            t = i[7]
            if not scan and re.fullmatch(r'\s*\d{1,2}\s*', t) and i[5] < L.size - 2 and len(its) > 1:
                t = ''.join(SUP[c] for c in t.strip())
            if L.runs and (scan or i[1] - end > 3) and not L.runs[-1][0].endswith(' '):
                L.runs[-1][0] += ' '
            if L.runs and L.runs[-1][1] == bool(i[6] & 1):
                L.runs[-1][0] += t
            else:
                L.runs.append([t, bool(i[6] & 1)])
            end = i[3]
        L.style = all(i[6] & 2 for i in its) and any(re.search('[A-Za-z]{2}', i[7]) for i in its)
        L.text = squash(''.join(t for t, _ in L.runs))
        if scan:       # a raised number after a word or a stop
            s = re.sub(r'(?<=[a-z][.,;”"])(\d{1,2})(?=\s|$)', lambda m: ''.join(SUP[c] for c in m.group(1)), L.text)
            L.runs, L.text = [[s, False]], s
        out.append(L)
    return out


SECTION = re.compile(r'\W*(?:Syn[ao]psis|Introduction|(?:Procedural |Factual )?Background|Findings? of Facts?|Conclusions? of Law|Discussion|Standard of Review|Analysis|Conclusion|Opinion|O P I N I O N|O R D E R|Order|A D J U D I C A T I O N)\W*', re.I)
PAGE = re.compile(r'\W*Page\s*\w{1,4}\W*|\W*\d{1,3}\W*')
TOP = re.compile(r'BEFORE THE LAND ?USE BOARD ?OF APPEALS', re.I)
CAPS = lambda t: len(re.findall('[A-Z]', t)) > 3 and len(re.findall('[a-z]', t)) <= .12 * len(re.findall('[A-Za-z]', t))
OPEN = re.compile(r'[•o▪] |["“‘\'*(\[]|\d{1,2}[.)] |[A-Za-z][.)] ')
NOTE = re.compile(r'\W?([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2}|\d{1,2})\W?\s*(?=[A-Z“"‘(§*\[]|$)')
MARK = re.compile(r"['‘’`*°,.^|~!]{1,2} ?(?=[A-Z“])")
plain = lambda s: re.sub('[⁰¹²³⁴⁵⁶⁷⁸⁹]', lambda m: str('⁰¹²³⁴⁵⁶⁷⁸⁹'.index(m.group())), s)


WRITER = re.compile(r"(?:Opinion by ([A-Za-z]+)|([A-Z][A-Za-z]+)[.,]{1,2} ?(?:Chief )?(?:Hearings )?(?:Referee|Administrative Law Judge|Board (?:Member|Chair)))[.,]?$")


def paragraphs(doc, pages=None, numbered=True):
    """-> ([[kind, runs, page]], notes) kind: p, q (quotation), h (heading). pages: the lines of each page, when read already;
    numbered: the lines of a page have numbers at the side."""
    scan, out, notes, cur, ends, running = doc['scan'], [], [], None, False, False
    sizes = collections.Counter()
    if pages is None:
        pages = [grouped(x, scan) for x in doc['pages']]
        pages = [lines(x, scan, m) for x, m in zip(pages, begins(pages, scan))]
    for pg in pages:
        for L in pg:
            sizes[L.size] += len(L.text)
    body = sizes.most_common(1)[0][0] if sizes else 0

    def add(target, L):
        if target:
            last = target[-1][0].rstrip()
            target[-1][0] = last[:-1] if (scan or doc.get('join')) and re.search(r'[a-z]-$', last) and re.match('[a-z]', L.text) and not re.search(r'\w-\w+-$', last) else last if last.endswith(('-', '—', '–')) else last + ' '
        for t, i in L.runs:
            if target and target[-1][1] == i:
                target[-1][0] += t
            else:
                target.append([t, i])

    def close():
        nonlocal cur
        if cur:
            x = cur
            inner = all(l > 18 for l in x['lefts'])
            q = inner and (len(x['lefts']) > 1 or bool(re.match(r'["“*]', x['first'])))
            out.append(['h' if x['head'] else 'q' if q else 'p', x['runs'], x['page']])
        cur = None

    def last_note():
        return int(plain(re.match('[⁰¹²³⁴⁵⁶⁷⁸⁹]+', notes[-1][0][0]).group()))

    def note(L, alone):
        want = last_note() + 1 if notes else 1
        m = NOTE.match(L.text)
        n = int(plain(m.group(1))) if m else 0
        if m and not notes and n > 4:     # "3" with its underline reads as 30
            n = 1
        got = m and (n == want or want < n < want + 3 or not notes)
        mark = MARK.match(L.text)
        if not got and scan and alone and mark:   # a small raised number read as a mark
            m, n, got = mark, want, True
        if got:
            notes.append([[''.join(SUP[c] for c in str(n)) + ' ', False]])
            k, rest = m.end(), []
            for t, i in L.runs:
                if k < len(t):
                    rest.append([t[k:].lstrip() if k else t, i])
                k = max(0, k - len(t))
            L.runs = rest
            if rest:
                for t, i in rest:
                    if notes[-1][-1][1] == i:
                        notes[-1][-1][0] += t
                    else:
                        notes[-1].append([t, i])
            return
        if notes:
            add(notes[-1], L)

    for n, pg in enumerate(pages, 1):
        while pg and (PAGE.fullmatch(pg[-1].text) or scan and len(pg[-1].text) < 5):
            pg.pop()
        if numbered and n > 1 and any(TOP.search(L.text) or 'INTEROFFICE MEMO' in L.text for L in pg[:9]):    # another paper bound in after the decision
            break
        if not pg:
            continue
        right = sorted(L.right for L in pg)[int(.85 * len(pg))]
        foot = len(pg)
        if ends or re.fullmatch(r'\W*FOOTNOTES?\W*', pg[0].text) or len(pg) > 1 and re.fullmatch(r'\W*FOOTNOTES?\W*', pg[1].text):
            foot, ends = 0, True
        elif not scan and pg[-1].size <= body - 2:
            while foot and pg[foot - 1].size <= body - 2:
                foot -= 1
        elif sum(L.number for L in pg) > 1:     # the numbers of a page stand beside its text, not beside its notes
            while foot and not pg[foot - 1].number:
                foot -= 1
            want, n0 = (last_note() + 1 if notes else 1), foot
            open_ = notes and running and not re.search(r'[.:;?!”"\')\]]$', text(notes[-1]))
            while foot < len(pg) and not (NOTE.match(pg[foot].text) and want <= int(plain(NOTE.match(pg[foot].text).group(1))) < want + 3 or scan and MARK.match(pg[foot].text) and pg[foot].left > 9):
                foot += 1
            if open_:
                foot = n0
        elif not numbered:
            gaps = [b.top - a.top for a, b in zip(pg, pg[1:])]
            usual, want = (sorted(gaps)[int(.6 * len(gaps))] if gaps else 36), (last_note() + 1 if notes else 1)
            for i in range(1, len(pg)):
                if doc.get('marks') and not (re.match(r'\W*\d{1,2} ?/', pg[i].text) or pg[i].size < body or re.search(r'(?<=[\w.,;)”"’])\s?(?:%d ?/|%s)' % (want, ''.join(SUP[x] for x in str(want))), ' '.join(x.text for x in pg[:i]))):
                    continue
                m = re.match(r"['‘“*]{0,2}([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2}|\d{1,2})[/’'°]? ?(?=[A-Z“\"‘(§*\[])", pg[i].text)
                if m and want <= int(plain(m.group(1))) < want + 3 and pg[i].top > 300 and (gaps[i - 1] > 1.2 * usual or usual > 27 and (i + 1 < len(pg) and gaps[i] < .8 * usual or i + 1 == len(pg))):
                    foot = i
                    break
        running = foot < len(pg)
        low = pg[foot:]
        steps = sorted(b.top - a.top for a, b in zip(pg[:foot], pg[1:foot]) if b.top > a.top)
        wide = steps[int(.75 * len(steps))] if steps else 36
        prev = None
        for L in pg[:foot]:
            t, gap = L.text, L.top - prev.top if prev else 0
            tight = prev is not None and gap < .74 * wide or wide < 27 and gap < 27
            middle = L.left > 90 and L.right < right - 90 and abs((L.left * 2 + L.right - (L.right - (L.right - L.left))) / 2) >= 0
            head = not numbered and SECTION.fullmatch(t) is not None or CAPS(t) and len(t) < 160 and not re.match(r'["“*]', t) or L.style and len(t) < 160 or bool(re.fullmatch(r'(?:[A-Z]|[IVX]{1,4}|\d{1,2})\. +(?:[A-Z][\w’\'-]*[ ,/&]*(?:(?:of|the|and|to|in|for|on|a|or|with|by|from)[ ,]+)*){1,12}', t)) and L.right < right - 60
            if head and not L.style and cur and not cur['head'] and prev is not None and prev.right > right - 110 and not re.search(r'[.:;?!”"\')\]⁰¹²³⁴⁵⁶⁷⁸⁹]$', prev.text):
                head = False      # the end of a sentence that is all capitals and numbers
            if head and not numbered and t.startswith('IT IS '):
                head = False
            if cur and head and cur['head']:
                add(cur['runs'], L)
                prev = L
                continue
            mine = WRITER.match(t) is not None
            new = cur is None or head or cur['head'] or mine or cur['mine']
            if not new:
                last = squash(''.join(x for x, _ in cur['runs'][-2:]))[-2:]
                done = re.search(r'[.:;?!”"\')\]⁰¹²³⁴⁵⁶⁷⁸⁹]$', last) is not None
                if prev is None:      # over the page
                    new = L.left > 25 and done and not (min(cur['lefts']) > 18 and not OPEN.match(t)) or not numbered and done and re.match(r'\d{1,2}[.)] +[A-Z“"]', t) is not None
                else:
                    a, b = cur['lefts'][-1], L.left
                    if len(cur['lefts']) == 1:
                        new = b < a - (80 if numbered else 130) or a <= 18 < b - 12 or b - a > 14 and not (tight or cur['tight']) or a > 18 and b > 18 and not tight and gap > 25 and (done or OPEN.match(t) is not None) or prev.right < right - 130 and done
                    else:
                        new = cur['gap'] and gap > 1.45 * cur['gap'] and (done or OPEN.match(t)) or b > cur['lefts'][-1] + 14 or b < cur['lefts'][-1] - 14 or min(cur['lefts']) > 18 and tight is False and cur['tight'] or prev.right < right - 200 and done
            if new and not numbered and not head and prev is not None and not cur['head'] and prev.right > right - 130 and re.search(r'[A-Za-z,;]$', prev.text) and not OPEN.match(t.lstrip('(')):
                new = False     # the sentence goes on, whatever the indent
            if not new and not numbered and prev is not None and re.match(r'(?:\d{1,2}|[a-z])[.)] +[A-Z“"]', t) and re.search(r'[.;:?]$|\b(?:and|or)$', prev.text):
                new = True      # the next of a numbered list
            if new:
                close()
                cur = {'runs': [], 'lefts': [], 'page': n, 'head': head, 'first': t, 'tight': False, 'mine': mine, 'gap': 0}
            elif prev is not None and tight:
                cur['tight'] = True
            if not new and prev is not None and gap > 9:
                cur['gap'] = min(cur['gap'] or gap, gap)
            add(cur['runs'], L)
            cur['lefts'].append(L.left)
            prev = L
        for i, L in enumerate(low):
            if re.fullmatch(r'\W*FOOTNOTES?\W*', L.text):
                continue
            note(L, i == 0 or L.left > 25 or low[i - 1].right < right - 100)
    close()
    return out, [x for x in notes if squash(''.join(t for t, _ in x[0:]))[2:]]


# ---------------------------------------------------------------- what the caption says
MEMBERS = 'Reynolds Cox Bagg DuBay Kressel Holstun Sherton Kellington Livingston Gustafson Hanna Briggs Bassham Davies Ryan Rudd Zamudio Wilson'.split()
WHAT = r'AFFIRMED|REMANDED|REVERSED|DISMISSED|TRANSFERRED|DENIED|GRANTED|INVALIDATED|VACATED|STAYED'
RESULT = re.compile(r'\b((?:APPEALS? |MOTIONS? |STAY |PETITION )?(?:' + WHAT + r')(?:(?: IN PART|[,;/]| AND| OR| REMANDED| REVERSED| AFFIRMED| DISMISSED| DENIED| GRANTED)*(?: ?IN PART)?)?)\W{0,3}(?:.{0,24}?(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d\d)\b)?', re.I)


def about(items, r):
    """-> (items of the opinion with the appearances, author, outcome, day, what the case is about)"""
    n = next((i for i, x in enumerate(items[:40]) if re.match(r'(?:\W*\d* )?(?:(?:Cross-)?Appeal|On (?:appeal|review|remand|reconsideration)|Petition for Review)\b.{0,30}\b(?:from|of|by)\b', text(x[1]), re.I)), None)
    out, by, what, day, nature, on = [], '', '', '', [], False
    if n is None:     # an order: its text begins after the caption
        n = next((i for i, x in enumerate(items[:40]) if x[0] != 'h' and len(re.findall(r'\b[a-z]{2,}\b', text(x[1]))) > 9), 0)
    for how, runs, page in items[n:]:
        t = text(runs)
        if page <= 4 and not what:
            m = RESULT.search(t) if len(t) < 90 and not re.search(r'\b(?:is|are|was|were|the)\b', t) else None
            if m:
                what = re.sub(r'\s*\bAND\b\s*', ' and ', squash(m.group(1)).strip(' ,;/').capitalize(), flags=re.I)
                if m.group(4):
                    y = int(m.group(4)) if len(m.group(4)) == 4 else 1900 + int(m.group(4)) + (100 if int(m.group(4)) < 70 else 0)
                    d = f'{y}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
                    if d[:7] == r['month'] or d[:4] == str(r['y']) and not r['month']:
                        try:
                            datetime.date.fromisoformat(d)
                            day = d
                        except ValueError:
                            pass
                if len(t) - len(m.group()) < 25:
                    continue
        if page <= 4:
            if re.match(r'You are entitled to judicial review', t) or re.match(r'(?:Judicial review is governed|provisions of ORS 197\.8|governed by the prov|1979, ch 772|197\.8\d\d\W*$)', t) and len(t) < 260:
                continue
            m = WRITER.match(t)
            if not by and m:
                k = difflib.get_close_matches((m.group(1) or m.group(2)).capitalize().replace('Dubay', 'DuBay'), MEMBERS, 1, .75)
                if k:
                    by = k[0]
                    continue
        if how == 'h' and re.match(r'(?:NATURE OF (?:THE )?(?:DECISION|PROCEEDING|APPEAL)|INTRODUCTION)', t, re.I):
            on = True
        elif on and how == 'h':
            on = False
        elif on and len(' '.join(nature)) < 420:
            nature.append(t)
        out.append([how, runs, page])
    s = ' '.join(nature)
    s = re.sub('[⁰¹²³⁴⁵⁶⁷⁸⁹]', '', s)
    return out, by, what, day, s if len(s) <= 600 else s[:s.rfind(' ', 0, 600)] + ' …'


# ---------------------------------------------------------------- private addresses
DIR = r'(?:[NSEW]\.? ?[NSEW]?\.?|North|South|East|West|North(?:east|west)|South(?:east|west))'
KIND = r'(?:Streets?|St|Roads?|Rd|Drives?|Dr|Lanes?|Ln|Avenues?|Ave?|Courts?|Ct|Circle|Cir|Boulevard|Blvd|Way|Place|Pl|Highway|Hwy|Trail|Trl|Parkway|Pkwy|Terrace|Ter|Loop|Alley|Crescent|View|Ridge|Hill|Row|Square|Run|Path|Plaza)'
WORD = r"(?:[A-Z][\w’'.-]*|\d{1,3}(?:st|nd|rd|th)|of|the|de|la)"
AT = r'(?<![\w.,$§/:#–-])'
HOUSE = re.compile(AT + r'(\d{1,6}(?:-?[A-Z])?(?:(?:-| and | & |, |, and |/)\d{2,6}[A-Z]?)*)(?=,? (?!the |of |de |la )(?:' + DIR + r' )?(?:' + WORD + r' ){1,4}?' + KIND + r'\b(?!\. ?\d(?!\d?(?:st|nd|rd|th)\b))|,? ' + DIR + r' (?:\d{1,3}(?:st|nd|rd|th)|(?:' + WORD + r' ?){1,2})\b|,? (?:Old )?(?:Highway|Hwy\.?|U\.?S\.? (?:Highway )?|State Highway|Route) ?\d+\b)')
POST = re.compile(r'\bP\.? ?O\.? ?(?:Box|Drawer) ?\d+|\bPost Office Box \d+|\b(?:Rural )?(?:Route|Rt\.?|RR|R\.R\.|Star Route|HCR?) ?#?\d+,? Box \d+\w*|\bBox \d{2,5}\w?(?=,)')
ZIP = re.compile(r'(?<=Oregon )97\d{3}(?:-\d{4})?|(?<=Oregon, )97\d{3}(?:-\d{4})?|(?<=OR )97\d{3}(?:-\d{4})?|(?<=OR\. )97\d{3}(?:-\d{4})?|(?<=O[Rr] )97\d{3}(?:-\d{4})?|(?<=O[Rr]\. )97\d{3}(?:-\d{4})?|(?<=Ore )97\d{3}(?:-\d{4})?|(?<=OR, )97\d{3}(?:-\d{4})?')
PHONE = re.compile(r'\(?\b(?:503|541|458|971|360|1-800|800)\)?[ .-]{1,2}\d{3}[ .-]\d{4}\b|(?<=[Tt]elephone )\d{3}-\d{4}\b')
MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]*\w')
DWELL = re.compile(r"(?:\b(?:resid(?:es?|ed|ing|ence)|lives?|lived|living|home|house|dwelling|addresse?s?d?|located|property|situs|premises)\b[^.;\d]{0,40}?\b(?:at|is|of|as|to|:) )(\d{2,6}[A-Z]?)(?= (?:[NSEW]\.? ?[NSEW]?\.? )?[A-Z][a-z])")
FALSE = re.compile(r"\d+[a-z]*-\d+[a-z]*,? (?:C\.? ?)?G\.? ?S\b|[1-6]?\d{1,2},? U\. ?S\.,? \d+|\S+,? (?:Pa\b|The\b|EHB|D\. ?& ?C|January|February|March|April|May|June|July|August|September|October|November|December|Or\b|Or\.|Oregon (?:Laws|LUBA|App)|LUBA|OLCC|P2d|P3d|US\b|U\.? ?S\.? (?:Supreme|Court|C)|F\b|F\.|Wash|Cal|Friends|S\. ?Ct|L\. ?Ed|NW2d|SW2d|SE2d|NE2d|Supreme|Record|Petition|Ordinance|Goal|Board|Council|Metro|ORS|OAR|Act|Plan)\b")
BEFORE = re.compile(r"(?:\b(?:Or|App|Codes?|LUBA|P[23]d|US|F[23]d|Supp|ORS|OAR|Goals?|Policy|Policies|[Ss]ections?|[Cc]hapter|ch|[Pp]ages?|pp?|at|No|Nos|Lots?|Records?|Rec|[Ee]xhibits?|Ordinance|[Pp]arcels?|[Hh]ighways?|Hwy|Route|I|Interstate|SR|OR|[Ff]igures?|[Tt]able|[Ii]tems?|[Pp]hase|[Ss]tep|[Nn]umber|[Cc]onditions?|[Cc]riteri(?:on|a)|[Tt]rips|[Zz]ones?|Zoning|[Aa]ssignments?|[Pp]aragraphs?|[Nn]otes?|[Bb]rief|[Rr]eview|Response|Tr|Transcript|Ex|App)\.? ?(?:\d+[-–/]?\d*,? ?(?:and |to |, )?)*)$")
YEARS = re.compile(r'(?:19|20)\d\d')
DATE = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Township|Range|Section|Scenario|Alternative|Suite|T|R)\.? $')
ODD = re.compile(r'(?:(?<=\.\.\.)|(?<=[#§:_])(?=\d{3})|(?<=\bNo\. \d )|(?<=\bNo\. \d{3} )|(?<=\bNo\. \d{4}, )|(?<=\bNo\. \d{5}, )|(?<=…)|(?<=(?:19|20)\d\d, )|(?<=\bbetween )|(?<= 19\d\d at )|(?<= 20\d\d at )|(?<=\bat No\. )|(?<=[ ,][.,-])(?=\d{2})|(?<![\w.,$§/:#–-])(?=\d{1,4} and \d)|(?<![\w.,$§/:#–-])(?=\d+ ?[/&]))(\d{1,6}[A-Z]?(?:(?: ?[/&] ?| and )\d{1,6}(?:\.\d+)?)?)(?=,? (?:' + DIR + r' )?(?:' + WORD + r' ){1,3}?(?:Street|St\.?|Road|Rd\.?|Avenue|Ave\.?|Drive|Dr\.|Lane|Ln\.?|Circle|Place|Terrace|Boulevard|Blvd\.?|Highway\b(?! \d))(?![\w.]*\d))')
UNITNO = re.compile(r'(?<=#)(\d{1,5})(?= (?:' + WORD + r' ){1,2}(?:Court|Ct|Street|Road|Avenue|Drive|Lane|Circle|Place)\b)')
BLOCK = re.compile(r'\d{2,6} [Bb]lock')


def private(t, zips=ZIP, phones=PHONE, more=None, suspect=None):
    """The places in a passage that give a house number, a box, a postcode, a telephone number or an e-mail address: [(start, end, what is said instead)]"""
    out = []
    for rx, say in ((POST, '[box left out]'), (more, '[number left out]'), (zips, ''), (phones, '[telephone number left out]'), (MAIL, '[e-mail address left out]')):
        if not rx:
            continue
        out += [(m.start(), m.end(), say) for m in rx.finditer(t)]
    for rx in (HOUSE, DWELL):
        for m in rx.finditer(t):
            a, b = m.span(1)
            near, rest = t[max(0, a - 40):a], t[a:b + 60]
            if FALSE.match(rest) or BLOCK.match(rest) or DATE.search(near):
                continue
            home = rx is DWELL
            street = re.search(r'\bat $', near) and (re.search(r'[A-Z][a-z]+ \d\d?, \d{4},? at $', near) or not re.search(r'(?:\d,?|\b(?:op|[Rr]ecord|[Ss]upra|[Ii]d|[Ii]bid|[Tt]r|[Bb]rief|[Pp]etition|[Rr]ev(?:iew)?|[Rr]esponse|EHB|LUBA)\b[.,]*) at $', near))
            if not home and (BEFORE.search(near) and not street and not re.search(r'\b(?:located|situated|lives?|resid\w+|address(?:ed|es)?|property|home|house|dwelling|residence|site|premises|restaurant|store|building|mailed|sent|delivered)\b[^.;]{0,20}\bat $', near) or
                             YEARS.fullmatch(m.group(1)) and re.search(r'(?:\b(?:[Ii]n|[Ss]ince|[Bb]y|[Uu]ntil|the|of|and|or|from|to|[Dd]uring|[Aa]fter|[Bb]efore|its|a|county|city)|\d,|[a-z]’s) $', near)):
                continue
            if YEARS.fullmatch(m.group(1)) and home and re.match(r'\S+ (?:[A-Z][a-z]+ )?(?:Plan|Code|Act|Comprehensive)', rest):
                continue
            out.append((a, b, '[number left out]'))
    out += [(*m.span(1), '[number left out]') for rx in (ODD, UNITNO) for m in rx.finditer(t)]      # after dots or a date, two numbers, or "#2 Caddy Court"
    for m in (suspect or SUSPECT).finditer(t):       # a number before a town and the state: in a list of lawyers a suite or a page, elsewhere a house
        n = re.search(r'\d+(?:-\d{4})?[A-Z]?\b', m.group())
        if n and not FALSE.match(m.group()) and not YEARS.fullmatch(n.group()) and not re.match(r'\d+,? (?:In |(?:[A-Z]\w+ ){1,2}County\b)', m.group()):
            out.append((m.start() + n.start(), m.start() + n.end(), '[number left out]'))
    out.sort()
    keep_, end = [], -1
    for x in out:
        if x[0] >= end:
            keep_.append(x)
            end = x[1]
    return keep_


def quiet(runs, after='', *local):
    """The runs without private addresses. after: the start of the next paragraph, where an address may run on."""
    whole = ''
    for x in (runs := [list(x) for x in runs]):       # two spaces would hide a street from its number
        x[0] = re.sub(r'\s+', ' ', x[0])
        x[0] = x[0].lstrip() if whole.endswith(' ') else x[0]
        whole = x[0] or whole
    for _ in range(30):      # taking one number out can bring another into view
        flat = ''.join(t for t, _ in runs)
        spans = [x for x in private(flat + (' ' * (not flat.endswith(' ')) + re.sub(r'\s+', ' ', after[:80]).lstrip() if after else ''), *local) if x[0] < len(flat)]
        spans = spans or private(flat, *local)      # and by itself: the next paragraph's number can hide a street's end
        if not spans:
            break
        for a, b, say in reversed(spans):
            pos, new = 0, []
            for t, i in runs:
                s, e = max(a - pos, 0), min(b - pos, len(t))
                new.append([t[:s] + (say if a >= pos else '') + t[e:] if s < e else t, i])
                pos += len(t)
            runs = new
    return runs


SUSPECT = re.compile(AT + r"(?<!Suite )\d{2,6}[A-Z]?,? (?:[NSEW]\.? ?[NSEW]?\.? )?[A-Z][a-z]\w*(?: [A-Z][a-z]\w*){0,3}(?:,? (?:in )?[A-Z][a-z]+)?,? (?:Oregon|OR)\b(?! (?:LUBA|App|Laws|Admin))|\b(?:resid(?:es?|ed|ing)|lives?|lived) (?:at|on) \d+|97\d{3}(?:-\d{4})?\b(?=\W*$)|(?<=Oregon )97\d{3}")


def left(t, *local):
    """What still looks like an address after quiet(): stops the weekly job until a person has read it."""
    return [t[max(0, a - 30):b + 40] for a, b, _ in private(t, *local)] + [m.group() for m in SUSPECT.finditer(t) if not FALSE.match(m.group())]


# ---------------------------------------------------------------- the courts
CODES = {'AFF': 'affirmed', 'AWO': 'affirmed without opinion', 'APC': 'affirmed', 'ANM': 'affirmed by nonprecedential opinion', 'R&R': 'reversed and remanded', 'REV': 'reversed', 'RPC': 'reversed', 'REM': 'remanded',
         'RNM': 'reversed and remanded by nonprecedential opinion', 'DIS': 'dismissed', 'DNM': 'dismissed by nonprecedential opinion', 'RDN': 'review denied', 'RAL': 'review allowed', 'VAC': 'judgment vacated', 'CDN': 'review denied',
         'ADH': 'opinion adhered to', 'MOD': 'modified', 'MPC': 'modified', 'CLR': 'clarified', 'TRA': 'transferred', 'ALL': 'motion allowed'}
CHIP = {'R&R': 'reversed and remanded', 'REV': 'reversed', 'RPC': 'reversed', 'RNM': 'reversed and remanded', 'VAC': 'vacated', 'AFF': 'affirmed on appeal', 'AWO': 'affirmed on appeal', 'APC': 'affirmed on appeal', 'ANM': 'affirmed on appeal'}


def reviews(rows):
    """{id: ([sentences], [chips])} from the Board's list: under each case the newest ruling comes first, each court's above the decision it reviewed."""
    t = subprocess.run(['pdftotext', '-layout', os.path.join(RAW, 'courts.pdf'), '-'], capture_output=True).stdout.decode('utf-8', 'replace').replace('\f', '\n')
    rep = {r['rep']: r['id'] for r in rows if r['rep']}
    no = collections.defaultdict(list)
    for r in rows:
        for x in numbers(r['no']):
            no[x].append(r)
    out, above = {}, []
    for l in t.split('\n'):
        m = re.match(r'\s{8,}(\S.*?)(?:\s{3,}([A-Z&]{3}(?:/[A-Z&]{3})*))?\s*$', l)
        if not m:
            continue
        s, codes = re.sub(r'\(l(?=9\d\d\))', '(1', squash(m.group(1))), (m.group(2) or '').split('/')
        if re.search(r'LUBA', s):
            c, k = re.search(r'(\d+) Or LUBA (\d+)', s), None
            if c:
                k = rep.get(f'{c[1]} Or LUBA {c[2]}')
            d = re.search(r'\((\w{3})\w*\.? \d{1,2}, (\d{4})\)', s)
            n = re.search(r'LUBA Nos?\.? ?((?:\d\d|\d{4})-\d{3})', s)
            if not k and n and d and not c:
                hits = [r['id'] for r in no.get(short(n[1]), []) if str(r['y']) == d[2]]
                k = hits[0] if len(hits) == 1 else None
            if k and above:
                out[k] = (above[:], [])
            above = []
        elif re.match(r'(?:\d+ (?:Or|US)\b|A\d{6})', s) and codes[0] in CODES:
            court = 'U.S. Supreme Court' if re.match(r'\d+ US\b', s) else 'Oregon Supreme Court' if re.match(r'\d+ Or \d', s) else 'Oregon Court of Appeals'
            above.append((court, s, codes))
        elif re.search(r' v\.? | v$|^In re', s) and not codes[0]:
            above = []
    res = {}
    for k, (rs, _) in out.items():
        said, chip = [], ''
        for court, s, codes in reversed(rs):
            said.append(f"{court}, {s}: " + ', '.join(CODES.get(c, c) for c in codes))
            x = next((CHIP[c] for c in codes if c in CHIP), '')
            if x:
                chip = 'affirmed in part on appeal' if len({CHIP.get(c, c)[:4] for c in codes if c in CHIP}) > 1 else x
        res[k] = (said, [chip] if chip else [])
    return res


short = lambda n: re.sub(r'^(?:19|20)(?=\d\d-)', '', n)


def numbers(s):
    """"2005-178/2006-002" or "92-213/214" -> 05-178, 06-002 ..."""
    out, y = [], ''
    for x in re.findall(r'(?:(?:19|20)?(\d\d)-)?(\d{3})', s):
        y = x[0] or y
        out.append(f'{y}-{x[1]}')
    return out


ORS = re.compile(r'(\bORS )(\d{1,3}[A-Z]?\.\d{3})\b(?!\d)')
OWN = re.compile(r'\bLUBA Nos?\. ?((?:19|20)?\d\d-\d{3})')


class Board(Links):
    """Links "28 Or LUBA 561" and "LUBA No. 94-222" to the decision, and the sections of the Oregon Revised Statutes the site has."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'(\d{1,3}) Or LUBA (\d{1,4})', 2005)
        for r in rows:
            m = re.match(r'(\d+) Or LUBA (\d+)', r['rep'])
            if m:
                self.start[int(m[1])].append((int(m[2]), r['id']))
        for v in self.start:
            self.start[v].sort()
        self.no = collections.defaultdict(list)
        for r in rows:
            for x in numbers(r['no']):
                self.no[x].append(r['id'])
        try:
            self.codes = Statutes('or')
        except (KeyError, urllib.error.URLError) as e:
            print('no Oregon statutes to link:', e, flush=True)
            self.codes = None

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark([(t, i) for t, i in runs], year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in sorted([*ORS.finditer(p), *OWN.finditer(p)], key=lambda m: m.start()):
                if m.re is OWN:
                    hit = [x for x in self.no.get(short(m.group(1)), []) if x != here and int(x[:4]) <= year]
                    to = 'n:' + hit[0] if len(hit) == 1 else None
                    if to:
                        cited.append(hit[0])
                else:
                    k = self.codes and self.codes.key(m.group(2))
                    to = 'c:' + k if k else None
                if to:
                    out += [p[at:m.start()], [to, m.group()]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


# ---------------------------------------------------------------- build
def one(r):
    p = words_of(r['id'])
    if not os.path.exists(p):
        return r['id'], None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        doc = json.load(f)
    items, notes = paragraphs(doc)
    items, by, what, day, nature = about(items, r)
    flat = [text(x[1]) for x in items]
    items = [[x[0], quiet(x[1], flat[n + 1] if n + 1 < len(flat) else ''), x[2]] for n, x in enumerate(items)]
    notes = [quiet(x) for x in notes]
    nature = squash(''.join(t for t, _ in quiet([[nature, False]])))
    return r['id'], (items, notes, by, what, day, nature, doc['scan']) if sum(len(text(x[1])) for x in items) > 150 else None


cite = lambda r: r['rep'] or f"LUBA No{'s' if '/' in r['no'] else ''}. {r['no']}"


def build(rows):
    L, texts, by, info = Board(rows), {}, collections.defaultdict(list), {}
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    past = reviews(rows)
    for r in rows:
        r['name'] = squash(''.join(t for t, _ in quiet([[r['name'], False]])))
        if not got[r['id']]:
            continue
        items, notes, *info[r['id']], scan = got[r['id']]
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': [c for c in dict.fromkeys(cited) if c != r['id']], 'scan': 3 if scan else 0, 'later': past.get(r['id'], ([], []))[0]}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(t['scan'] > 0 for t in texts.values()), 'from pictures;', *(f'{sum(bool(x[n]) for x in info.values())} {w};' for n, w in enumerate(('with the author', 'with the outcome', 'with the day', 'described'))),
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:or' in json.dumps(t['p']) for t in texts.values()), 'link to the statutes;', len(past), 'reviewed by a court', flush=True)
    return texts, by, info, past


def main():
    rows = listed()
    texts, by, info, past = build(rows)
    if '--check' in sys.argv:
        return rows, texts, info
    if len(rows) < 6500 or len(texts) < 400:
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
        out = []
        for r in rs:
            who, what, day, nature = info.get(r['id']) or ('', '', '', '')
            note = ' · '.join(x for x in ('' if not r['rep'] else f"LUBA No{'s' if '/' in r['no'] else ''}. {r['no']}", what, 'Unpublished' if r['unpub'] else '') if x)
            out.append([r['id'], r['name'], who, y, note, r['url'], ['', nature], [[c, ''] for c in past.get(r['id'], ([], []))[1]], len(by[r['id']]), 1 if r['id'] in texts else 0, day, '', '', cite(r)])
        write(f'v/{y}.json', out)
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], cite(r)] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


def scan(out=OUT, read=READ, left=left):
    """Reads what was written. The log of the job is public, so only the numbers of decisions are printed."""
    say = lambda p: p if isinstance(p, str) else p[1]
    ok, bad = set(), {}
    if os.path.exists(read):
        with open(read) as f:
            ok = set(f.read().split())
    for f in sorted(os.listdir(os.path.join(out, 'tx'))):
        with open(os.path.join(out, 'tx', f), encoding='utf-8') as g:
            t = json.load(g)
        ps = [''.join(say(p) for p in x[1]) for x in t['p']] + [''.join(say(p) for p in x) for x in t['f']]
        bad[f[:-5]] = [y for x in ps for y in left(x)] + [y for a, b in zip(ps, ps[1:]) for y in left(a[-60:] + ' ' + b[:60])]
    for f in os.listdir(os.path.join(out, 'v')):
        with open(os.path.join(out, 'v', f), encoding='utf-8') as g:
            for r in json.load(g):
                bad[r[0]] = bad.get(r[0], []) + left(r[1]) + left(r[6][1])
    bad = {k: v for k, v in bad.items() if v and k not in ok}
    print(len(bad), 'decisions may still print an address:', ' '.join(sorted(bad)), flush=True)
    if '--show' in sys.argv:       # by hand only, never in the public job
        for k, v in bad.items():
            print(k, v)
    if bad:
        raise SystemExit(1)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        scan()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/orluba/')
    else:
        main()
