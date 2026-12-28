#!/usr/bin/env python3
"""Decisions of the Pennsylvania Environmental Hearing Board, for #/code/state-agency/paehb (docs/app-agency-text.js).

Source: the Board's own bound volumes since 1972 (ehb.pa.gov/opinion-and-adjudication-volumes) and its slip opinions since the last
volume. robots.txt allows all of it and says its content may be used for search and by AI systems. Decisions of a state tribunal
are government edicts, free to reuse; the volumes' covers, forewords and tables are left out.

    python scripts/pa_ehb.py --fetch [--minutes 240]   # the words of each volume, forty pages at a time -> data/raw/agency/paehb/
    python scripts/pa_ehb.py [--check]                 # data/raw/agency/paehb-out/; --check: only read and count
    python scripts/pa_ehb.py --scan                    # stops when a decision may still print a private address
    python scripts/pa_ehb.py --upload                  # to R2, agency/paehb/
Runs weekly on GitHub (.github/workflows/pa-ehb.yml). Needs poppler and tesseract: most volumes are pictures of pages. The PDFs are
not kept, only their words. An id is <year>-<page of the EHB volume>, e.g. 1992-90; a slip opinion's is <year>-<docket number>.
"""
import collections, datetime, difflib, faulthandler, gzip, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.parse

