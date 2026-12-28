#!/usr/bin/env python3
"""Decisions of Connecticut's Freedom of Information Commission (#/code/state-agency/ctfoi, docs/app-agency-text.js).

Source: the Commission's lists of final decisions, one page a year since 1975 (portal.ct.gov/foi/decisions/), and the PDF or page each
entry links to. robots.txt closes none of it and the state's disclaimer says nothing against reuse; decisions of a state commission are
government edicts besides. The decisions of 1986 to 2011 are on an older host that asks visitors to solve a captcha: those are left out.

    python scripts/ct_foi.py --fetch [--minutes N]   # lists and words into data/raw/agency/ctfoi/, resumes where it stopped
    python scripts/ct_foi.py [--check]               # data/raw/agency/ctfoi-out/; --check: only read and count
    python scripts/ct_foi.py --scan                  # stops when a decision may still print a private address
    python scripts/ct_foi.py --upload                # to R2, agency/ctfoi/
Runs weekly on GitHub (.github/workflows/ct-foi.yml). The PDFs are pictures of pages, read by tesseract; only their words are kept.
An id is <year decided>-<docket number>, e.g. 2024-2023-0465.
"""
import collections, datetime, gzip, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time

import or_luba as luba
from build_bia import Links, squash, supreme, upload
from build_state_regs import Statutes
from or_luba import get, text
from pa_ehb import margins

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ctfoi')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'ctfoi-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ct_foi_checked.txt')
SITE = 'https://portal.ct.gov'
words_of = lambda k: os.path.join(RAW, 'words', k + '.json.gz')


# ---------------------------------------------------------------- the lists
clean = lambda h: squash(html.unescape(re.sub(r'<[^>]+>', ' ', h)).replace('\xa0', ' ').replace('\u200b', ''))
DOCKET = re.compile(r'(?:FIC)?\s*#?\s*((?:19|20)?\d\d)\s*[-–_]{1,2}\s*(\d{1,4})\s?([A-Z]?)\b', re.I)
ENTRY = re.compile(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a\b|</td>|</li>|</p>)', re.S | re.I)


