"""Opinions of the Illinois Pollution Control Board (#/code/state-agency/ilpcb).

The Board's Clerk's Office On-Line lists every case since 1970 and, for each, what was filed and decided, with the date and the file.
The site has no robots.txt and no terms on reuse, and decisions of a state body are government edicts. Only the Board's own opinions
and orders are taken, never the parties' papers or the lists of people served.

    python scripts/il_pcb.py --lists [--minutes N]   # cases and their decisions into data/raw/agency/ilpcb/, resumes where it stopped
    python scripts/il_pcb.py --fetch [--minutes N]   # the words of the opinions, resumes too; the PDFs are not kept
    python scripts/il_pcb.py [--check]               # data/raw/agency/ilpcb-out/; --check: only read and count
    python scripts/il_pcb.py --scan                  # stops when a decision may still print a private address
    python scripts/il_pcb.py --upload                # to R2, agency/ilpcb/
Runs on GitHub (.github/workflows/il-pcb.yml).
"""
import collections, datetime, difflib, gzip, json, multiprocessing, os, re, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

import or_luba as luba
from build_bia import Links, squash, supreme, upload
from build_state_regs import Statutes
from ca_tax_appeals import SMALL, STAY
from or_luba import text
from pa_ehb import margins

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ilpcb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'ilpcb-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'il_pcb_checked.txt')
words_of = lambda k: os.path.join(RAW, 'words', k + '.json.gz')
SITE = 'https://pcb.illinois.gov'
PAUSE = 1.5
MINE = re.compile(r'opinion|^(?:interim |supplemental |final )?order\b', re.I)      # not "Hearing Officer Order/Correspondence"