import or_luba as luba
from build_bia import Links, squash, supreme, title, upload
from build_state_regs import Statutes
from or_luba import get, lift, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'paehb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'paehb-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pa_ehb_checked.txt')
SITE = 'https://ehb.pa.gov/'
VOLUMES, SLIPS = SITE + 'opinion-and-adjudication-volumes', SITE + '2024-slip-opinions'
STEP = 40


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    os.makedirs(os.path.join(RAW, 'words'), exist_ok=True)
    links = lambda t: re.findall(r'<a [^>]*href="([^"]+/_files/ugd/[^"]+\.pdf)"[^>]*>(.*?)</a>', html.unescape(t), re.S)
    clean = lambda s: squash(re.sub(r'<[^>]+>', ' ', s))
    vols = {}
    for a, t in links(get(VOLUMES).decode('utf-8', 'replace')):
        m = re.match(r'(\d{4})-Vol (\d)(?: & \d)? \(pp\. ?(\d+)-(\d+)\)', clean(t))
        if m:
            vols[f'{m[1]}-{m[2]}'] = {'url': a, 'first': int(m[3]), 'last': int(m[4])}
        else:
            print('left out:', clean(t), a, flush=True)
    print(len(vols), 'volumes', flush=True)
    if len(vols) < 100:
        raise SystemExit('fewer volumes than expected: stopping')
    page = get(SLIPS).decode('utf-8', 'replace')
    with open(os.path.join(RAW, 'slips.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    p = os.path.join(RAW, 'volumes.json')
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for k, v in vols.items():
        if old.get(k, {}).get('url') == v['url']:
            v['pages'] = old[k].get('pages', 0)
    slips = {}
    for a, t in links(page):
        slips['s-' + re.sub(r'\W', '', urllib.parse.urlparse(a).path.rsplit('/', 1)[1][:-4])] = {'url': a, 'name': clean(t)}

    def save():
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({**vols, **slips}, f, ensure_ascii=False, indent=0)
    save()
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        for k, v in [*slips.items(), *sorted(vols.items(), reverse=True)]:     # the newest first
            if v.get('pages') and all(os.path.exists(piece(k, n)) for n in range(1, v['pages'] + 1, STEP)) or 'name' in v and os.path.exists(piece(k, 1)):
                continue
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            b = get(v['url'])
            if b[:1024].find(b'%PDF') < 0:
                print('NO PDF', k, v['url'], flush=True)
                continue
            q = os.path.join(tmp, k + '.pdf')
            with open(q, 'wb') as f:
                f.write(b)
            v['pages'] = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', q], capture_output=True).stdout.decode('utf-8', 'replace')).group(1))
            save()
            todo = [(q, n, min(n + STEP - 1, v['pages']), piece(k, n), end) for n in range(1, v['pages'] + 1, STEP) if not os.path.exists(piece(k, n))]
            pool.map(keep, todo, 1)
            os.remove(q)
            print(k, v['pages'], 'pages', flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


piece = lambda k, n: os.path.join(RAW, 'words', f'{k}.{n:04d}.json.gz')


def keep(job):
    q, a, b, out, end = job
    if time.time() > end + 600:
        return
    try:
        scan, pages = lift(q, (a, b))
    except Exception as e:
        print('cannot read', os.path.basename(out), type(e).__name__, str(e)[:100], flush=True)
        return
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump({'scan': scan, 'pages': pages}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


# ---------------------------------------------------------------- the volumes, cut into decisions
DOCKET = re.compile(r'\b[DB][oa][ce]k?[ec]t\W{0,3}\s*N[oO0]', re.I)
MONTH = r'(?:January|February|March|April|May|June|July|August|September|October|November|December)'
BY = re.compile(r"^\W*By\b\W? ?(?:[A-Z].{3,60}(?:Member|Chair\w*|Judge|Examiner|" + MONTH + r")\b|the Board\W|[A-Z][\w.' ]{6,30}$)", re.I)
ISSUED = re.compile(r'\bIssued\W{0,3}\s*' + MONTH[:-1] + r'|$)', re.I)
HEADS = re.compile(r'^\W*(?:A ?D ?J ?U ?D ?I ?C ?A ?T ?I ?O ?N|O ?P ?I ?N ?I ?O ?N)\b')
STATE = re.compile(r'C ?OMMON\w+ OF P ?ENN|E ?NV\w+ H ?EARING B ?OARD')
ORDER = re.compile(r'^\W*(?:[A-Z]+ ){0,3}ORDER\W*$')
JUNK = re.compile(r'Rachel Carson State|https?://|ehb\.court|^\W*(?:\(?\d{3}\)? ?\d{3}.\d{4}|TELECOPIER)|^\W*\w{0,2}\W*$', re.I)


def volume(k):
    """The pages read of a volume: [(place in the file, scan, rows)]"""
    out = []
    for n in range(1, 2000, STEP):
        if os.path.exists(piece(k, n)):
            with gzip.open(piece(k, n), 'rt', encoding='utf-8') as f:
                d = json.load(f)
            out += [(n + i, d['scan'], trimmed(luba.grouped(p, d['scan']), d['scan']) if p else []) for i, p in enumerate(d['pages'])]
    return out


LITTLE = set("a i an am as at be by do et al id re go he if in is it me mr my no of ok on or pa so to up us v vs we ii iii iv vi cc co ft lb oz ph dr st jr sr inc the and for not are was".split())


def trimmed(rows, scan):
    """Without the specks a scanner read as marks at the ends of a line. A short word that is one stays."""
    if not scan:
        return rows
    long_ = [r for r in rows if len(r) > 6]
    left = sorted(r[0][1] for r in long_)[len(long_) // 5] if long_ else 80
    right = sorted(r[-1][3] for r in long_)[int(.8 * len(long_))] if long_ else 900

    def speck(i, out):
        t = i[7]
        if not re.search(r'[^\W_]', t):
            return out or not re.fullmatch(r'["“”‘’\'(*§&:;,.-]+|\.\.\.', t)
        return out and len(t) < 6 and re.sub(r'\W', '', t).lower() not in LITTLE and not re.search(r'\d', t)
    out = []
    for r in rows:
        while r and speck(r[0], r[0][3] < left - 6):
            r = r[1:]
        while len(r) > 1 and speck(r[-1], r[-1][1] > right + 14):
            r = r[:-1]
        if r:
            out.append(r)
    return out


def margins(pages, scan):
    """The left edge of the text of each page. Sheets printed on both sides stand further right on one of them."""
    out, sure = [], {0: [], 1: []}
    for n, rows in enumerate(pages):
        at = sorted(r[0][1] for r in rows if (len(r) > 6 if scan else sum(len(i[7]) for i in r) > 45))
        m = next((x for x in at if sum(x <= y < x + 12 for y in at) >= max(3, .15 * len(at))), None)
        if m is not None:
            near = [y for y in at if m <= y < m + 14]
            m = near[len(near) // 2]
            sure[n % 2].append(m)
        out.append(m)
    for n, m in enumerate(out):
        side = sorted(sure[n % 2] or sure[1 - n % 2] or [80])
        out[n] = side[len(side) // 2] if m is None or m > side[len(side) // 2] + 40 and len(side) > 2 else m
    return out


said = lambda r: squash(' '.join(i[7] for i in r))


def printed(pages):
    """{place in the file: the number printed on the page}: the volumes number their pages in one run, with a few loose sheets between."""
    by = {}
    for n, _, rows in pages:
        rs = [said(r) for r in rows]
        by[n] = {n - int(x) for r in rs[:2] + rs[-3:] if len(r) < 70 for x in re.findall(r'(?<![\d.,/])(\d{1,4})(?![\d,/]|-\d)', r)}
    out = {}
    for n in by:
        c = collections.Counter(x for m in range(n - 7, n + 8) for x in by.get(m, ()))
        if not c:
            continue
        best = max(c.values())
        near = [x for x, v in c.items() if v == best]
        if best > 2:
            out[n] = n - (near[0] if len(near) == 1 else next((x for x in near if x in by[n]), near[0]))
    return out


def entry(r):
    """(name, page, second page) of a line in the tables, without the dots between and the letters they were read as"""
    m = re.search(r'[\s.,](\d{1,4})(?:, ?(\d{1,4}))?\W*$', r)
    if not m:
        return None
    s, was = re.sub(r'[\s.·•,]{3,}.*$', '', r[:m.start() + 1]), ''
    while s != was:
        was = s
        s = re.sub(r'(?<=[\s.,·•_:;~-])[ces]{2,}$|\.[\s.csevu]{3,}$', '', s.rstrip(' .,·•_:;~-') if not re.search(r'\.[\s.csevu]{3,}$', s) else s)
    return (s, m[1], m[2]) if re.search(r"(?:[A-Za-z.]{2}|\w\)|/\d\d\)?)[)'’]?$", s) else None


def contents(pages):
    """{page: [case names]} from the tables at the front."""
    out, hold = collections.defaultdict(list), ''
    for _, _, rows in pages[:16]:
        rs = [said(r) for r in rows]
        if sum(bool(re.search(r'\w.*\d\W*$', r)) for r in rs) < 6 or any(DOCKET.search(r) for r in rs):
            continue
        for r in rs:
            m = entry(r)
            if re.search(r'^\W*(?:Case( Name)?|PAGE|CASE NAME)\b|TABLE OF CASES|ADJUDICATIONS$|OPINIONS AND ORDERS$', r, re.I):
                hold = ''
            elif m:
                s = squash(hold + ' ' + m[0])
                hold = ''
                for x in m[1:]:
                    if x:
                        out[int(x)].append(re.sub(r'[\s.·•,]{3,}.*$', '', s).strip(' .,·•'))
            else:
                hold = r if len(r) > 6 and not re.search(r'\.{4}', r) else ''
    return out


def cases(k):
    """The decisions of a volume: {page, name, lines of each page, ...}"""
    pages = volume(k)
    if not pages:
        return []
    if k.startswith('s-'):      # a slip opinion stands alone
        return [{'v': k, 'y': 0, 'page': 0, 'names': [], 'others': [], 'part': [x for x in pages if x[2]]}]
    num, names, year = printed(pages), contents(pages), int(k[:4])
    starts = []
    for at, (n, scan, rows) in enumerate(pages):
        if n not in num:
            continue
        rs = [said(r) for r in rows]
        i = next((i for i, r in enumerate(rs) if DOCKET.search(r) and not re.search(r'\b(?:at|see|DER|DEP|EHB|the)\b.{0,30}Docket', re.sub(r'(?:EHB|E[MB]B) Docket', 'Docket', r), re.I) and not re.search(r'issued', r)), None)
        listed_ = num[n] in names
        top = any(STATE.search(r) for r in rs[:9])
        if i is None and not (listed_ and top):
            continue
        if not top and any(len(r) > 66 and len(re.findall('[a-z]', r)) > .6 * len(r) for r in rs[max(0, i - 1):i + 2]):
            continue     # a mention of another case in running text
        rest = rs[i or 0:(i or 0) + 26]
        whose = next((j for j, r in enumerate(rest) if BY.search(r) or top and ISSUED.search(r)), None)
        head = next((j for j, r in enumerate(rest) if HEADS.search(r)), None)
        order = next((j for j, r in enumerate(rest) if ORDER.search(r)), None)
        if order is not None and (whose is None or order < whose) and (head is None or order < head) and not listed_:
            continue     # the order that ends a decision repeats its caption
        if whose is None and head is None and not (listed_ and top and i is not None):
            continue
        if not listed_ and not any(BY.search(r) for r in rest) and any(re.match(r'\W*(?:AND )?NOW\b', r) for r in rest):
            continue
        row = 0
        if not top and i is not None and i > 2:      # a decision that begins part-way down the page
            row = i
            while row and i - row < 6 and re.search('[A-Z]{3}', rs[row - 1]) and not re.search('[a-z]{3}', rs[row - 1]):
                row -= 1
            if row and len(rs[row - 1]) < 60 and re.search(r'(?:[A-Za-z0-9)]|Inc\.|Co\.|al\.)$', rs[row - 1]) and re.match('[A-Z]', rs[row - 1]):
                row -= 1     # the name over the caption
        no = re.findall(r'\d\d-\d{3}', ' '.join(rs[i:i + 3])) if i is not None else []
        if whose is None and head is None and starts and set(no) & set(starts[-1][4]):
            continue     # another caption in the same decision, before its order or a dissent
        starts.append((at, row, num[n], names.get(num[n], []), no))
    out = []
    for a, b in zip(starts, starts[1:] + [(len(pages), 0, 0, [], [])]):
        part = []
        for at in range(a[0], min(b[0] + (b[1] > 0), len(pages))):
            n, scan, rows = pages[at]
            rows = rows[a[1] if at == a[0] else 0:b[1] if at == b[0] else None]
            if rows and n in num:
                part.append((num[n], scan, rows))
        if part:
            out.append({'at': pages[a[0]][0], 'v': k, 'y': year, 'page': a[2], 'names': a[3], 'others': [n for p, x in names.items() if p not in {q[2] for q in starts} for n in x], 'part': part})
    return out


# ---------------------------------------------------------------- one decision
LETTER = re.compile(r"HEARING BOARD|HARRISBURG|\bSTREET|\bFLOOR|BUILDING|\bSUITE|\d{3}\W{1,3}\d{4}$|SECRETARY|MEMBER|CHAIRM|TELECO|JUDGE|VERILAW|HTTP|WWW", re.I)


def caption(rows):
    """-> (name of the first party, the docket numbers, day)"""
    rs = [said(r) for r in rows[:46]]
    head = ' '.join(rs)
    d = re.search(r'\bIssued\W{0,3}\s*(' + MONTH + r')\s+(\d{1,2})\W{1,3}(\d ?\d ?\d ?\d)', head, re.I) or re.search(r'\bBy\b.{4,90}?(' + MONTH + r')\s+(\d{1,2})\W{1,3}(\d ?\d ?\d ?\d)', head, re.I)
    day = ''
    if d:
        try:
            day = datetime.datetime.strptime(f"{d[1].title()} {d[2]} {d[3].replace(' ', '')}", '%B %d %Y').strftime('%Y-%m-%d')
        except ValueError:
            pass
    nos = []
    for i, r in enumerate(rs):
        if DOCKET.search(r):
            for x in rs[i:i + 6]:
                nos += re.findall(r'(?<![\d-])((?:19|20)?\d\d-\d{3}(?:-?[A-Z]{1,3})?(?:-?[A-Z])?)\b', x)
            break
    i = next((i for i, r in enumerate(rs) if DOCKET.search(r)), 0)
    top = max([j for j in range(i) if LETTER.search(rs[j])] + [max(-1, i - 9)]) + 1
    left, ours = [], False
    for r in rows[top:i + 9]:
        cell = [w for w in r if w[3] < 500]
        for n in range(1, len(cell)):       # what stands beside the docket number is another column
            if cell[n][1] - cell[n - 1][3] > 45:
                cell = cell[:n]
                break
        t = re.split(r'\W*(?:\b[A-Z]{2,3} )?\bDocket\b', re.sub(r'(?<=\s)(?:[^\w&\s]+|(?!of\b|al\b|et\b|[vVaA]\b)[a-z]{1,2}|[A-Z]:)(?=\s|$)', '', said(cell)))[0].strip(' :;.,|')
        if left and (re.match(r'\W*By\b', t) or HEADS.search(t) or re.match(r'\d{2,5} |(?:Room|Suite|Box|R\. ?D|P\. ?O|Attorney|c/o)\b|.{3,40} (?:Street|Avenue|Road|Building|Plaza)$|.{0,40}, (?:PA|Pa\.?|Pennsylvania)\b', t) or re.search(r'^[A-Z][A-Za-z]+ County\b|\bCount(?:y|ies)$', t) and len(left) and not re.search(r'\b(?:and|of|,)$', left[-1])):
            break
        if not left and re.search(r'^COMMON\w*|^DEPA\w*|^RESOURCES|^PROTECTION|^ENVIRONMENTAL (?:RES|PRO)', t, re.I):     # the Department began the case
            ours = True
            continue
        if not left and (re.search('^In (?:the|re)|Matter of', t, re.I) or ours and re.fullmatch(r'[vV]{1,2}[.,sy]*', t)):
            continue
        if re.fullmatch(r'v[.,sy]*|vs\.?|V\.|Vv\.?', t) or left and re.match('COMMONWEALTH|DEPARTMENT', t, re.I):
            break
        if re.search('[A-Za-z]{3}', t):
            left.append(t)
    if len(left) > 1 and difflib.SequenceMatcher(None, re.sub('[^a-z]', '', left[0].lower()), re.sub('[^a-z]', '', left[1].lower())).ratio() > .6:
        left.pop(0)      # the name printed over the page and again in the caption
    return ('Department v. ' if ours and left else '') + ' '.join(left), list(dict.fromkeys(nos)), day


KEEP = {'DER', 'DEP', 'LLC', 'LLP', 'LP', 'II', 'III', 'IV', 'PPL', 'UGI', 'EQT', 'PA', 'USA', 'CNX', 'BFI', 'SEPTA', 'UMCO', 'PECO', 'RAG', 'NPDES'}


SIGNED = re.compile(r"\W*(?:s/|(?:Acting |Chief )?(?:Administrative Law )?(?:Judge|Member|Chair(?:man|woman)?)\b.{0,60}$|.*\bEsq(?:uire|\b)|(?:DER,? )?(?:Bureau of |Law )?(?:Litigation|Library)\b|[A-Z][A-Z.,’' -]{7,45}(?:$|\W+(?:Chief |Acting )?(?:Judge|Member|Chairman|Administrative)\b)|Environmental Hearing Board\W*$)", re.S)


def noise(t):
    """Marks and stamps a scanner read as letters."""
    w = t.split()
    return len(re.findall(r"\b[A-Za-z]{4,}\b", t)) < .25 * len(w) and len(w) > 4 and not re.search(r'\d{4}', t)


def told(name, body):
    """How often the decision speaks of this party."""
    w = [x.lower() for x in re.findall("[A-Z][A-Za-z]{3,}", name) if not re.match('(?:Township|Borough|Company|Coal|Municipal|Authority|County|Corporation|City|Association|Pennsylvania|Department)$', x, re.I)]
    return 99 if not w else max(body.lower().count(x) for x in w)


def spelled(name, body):
    """A word of the name that the scan of the table misread, as the decision itself spells it."""
    seen = collections.Counter(re.findall(r"\b[A-Z][A-Za-z’'-]{3,}", body))
    has = {w.lower() for w in seen}

    def fix(m):
        w = m.group()
        if w.lower() in has or len(w) < 5 or w.lower() in ('corporation', 'company', 'incorporated', 'authority', 'township', 'borough'):
            return w if w[1:].islower() or w.isupper() or not re.search('[a-z][A-Z]', w) or re.match('Mc|Mac|De|La', w) else w[0].upper() + w[1:].lower()
        near = [(difflib.SequenceMatcher(None, w.lower(), x.lower()).ratio(), n, x) for x, n in seen.items() if n > 1 and abs(len(x) - len(w)) < 3]
        best = max(near, default=(0, 0, ''))
        return best[2] if best[0] > .84 and not best[2].isupper() else w
    return re.sub(r"[A-Za-z][A-Za-z’'-]{3,}", fix, name)


def named(one, r):
    """"Benner Township Water Authority v. DEP": as the Board cites its decisions."""
    s = squash(re.sub(r' (?:fe|ve|ce|fo|oe|ee)$|\((?:Issued |issued )?[^()]*\d[^()]*\)?|\([^()]*(?:Motion|Petition|Order|Opinion)[^()]*\)?|, ?(?:Permittees?|Intervenors?)\b.*$|\s\d{1,3}$', '', one)).strip(' .,:;-')
    s = re.sub(r'\s*&\s*', ' & ', s)
    if len([w for w in re.findall("[A-Z][A-Z’']{2,}", s) if w not in KEEP]) > 1 or s.isupper():
        s = re.sub(r"[A-Z][A-Z'’]+", lambda m: m.group() if m.group() in KEEP else m.group().lower() if m.start() and m.group() in ('OF', 'AND', 'THE', 'FOR', 'IN', 'ON', 'BY', 'ET', 'AL', 'TO') else re.sub(r"^(Mc|O'|O’)([a-z])", lambda k: k.group(1) + k.group(2).upper(), m.group()[0] + m.group()[1:].lower()), s)
    s = re.sub(r'\b(Inc|Co|Jr|Sr|Corp|Ltd|et al)\b(?!\.)', r'\1.', s)
    dept = 'DEP' if (r['day'] or f"{r['y']}-06") >= '1995-07' else 'DER'
    s = re.sub(r"\bv\.? Comm(?:onwealth)?\b.*$", f'v. {dept}', re.sub(r'^(?:Department|Comm\w*\.?) v\.', f'{dept} v.', s))
    m = re.match(r'(.*?), (DE[RP]) v\.?$', s)     # the table also lists the Department's own cases by the other side's name
    if m:
        return f'{m[2]} v. {m[1]}'
    return s if re.search(r'\bv\.? ', s) or not s else f'{s} v. {dept}'


WHO = re.compile(r"^\W*(?:Opinion )?By\b[:;.,]?\s*(?:the Board|(?:Hon\w*\.? )?((?:[A-Z][\w.’'-]*,? ?){2,5}?))(?:,? ?(?:Jr|Sr)\b\.?)?\W*(?:(?:Acting |Chief |Administrative |Law |Hearing )*(?:Member|Chair\w*|Judge|Board|Esq\w*|Examiner)|" + MONTH + r"|$)", re.I)


JUDGES = {x.split()[-1]: x for x in """Robert Broughton|Paul E. Waters|Gerald H. Goldberg|Joseph L. Cohen|Joanne R. Denworth|Dennis J. Harnish|Anthony J. Mazullo|Edward Gerjuoy|Maxine Woelfling|William A. Roth
Robert D. Myers|Terrance J. Fitzpatrick|Richard S. Ehmann|Joseph N. Mack|Bernard A. Labuskes|Thomas W. Renwand|George J. Miller|Michael L. Krancer|Michelle A. Coleman|Richard P. Mather|Steven C. Beckman""".replace('\n', '|').split('|')}


def writer(s):
    """The name of the member or judge, spelled right where a scan misread it."""
    if re.fullmatch('The Board', s, re.I):
        return 'The Board'
    for w in re.findall(r"[A-Za-z]{4,}", s):
        for k, v in JUDGES.items():
            if difflib.SequenceMatcher(None, w.lower(), k.lower()).ratio() > .74:
                return v
    s = re.sub(r',? ?(?:Jr|Sr)\b\.?|, ?(?:Ch|Mem|Judge|Acting).*$', '', s).strip(' ,.')
    if not re.fullmatch(r"(?:[A-Z][A-Za-z’'-]+|[A-Z]\.)(?: (?:[A-Z]\.|[A-Z][A-Za-z’'-]+)){1,3}", s):
        return ''
    return title(s) if s.isupper() else s


def opening(ls):
    """Takes the caption off the first page -> (author, kind of decision)"""
    flat = [(p, i, L.text) for p, x in enumerate(ls[:3]) for i, L in enumerate(x)][:60]
    who, cut, kind = '', None, ''
    for k, (p, i, t) in enumerate(flat):
        m = WHO.match(t) or WHO.match(squash(t + ' ' + flat[k + 1][2])) if k + 1 < len(flat) and re.match(r'\W*(?:Opinion )?By\b', t, re.I) else None
        if m:
            who, cut = squash(m[1] or 'The Board').strip(' ,.'), k + 1
            while cut < len(flat) and re.match(r'\W*(?:Issued\W*)?(?:' + MONTH + r'\b.{0,14}|(?:Issued|Chair\w*|Member|Judge)\W*|.{0,24}, (?:Chair\w*|Member|Judge)\W*)$', flat[cut][2], re.I):
                cut += 1
            break
    syn = next((k for k, x in enumerate(flat) if re.match(r'\W*S ?[yv] ?n ?o ?p ?s ?i ?s\b', x[2], re.I)), None)
    at = [k for k, x in enumerate(flat[:cut or syn or 45]) if HEADS.search(x[2])]
    if at:
        kind = flat[at[0]][2]
        syn = syn if syn is not None else next((k for k in range(at[0] + 1, len(flat)) if len(flat[k][2]) > 60), None)
        for k in range(at[0] + 1, cut - 1 if cut else syn or at[0] + 1):
            if len(flat[k][2]) > 90 or re.match(r'\W*By\b', flat[k][2], re.I):
                break
            kind += ' ' + flat[k][2]
    if cut is None:
        cut = syn if syn is not None else at[0] + 1 if at else next((k + 1 for k in range(len(flat) - 1, -1, -1) if ISSUED.search(flat[k][2]) or DOCKET.search(flat[k][2])), 0)
    for p, i, _ in reversed(flat[:cut]):
        del ls[p][i]
    kind = re.sub(r'\b(?:[A-Z] ){3,}[A-Z]\b', lambda m: m.group().replace(' ', ''), kind)
    kind = ' '.join(re.findall(r"\b(?:[A-Z][A-Z’']+|A|[A-Z][a-z]{3,})\b", re.sub(r'\b(?:Introduction|Background|Synopsis|Findings).*', '', kind)))
    return who, kind[:140]


def one(c):
    scan = c['part'][0][1]
    first, nos, day = caption(c['part'][0][2] + (c['part'][1][2][:12] if len(c['part']) > 1 else []))
    c['y'] = c['y'] or int(day[:4] or 0)
    c['day'] = day if day[:4] == str(c['y']) else ''
    pages = [p[2] for p in c['part']]
    lefts = margins(pages, scan)
    ls = []
    for (n, _, rows), m in zip(c['part'], lefts):
        L = luba.lines([r for r in rows if not JUNK.search(said(r))], scan, m)
        while L and re.fullmatch(r'\W*(?:\d{1,4}|[ivx]{1,5})\W*|.{0,60}\b' + str(n) + r'\W{0,3}|\W*' + str(n) + r'\. ?[A-Z].{0,60}', L[-1].text):
            L.pop()
        while L and n > 0 and re.fullmatch(r'.{0,60}\b' + str(n) + r'\W{0,3}|\W*' + str(n) + r'\. ?[A-Z].{0,60}', L[0].text):
            L.pop(0)
        ls.append(L)
    for L in ls[1:]:        # the order that ends a decision repeats its caption
        if any(STATE.search(x.text) for x in L[:6]):
            k = next((k for k, x in enumerate(L[:34]) if re.match(r'\W*(?:(?:[A-Z]+ ){0,4}[OQ0C]RDER|O ?R ?D ?E ?R)\b', x.text)), None)
            if k is None and any(DOCKET.search(x.text) for x in L[:24]):
                k = next((k for k, x in enumerate(L[:34]) if re.match(r'\W*(?:AND )?NOW\b', x.text)), None)
            if k:
                del L[:k]
    who, kind = opening(ls)
    items, notes = luba.paragraphs({'scan': scan, 'pages': []}, ls, False)
    for i in range(len(items) - 1, 0, -1):       # a sentence cut in two by a page or a crooked line
        a, b = items[i - 1], items[i]
        if a[0] != 'h' and b[0] != 'h' and (a[0] == b[0] or b[0] == 'p') and re.search(r"[a-z,-]$", text(a[1])) and re.match('[a-z]', text(b[1])):
            t = a[1][-1][0].rstrip()
            a[1][-1][0] = t[:-1] if scan and re.search('[a-z]-$', t) else t if t.endswith('-') else t + ' '
            a[1].extend(b[1])
            del items[i]
    body, on, sign = [], True, []
    for how, runs, p in items:
        t = text(runs)
        m = re.match(r'\W*DATED?\W{0,3}\s*(' + MONTH + r'\s+\d{1,2}\W{1,3}\d{4})?', t, re.I)
        if m and (m[1] or len(t) < 40) and len(body) > 2:
            if m[1]:
                body.append(['p', [[f'Dated: {m[1]}', False]], c['part'][p - 1][0]])
            on = False
            sign.append(t)
            continue
        if how == 'h' and re.search(r'OPINION|DISSENT|CONCUR|ADJUDICATION', t) and not on or not on and len(t) > 330 and not re.search(r'(?:Litigation|Counsel|Esquire|For the)', t):
            on = True
        elif (re.fullmatch(r'\W*ENVIRONMENTAL HEARING BOARD\W*.{0,120}', t) or len(t) < 400 and re.match(r'\W*(?:cc?|DE[RP]),? ?.{0,9}: |\W*[Ff]or (?:the )?(?:App|Comm|Perm|Inter|DE[RP])[\w ,/]*\W*:|.*\(via (?:electronic|e-?mail|first)', t)) and len(body) > 3:
            on = False
        if on:
            body.append([how, runs, c['part'][p - 1][0]])
        else:
            sign.append(t)
    last = max((i for i, x in enumerate(body) if x[0] == 'h' and re.search(r'ORDER|O R D E R', text(x[1]))), default=max(1, len(body) - 8))
    body = body[:last + 1] + [x for x in body[last + 1:] if text(x[1]).startswith('Dated: ') or not (len(text(x[1])) < 160 and SIGNED.match(text(x[1])) or scan and x[0] != 'h' and noise(text(x[1])))]
    if not c['day']:
        m = re.search('(' + MONTH + r')\s+(\d{1,2})\W{1,3}' + str(c['y']), ' '.join(sign), re.I)
        c['day'] = datetime.datetime.strptime(f"{m[1].title()} {m[2]} {c['y']}", '%B %d %Y').strftime('%Y-%m-%d') if m and int(m[2]) < 29 else ''
    if not who:     # from 1984 to 1990 only the signature names the member who wrote
        m = re.search(r"([A-Z][A-Za-z.’'-]+(?: [A-Z][A-Za-z.’'-]*){1,3}),? (?:Acting )?(?:Chair\w*|Member|Administrative Law Judge|Judge)", re.sub(r'.*ENVIRONMENTAL HEARING BOARD\W*', '', ' '.join(sign)), re.I)
        who = m[1] if m and len(re.findall('Member|Chair', ' '.join(sign), re.I)) == 1 else ''
    who = writer(who)
    syn = next((i for i, x in enumerate(body[:8]) if re.match(r'\W*(?:Synopsis|Syllabus)\b', text(x[1]), re.I)), None)
    about = ''
    if syn is not None:
        got = [re.sub(r'^\W*(?:Synopsis|Syllabus)\W*', '', text(body[syn][1]), flags=re.I)]
        for x in body[syn + 1:syn + 7]:
            if x[0] == 'h' or HEADS.search(text(x[1])):
                break
            got.append(text(x[1]))
            about = squash(' '.join(got))
        m = re.match(r'(?!["“]?(?:An?|The|[A-Z][a-z]{2,}) )(?:\W*\b\w{0,3}\b\W+){1,8}?(?=(?:An?|The|Where|[A-Z][a-z]{3,}) )', about)
        about = about[m.end():] if m else about
    if len(about) > 700:
        about = about[:about.rfind(' ', 0, 700)] + ' …'
    flat = [text(x[1]) for x in body]
    body = [[x[0], quiet(x[1], flat[i + 1] if i + 1 < len(flat) else ''), x[2]] for i, x in enumerate(body)]
    whole_ = ' '.join(flat)
    name = pick(c['names'], first, c['others'])
    best = max([n for n in (first, *map(sound, c['names'])) if n and told(n, whole_) < 99], key=lambda n: told(n, whole_), default='')
    if best and told(best, whole_) > 2 + 3 * told(name, whole_):       # a table entry read against the wrong page: the decision's own words decide
        name = best
    name = named(spelled(name, whole_), c) or f"EHB Docket No. {nos[0] if nos else 'not given'}"
    return {'id': f"{c['y']}-{c['page']}", 'y': c['y'], 'page': c['page'], 'name': squash(text(quiet([[name, False]]))), 'toc': bool(c['names']), 'nos': nos, 'day': c['day'], 'who': who, 'kind': kind, 'v': c['v'], 'at': c.get('at', 1), 'first': first,
            'about': squash(text(quiet([[about, False]]))), 'scan': scan, 'body': body, 'notes': [quiet(x) for x in notes]}


def sound(s):
    """A name from the tables without what was read out of the dots after it."""
    s = re.sub(r'\.[\ssceru.v,]{6,}.*$|(?<=[a-z.])[sce]{5,}.*$', '', s)
    s = re.sub(r'^.*\b(?:Case.?Name|PAGE|Page)\b\.?', '', s).strip()
    s = re.sub(r'\bC?t al\b|\bet al(?:eo|\.o)\b', 'et al', s)
    while re.search(r'\s\S+$', s) and re.fullmatch(r'[a-z0-9.,·•:;_-]+', s.split()[-1]) and s.split()[-1].strip('.,') not in ('al', 'ux', 'vir') and not s.endswith('/'):
        s = s.rsplit(' ', 1)[0]
    return re.sub(r' (?!al$)[a-z]{2}$', '', s).strip(' .,“"')


def alike(a, b):
    w = lambda x: {y for y in re.findall('[a-z]{3,}', x.lower())} - {'pennsylvania', 'water', 'authority', 'municipal', 'inc', 'company', 'the', 'and', 'der', 'dep', 'comm', 'corporation', 'township', 'borough', 'department', 'city', 'coal'}
    A, B = w(a), w(b)
    return sum(any(difflib.SequenceMatcher(None, x, y).ratio() > .79 for y in B) for x in A) / max(1, min(len(A), len(B)))


def pick(names, first, others=()):
    """The table's name for the case; the caption's where the table was misread. others: the names no decision was found for."""
    if not re.search(r'[A-Z][A-Za-z’\']{2,}', first) or re.search(r'[a-z]{3,} [a-z]{3,} [a-z]{3,}', first):
        first = ''
    names = [n for n in map(sound, names) if len(re.findall('[A-Za-z]{3,}', n)) and not re.search(r'Pa\. Code|\d\d (?:reg|Pa)|--', n)]
    ok = [n for n in names if alike(n, first) >= .5]
    if ok:
        return max(ok, key=lambda x: difflib.SequenceMatcher(None, x.lower(), first.lower()).ratio())
    if len(names) == 1 and not re.fullmatch(r'Comm\W*', names[0]) and not re.search('[A-Z]{3}', first):
        return names[0]
    more = [n for n in map(sound, others) if len(n) > 5 and difflib.SequenceMatcher(None, re.sub(r' v[.y]* Comm.*', '', n).lower(), first.lower()).ratio() > .78]
    return more[0] if more else first or (names or [''])[0]


ZIP = re.compile(r'(?<=PA )1\d{4}(?:-\d{4})?|(?<=PA\. )1\d{4}(?:-\d{4})?|(?<=Pa\. )1\d{4}(?:-\d{4})?|(?<=PA, )1\d{4}(?:-\d{4})?|(?<=Pennsylvania )1\d{4}(?:-\d{4})?|(?<=Pennsylvania, )1\d{4}(?:-\d{4})?')
PHONE = re.compile(r'\(?\b(?:215|267|412|484|570|610|717|724|814|878)\)?[ .-]{1,2}\d{3}[ .-]\d{4}\b')
RD = re.compile(r'\bR\. ?D\. ?(?:#|No\. ?)?\d+(?:,? Box \d+\w*)?|\bBox \d{2,4}\w?(?=,? [A-Z])')
quiet = lambda runs, after='': luba.quiet(runs, after, ZIP, PHONE, RD, SUSPECT)


SUSPECT = re.compile(luba.AT + r"(?<!Suite )\d{2,6}[A-Z]?,? (?:[NSEW]\.? )?[A-Z][a-z]\w*(?: [A-Z][a-z]\w*){0,3}(?:,? (?:in )?[A-Z][a-z]+)?,? (?:Pennsylvania|PA|Pa)\b(?!\.? ?(?:Code|Bull|C|D|Cmwlth|Super|EHB|St))|\b(?:resid(?:es?|ed|ing)|lives?|lived) (?:at|on) \d+|(?<=Pennsylvania )1\d{4}")


def left(t):
    """What still looks like an address after quiet(): stops the job until a person has read it."""
    return [t[max(0, a - 30):b + 40] for a, b, _ in luba.private(t, ZIP, PHONE, RD, SUSPECT)] + [m.group() for m in SUSPECT.finditer(t) if not luba.FALSE.match(m.group())]


# ---------------------------------------------------------------- build
class Board(Links):
    """Links "1990 EHB 338" to the decision that begins on that page: never to one that only contains it, since a start may have been missed."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'((?:19|20)\d\d) E\.?H\.?B\.? (\d{1,4})', 2005)
        for r in rows:
            if r['page']:
                self.start[r['y']].append((r['page'], r['id']))
        for v in self.start:
            self.start[v].sort()

    def place(self, v, p):
        return self.dec(int(v), int(p), True)


def whole(k):
    out = []
    for c in cases(k):
        t = time.time()
        faulthandler.dump_traceback_later(90, exit=False)      # which line a slow decision is stuck on
        out.append(one(c))
        faulthandler.cancel_dump_traceback_later()
        if time.time() - t > 20:
            print('slow:', c['y'], c['page'], round(time.time() - t), 'seconds', flush=True)
    return out


def build():
    with open(os.path.join(RAW, 'volumes.json'), encoding='utf-8') as f:
        vols = json.load(f)
    with multiprocessing.Pool() as pool:
        got = dict(zip(vols, pool.imap(whole, vols)))
    rows, seen = [], collections.Counter()
    for k, rs in got.items():
        for r in rs:
            if not r['y'] or sum(len(text(x[1])) for x in r['body']) < 300:
                continue
            r['id'] = f"{r['y']}-{r['page'] or (r['nos'] or [k[2:]])[0]}"
            seen[r['id']] += 1
            if seen[r['id']] > 1:
                r['id'] += f".{seen[r['id']]}"
            r['url'] = vols[k]['url'] + (f"#page={r['at']}" if r['page'] else '')
            r['cite'] = f"{r['y']} EHB {r['page']}" if r['page'] else f"EHB Docket No. {r['nos'][0] if r['nos'] else k[2:]}"
            rows.append(r)
        if not k.startswith('s-') and rs:
            print(k, len(rs), 'decisions, pages', rs[0]['page'], 'to', rs[-1]['page'], flush=True)
    L, texts, by = Board(rows), {}, collections.defaultdict(list)
    for r in rows:
        cited, out, page = [], [], 0
        for how, runs, pg in r['body']:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in r['notes']]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': [c for c in dict.fromkeys(cited) if c != r['id']], 'scan': 3 if r['scan'] else 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions from', sum(bool(x) for x in got.values()), 'of', len(vols), 'files;', *(f'{sum(bool(r[n]) for r in rows)} {w};' for n, w in (('who', 'with the author'), ('day', 'with the day'), ('about', 'described'), ('toc', 'in the tables of cases'), ('scan', 'from pictures'))),
          sum(len(t['cites']) for t in texts.values()), 'links between decisions', flush=True)
    return rows, texts, by


def main():
    rows, texts, by = build()
    if '--check' in sys.argv:
        return
    if len(rows) < 2000 and '--part' not in sys.argv:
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
            what = r['kind'].capitalize()
            note = ' · '.join(x for x in (f"Docket No{'s' if len(r['nos']) > 1 else ''}. {', '.join(r['nos'][:3])}{' and others' if len(r['nos']) > 3 else ''}" if r['nos'] and r['page'] else '', what) if x)
            out.append([r['id'], r['name'], r['who'], y, note, r['url'], ['', r['about']], [], len(by[r['id']]), 1, r['day'], '', '', r['cite']])
        write(f'v/{y}.json', out)
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], r['cite']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        luba.scan(OUT, READ, left)
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/paehb/')
    else:
        main()
