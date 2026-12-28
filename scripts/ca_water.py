#!/usr/bin/env python3
"""Decisions and orders of California's State Water Resources Control Board (#/code/state-agency/cawater, docs/app-agency-text.js).

Source: the Board's lists of water rights decisions (since 1924), water rights orders, water quality orders and drinking water orders, and
the PDF each entry links to (www.waterboards.ca.gov). robots.txt closes none of it, and the site's conditions of use call its
information public domain. Left out: general permits and the routine closing of cleaned-up fuel tank cases, which decide no dispute.

    python scripts/ca_water.py --fetch [--minutes N]   # lists and words into data/raw/agency/cawater/, resumes where it stopped
    python scripts/ca_water.py [--check]               # data/raw/agency/cawater-out/; --check: only read and count
    python scripts/ca_water.py --scan                  # stops when a decision may still print a private address
    python scripts/ca_water.py --upload                # to R2, agency/cawater/
Runs weekly on GitHub (.github/workflows/ca-water.yml). Most PDFs are pictures of typed pages, read by tesseract; only their words are kept.
Ids: d1600 (Decision 1600), wr-2009-0061, wq-85-7, dw-2023-0001-exec. The year is in names.json, because the numbers don't always say it.
"""
import collections, datetime, gzip, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time
from urllib.parse import quote, urljoin

import or_luba as luba
from build_bia import Links, squash, supreme, upload
from build_state_regs import Statutes
from ca_tax_appeals import PHONE, ZIP, left, named as cased, quiet
from ct_foi import store
from or_luba import get, text
from pa_ehb import margins

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'cawater')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'cawater-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ca_water_checked.txt')
SITE = 'https://www.waterboards.ca.gov'
PAUSE = 1.5
RIGHTS, OTHER = SITE + '/waterrights/board_decisions/adopted_orders/', SITE + '/board_decisions/adopted_orders/'
LISTS = {'d': (RIGHTS + 'decisions/', r'd\d{4}_d\d{4}\.s?html'), 'wr': (RIGHTS + 'orders/', r'wro[a-z0-9]*\.s?html'),
         'wq': (OTHER + 'water_quality/', r'wqo[a-z0-9]*\.s?html'), 'dw': (OTHER + 'drinking_water/', r'dwo[a-z0-9]*\.s?html')}
KIND = {'d': 'Water rights decision', 'wr': 'Water rights order', 'wq': 'Water quality order', 'dw': 'Drinking water order'}
# Orders signed by the staff under delegated power. The Board counts only its own decisions as precedent.
STAFF = {'DWR': 'by the Division of Water Rights', 'EXEC': 'by the Executive Director', 'OE': 'by the Office of Enforcement', 'UST': 'on the fuel tank cleanup fund', 'DWM': 'by the Division of Water Rights', 'DDW': 'by the Division of Drinking Water'}
words_of = lambda k: os.path.join(RAW, 'words', k + '.json.gz')


