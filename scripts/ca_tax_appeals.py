"""Decisions in California tax appeals (#/code/state-agency/caota).

The Office of Tax Appeals' website lists the formal opinions of the State Board of Equalization on franchise and income tax from
1930 to 2015 and, year by year, its own opinions since 2018, with the citation, the month, the kind of opinion and the issues, each
linked to a PDF. Its conditions of use say that what it presents is in the public domain unless marked otherwise, and decisions of a
state body are government edicts besides. robots.txt asks for ten seconds between requests.

    python scripts/ca_tax_appeals.py --fetch [--minutes N]   # lists and words into data/raw/agency/caota/, resumes where it stopped
    python scripts/ca_tax_appeals.py [--check]               # data/raw/agency/caota-out/; --check: only read and count
    python scripts/ca_tax_appeals.py --scan                  # stops when a decision may still print a private address
    python scripts/ca_tax_appeals.py --upload                # to R2, agency/caota/
Runs weekly on GitHub (.github/workflows/ca-tax-appeals.yml). The PDFs are not kept, only their words.
"""
import collections, datetime, gzip, html, json, multiprocessing, os, re, sys, tempfile, time

import or_luba as luba
from build_bia import Links, squash, supreme, upload
from build_state_regs import Statutes
from or_luba import get, text
from pa_ehb import MONTH, margins

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'caota')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'caota-out')
READ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ca_tax_appeals_checked.txt')
SITE = 'https://ota.ca.gov'
PAUSE = 10
words_of = lambda k: os.path.join(RAW, 'words', k + '.json.gz')


# ---------------------------------------------------------------- the lists
clean = lambda h: squash(html.unescape(re.sub(r'<[^>]+>', ' ', h)))
CITE = re.compile(r'((?:19|20)?\d\d)\s*[-–_]\s*(SBE|OTA)\s*[-–_]\s*(\d{1,3})\s*[-–]?\s*([A-Z])?', re.I)


def listed():
    """[{id, cite, y, name, url, prec, issues}], each citation once. An OTA number that ends in P is a precedential opinion."""
    out = {}
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        with open(os.path.join(RAW, 'ls', f), encoding='utf-8', errors='replace') as g:
            h = g.read()
        for tr in re.findall(r'<tr class="row-\d+[^"]*">(.*?)</tr>', h, re.S):
            td = re.findall(r'<td class="column-\d+">(.*?)</td>', tr, re.S)
            a = td and re.search(r'href="([^"]+?\.pdf)"[^>]*>(.*?)</a>', td[0], re.S)
            m = a and next((m for m in (CITE.fullmatch(clean(x)) for x in td[1:]) if m), None)
            if not m:
                continue       # notices of errata, and entries without a citation
            y = int(m[1]) if len(m[1]) == 4 else 1900 + int(m[1]) if int(m[1]) > 25 else 2000 + int(m[1])
            kind, n, end = m[2].upper(), int(m[3]), (m[4] or '').upper()
            cite = f"{y if y > 1999 else y % 100}-{kind}-{n:03d}{('' if kind == 'OTA' else '-') + end if end else ''}"
            k = f"{y}-{kind.lower()}-{n:03d}{end.lower() if end != 'P' else ''}"
            rest = [clean(x) for x in td[1:]]
            row = {'id': k, 'cite': cite, 'y': y, 'name': clean(a[2]), 'url': html.unescape(a[1]).replace('http://', 'https://').replace('.govhref/', '.gov/'),
                   'prec': kind == 'SBE' or end == 'P', 'kind': kind, 'issues': rest[-1] if len(rest) > 4 and not CITE.fullmatch(rest[-1]) and 'recedential' not in rest[-1] else ''}
            if k not in out or row['issues'] and not out[k]['issues']:
                out[k] = row
    return sorted(out.values(), key=lambda r: (r['y'], r['kind'], r['id']))


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'words'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)
    first = get(SITE + '/opinions/')
    if first.count(b'.pdf') < 4000:
        raise SystemExit('the list of opinions is shorter than expected: stopping')
    with open(os.path.join(RAW, 'ls', 'opinions.html'), 'wb') as f:
        f.write(first)
    this = datetime.date.today().year
    for u in dict.fromkeys(re.findall(r'href="https?://ota\.ca\.gov/(20\d\d-(?!precedential)[a-z-]*opinions[a-z0-9-]*)/"', first.decode('utf-8', 'replace'))):
        p = os.path.join(RAW, 'ls', u + '.html')
        if 'precedential' in u or os.path.exists(p) and int(u[:4]) < this - 1:
            continue
        time.sleep(PAUSE)
        d = get(f'{SITE}/{u}/')
        if b'tablepress' in d:
            with open(p, 'wb') as f:
                f.write(d)
    rows = listed()
    todo = [r for r in reversed(rows) if not os.path.exists(words_of(r['id']))]
    print(len(rows), 'opinions listed;', len(todo), 'to read', flush=True)
    if len(rows) < 6000:
        raise SystemExit('fewer opinions than expected: stopping')
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        wait = []
        for n, r in enumerate(todo):
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            time.sleep(PAUSE)
            b = get(r['url'])
            if b[:1024].find(b'%PDF') < 0:
                print('NO PDF', r['id'], r['url'], flush=True)
                continue
            p = os.path.join(tmp, r['id'] + '.pdf')
            with open(p, 'wb') as f:
                f.write(b)
            wait.append(pool.apply_async(keep, (p, words_of(r['id']))))
            wait = [w for w in wait if not w.ready()]
            if n % 100 == 99:
                print(n + 1, r['id'], flush=True)
        for w in wait:
            w.get()
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