def ask(path, form):
    """The JSON a page of the site asks for. An outage is waited out for a while; a refusal stops the job."""
    for wait in (20, 60, 300, 900, 0):
        try:
            time.sleep(PAUSE)
            q = urllib.request.Request(SITE + path, urllib.parse.urlencode(form).encode(), {'User-Agent': 'legal-research-index/1.0'})
            with urllib.request.urlopen(q, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            print(path, e.code, flush=True)
            if e.code not in (500, 502, 503, 504) or not wait:
                raise SystemExit(f'{path}: answered {e.code}; stopping')
        except (OSError, ValueError) as e:
            print(path, repr(e)[:200], flush=True)
            if not wait:
                raise
        time.sleep(wait)


def load(name, empty):
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        return empty
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        return json.load(f)


def save(name, obj):
    p = os.path.join(RAW, name)
    with gzip.open(p + '.part', 'wt', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.part', p)


def day(s):
    """/Date(454654800000)/ is midnight in Illinois."""
    m = re.search(r'-?\d+', s or '')
    return (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=int(m[0]), hours=-5)).date().isoformat() if m else ''


def lists():
    span = 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    os.makedirs(RAW, exist_ok=True)
    cases, at, total = {}, 0, 1
    while at < total:
        d = ask('/Cases/GetCases', {'draw': 1, 'start': at, 'length': 1000, 'order[0][column]': 0, 'order[0][dir]': 'desc', 'CaseNumber': '', 'CaseName': '', 'County': '', 'CaseTypeId[]': '', 'MediaTypeId[]': '', 'CaseSubTypeID[]': '', 'CaseStatusId': -1})
        total = d['recordsTotal']
        if not d['data']:
            break
        for c in d['data']:
            cases[str(c['CaseId'])] = [c['CaseNumber'].strip(), ' '.join((c['CaseName'] or '').split()), c['CaseTypeDescription'] or '', c['MediaType'] or '', c['County'] or '']
        at += len(d['data'])
    print(len(cases), 'cases of', total, flush=True)
    if len(cases) < 15000:
        raise SystemExit('fewer cases than expected: stopping')
    save('cases.json.gz', cases)
    acts, end = load('acts.json.gz', {}), time.time() + span
    new = datetime.date.today().year - 5
    late = [k for k, c in cases.items() if (m := re.search(r'(?:19|20)\d\d', c[0])) and int(m[0]) >= new]       # may still be decided
    todo = [k for k in cases if k not in acts] or late
    print(len(todo), 'cases to look up', flush=True)
    for n, k in enumerate(todo):
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = ask('/Cases/GetCaseActivitiesById', {'draw': 1, 'start': 0, 'length': 2000, 'order[0][column]': 0, 'order[0][dir]': 'desc', 'caseId': k})
        acts[k] = [[day(a['dtActivity']), a['FileType'], ' '.join((a['ActivityNotes'] or '').split()), a['Handle'] or ''] for a in d['data'] if MINE.search(a['FileType'] or '')]
        if n % 500 == 499:
            save('acts.json.gz', acts)
            print(n + 1, cases[k][0], flush=True)
    save('acts.json.gz', acts)
    print(len(acts), 'cases looked up;', sum(map(len, acts.values())), 'opinions and orders;', sum('pinion' in a[1] for v in acts.values() for a in v), 'opinions', flush=True)


# ---------------------------------------------------------------- the opinions
def short(no):
    """PCB 1983-077 -> PCB 83-77, as the Board prints it"""
    m = re.match(r'(PCB|AC|AS|R|IEPA)\s*(\d{4})-?0*(\d+)\s*(.*)', no, re.I)
    return f"{m[1].upper()}{'' if m[1] == 'R' else ' '}{m[2][2:]}-{m[3]}{m[4].replace(' ', '')}" if m else no


def listed():
    """[{id, no, cases, y, day, name, url, type, media, county, note}]: one a file, though a file may decide several cases"""
    cases, out = load('cases.json.gz', {}), {}
    for k, v in load('acts.json.gz', {}).items():
        c = cases.get(k)
        for day_, kind, note, file in v if c else ():
            if 'pinion' not in kind or not file.startswith('File-') or not day_:
                continue
            i = f'{day_[:4]}-{file[5:]}'
            if i in out:
                if short(c[0]) not in out[i]['cases']:
                    out[i]['cases'].append(short(c[0]))
                continue
            out[i] = {'id': i, 'no': c[0], 'cases': [short(c[0])], 'y': int(day_[:4]), 'day': day_, 'name': c[1], 'url': f'{SITE}/documents/dsweb/Get/Document-{file[5:]}', 'type': c[2], 'media': c[3], 'county': c[4], 'note': note}
    return sorted(out.values(), key=lambda r: (r['day'], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    os.makedirs(os.path.join(RAW, 'words'), exist_ok=True)
    rows = listed()
    todo = [r for r in reversed(rows) if not os.path.exists(words_of(r['id']))]
    print(len(rows), 'opinions listed;', len(todo), 'to read', flush=True)
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        wait = []
        for n, r in enumerate(todo):
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            time.sleep(PAUSE)
            b = luba.get(r['url'])
            if b[:1024].find(b'%PDF') < 0:
                print('NO PDF', r['id'], r['url'], flush=True)
                continue
            p = os.path.join(tmp, r['id'] + '.pdf')
            with open(p, 'wb') as f:
                f.write(b)
            wait.append(pool.apply_async(words, (p, words_of(r['id']))))
            while len(wait := [w for w in wait if not w.ready()]) > 40:      # reading old pages is slower than fetching them
                time.sleep(2)
            if n % 200 == 199:
                print(n + 1, r['id'], flush=True)
        for w in wait:
            w.get()
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


def words(pdf, out):
    """Pictures of typed pages carry a poor reading made about 2000, so they are read again; Word files have their own text."""
    try:
        scan, pages = luba.lift(pdf)
    except Exception as e:
        print('cannot read', os.path.basename(pdf), type(e).__name__, str(e)[:100], flush=True)
        return
    finally:
        os.remove(pdf)
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump({'scan': scan, 'pages': pages}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


FURNITURE = re.compile(r'^\W*\d{1,4}\W*$|^\W*\d{1,3}\s?[-–—]\s?\d{1,4}\W*$|^\W*[-–—]\s*\d{1,4}\s*[-–—]\W*$|^\W*Printed on Recycled Paper\W*$|^\W*This (?:filing|document) .{0,40}recycled paper\W*$', re.I)
OPENS = re.compile(r'^\W*(?:[A-Z][A-Za-z’\']*,? ){0,6}(?:OPINION|ORDER|O[PF]INI[O0]N|Opinion)\b.{0,40}\b(?:B[O0]ARD|Board)\b|^\W*(?:[A-Za-z]+ (?:and|AND|IN PART AND|in part and) )?(?P<apart>CONCURRING|DISSENTING|SUPPLEMENTAL|SEPARATE|SPECIAL\w*|Concurring|Dissenting|Supplemental|Separate)\b.{0,30}\b(?:OPINION|STATEMENT|Opinion|Statement)|^\W*(?:OPINION|Opinion)\W+\([Bb]y ', re.S)
WHO = re.compile(r'\(\s*[Bb][yv]:?\s+(?:the\s+)?(?:Mr\.|Mrs\.|Ms\.|Dr\.|Board Member|Chairman)?\s*([^()]{3,70}?)\s*\)?\W*$')
CERT = re.compile(r'^\W*(?:I|1|l|L|T)\s?[,.]? [A-Z].{3,45}?(?:\bCler[kc]\b|\bhereby cert|\bcertify\b)')
RULE = re.compile(r'^\W*TITLE \d+: ')
SIGN = re.compile(r'\b(?:Board Member|Chair(?:man|woman)?|Member|P\. ?E\.)\W*$')
MEMBERS = "Aldrich Anderson Blankenship Burke Carter Currie Dumelle Flemal Forcade Fredrickson Gibson Girard Glosser Goodman Hennessey Henss Holbrook Johnson Keenan Kezelis Kissel Lawton Lin Mankowski Manning Marder Marlin Marovitz McFawn Melas Meyer Moore Nardulli Nega Novak O'Leary Odell Palivos Parker Rao Santos Satchell Seaman Theodore Tin Werner Yi Young Zalewski Zeitlin".split()
CITE = re.compile(r'\b(PCB|AC|AS|R)\s?(\d\d)\s?[-–—]\s?(\d{1,3})(?:\s?\(([A-Z])\))?\b')
WHEN = re.compile(r'\((?:[A-Z][^()]{0,30}, )?(' + r'Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|June?|July?|Aug\w*|Sept?\w*|Oct\w*|Nov\w*|Dec\w*' + r')\.? (\d{1,2}), ?((?:19|20)\d\d)\)')
ACT = re.compile(r'(\b415 ILCS )(5/\d+(?:\.\d+)?[a-z]?)(?![\d/])')
MON = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}


def one(r):
    p = words_of(r['id'])
    if not os.path.exists(p):
        return r['id'], None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        doc = json.load(f)
    pages = [luba.grouped(x, doc['scan']) for x in doc['pages']]
    ls = [[x for x in luba.lines(rows, doc['scan'], m) if not FURNITURE.search(x.text)] for rows, m in zip(pages, margins(pages, doc['scan']))]
    by, start, apart = '', None, ''
    for n, L in enumerate(ls[:4]):
        i = next((i for i, x in enumerate(L) if OPENS.match(x.text)), None)
        if i is not None:
            start = (n, i)
            break
    if start:
        n, i = start
        L, head = ls[n], ls[n][i].text
        j = i + 1
        while j < len(L) and j < i + 3 and '(' in head and ')' not in head:
            head += ' ' + L[j].text
            j += 1
        m = WHO.search(re.sub(r'\)\W*$', ')', head))
        by = squash(m[1]).rstrip(':;,') if m else ''
        if doc['scan'] and by:       # initials are often misread in the old pages, surnames seldom
            by = next(iter(difflib.get_close_matches(by.split()[-1], MEMBERS, 1, .75)), '')
        apart = (OPENS.match(L[i].text)['apart'] or '').capitalize()
        for Q in ls[:n]:
            Q.clear()
        del L[:j]
    end, rule = False, False
    for n, L in enumerate(ls):
        i = 0 if end else next((i for i, x in enumerate(L) if CERT.match(x.text) and re.search(r'cert|Cler[kc]', x.text + ' ' + ' '.join(y.text for y in L[i + 1:i + 3])) and (n or i > 1)), None)       # the clerk's certificate: signatures and lists follow
        if i is not None:
            del L[i:]
            end = True
    for n, L in enumerate(ls):
        i = 0 if rule else next((i for i, x in enumerate(L) if r['type'].startswith('Rule') and RULE.match(x.text)), None)
        if i is not None:
            del L[i:]
            rule = True
    items, notes = luba.paragraphs({'scan': doc['scan'], 'pages': [], 'join': bool(doc['scan']), 'marks': not doc['scan']}, ls, False)
    for i in range(len(items) - 1, 0, -1):       # a sentence cut in two by a page
        a, b = items[i - 1], items[i]
        if a[0] != 'h' and b[0] != 'h' and (a[0] == b[0] or b[0] == 'p') and re.search(r'[a-z,-]$', text(a[1])) and re.match('[a-z]', text(b[1])):
            t = a[1][-1][0].rstrip()
            a[1][-1][0] = t[:-1] if re.search('[a-z]-$', t) and doc['scan'] else t if t.endswith('-') else t + ' '
            a[1].extend(b[1])
            del items[i]
    while len(items) > 2 and (apart or not end) and len(t := text(items[-1][1])) < 60 and (SIGN.search(t) or not re.search(r'[.!?”"]\W*$', t) or len(t) < 12):
        items.pop()       # a signature
    if rule:
        items.append(['p', [["[The text of the rule follows in the Board's PDF.]", False]], len(pages)])
    flat = [text(x[1]) for x in items]
    items = [[x[0], quiet(x[1], flat[i + 1] if i + 1 < len(flat) else ''), x[2]] for i, x in enumerate(items)]
    return r['id'], {'body': items, 'notes': [quiet(x) for x in notes], 'by': by, 'scan': doc['scan'], 'open': start is not None, 'end': end, 'apart': apart, 'pages': len(pages)}


ZIP = re.compile(r'(?<=IL )6\d{4}(?:-\d{4})?|(?<=Illinois )6[0-2]\d{3}(?:-\d{4})?|(?<=Illinois, )6[0-2]\d{3}(?:-\d{4})?|(?<=Ill\. )6[0-2]\d{3}(?:-\d{4})?')
PHONE = re.compile(r'(?<![\w-])(?:1-)?[({]\d{3}\)? ?\d{3}[-– ]\d{4}\b|(?<![\w-])(?<!No\. )(?:1-)?\d{3}[-.]\d{3}[-.]\d{4}\b')
STREET = r"(?:Street|St\.|Road|Rd\b\.?|Avenue|Ave\b\.?|Drive|Dr\.|Lane|Ln\b\.?|Circle|Place|Terrace|Boulevard|Blvd\b\.?|Highway|Hwy\b\.?|Turnpike|Parkway|Trail)"
WAY = r"(?: (?:[NSEW]\.|[A-Z0-9][\w'’.]*)){1,3}? " + STREET
RURAL = re.compile(r"\b(?:Rural (?:Route|Delivery)|R\. ?R\.|RR|R\. ?F\. ?D\.|RFD) ?(?:No\. ?|#)?\d+(?:,? (?:Box|P\.O\. Box) \d+\w?)?"
                   r"|(?<![\w-])\d{3}[-–] ?\d\d[-–] ?\d{4}(?![\w-])|(?<=[Ss]ecurity [Nn]umber )[\dXx][\dXx –-]{7,12}\d"      # some old orders print a person's Social Security number
                   r"|\b\d{2,5}(?= \d{3,5}[NSEW]?(?: (?:North|South|East|West|N\.|S\.|E\.|W\.))? (?:Road|Street|Avenue|Lane)\b)"      # 587 1600 North Road
                   r"|(?<=\bat )\d{2,6}(?:[-–]\d+)?(?=" + WAY + r")|(?<=\bof )(?:19|20)\d\d(?=" + WAY + r",? [(A-Z])|(?<=\band )(?:19|20)\d\d(?=" + WAY + r")"
                   r"|(?<=\d, )(?:\d{5}|[3-9]\d{3})(?=" + WAY + r")|(?<=\d )\d{3,5}(?= [A-Z][a-z]+ (?:Dr|Rd|St|Ave|Ln)\. \d)|\b\d+-1/2(?= [A-Z])"
                   r"|\b(?:Apt|Apartment)\.? (?:No\. ?|#)?\d+\w?\b|(?<=Unit \d{3}, )\d+(?= [A-Z])")
SUSPECT = re.compile(luba.AT + r"(?<!Suite )\d{2,6}[A-Z]?,? (?:[NSEW]\.? )?[A-Z][a-z]\w*(?: [A-Z][a-z]\w*){0,3}(?:,? (?:in )?[A-Z][a-z]+)?,? (?:Illinois|IL)\b(?!\.? ?(?:Code|App|Rev|Reg|Adm|St|Pollution|Environmental|Dec|Supreme|2d|Compiled|Commerce|Department|Register))|\b(?:resid(?:es?|ed|ing)|lives?|lived) (?:at|on) \d+")
LOCAL = (ZIP, PHONE, RURAL, SUSPECT)
quiet = lambda runs, after='': luba.quiet(runs, after, *LOCAL)


# the Agency's own offices, survey lines, numbers of public comments and stages of a cleanup
FINE = re.compile(r"Churchill R|\bN(?:orth|\.)? Grand Ave|1701 S(?:outh|\.)? First Ave|Principal Meridian|\bRange \d|\bPC \d+|\bStage \d|Network Pl")


def left(t):
    """What still looks like an address after quiet(): stops the job until a person has read it."""
    got = [(m.start(), m.end()) for m in SUSPECT.finditer(t) if not luba.FALSE.match(m.group()) and not luba.YEARS.match(m.group())]
    return [t[max(0, a - 30):b + 40] for a, b in [(a, b) for a, b, _ in luba.private(t, *LOCAL)] + got if not FINE.search(t[max(0, a - 12):b + 40])]


# ---------------------------------------------------------------- build
class Board(Links):
    """Links "PCB 73-313 (Jan. 31, 1974)" to that opinion, a bare "PCB 73-313" when the case has only one, and "415 ILCS 5/39" to the Act."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'(?!)()()', 2005)
        self.no = collections.defaultdict(list)
        for r in rows:
            for c in r['cases']:
                self.no[re.sub(r'\(.*|PC$', '', c.replace(' ', ''))].append((r['day'], r['id']))
        self.codes = Statutes('il', 'il415')

    def find(self, m, after, year, here):
        got = self.no.get(f'{m[1]}{m[2]}-{int(m[3])}', [])
        w = WHEN.search(after)
        if w and not CITE.search(after[:w.start()]):
            d = f'{w[3]}-{MON[w[1][:3].lower()]:02d}-{int(w[2]):02d}'
            return next((k for x, k in got if x == d and k != here), None)
        return got[0][1] if len(got) == 1 and got[0][1] != here and int(got[0][0][:4]) <= year else None

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark([(t, i) for t, i in runs], year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in sorted([*CITE.finditer(p), *ACT.finditer(p)], key=lambda m: m.start()):
                if m.re is CITE:
                    k = self.find(m, p[m.end():m.end() + 60], year, here)
                    to, a = 'n:' + k if k else None, m.start()
                    if k:
                        cited.append(k)
                else:
                    k = self.codes.key(m[2])
                    to, a = 'c:' + k if k else None, m.start()
                if to and a >= at:
                    out += [p[at:a], [to, p[a:m.end()]]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


KEEP = STAY | {'IEPA', 'USEPA', 'EPA', 'IDOT', 'INC', 'USA', 'ESG', 'RCRA', 'NPDES', 'PCB', 'VOM', 'NOX', 'SO2', 'UST', 'LUST', 'CWA', 'SDWA', 'UIC', 'IIT', 'SCA', 'USX', 'CECO', 'CIPS', 'CILCO', 'AKZO', 'PPG', 'BFI'} - {'INC', 'AKZO'}


def named(s):
    s = re.sub(r'\s+([.,])', r'\1', squash(s))
    s = re.sub(r' (?:v|V|vs|VS)\.? (?=\S)', ' v. ', s)

    def low(m):
        w = m.group()
        if w in KEEP or len(w) > 1 and not re.search('[AEIOUY]', w) and w not in ('JR', 'SR', 'DR', 'MR', 'MRS', 'LTD', 'ST', 'MT', 'FT'):
            return w
        if m.start() and w in SMALL:
            return w.lower()
        return re.sub(r"^(Mc|O'|O’)([a-z])", lambda k: k[1] + k[2].upper(), w[0] + w[1:].lower())
    parts = s.split(' v. ')
    for i, p in enumerate(parts):
        t = re.sub(r'\b(?:IEPA|USEPA|EPA)\b', '', p)
        if len(re.findall('[A-Z]', t)) > .6 * len(re.findall('[A-Za-z]', t) or 'x'):
            parts[i] = re.sub(r"[A-Z][A-Z'’]+", low, p)
    s = re.sub(r'^In the Matter of:?\s*', 'In the Matter of ', ' v. '.join(parts), flags=re.I)
    s = s.replace(', v. ', ' v. ')
    return s.strip(' ,-')


# numbers in a case name that are no address of a person: a rule, a permit, a company called after its building
NOTHOME = re.compile(r"(?<=Code )\d{3}|(?<=\bLM )\d+|(?<=District )\d+|(?<=Trust #)\d+|\b\d+(?:-\d+)?(?= (?:[A-Z][\w.]* ){1,4}?(?:\w+, )?(?:LLC|L\.L\.C|L\.P\.|Venture|Building Partnership|Homeowners|Condominium|Quick Stop))|\b\d+(?= (?:\w+\.? ){1,3}\w+, (?:LLC|L\.L\.C|L\.P\.))")


def name(s):
    kept = []
    s = NOTHOME.sub(lambda m: kept.append(m.group()) or '\ue000', named(s))
    s = squash(text(quiet([[s, False]])))
    return re.sub('\ue000', lambda m: kept.pop(0), s)


def build(rows):
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    L, texts, by = Board(rows), {}, collections.defaultdict(list)
    for r in rows:
        r['name'] = name(r['name'])
        m = re.match(r'(?:.{0,40}?Opinion(?: and Order)?|(?:Interim )?Order) of the Board(?: by ([^:]{3,60}))?\s*(?::\s*(.*))?$', r['note'], re.I)
        r['by'], r['about'] = (m[1] or '', m[2] or '') if m else ('', '')
        r['about'] = squash(text(quiet([[r['about'], False]])))
        r['about'] = r['about'][:1].upper() + r['about'][1:]
        d = got[r['id']]
        if not d or sum(len(text(x[1])) for x in d['body']) < 200:
            continue
        r.update({k: d[k] for k in ('open', 'end', 'scan', 'apart')})
        r['by'] = re.sub(r'\b([A-Z]\.) (?=[A-Z]\.)', r'\1', re.sub(r'(?<=\.),', '', r['by']) or d['by'])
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
    print(len(rows), 'opinions;', len(texts), 'with text;', *(f'{sum(bool(r.get(n)) for r in rows)} {w};' for n, w in (('by', 'with the member'), ('about', 'with the outcome'), ('open', 'start at the title'), ('end', 'end at the certificate'), ('scan', 'read from pictures'))),
          sum(len(t['cites']) for t in texts.values()), 'links between opinions;', sum('["c:il415' in json.dumps(t['p']) for t in texts.values()), 'link to the Act', flush=True)
    return texts, by


def main():
    rows = listed()
    texts, by = build(rows)
    if '--check' in sys.argv:
        return
    if (len(rows) < 8000 or len(texts) < 400) and '--part' not in sys.argv:
        raise SystemExit('fewer opinions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], r['name'], r.get('by', ''), y, ' · '.join(x for x in (r.get('apart') and r['apart'] + ' opinion', r['type'], r['media'].replace(',', ', '), r['county'] + ' County' if r['county'] not in ('', 'Statewide', 'Multiple') else '') if x), r['url'], ['', r.get('about', '')], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', ', '.join(r['cases'][:4])] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], r['cases'][0]] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--lists' in sys.argv:
        lists()
    elif '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        luba.scan(OUT, READ, left)
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/ilpcb/')
    else:
        main()