def listed():
    """[{id, y: year decided, no: docket, name, url}] for the decisions on the state's present site, each file once."""
    out, seen = {}, set()
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        y = int(f[:4])
        with open(os.path.join(RAW, 'ls', f), encoding='utf-8', errors='replace') as g:
            h = g.read()
        for a, t, after in ENTRY.findall(h):
            u = html.unescape(a).replace('http://', 'https://').replace('https://www.ct.gov/', SITE + '/')
            m = DOCKET.match(clean(t))
            if not m or not re.match(re.escape(SITE) + r'/(?:-/media/foi/|foi/decisions/|lib/foi/)', u, re.I) or u.split('?')[0].lower() in seen:
                continue
            seen.add(u.split('?')[0].lower())
            d = int(m[1]) if len(m[1]) == 4 else 1900 + int(m[1]) if int(m[1]) > 70 else 2000 + int(m[1])
            if not 1974 < d <= y:
                print('left out:', y, clean(t)[:60], flush=True)
                continue
            no = f"{d}-{int(m[2]):0{4 if d > 2016 else 3}d}{m[3].upper()}"
            k = n = f'{y}-{no}'
            i = 2
            while k in out:      # a second decision in the same matter and year
                k, i = f'{n}.{i}', i + 1
            name = squash(clean(t)[m.end():] + ' ' + clean(after)).strip(' ,;-–')
            out[k] = {'id': k, 'y': y, 'no': no, 'name': name if re.search(r'\bvs?\b', name) else '', 'url': u}
    return sorted(out.values(), key=lambda r: (r['y'], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'words'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)
    this = datetime.date.today().year
    index = get(SITE + '/foi/decisions/final-decisions/final-decisions').decode('utf-8', 'replace')
    for u in dict.fromkeys(re.findall(r'href="(https://portal\.ct\.gov/foi/decisions/[^"]+)"', index)):
        y = re.search(r'(?:19|20)\d\d', u.split('/')[-1])
        if 'court-dec' in u or not y or 1985 < int(y[0]) < 2012:
            continue
        p = os.path.join(RAW, 'ls', y[0] + '.html')
        if not os.path.exists(p) or int(y[0]) >= this - 1:
            d = get(u)
            if DOCKET.search(d.decode('utf-8', 'replace')):
                with open(p, 'wb') as f:
                    f.write(d)
    rows = listed()
    if '--sample' in sys.argv:
        n = int(sys.argv[sys.argv.index('--sample') + 1])
        rows = rows[n // 2::n]
    todo = [r for r in reversed(rows) if not os.path.exists(words_of(r['id']))]
    print(len(rows), 'decisions listed;', len(todo), 'to read', flush=True)
    if len(rows) < 4800 and '--sample' not in sys.argv:
        raise SystemExit('fewer decisions than expected: stopping')
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        wait = []
        for n, r in enumerate(todo):
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            b = get(r['url'])
            if b[:1024].find(b'%PDF') >= 0:
                p = os.path.join(tmp, r['id'] + '.pdf')
                with open(p, 'wb') as f:
                    f.write(b)
                wait.append(pool.apply_async(keep, (p, words_of(r['id']))))
            elif b'captcha' in b[:60000].lower() or b'enable JavaScript to view the page' in b:
                raise SystemExit(f"{r['url']}: the site asks for a captcha; stopping")
            elif DOCKET.search(clean(b.decode('utf-8', 'replace'))) and '.pdf' not in r['url'].lower():
                store(words_of(r['id']), {'scan': 0, 'html': body(b.decode('utf-8', 'replace'))})
            else:
                print('NO TEXT', r['id'], r['url'].split('?')[0], flush=True)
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


def body(h):
    """The decision out of the page around it."""
    i = h.find('Final Decision FIC')
    return h[h.rfind('<', 0, i):] if i > 0 else h


def store(out, obj):
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


def keep(pdf, out):
    try:
        made = subprocess.run(['pdfinfo', pdf], capture_output=True).stdout.decode('utf-8', 'replace')
        born = re.search(r'(?:Creator|Producer): .*(?:Word|PDFMaker|Distiller|Quartz|LibreOffice)', made)     # else a copier's file: its own reading of the page is worse than ours
        scan, pages = luba.lift(pdf) if born else (1, luba.ocr(pdf))
    except Exception as e:
        print('cannot read', os.path.basename(pdf), type(e).__name__, str(e)[:100], flush=True)
        return
    finally:
        if pdf.startswith(tempfile.gettempdir()):
            os.remove(pdf)
    store(out, {'scan': scan, 'pages': pages})


# ---------------------------------------------------------------- one decision
MONTH = r'(?:January|February|March|April|May|June|July|August|September|October|November|December)'
DAY = re.compile(r'(' + MONTH + r')\s*(\d{1,2})\s?[,.]?\s?((?:19|20)\d\d)', re.I)
RUNNING = re.compile(r'^\W*(?:(?:Docket )?\W?\s?F[I1l]C?\s?\W?\s?(?:19|20)?\d\d\s?-\s?\d+.{0,40}|Docket\b.{0,40}|(?:Final Decision|Report of Hearing Officer)\b.{0,50}|Page\s*\w{1,4}(?: of \d+)?|\d{1,3})\W*$', re.I)
STARTS = re.compile(r'\b(?:above|captioned|matters? (?:was|were|came)|consideration of|following facts|hearing|heard|This (?:case|complaint))\b', re.I)
APPROVED = re.compile(r'\W*(?:Approved|Adopted)\b.{0,40}\b(?:order|vote|Commission)\b', re.I | re.S)
# After the approval each decision lists the parties' mailing addresses, many of them homes: nothing past that point is kept.
PARTIES = re.compile(r'PURSUANT TO SECTION\s*4-?\s?1|NAMES? OF EACH PARTY|MOST RECENT MAILING|PARTIES TO THIS (?:CONTESTED|UNCONTESTED)', re.I)
SAID = re.compile(r'(?:\b(?:By|On|In) [^.]{0,120}(?:(?:letter|complaint|e-?mail|facsimile|appeal|notice|filed|received)[^.]{0,160})?|(?:The|the) complainants? [^.]{0,80})\b(?:appealed (?:to|the)|alleg(?:ed|es|ing)|complained)\b[^.]*(?:\.(?=\d|\S)[^.]*)*\.')


class Row:
    """A line of a caption: what stands on the left and what on the right."""
    def __init__(self, its):
        k = next((i for i in range(1, len(its)) if its[i][1] - its[i - 1][3] > 34 and its[i][1] > 380), len(its))
        self.left = squash(' '.join(x[7] for x in its[:k])) if its[0][1] < 420 else ''
        self.right = squash(' '.join(x[7] for x in (its[k:] if self.left else its)))


def parties(t):
    """"Christopher Coleman v. Director, State of Connecticut, Judicial Marshal Services" from the caption's left side."""
    t = squash(re.sub(r'[|()\[\]{}_~]|(?<= )[:;.]+(?= |$)', ' ', t))
    m = re.search(r'Complaints?\s+by\W*(.*?)[\s,.]*(?:Complainants?|Appellants?)?\W*\bagainst\b\W*(.*?)[\s,.;]*(?:Respondents?\b|$)', t, re.I)
    if not m:       # a letter from the clerk: "Docket #FIC83-36 Matthew Burns vs. Connecticut State Insurance Dept."
        m = re.search(r'Docket \W?\S{4,14}[,.]? (?:M(?:r|s|rs|iss)\. )?([A-Z].{2,120}?) ?vs?\.? (.{3,160}?)[\s,.;]*(?:The (?:above|complaint)|; and|$)', t)
    if not m:
        return ''
    a, b = (re.sub(r'^[,;.\s]+|[,;.:\s]+$', '', re.sub(r'\s+([,;])', r'\1', x)) for x in m.groups())
    b = re.split(r'\s*;\s*(?:and\b)?', b)[0]
    a = re.sub(r'^(?:\W|[a-z]{1,2}\b|[A-Z]\b(?!\.))+', '', re.sub(r'[-,\s]*[CG]om[pe]lainants?\b.*$', '', a))
    a, b = (re.sub(r'(?<=[a-z]{3})\.(?= [A-Z])', '', re.sub(r'(?: (?:\W|[a-z]))+$', '', x)) for x in (a, b))
    return f'{a} v. {b}' if 2 < len(a) < 160 and 2 < len(b) < 200 else ''


def named(s):
    return re.sub(r'\bvs?\b\.?(?= )', 'v.', re.sub(r'\bSt\. of CT\b|\bState of CT\b', 'State of Connecticut', s), count=1)


def paged(doc):
    """-> (caption's left side, caption's right side, [[kind, runs, page]], notes) from a picture of pages"""
    pages = [luba.grouped(x, doc['scan']) for x in doc['pages']]
    side, right, begin = [], [], 0
    if pages and re.search(r'Transmittal of Proposed|Notice of Meeting', ' '.join(i[7] for x in pages[0] for i in x)):      # the clerk's letter over a hearing officer's proposal
        pages.pop(0)
    for n, its in enumerate(pages[0][:60] if pages else []):
        r = Row(its)
        whole = squash(' '.join(x[7] for x in its))
        seen = re.search(r'against', ' '.join(side), re.I) and re.search(r'Respondent', ' '.join(side + right), re.I)
        if (seen or n > 14) and len(whole) > 45 and STARTS.search(whole) and r.right in ('', whole) or n > 45:
            begin = n
            break
        side.append(r.left)
        right.append(r.right)
    ls, foot = [], []
    for n, (rows, m) in enumerate(zip(pages, margins(pages, doc['scan']))):
        if doc['scan']:
            rows, more = footnotes(rows, m)
            foot += [squash(' '.join(i[7] for x in f for i in x)) for f in more]
        L = luba.lines(rows[begin:] if n == 0 else rows, doc['scan'], m)
        if n:
            for _ in range(4):
                if L and RUNNING.match(L[0].text):
                    L.pop(0)
        ls.append(L)
    items, notes = luba.paragraphs({'scan': doc['scan'], 'pages': [], 'marks': True}, ls, False)
    for i in range(len(items) - 1, 0, -1):       # a sentence cut in two by a page
        a, b = items[i - 1], items[i]
        if a[0] != 'h' and b[0] != 'h' and a[2] != b[2] and re.search(r'[a-z,-]$', text(a[1])) and re.match('[a-z]', text(b[1])):
            t = a[1][-1][0].rstrip()
            a[1][-1][0] = t if t.endswith('-') else t + ' '
            a[1].extend(b[1])
            del items[i]
    if doc['scan']:
        notes = [[[''.join(luba.SUP[c] for c in str(n)) + ' ' + t, False]] for n, t in enumerate(foot, 1)]
    return ' '.join(side), ' '.join(right), items, notes


MARKED = re.compile(r'\d{1,2}|[^\w\s(\[“"]{1,2}')


def footnotes(rows, margin):
    """The rows of a page without its footnotes, and the footnotes: [[rows]]. A note begins at the margin with a raised number,
    read as a figure or a mark, after a wider gap than the lines of a paragraph have; its own lines stand closer."""
    top = [min(i[2] for i in x) for x in rows]
    for n in range(3, len(rows)):
        its = rows[n]
        if top[n] < 480 or abs(its[0][1] - margin) > 14 or not (len(its) > 1 and MARKED.fullmatch(its[0][7]) or re.match(r'[*°\'’‘!?¹²³]\w', its[0][7])) or top[n] - top[n - 1] < 24:
            continue
        steps = sorted(b - a for a, b in zip(top[n:], top[n + 1:]))
        if steps and steps[len(steps) // 2] > 19.5 or not steps and top[n] < 900:
            continue
        out = []
        for k in range(n, len(rows)):
            x = rows[k]
            if k == n or abs(x[0][1] - margin) < 14 and len(x) > 1 and MARKED.fullmatch(x[0][7]) and (not x[0][7].isdigit() or int(x[0][7]) < 60 and re.match('[A-Z“"§]', x[1][7])):
                out.append([x[1:] if MARKED.fullmatch(x[0][7]) else x])
            else:
                out[-1].append(x)
        return rows[:n], out
    return rows, []


def written(doc):
    """The same from a page of the site, 2012 to 2016."""
    h = doc['html']
    h = h[:h.find('</main>')] if '</main>' in h else h
    h = re.sub(r'(?s)<(script|style)\b.*?</\1>|<!--.*?-->', '', h)
    parts = []
    for x in re.split(r'(?i)</?(?:p|div|td|tr|table|tbody|blockquote|li|ul|ol|h\d)\b[^>]*>|(?:<br\s*/?>\s*){2,}', h):
        raw = html.unescape(re.sub(r'(?i)<br\s*/?>', '\n', x))
        runs = [[re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', t)), i % 2 == 1] for i, t in enumerate(re.split(r'(?i)</?(?:em|i)\b[^>]*>', raw))]
        if text(runs):
            parts.append(runs)
    begin = next((i for i, r in enumerate(parts) if len(text(r)) > 45 and STARTS.search(text(r)) and i > 3), None)
    if begin is None:
        return '', '', [], []
    head = [text(r) for r in parts[:begin]]
    left = [x for x in head if not re.match(r'(?:FINAL DECISION|Docket|Final Decision|' + MONTH + r')', x)]
    return ' '.join(left), ' '.join(x for x in head if x not in left), [['p', r, 0] for r in parts[begin:]], []


def mended(t):
    """The scan's steady misreadings of a few words that every decision has."""
    t = re.sub(r'\b(I[tn])(is|a)\b(?= (?:also |further |therefore |hereby |found|concluded|well|letter|email|series))', r'\1 \2', t)
    t = re.sub(r'^(\d{1,2}), (?=[A-Z])', r'\1. ', t)
    return re.sub(r'(?<=[§ ])[lI|]-([12])([0-9lI|]{1,2})(?=[(,. a])', lambda m: '1-' + m[1] + re.sub('[lI|]', '1', m[2]), t)


def one(r):
    p = words_of(r['id'])
    if not os.path.exists(p):
        return r['id'], None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        doc = json.load(f)
    side, right, items, notes = written(doc) if 'html' in doc else paged(doc)
    whole = ' '.join(' '.join(i[7] for i in pg) for pg in doc.get('pages', []))
    if len(whole) < 1100 and re.search(r'\bwith-?dr\w+|Withd\w+|wichd\w+', whole, re.I):      # a form that says the case was withdrawn
        m = DAY.search(whole)
        name = parties(side) or parties(whole)
        return r['id'], {'body': [], 'notes': [], 'day': '', 'what': 'Complaint withdrawn', 'name': name, 'about': '', 'scan': 1, 'end': True, 'side': side}
    if not re.search('against', side, re.I) and re.search('against', right, re.I):
        side = side + ' ' + right
    for i in range(len(items) - 1, -1, -1):       # the approval run on to the last order
        t = text(items[i][1])
        m = re.search(r'(?<=[.;\w]) (?=Approved by [Oo]rder of the F)', t)
        if m:
            items[i:i + 1] = [[items[i][0], [[t[:m.start()], False]], items[i][2]], ['p', [[t[m.end():], False]], items[i][2]]]
    if doc['scan']:
        items = [[a, [[mended(t), i] for t, i in b], c] for a, b, c in items]
        notes = [[[mended(t), i] for t, i in n] for n in notes]
    end = next((i for i, x in enumerate(items) if PARTIES.search(text(x[1]))), len(items))
    items, day = items[:end], ''
    ok = [i for i, x in enumerate(items) if APPROVED.match(text(x[1])) and len(text(x[1])) < 600]
    if ok:
        items = items[:ok[-1] + 1]
        t = text(items[-1][1])
        m = DAY.search(t)
        items[-1][1] = [[t[:m.end()] + '.' if m else re.split(r'(?<=[a-z]\.) |_{3,}', t)[0], False]]
    elif end == len(items):       # no approval was found: leave out the end of the last page, where the addresses would be
        while items and (len(text(items[-1][1])) < 90 or re.search(r'\bCT\b|0\s?6\d{3}\b|Esq', text(items[-1][1]))):
            items.pop()
        m = None
    else:
        m = None
    if PARTIES.search(' '.join(text(n) for n in notes)):
        notes = [n for n in notes if not PARTIES.search(text(n))]
    m = m or DAY.search(right) or next((m for x in items[-3:] for m in [DAY.search(text(x[1]))] if m), None)
    if m:
        try:
            day = datetime.datetime.strptime(f'{m[2]} {m[1].title()} {m[3]}', '%d %B %Y').date().isoformat()
        except ValueError:
            pass
    if day and not 0 <= int(day[:4]) - r['y'] <= (3 if r['y'] < 1986 else 0):      # the old lists go by the year of the complaint
        day = ''
    if not day:
        m = re.search(r'/((?:19|20)\d\d)/([a-z]{3,4})[a-z]*?(\d{1,2})/', r['url'], re.I)
        try:
            day = m and datetime.datetime.strptime(f'{m[3]} {m[2][:3]} {m[1]}', '%d %b %Y').date().isoformat() or ''
        except ValueError:
            pass
    whole = [text(x[1]) for x in items]
    about = next((squash(re.sub(r'^\W*\d{1,2}[.,]?\s+', '', m.group())) for t in whole[:12] for m in [SAID.search(t)] if m and len(m.group()) > 60), '')
    about = re.sub(r"(?<=\d,)['’”\"!?*°]+(?= )|(?<= )[^\w\s§“\"(\[$&–—-]+ ", '', about)
    if len(about) > 600:
        about = about[:about.rfind(' ', 0, 600)] + ' …'
    k = next((i for i in range(len(whole) - 1, -1, -1) if re.search(r'following (?:final )?orders?\b|(?:orders?|dismissal) (?:by|of) the Commission (?:is|are)', whole[i], re.I)), None)
    orders = ' '.join(whole[k:]) if k is not None else ''
    gone = re.search(r'\b(?:complaints?|appeals?|case|matter)\b[^.]{0,60}\bdismissed', orders, re.I)
    act = re.search(r'\brespondents?\b[^.]{0,120}\b(?:shall|must|ordered|remit|pay)\b|Forthwith|Henceforth', orders, re.I)
    what = 'Complaint dismissed' if gone and not act else 'Order to the agency' if act else ''
    if re.search(r'proposed finding and decision|Report of Hearing Officer', right + side) and not ok:
        what = "Hearing officer's proposed decision"
    items = [[x[0], quiet(x[1], whole[i + 1] if i + 1 < len(whole) else ''), x[2]] for i, x in enumerate(items)]
    return r['id'], {'body': items, 'notes': [quiet(n) for n in notes], 'day': day, 'what': what, 'name': parties(side), 'about': squash(text(quiet([[about, False]]))), 'scan': doc['scan'], 'end': bool(ok), 'side': side}


ZIP = re.compile(r'(?:(?<=C[Tt] )|(?<=C[Tt], )|(?<=C[Tt]\. )|(?<=Conn\. )|(?<=Connecticut )|(?<=Connecticut, ))0\s?6\d{3}(?:-\d{4})?')
PHONE = re.compile(r'(?<![\w-])(?<!No\. )(?<!CV )(?:\(\d{3}\)|\d{3})[ .-]{1,2}\d{3}[ .-]\d{4}\b')
UNIT = re.compile(r'(?<=, Unit )\d+[A-Z]?|(?<=[a-z] Unit )\d+(?= application)')
INMATE = re.compile(r'\b[Ii]nmate (?:#|[Nn]o\.? ?|[Nn]umber ?)\d{4,7}')
quiet = lambda runs, after='': luba.quiet(runs, after, ZIP, PHONE, UNIT, SUSPECT)
SUSPECT = re.compile(luba.AT + r"(?<!Suite )\d{1,6}[A-Z]?,? (?:[NSEW]\.? )?[A-Z][a-z]\w*(?: [A-Z][a-z]\w*){0,3}(?:,? (?:in )?[A-Z][a-z]+)?,? (?:Connecticut|CT|Conn)\b(?!\.? ?(?:App|Supp|L|Gen|Agencies))|\b(?:resid(?:es?|ed|ing)|lives?|lived) (?:at|on) \d+|\bC[Tt]\b\W*0\s?6\d{3}|(?<=Connecticut )0\s?6\d{3}|MAILING ADDRESS")


def left(t):
    """What still looks like an address after quiet(): stops the job until a person has read it."""
    return [t[max(0, a - 30):b + 40] for a, b, _ in luba.private(t, ZIP, PHONE, UNIT, SUSPECT)] + [m.group() for m in SUSPECT.finditer(t) if not luba.FALSE.match(m.group())]


# ---------------------------------------------------------------- build
OWN = re.compile(r'(?:Docket )?\W{0,2}\bF\.?I\.?C\.? ?(?:No\. ?)?#? ?((?:19|20)?\d\d) ?[-–] ?(\d{1,4})\b', re.I)
CODE = re.compile(r'(?:§§? ?|\b[Ss]ections? |\band |\bor |, )(\d{1,2}[a-z]?-\d{1,3}[a-z]{0,2})(?=(?:\(\w+\))*[ ,.;]|$)')


class Board(Links):
    """Links "Docket #FIC 2012-355" to the decision, and the General Statutes the site has."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'(?!)()()', 2005)
        self.no = collections.defaultdict(list)
        for r in rows:
            self.no[tuple(int(x) for x in re.findall(r'\d+', r['no'])[:2])].append(r['id'])
        try:
            self.codes = Statutes('ct')
        except (KeyError, OSError) as e:
            print('no Connecticut statutes to link:', e, flush=True)
            self.codes = None

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark([(t, i) for t, i in runs], year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in sorted([*OWN.finditer(p), *CODE.finditer(p)], key=lambda m: m.start()):
                if m.re is OWN:
                    y = int(m[1]) if len(m[1]) == 4 else 1900 + int(m[1]) if int(m[1]) > 70 else 2000 + int(m[1])
                    hit = [k for k in self.no.get((y, int(m[2])), []) if k != here and k[5:] != here[5:] and int(k[:4]) <= year]
                    to, a = 'n:' + hit[-1] if hit else None, m.start()
                    if to:
                        cited.append(hit[-1])
                else:      # the numbers of the Act changed in 1997: older ones would lead to other sections
                    k = self.codes.key(m[1]) if self.codes and year > 1998 else None
                    to, a = 'c:' + k if k else None, m.start(1)
                if to and a >= at:
                    words = p[a:m.end()]
                    a += len(words) - len(words.lstrip(' ,(;'))
                    out += [p[at:a], [to, p[a:m.end()]]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


cite = lambda r: f"Docket #FIC {r['no']}"


def build(rows):
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    same, keep_ = {}, []
    for r in rows:      # the lists of 2020 give some decisions twice
        d = got[r['id']]
        k = d and d['day'] and (r['no'], d['day'])
        if k and k in same and '.' in r['id']:
            continue
        if k:
            same[k] = 1
        keep_.append(r)
    rows[:] = keep_
    L, texts, by = Board(rows), {}, collections.defaultdict(list)
    for r in rows:
        d = got[r['id']]
        r['name'] = squash(text(quiet([[named(r['name']) or (d['name'] if d else '') or cite(r), False]])))
        if not d:
            continue
        r.update(what=d['what'], end=d['end'])
        if sum(len(text(x[1])) for x in d['body']) < 150:
            continue
        r.update({k: d[k] for k in ('day', 'about', 'what', 'end', 'side')})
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
    print(len(rows), 'decisions;', len(texts), 'with text;', *(f'{sum(bool(r.get(n)) for r in rows)} {w};' for n, w in (('day', 'with the day'), ('about', 'with the complaint'), ('what', 'with the outcome'), ('end', 'end at the approval'))),
          sum(r['name'].startswith('Docket') for r in rows), 'without a name;', sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:ct' in json.dumps(t['p']) for t in texts.values()), 'link to the statutes', flush=True)
    return texts, by


def main():
    rows = listed()
    texts, by = build(rows)
    if '--check' in sys.argv:
        return rows, texts
    if (len(rows) < 4800 or len(texts) < 400) and '--part' not in sys.argv:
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
        write(f'v/{y}.json', [[r['id'], r['name'], '', y, r.get('what', ''), r['url'], ['', r.get('about', '')], [], len(by[r['id']]), 1 if r['id'] in texts else 0, r.get('day', ''), '', '', cite(r)] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], cite(r)] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        luba.scan(OUT, READ, left)
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/ctfoi/')
    else:
        main()