# ---------------------------------------------------------------- the lists
clean = lambda h: squash(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<!--.*?-->', '', h))).replace('\xa0', ' ').replace("\\'", "'"))
LINK = re.compile(r'(?is)<a\b[^>]*?href\s*=\s*("[^"]*"|[^\s>]+)[^>]*>(.*?)</a>')
NUMBER = re.compile(r'(?:(?:WRO?|WQO?|DWO?|DDW)[ -]*)?((?:19|20)?\d\d)\s*-\s*(\d{1,4}[A-Z]?|WRD ?\d+)(?:\s*[-_ ]\s*(DWR|EXEC|UST|OE|DWQ|DWM|DDW|CWP|CO)\b)?', re.I)
WHEN = re.compile(r'(\d{1,2})[/-](\d{1,2})[/-]((?:19|20)?\d\d)|(' + luba.DATE.pattern[luba.DATE.pattern.index('January'):luba.DATE.pattern.index('|Township')] + r')\.? (\d{1,2}), ?(\d{4})')
SKIP = re.compile(r'\bcase closure pursuant\b|\bgeneral\b.{0,60}\b(?:permit|order|requirements)\b|\bstatewide\b|National Pollutant Discharge Elimination System (?:\(NPDES\) )?Permit for', re.I)
MONTHS = 'January February March April May June July August September October November December'.split()


def dated(m):
    try:
        if m[4]:
            return datetime.date(int(m[6]), MONTHS.index(m[4].title()) + 1, int(m[5])).isoformat()
        y = int(m[3])
        return datetime.date(y if y > 99 else 1900 + y if y > 50 else 2000 + y, int(m[1]), int(m[2])).isoformat()
    except ValueError:
        return ''


def named(s):
    s = re.sub(r'^\W*(?:in the matters? of (?:the )?|order (?=in the matter))+', '', s, flags=re.I)
    s = re.sub(r"[\s.,-]*(?:Our File|SWRCB/OCC|OCC|SWRCB)\b[^.]*(?:File|No)\b.*$|(?<=.) Order No\. WQ [\d-]+(?= )", '', s)
    s = re.sub(r'(?<=\d)[l|O](?=[\dO ])|(?<=[a-z])l(?=\d)', lambda m: '0' if m.group() == 'O' else '1', s)
    if len(re.findall('[A-Z]', s)) > .7 * len(re.findall('[A-Za-z]', s) or 'x'):
        s = cased(s)
    s = re.sub(r'(?<= of )[a-z]+(?= to appropriate)', lambda m: m.group().title(), re.sub(r'\b(of|the|by)(?=[A-Z][a-z])', r'\1 ', s))
    s = re.sub(r'\.\.$', '.', s[:1].upper() + s[1:])
    s = s[:-1] if s.endswith('.') and not re.search(r'\b(?:Inc|Co|Ltd|Corp|Assn|al|Jr|Sr|Dist)\.$', s) else s
    return s[:s.rfind(' ', 0, 260)] + ' …' if len(s) > 260 else s


def listed():
    """[{id, no, kind, staff, y, day, name, url}], each file once"""
    out, files, left_out = {}, {}, collections.Counter()
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        kind = f.split('=')[0]
        with open(os.path.join(RAW, 'ls', f), encoding='utf-8', errors='replace') as g:
            h = g.read()
        h = re.split(r'\(Page last updated|Back to Top|<script', h[h.find('<h1'):])[0]
        for tr in re.split(r'(?i)<tr\b', h)[1:]:
            tds = [x for x in re.split(r'(?i)<t[dh]\b[^>]*>', tr)[1:] if clean(x)]
            at = next((i for i, x in enumerate(tds[:3]) if (re.match(r'D?-?\d{1,4}(?:\.\d)?\b', clean(x)) if kind == 'd' else NUMBER.match(clean(x)))), None)
            if at is None:
                continue
            links = [(html.unescape(u.strip('"')).strip().split('#')[0], clean(t)) for u, t in LINK.findall(tds[at])]
            url = next((u for u, t in links if u.lower().endswith('.pdf')), '')
            cells = [clean(x) for i, x in enumerate(tds) if i != at]
            day = next((dated(m) for x in cells for m in [WHEN.fullmatch(x.strip(' .'))] if m), '')
            about = max((x for x in cells if x != 'Summary'), key=len, default='')
            about = squash(re.split(r'\b(?:See )?(?:Related|Associated) Orders?\b|See Related', about)[0])
            if not url or not about:
                left_out['without a PDF'] += 1
                continue
            url = quote(urljoin(LISTS[kind][0], url).replace('http://', 'https://'), safe=':/%')
            n = clean(tds[at])
            if kind == 'd':
                no = re.match(r'D?-?(\d{1,4}(?:\.\d)?)', n)[1]
                k, no, staff, y = 'd' + no.replace('.', '-'), 'Decision ' + no, '', 0
            else:
                m = NUMBER.match(n)
                staff = (m[3] or '').upper()
                if SKIP.search(about) and not re.search(r'\bpetitions?\b|\breview\b|reconsider|violation|liability', about, re.I) or staff == 'DWQ':
                    left_out['general permits and tank closures'] += 1
                    continue
                y = int(m[1]) if len(m[1]) == 4 else 1900 + int(m[1]) if int(m[1]) > 30 else 2000 + int(m[1])
                k = f"{kind}-{m[1]}-{m[2]}{'-' + staff if staff else ''}".lower().replace(' ', '')
                no = f"Order {kind.upper()} {m[1]}-{m[2].upper()}{'-' + staff if staff else ''}"
            if url.lower() in files:
                left_out['listed twice'] += 1
                continue
            if day and y and not 0 <= int(day[:4]) - y <= 1:
                day = ''
            i, first = 2, k
            while k in out:
                k, i = f'{first}.{i}', i + 1
            files[url.lower()] = k
            out[k] = {'id': k, 'no': no, 'kind': kind, 'staff': staff, 'y': y, 'day': day, 'name': squash(text(quiet([[named(about), False]]))), 'url': url}
    order = {'d': 0, 'wr': 1, 'wq': 2, 'dw': 3}
    print(dict(left_out), flush=True)
    return sorted(out.values(), key=lambda r: (order[r['kind']], r['y'], [int(x) if x.isdigit() else 0 for x in re.split(r'\D+', r['id'])], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'words'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)
    this = datetime.date.today().year
    for kind, (home, rx) in LISTS.items():
        first = get(home + ('index.html' if kind == 'd' else '')).decode('utf-8', 'replace')
        pages = list(dict.fromkeys(re.findall(rf'(?i)href="?({rx})', first)))
        if len(pages) < {'d': 30, 'wr': 50, 'wq': 50, 'dw': 3}[kind]:
            raise SystemExit(f'{kind}: {len(pages)} years listed, fewer than expected ({len(first)} characters, title {re.findall("<title>(.*?)</title>", first, re.S)[:1]}): stopping')
        for n, u in enumerate(pages):
            p = os.path.join(RAW, 'ls', f'{kind}={u}')
            if not os.path.exists(p) or re.search(rf'{this}|{this - 1}|{str(this)[2:]}\.|{str(this - 1)[2:]}\.', u) or kind == 'd' and n == len(pages) - 1:
                time.sleep(PAUSE)
                d = get(home + u)
                if b'<h1' in d:
                    with open(p, 'wb') as f:
                        f.write(d)
    rows = listed()
    todo = [r for r in reversed(rows) if not os.path.exists(words_of(r['id']))]
    print(len(rows), 'decisions listed;', len(todo), 'to read', flush=True)
    if len(rows) < 3200:
        raise SystemExit('fewer decisions than expected: stopping')
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        wait = []
        for n, r in enumerate(todo):
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            time.sleep(PAUSE)
            try:
                b = get(r['url'])
            except Exception as e:
                if getattr(e, 'code', 0) != 404:
                    raise
                b = b''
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


def keep(pdf, out):
    """The files of the 1990s ("Acrobat 3.0 Import Plug-in") hold a guessed text with pictures of the words it was unsure of: worse than a new reading."""
    try:
        made = subprocess.run(['pdfinfo', pdf], capture_output=True).stdout.decode('utf-8', 'replace')
        born = re.search(r'(?:Creator|Producer): .*(?:Word|PDFMaker|Distiller|Ghostscript|PDFWriter|Adobe PDF Library|LibreOffice)', made)
        scan, pages = luba.lift(pdf) if born else (1, luba.ocr(pdf))
        if not scan and sum(len(i[7].split()) for p in pages for i in p) < 80 * len(pages):
            scan, pages = 1, luba.ocr(pdf)
    except Exception as e:
        print('cannot read', os.path.basename(pdf), type(e).__name__, str(e)[:100], flush=True)
        return
    finally:
        if pdf.startswith(tempfile.gettempdir()) and out.startswith(RAW):
            os.remove(pdf)
    store(out, {'scan': scan, 'pages': pages})


# ---------------------------------------------------------------- one decision
MONTH = r'(?:January|February|March|April|May|June|July|August|September|October|November|December)'
DAY = re.compile(rf'({MONTH}|JAN|FEB|MAR|APR|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[a-z]*\.? ?(\d{{1,2}})(?:st|nd|rd|th)?[,.]? ?((?:19|20)\d\d)\b|\b(\d{{1,2}})(?:st|nd|rd|d|th)? day of ({MONTH}),? ?((?:19|20)\d\d)', re.I)
RUNNING = re.compile(r'^\W*(?:(?:Page|-)?\s*\d{1,3}(?: of \d+)?\W*|(?:In the Matter of|Order(?: No\.?)?:?|Decision|D-?|Application|License|Permit|Statement|W[RQ])\b.{0,70}(?: Page.{0,12})?|Page \d+.{0,12}|D-?\d{3,4}|W[RQ] ?\d\d.{0,12})$', re.I)
OPENS = re.compile(r"^\W*(?:BY (?:THE )?(?:STATE WATER )?BOARD|BY THE (?:EXECUTIVE|DEPUTY|ACTING|CHIEF)|WHEREAS\b|O ?P ?I ?N ?I ?O ?N|APPEARANCES?\b|SUBSTANCE OF|FINDINGS?\b|INTRODUCTION|BACKGROUND|(?:\d\.0|I\.) +[A-Z]|GENERAL FEATURES|DESCRIPTION OF|FACTUAL)", re.I)
TITLE = re.compile(r"^\W*((?:(?:AMENDED|INTERIM|FINAL|CORRECTED|PROPOSED|TEMPORARY|REVISED|PRECEDENTIAL) )*(?:ORDER|DECISION|CEASE AND DESIST|ADMINISTRATIVE CIVIL)(?: [A-Z',&()\d/-]+){1,30})\W*$")
ENDS = re.compile(r"^\W*(?:Dated?:?\s|Adopted (?:as|at|by|on|this)\b|CERTIFICATION|C ?E ?R ?T ?I ?F|The undersigned,|I hereby certify|WE CONCUR|WITNESS my hand|Done (?:at|this)|I,? [A-Z][\w. ]{4,30}, (?:Executive|do hereby))", re.I)


SPECKS = re.compile(r'(?:(?<=^)|(?<= ))(?:[^\w\s&§—–$“"(\[)\]…*-]{1,3}|[_|~°•@^{}\\]+)(?= |$)|(?<=\w)\.{0,3}[ .ecsto]*\b[.ecsto]{9,}(?= |$)')      # dust on the page, and rows of dots
WORD = re.compile(r'(?<![\w.])[a-z]{3,}(?!\w)')


def readable(t):
    """The share of a scan's plain words that are words: below .88 (faint carbon copies of the 1920s and 1930s) the text is not shown."""
    global KNOWN
    if not KNOWN:
        with open('/usr/share/dict/words', encoding='utf-8') as f:
            KNOWN = {w.strip().lower() for w in f}
    w = WORD.findall(t)
    return sum(x in KNOWN for x in w) / (len(w) or 1)


KNOWN = set()


def day_in(t):
    got = []
    for m in DAY.finditer(t):
        mon, d, y = (m[1], m[2], m[3]) if m[1] else (m[5], m[4], m[6])
        try:
            got.append(datetime.date(int(y), [x[:3].lower() for x in MONTHS].index(mon[:3].lower()) + 1, int(d)).isoformat())
        except ValueError:
            pass
    return got


def one(r):
    p = words_of(r['id'])
    if not os.path.exists(p):
        return r['id'], None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        doc = json.load(f)
    pages = [luba.grouped(x, doc['scan']) for x in doc['pages']]
    ls = []
    for n, (rows, m) in enumerate(zip(pages, margins(pages, doc['scan']))):
        L = [x for x in luba.lines(rows, doc['scan'], m) if re.search(r'\w\w', x.text)]
        if n:
            for _ in range(3):
                if L and RUNNING.match(L[0].text):
                    L.pop(0)
        while L and RUNNING.match(L[-1].text) and len(L[-1].text) < 14:
            L.pop()
        ls.append(L)
    head = ls[0] if ls else []
    flat = squash(' '.join(x.text for x in head))
    # the caption: up to a heading that opens the text, else to the first full lines in a row
    begin = next((i for i, x in enumerate(head[:60]) if i > 2 and OPENS.match(x.text)), None)
    wide = max((len(x.text) for x in head), default=0)
    if begin is None:
        begin = next((i for i in range(3, len(head) - 2) if all(len(x.text) > .6 * wide for x in head[i:i + 3]) and not re.search(r'matter of', ' '.join(x.text for x in head[max(0, i - 2):i + 1]), re.I)), 0)
    what = []
    for x in head[:begin]:
        m = TITLE.match(x.text)
        if m and not re.fullmatch(r'(?:DECISION|ORDER)(?: NO\.?)?:?(?: [DWRQ])*(?: ?[\d-]+(?:-?[A-Z]+)?)?\W*', m[1]):
            what = [m[1]]
        elif what and x.text.isupper() and len(x.text) > 5 and not re.search(r'SOURCE|COUNTY', x.text):
            what.append(x.text)
        elif what:
            break
    what = re.sub(r'^Order (?:NO\.? ?)?W[RQ]?O?\b[^A-Za-z]*(?:-?(?:DWR|EXEC|OE|UST)\b)?|\bState of California\b.*', '', squash(' '.join(what)), flags=re.I)
    what = '' if re.match(r'\W*(?:in the matter|\(|$)', what, re.I) else what.strip(' :-')
    top = re.search(r'\b(?:Decided|DECIDED|Adopted|ADOPTED|Dated?):?(.{0,60})', squash(' '.join(x.text for x in head[:begin or 30])))
    early = day_in(top[1]) if top else []
    year = re.search(r'\b19[2-9]\d\b', top[1]) if top else None
    ls[0:1] = [head[begin:]] if ls else []
    items, notes = luba.paragraphs({'scan': doc['scan'], 'pages': [], 'marks': True}, ls, False)
    for i in range(len(items) - 1, 0, -1):       # a sentence cut in two by a page
        a, b = items[i - 1], items[i]
        if a[0] != 'h' and b[0] != 'h' and (a[2] != b[2] or doc['scan']) and re.search(r'[a-z,-]$', text(a[1])) and re.match(r'[a-z]\w*[^\w.)]', text(b[1])):
            t = a[1][-1][0].rstrip()
            cut = re.search(r'([A-Za-z]+)-$', t)
            whole_ = cut and readable((cut[1] + re.match('[a-z]+', text(b[1]))[0]).lower() + ' x') == 1
            a[1][-1][0] = t[:-1] if whole_ else t if t.endswith('-') else t + ' '
            a[1].extend(b[1])
            del items[i]
    if doc['scan']:
        items = [[a, b, c] for a, runs, c in items for b in [[[SPECKS.sub('', t), i] for t, i in runs]] if len(re.findall(r'[A-Za-z]{2,}', text(b))) or re.search(r'\d{2}', text(b))]
        for x in items:
            x[0] = 'h' if x[0] == 'h' else 'q' if x[0] == 'q' and re.match(r'\W*["“]', text(x[1])) else 'p'      # typed pages lie askew: only a quotation mark tells
            x[1][0][0] = re.sub(r'^[^\w(\[“"§$*]+', '', x[1][0][0])
    whole = [text(x[1]) for x in items]
    size = sum(map(len, whole))
    done, seen = None, 0
    for i, t in enumerate(whole):
        if seen > .3 * size and (ENDS.match(t) or len(t) < 260 and re.search(r'\bD(?:ated?|ATED?):', t)):
            done = i
            break
        seen += len(t)
    day = ''
    if done is not None:       # signatures, lists of people served and exhibits follow
        late = [d for t in whole[done:done + 6] for d in day_in(t)]
        year = year or re.search(r'\b(?:19[2-9]|20[0-3])\d\b', ' '.join(whole[done:done + 3]))
        keep_ = done + 1 if (len(whole[done]) > 60 or re.search(r'\bD(?:ated?|ATED?):', whole[done])) and not re.match(r'\W*(?:CERTIF|I,|The undersigned)', whole[done]) and len(whole[done]) < 700 else done
        items = items[:keep_]
        day = late[0] if late else ''
    if not day and early:
        day = early[-1]
    while items and re.fullmatch(r'\W*(?:STATE WATER RESOURCES CONTROL BOARD|STATE OF CALIFORNIA|/s/.*|.{1,40}, (?:Chair\w*|Vice.Chair\w*|Member|Chief|Director|Deputy Director.*|Executive Director)|.{0,24})\W*', text(items[-1][1]), re.I) and items[-1][2] > 1:
        items.pop()
    while len(items) > 5 and doc['scan'] and len(text(items[0][1])) < 60 and readable(text(items[0][1])) < .7:       # a stamp or a crest on the cover
        items.pop(0)
    if r['id'] == 'wq-2000-01':       # its lists of dairies give farmers' names with their addresses
        items = [x for x in items if len(re.findall(r'Dairy|Ranch|Farm', text(x[1]))) < 4 or len(re.findall(r'\b_*\d{3,5}\b', text(x[1]))) < 4]
    flat = [text(x[1]) for x in items]
    clear = readable(' '.join(flat)) if doc['scan'] else 1
    items = [[x[0], quiet(x[1], flat[i + 1] if i + 1 < len(flat) else ''), x[2]] for i, x in enumerate(items)]
    return r['id'], {'body': items, 'notes': [quiet(n) for n in notes], 'day': day, 'what': cased(what)[:140], 'scan': doc['scan'], 'end': done is not None, 'year': int(year[0]) if year else 0, 'clear': clear, 'pages': len(pages), 'kept': sum(map(len, flat)) / (size or 1)}


# ---------------------------------------------------------------- build
OWN = re.compile(r"\b(?:Water Rights? )?(?:(Decision)(?: No\.?)? ?(?:D-?)?(\d{2,4})\b|(D)-(\d{3,4})\b|(?:(?:State (?:Water )?Board )?Orders?,? ?(?:No\.? ?)?|State Board )?(?:No\.? ?)?(W[RQ])O? ?(?:No\.? ?)?((?:19|20)?\d\d)-(\d{1,4}[A-Z]?)(?:-(DWR|EXEC|UST|OE))?\b)")
CODE = re.compile(r'((?:\bWater Code,? (?:sections?|§§?) ?|\bWat(?:er)?\. ?Code,? ?§§? ?|\b[Ss]ections? ))(\d{2,5}(?:\.\d+)?)(?=(?:,? subd[^.;]{0,30}|\([\w)( ]+)?( of the (?:California )?Water Code)?)')


class Board(Links):
    """Links "Decision 1485" and "Order WR 84-12" to the decision, and the Water Code."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'(?!)()()', 2005)
        self.no, self.y = {}, {r['id']: r['y'] for r in rows}
        for r in rows:
            if r['kind'] == 'd':
                self.no[('d', r['id'][1:])] = r['id']
            elif '.' not in r['id']:
                k, y, n = r['id'].split('-')[:3]
                n = re.sub(r'^0+(?=\d)', '', n)
                self.no[(k, y, n, r['staff'].lower())] = r['id']
                self.no.setdefault((k, y, n, ''), r['id'])
        self.codes = Statutes('ca', 'cawat')

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark([(t, i) for t, i in runs], year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in sorted([*OWN.finditer(p), *CODE.finditer(p)], key=lambda m: m.start()):
                if m.re is OWN:
                    if m[5]:
                        k = self.no.get((m[5].lower(), m[6], re.sub(r'^0+(?=\d)', '', m[7]).lower(), (m[8] or '').lower()))
                    else:
                        k = self.no.get(('d', m[2] or m[4]))
                    ok = k and k != here and self.y[k] <= year + 1
                    to, a = 'n:' + k if ok else None, m.start()
                    if ok:
                        cited.append(k)
                else:
                    k = self.codes.key(m[2]) if 'Wat' in m[1] or m[3] else None
                    to, a = 'c:' + k if k and year > 1943 else None, m.start(2)
                if to and a >= at:
                    out += [p[at:a], [to, p[a:m.end()]]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


def years(rows):
    """The decisions are numbered in order but the lists give no dates: a date read from the page counts when it fits its neighbours'."""
    D = [r for r in rows if r['kind'] == 'd']
    got = [int(r['day'][:4]) if r['day'] else r.get('year') or None for r in D]
    for i, r in enumerate(D):
        near = sorted(y for y in got[max(0, i - 8):i] + got[i + 1:i + 9] if y)
        mid = near[len(near) // 2] if near else got[i] or 1924
        if got[i] and abs(got[i] - mid) > 2:
            r['day'] = ''
        r['y'] = int(r['day'][:4]) if r['day'] else got[i] if got[i] and abs(got[i] - mid) < 3 else mid


def build(rows):
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    for r in rows:
        d = got[r['id']]
        if d:
            r.update(what=d['what'], end=d['end'], year=d['year'])
            if not r['day'] and d['day'] and (r['kind'] == 'd' or 0 <= int(d['day'][:4]) - r['y'] <= 1):
                r['day'] = d['day']
    years(rows)
    L, texts, by, faint = Board(rows), {}, collections.defaultdict(list), 0
    for r in rows:
        d = got[r['id']]
        if d and d['clear'] < .88:
            faint += 1
            continue
        if not d or sum(len(text(x[1])) for x in d['body']) < 200:
            continue
        cited, out, page = [], [], 0
        for how, runs, pg in d['body']:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in d['notes']]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': [c for c in dict.fromkeys(cited) if c != r['id']], 'scan': 3 if d['scan'] else 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', faint, 'too faint to read;', *(f'{sum(bool(r.get(n)) for r in rows)} {w};' for n, w in (('day', 'with the day'), ('what', 'with a title'), ('end', 'end at the signatures'))),
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:cawat' in json.dumps(t['p']) for t in texts.values()), 'link to the Water Code', flush=True)
    return texts, by


def main():
    rows = listed()
    texts, by = build(rows)
    if '--check' in sys.argv:
        return
    if (len(rows) < 3200 or len(texts) < 400) and '--part' not in sys.argv:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    vols = collections.defaultdict(list)
    for r in rows:
        vols[r['y']].append(r)
    for y, rs in vols.items():
        write(f'v/{y}.json', [[r['id'], r['name'], '', y, ' · '.join(x for x in (KIND[r['kind']] + (' ' + STAFF[r['staff']] if r['staff'] in STAFF else ''), r.get('what', '')) if x), r['url'], ['', ''], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', r['no']] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], r['no']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(vols.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        luba.scan(OUT, READ, left)
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/cawater/')
    else:
        main()