def keep(pdf, out):
    """The old opinions are pictures under a text the Board had typed into them: that text is better than a new reading."""
    try:
        scan, pages = luba.lift(pdf, typed=True)
    except Exception as e:
        print('cannot read', os.path.basename(pdf), type(e).__name__, str(e)[:100], flush=True)
        return
    finally:
        if out.startswith(RAW) and pdf.startswith(tempfile.gettempdir()):
            os.remove(pdf)
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump({'scan': scan, 'pages': pages}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


# ---------------------------------------------------------------- one opinion
FURNITURE = re.compile(r'DocuSign Envelope|^\W*(?:19|20)\d\d\s*[–-]\s*(?:OTA|SBE)\s*[–-]\s*\d+\w?\W*$|^\W*(?:Non-?)?[Pp]recedential\W*$|^\W*(?:Page )?\d{1,4}[A-Z]?\W*$|^\W*[–-]\s*\d{1,4}\s*[A-Z]?\s*[–-]\W*$', re.I)
RUNNING = re.compile(r'^\W*(?:Appeals?|Petitions?|Consolidated Appeals?|In the Matter) of (?:the )?.{2,140}$', re.I)
OPENS = re.compile(r"^\W*(?:O ?P ?I ?N ?I ?O ?N|(?:[A-Z'’]+ ){0,9}(?:OPINION|ORDER)(?: [A-Z'’]+){0,12})\W*(?:\d/?)?\W*$")
JUDGE = re.compile(r"^\W*((?:[A-Z][A-Za-z’'-]*\.? ?){2,5}),? (?:Presiding |Chief |Lead )?(?:Administrative Law Judges?|ALJ|Hearing Officer)\s?:\s*")
ENDS = re.compile(r'^\W*(?:(?:Presiding |Chief |Lead )?Administrative Law Judges?\b.{0,40}$|We [Cc]oncur|I [Cc]oncur\W*$|Date Issued|ATTEST|.{0,40}, ?(?:Acting )?(?:Chair(?:man|woman)?|Member|Executive (?:Secretary|Director))\W*(?:\S+ ?){0,4}$|Executive (?:Secretary|Director))', re.S)
ISSUE = re.compile(r"[^.]*\b(?:(?:issues?|questions?)\b[^.]{0,120}\b(?:is|are|was|were|concerns?|presented|be decided)\b[^.]{0,120}\b(?:whether|did|is|the|what|if)\b|[Ww]e must (?:decide|determine) whether)[^.]*(?:(?:\.(?=\d|[A-Za-z]\.|,| [a-z])|(?<=\b[A-Z])\.|(?<=\bM[rs])\.|(?<=\bvs)\.|(?<=\bv)\.|(?<=\b(?:St|Dr|No|Co))\.(?= [A-Z\d])|(?<=\bMrs)\.)[^.]*)*\.")


bare = lambda s: re.sub('[^a-z]', '', s.lower())


def one(r):
    p = words_of(r['id'])
    if not os.path.exists(p):
        return r['id'], None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        doc = json.load(f)
    pages = [luba.grouped(x, doc['scan']) for x in doc['pages']]
    ls = []
    for n, (rows, m) in enumerate(zip(pages, margins(pages, doc['scan']))):
        L = [x for x in luba.lines(rows, doc['scan'], m) if not FURNITURE.search(x.text) or x.text.strip().isdigit() and len(ls) and False]
        if n:
            for at in (0, 0, -1):
                if len(L) > 1 and RUNNING.match(L[at].text) and (at or L[1].top - L[0].top > 24 or len(L[0].text) < 70) and not re.search(r'\b(?:from|against|is|was|are)\b', L[at].text):
                    L.pop(at)
                    if at == 0 and L and len(L[0].text) > 4 and bare(L[0].text) in bare(r['name']):
                        L.pop(0)      # a long name goes on in a second line
        ls.append(L)
    day, by = '', ''
    flat = squash(' '.join(x.text for L in ls for x in L))
    m = (re.search(r'(?:Done at|Dated at|dated? at)\b.{4,60}?(\d{1,2})\s?(?:st|nd|rd|d|th)?\s?(?:day)? ?of\s?(' + MONTH + r'),?\s?((?:19|20)\d\d)', flat, re.I)
         or re.search(r'Date Issued:?\s*(\d{1,2})/(\d{1,2})/(\d{4})', flat) or re.search(r'\b(\d{1,2})/(\d{1,2})/(20\d\d) (?:Date Issued)', flat) or re.search(r'\bADOPTED:? (' + MONTH + r') (\d{1,2}), ?(\d{4})', flat, re.I))
    if m:
        try:
            g = m.groups()
            day = (datetime.date(int(g[2]), int(g[0]), int(g[1])) if g[1].isdigit() and g[0].isdigit() else datetime.datetime.strptime(f'{g[0]} {g[1].title()} {g[2]}' if g[0].isdigit() else f'{g[1]} {g[0].title()} {g[2]}', '%d %B %Y').date()).isoformat()
        except ValueError:
            pass
    if day and abs(int(day[:4]) - r['y']) > 1:
        day = ''
    kind = ''
    k = next(((p, i) for p, L in enumerate(ls[:3]) for i, x in enumerate(L) if OPENS.match(x.text)), None)
    if k:
        kind = [ls[k[0]][k[1]].text]
        while k[1] + 1 < len(ls[k[0]]) and luba.CAPS(ls[k[0]][k[1] + 1].text) and len(ls[k[0]][k[1] + 1].text) < 80:
            k = (k[0], k[1] + 1)
            kind.append(ls[k[0]][k[1]].text)
        kind = squash(re.sub(r"[^A-Za-z’' -]", ' ', ' '.join(kind))).replace('O P I N I O N', 'OPINION')
        for L in ls[:k[0]]:
            L.clear()
        del ls[k[0]][:k[1] + 1]
    if r['kind'] == 'OTA':
        for p_, L in enumerate(ls[:3]):
            i = next((i for i, x in enumerate(L) if JUDGE.match(squash(x.text + ' ' + (L[i + 1].text if i + 1 < len(L) else '')))), None)
            if i is not None:
                for Q in ls[:p_]:
                    Q.clear()
                del L[:i]
                break
    items, notes = luba.paragraphs({'scan': doc['scan'], 'pages': [], 'join': r['y'] < 1996, 'marks': True}, ls, False)
    for i in range(len(items) - 1, 0, -1):       # a sentence cut in two by a page
        a, b = items[i - 1], items[i]
        if a[0] != 'h' and b[0] != 'h' and (a[0] == b[0] or b[0] == 'p') and re.search(r'[a-z,-]$', text(a[1])) and re.match('[a-z]', text(b[1])):
            t = a[1][-1][0].rstrip()
            a[1][-1][0] = t[:-1] if re.search('[a-z]-$', t) and r['y'] < 2000 else t if t.endswith('-') else t + ' '
            a[1].extend(b[1])
            del items[i]
    if items:
        m = JUDGE.match(text(items[0][1])) if r['kind'] == 'OTA' else None
        by = luba.squash(m[1]).title() if m and m[1].isupper() else squash(m[1]) if m else ''
    done = next((i for i, x in reversed(list(enumerate(items))) if i > len(items) // 3 - 1 and re.search(r'\b(?:Done|Dated|DONE) at\b', text(x[1]))), None)
    if done is not None and r['kind'] == 'SBE':
        items = items[:done + 1]
    else:
        last = max((i for i, x in enumerate(items) if x[0] == 'h' and re.search(r'DISPOSITION|ORDER|Disposition|HOLDING', text(x[1]))), default=len(items) * 2 // 3)
        cut = next((i for i, x in enumerate(items) if i > last and ENDS.search(text(x[1]))), None)
        if cut is not None:
            more = next((i for i, x in enumerate(items) if i > cut and (x[0] == 'h' and re.search('CONCUR|DISSENT', text(x[1]), re.I) or JUDGE.match(text(x[1])))), None)     # a separate opinion follows
            while cut > last + 1 and len(text(items[cut - 1][1])) < 45 and not re.search(r'[.:;]$', text(items[cut - 1][1])):
                cut -= 1     # the name over the title
            items = items[:cut] + (items[more:] if more else [])
    about = r['issues']
    whole = ' '.join(text(x[1]) for x in items[:14])
    if not about:
        m = ISSUE.search(whole)
        about = squash(m.group()) if m else ''
        about = re.sub(r'(?<=[a-z.,])\d{1,2}/?(?= )|\s?\d/(?= )|[⁰¹²³⁴⁵⁶⁷⁸⁹]+', '', about)
        about = re.sub(r'^[^.?!]{0,60}(?:\.\d\d)?[^.?!]{0,160}?(?<![.?!”"]) (?=The (?:\w+ ){0,3}(?:questions?|issues?) )', '', about)      # the end of a sum in the margin
        about = re.sub(r'^[^A-Za-z“"(‘]+(?=[A-Z])', '', about)
    if len(about) > 600:
        about = about[:about.rfind(' ', 0, 600)] + ' …'
    flat = [text(x[1]) for x in items]
    items = [[x[0], quiet(x[1], flat[i + 1] if i + 1 < len(flat) else ''), x[2]] for i, x in enumerate(items)]
    return r['id'], {'body': items, 'notes': [quiet(x) for x in notes], 'by': by, 'day': day, 'kind': kind[:120], 'about': squash(text(quiet([[about, False]]))), 'scan': doc['scan']}


ZIP = re.compile(r'(?<=CA )9\d{4}(?:-\d{4})?|(?<=California )9\d{4}(?:-\d{4})?|(?<=California, )9\d{4}(?:-\d{4})?|(?<=Calif\. )9\d{4}(?:-\d{4})?')
PHONE = re.compile(r'\(?\b(?:209|213|310|323|408|415|424|442|510|530|559|562|619|626|628|650|657|661|669|707|714|747|760|805|818|831|858|909|916|925|949|951)\)?[ .-]{1,2}\d{3}[ .-]\d{4}\b|\(\d{3}\) ?\d{3}-\d{4}\b|(?<![\w-])(?<!No\. )\d{3}-\d{3}-\d{4}\b')
quiet = lambda runs, after='': luba.quiet(runs, after, ZIP, PHONE, None, SUSPECT)
SUSPECT = re.compile(luba.AT + r"(?<!Suite )\d{2,6}[A-Z]?,? (?:[NSEW]\.? )?[A-Z][a-z]\w*(?: [A-Z][a-z]\w*){0,3}(?:,? (?:in )?[A-Z][a-z]+)?,? (?:California|CA|Calif)\b(?!\.? ?(?:Code|App|Rptr|St|L))|\b(?:resid(?:es?|ed|ing)|lives?|lived) (?:at|on) \d+|(?<=California )9\d{4}")


def left(t):
    """What still looks like an address after quiet(): stops the job until a person has read it."""
    return [t[max(0, a - 30):b + 40] for a, b, _ in luba.private(t, ZIP, PHONE, None, SUSPECT)] + [m.group() for m in SUSPECT.finditer(t) if not luba.FALSE.match(m.group()) and not luba.YEARS.match(m.group())]


# ---------------------------------------------------------------- build
OWN = re.compile(r'\b((?:19|20)?\d\d)\s?[-–]\s?(SBE|OTA)\s?[-–]\s?(\d{3})(?:-?([A-Z])\b)?', re.I)
CODE = re.compile(r'((?:\bR&TC,? (?:sections?|§§?) ?|\bRev\. ?(?:&|and) ?Tax\. ?Code,? ?§§? ?|\bRevenue and Taxation Code (?:\(R&TC\) )?(?:sections?|§§?) ?))(\d{3,6}(?:\.\d+)?)')


class Board(Links):
    """Links "82-SBE-012" and "2019-OTA-408P" to the opinion, and sections of the Revenue and Taxation Code cited since 1994, when it was renumbered."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'(?!)()()', 2005)
        self.no = {r['id']: r['y'] for r in rows}
        self.codes = Statutes('ca', 'cartc')

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark([(t, i) for t, i in runs], year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in sorted([*OWN.finditer(p), *CODE.finditer(p)], key=lambda m: m.start()):
                if m.re is OWN:
                    y = int(m[1]) if len(m[1]) == 4 else 1900 + int(m[1]) if int(m[1]) > 29 else 2000 + int(m[1])
                    e = (m[4] or '').lower()
                    k = f"{y}-{m[2].lower()}-{m[3]}{'' if e == 'p' else e}"
                    ok = k in self.no and k != here and self.no[k] <= year + 1
                    to, a = 'n:' + k if ok else None, m.start()
                    if ok:
                        cited.append(k)
                else:
                    k = self.codes.key(m[2]) if year > 1993 else None
                    to, a = 'c:' + k if k else None, m.start(2)
                if to and a >= at:
                    out += [p[at:a], [to, p[a:m.end()]]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


SMALL = {'AND', 'OF', 'THE', 'FOR', 'ET', 'AL', 'DBA', 'AS', 'IN', 'BY', 'OR', 'A', 'TO', 'FORMERLY'}
STAY = {'LLC', 'LP', 'LLP', 'II', 'III', 'IV', 'JR', 'SR', 'USA', 'IBM', 'PPG', 'CTS', 'VSI', 'PDA', 'BSR', 'AMP', 'CTI', 'CRG', 'NASSCO', 'NV', 'TV', 'RKO', 'MGM', 'CBS', 'NBC', 'ABC', 'TRW', 'FMC', 'GTE', 'ITT', 'JCB', 'MCA'}


def named(s):
    s = re.sub(r',?\s*(?:NO\. )?\d{7},?', ',', squash(s)).replace(',,', ',')
    s = re.sub(r'\s+([.,])', r'\1', re.sub(r', (?:TAXPAYER|ASSUMER|TRANSFEREE)\b.*$', '', s, flags=re.I))
    if len(re.findall('[A-Z]', s)) > .7 * len(re.findall('[A-Za-z]', s) or 'x'):
        s = re.sub(r"[A-Z][A-Z'’]+", lambda m: m.group() if m.group() in STAY and m.group() not in ('JR', 'SR') or not re.search('[AEIOUY]', m.group()) and m.group() not in ('JR', 'SR', 'DR', 'MR', 'MRS', 'LTD', 'ST') else m.group().lower() if m.start() and m.group() in SMALL else
                   re.sub(r"^(Mc|O'|O’)([a-z])", lambda k: k[1] + k[2].upper(), m.group()[0] + m.group()[1:].lower()), s)
    return re.sub(r'[ ,-]* (?:PFR|\(PFR\)|Petition for Rehearing)$', '', s).strip(' ,-')


def build(rows):
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 20))
    L, texts, by = Board(rows), {}, collections.defaultdict(list)
    for r in rows:
        r['name'] = squash(text(quiet([[named(r['name']), False]])))
        d = got[r['id']]
        if not d or sum(len(text(x[1])) for x in d['body']) < 200:
            continue
        r.update({k: d[k] for k in ('by', 'day', 'about', 'scan')}, what=d['kind'])
        cited, out, page = [], [], 0
        for how, runs, pg in d['body']:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in d['notes']]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': [c for c in dict.fromkeys(cited) if c != r['id']], 'scan': 3 if d['scan'] or r['y'] < 1995 else 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'opinions;', len(texts), 'with text;', *(f'{sum(bool(r.get(n)) for r in rows)} {w};' for n, w in (('by', 'with the judge'), ('day', 'with the day'), ('about', 'with the issue'))),
          sum(len(t['cites']) for t in texts.values()), 'links between opinions;', sum('["c:cartc' in json.dumps(t['p']) for t in texts.values()), 'link to the tax code', flush=True)
    return texts, by


def main():
    rows = listed()
    texts, by = build(rows)
    if '--check' in sys.argv:
        return
    if (len(rows) < 6000 or len(texts) < 400) and '--part' not in sys.argv:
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
        out = []
        for r in rs:
            what = r.get('what', '').capitalize()
            note = ' · '.join(x for x in ('State Board of Equalization' if r['kind'] == 'SBE' else 'Precedential' if r['prec'] else 'Not precedential', what if what.lower() != 'opinion' else '') if x)
            out.append([r['id'], r['name'], r.get('by', ''), y, note, r['url'], ['', r.get('about') or r['issues']], [], len(by[r['id']]), 1 if r['id'] in texts else 0, r.get('day', ''), '', '', r['cite']])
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
        upload(OUT, 'agency/caota/')
    else:
        main()
