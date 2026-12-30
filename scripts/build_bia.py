"""Build the immigration precedent decisions reader (#/code/agency/bia, docs/app-agency-text.js) from what fetch_bia.py saved.

    python scripts/build_bia.py [--check]      # build; --check: report only
    python scripts/build_bia.py --upload       # send the built files to r2:opinions/agency/bia/ (needs boto3 and the R2_* keys)

Needs poppler's pdftohtml and docs/data/scotus.js (to link U.S. Reports citations). Output, data/raw/agency/bia-out/, JSON:
    index.json      {got, total, texts, vols: [[volume, decisions, first year, last year]], by: [[label, n]]}
    v/<volume>.json [[page, name, decided by, year, interim decision no., PDF address, [headnotes], [[what, id]] later treatment,
                     decisions here that cite it, has text]] in page order
    tx/<volume>-<page>[b].json  {p: [items], f: [footnotes], cites: [ids], by: [ids]}
An id is "<volume>-<page>", with "b" for a second decision that starts on the same page. Items: ["p", pieces, first printed page
number on it or 0, 1 for an indented quotation], ["h", pieces], ["row", [left, right]]. A piece is text, ["i", text] for italics or [target, text] for a
link: "n:29-839" another decision here, "u:<case id>", "c:8/1158" the U.S. Code, "r:8/1003/1003.1" the C.F.R.

Later treatment is read only from the headnotes of later precedent decisions ("Matter of X, 23 I&N Dec. 1 (A.G. 2001),
overruled"), so it doesn't include what the courts of appeals or the Supreme Court did.
"""
import collections, gzip, hashlib, html, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

from private_numbers import mask

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'bia')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'bia-out')
SUP = dict(zip('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹'))
CITE = r'(\d{1,2})\s*I\s*&\s*N\.?\s*Dec\.?\s*(?:at\s*)?(\d{1,4})'


def squash(s):
    return re.sub(r'\s+', ' ', s).strip()


def tidy(s):
    """Windows-1252 punctuation that came through as control characters, and the space missing before a numbered headnote."""
    s = re.sub(r'[\x80-\x9f]', lambda m: m.group().encode('latin-1').decode('cp1252', 'ignore'), s)
    return squash(re.sub(r'(?<=[a-z][.;])(?=\(\d{1,2}\) )', ' ', s))


def title(n):
    """ACOSTA HIDALGO -> Acosta Hidalgo; initials (A-R-C-G-) and short company forms stay."""
    keep = {'LLC', 'LLP', 'USA', 'II', 'III', 'IV', 'INS', 'DHS', 'YMCA', 'IBM', 'TWA', 'KLM', 'SS', 'NY'}
    small = {'OF', 'AND', 'THE', 'FOR', 'IN', 'ON', 'BY', 'ET', 'AL', 'AS'}

    def word(m):
        w = m.group()
        if w in keep or len(w) == 1:
            return w
        if w in small and m.start():
            return w.lower()
        return re.sub(r"^(Mc|O')([a-z])", lambda k: k.group(1) + k.group(2).upper(), w[0] + w[1:].lower())
    n = re.sub(r',?\s*\d+ I ?& ?N Dec.*$', '', n.replace('\u2011', '-'))
    n = re.sub(r"(?<!\d)[A-Z\u00c0-\u00de]+(?:'[A-Z]+)?(?![a-z])", word, re.sub(r'\bHAll\b', 'HALL', n))
    return re.sub(r'(?<=[a-z]{4})-$', '', n).replace('1ST VER', '1st ver.')


# ---------------------------------------------------------------- lines of a PDF
class Line:
    __slots__ = ('top', 'left', 'right', 'size', 'runs', 'page')


def read(path):
    """[[Line]] by page. -hidden reads the text layer under a scanned page."""
    x = subprocess.run(['pdftohtml', '-xml', '-i', '-hidden', '-stdout', path], capture_output=True, timeout=300).stdout.decode('utf-8', 'replace')
    sizes = {i: int(s) for i, s in re.findall(r'<fontspec id="(\d+)" size="(-?\d+)"', x)}
    pages = []
    for pg in re.findall(r'<page [^>]*>(.*?)</page>', x, re.S):
        items = []
        for top, left, w, h, f, t in re.findall(r'<text top="(-?\d+)" left="(-?\d+)" width="(-?\d+)" height="(-?\d+)" font="(\d+)">(.*?)</text>', pg, re.S):
            words = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ').replace('\xad', '-')
            if words.strip():
                items.append([int(top), int(left), int(w), int(h), sizes.get(f, 0), words, bool(re.search(r'<i>', t))])
        items.sort(key=lambda i: (i[0] + i[3] / 2, i[1]))
        rows = []
        for it in items:
            mid = it[0] + it[3] / 2
            if rows and abs(mid - rows[-1][0]) <= max(5, 0.45 * max(it[3], rows[-1][1])):
                rows[-1][2].append(it)
                if it[3] > rows[-1][1]:
                    rows[-1][0], rows[-1][1] = mid, it[3]
            else:
                rows.append([mid, it[3], [it]])
        lines = []
        for _, _, its in rows:
            its.sort(key=lambda i: i[1])
            L = Line()
            L.size = max(its, key=lambda i: len(i[5]))[4]
            L.top, L.left, L.right = min(i[0] for i in its), its[0][1], max(i[1] + i[2] for i in its)
            L.runs, end = [], None
            for i in its:
                t = i[5]
                if re.fullmatch(r'\s*\d{1,2}\s*', t) and i[4] < L.size - 2 and len(its) > 1:
                    t = ''.join(SUP.get(c, c) for c in t.strip())
                gap = i[1] - end if end is not None else 0
                L.runs.append([t, i[6], gap])
                end = i[1] + i[2]
            lines.append(L)
        pages.append(lines)
    return pages


def words(L):
    return squash(''.join((' ' if g > 3 else '') + t for t, _, g in L.runs))


FURNITURE = re.compile(r'(Cite as \d+ I\s*&\s*N Dec|(?:Interim Decision|Interim Dec\.?)\s*[#*]?\s*\d{3,4}\s*$|^Cite as )', re.I)


def parse(path, first, old, drop=None):
    """-> (items, footnotes, headnotes) with runs still as (text, italic). drop: the running heads of another agency's typed
    decisions; their footnotes are found by the raised number, since the type is the same size."""
    pages = read(path)
    chars = collections.Counter()
    for pg in pages:
        for L in pg:
            chars[L.size] += len(words(L))
    if not chars:
        return [], [], []
    body = chars.most_common(1)[0][0]
    scanned = old or len([s for s, n in chars.items() if n > 200]) > 6
    items, notes = [], []
    cur = None          # the paragraph being filled: [runs, first line's left, lines, second line's left, page]
    number = first
    infoot = False

    def flush():
        nonlocal cur
        if cur and squash(''.join(r[0] for r in cur[0])):
            items.append([cur[5], cur[0], cur[4]])
        cur = None

    def add(target, L):
        if target:
            target[-1][0] = target[-1][0].rstrip() or ' '
        if scanned and target and re.search(r'[a-z]-$', target[-1][0]) and re.match(r'[a-z]', words(L)):
            target[-1][0] = target[-1][0][:-1]
        elif target and not target[-1][0].endswith(('-', '—', '–', ' ')):
            target.append([' ', False])
        for t, i, g in L.runs:
            if g > 3 and target and not target[-1][0].endswith(' '):
                target.append([' ', False])
            target.append([t, i and not scanned])   # a scan's italics are a guess

    for n, pg in enumerate(pages):
        rows = []
        for k, L in enumerate(pg):
            w = words(L)
            edge = k < 2 or k >= len(pg) - 2
            if edge and FURNITURE.search(w) and len(w) < 90 or drop and k < 5 and drop.search(w) and n:
                continue
            m = re.fullmatch(r'[-–—\s]*(\d{1,4})[-–—\s.]*', w)
            if edge and m:
                if abs(int(m.group(1)) - (first + n)) <= 6:
                    number = int(m.group(1))
                continue
            rows.append(L)
        if not rows:
            continue
        page = first + n if number < first + n - 6 else number
        # footnotes: the smaller type at the foot of the page
        cutat = len(rows)
        if not scanned:
            while cutat > 0 and rows[cutat - 1].size <= body - 1:
                cutat -= 1
            while cutat < len(rows) and not re.match(r'[\d⁰¹²³⁴⁵⁶⁷⁸⁹*]', words(rows[cutat])) and not infoot:
                cutat += 1
            if n == 0 and cutat < len(rows) and not any(r.size >= body for r in rows[:cutat]):
                cutat = len(rows)
        if drop and cutat == len(rows):
            cutat = next((i for i, L in enumerate(rows) if i and re.match(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2}\s*[A-Z“"‘(§]', words(L))), cutat)
        foot, rows = rows[cutat:], rows[:cutat]
        infoot = bool(foot)
        for L in foot:
            w = words(L)
            m = re.match(r'([\d⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2}|\*)\s*(?=[A-Z“"‘(§])', w)
            if m and (L.runs[0][0].strip()[:1] in SUP.values() or L.runs[0][0].strip() == m.group(1).strip() or not notes) or not notes:
                notes.append([])
            add(notes[-1], L)
        if not rows:
            continue
        lefts = collections.Counter(round(L.left / 4) * 4 for L in rows if len(words(L)) > 40)
        margin = min((k for k, v in lefts.items() if v >= max(2, 0.15 * sum(lefts.values()))), default=min(L.left for L in rows))
        right = max(L.right for L in rows)
        mid = (margin + right) / 2
        prev = None
        for L in rows:
            w = words(L)
            wide = [i for i, r in enumerate(L.runs) if r[2] > 60]
            centred = L.left > margin + 45 and L.right < right - 45 and abs((L.left + L.right) / 2 - mid) < 22
            step = L.top - prev.top if prev else 0
            if len(wide) == 1 and wide[0] > 0 and (re.match(r'(ON|FOR|BY|AMIC)', w) or items and items[-1][0] == 'row' and not cur):
                flush()
                cut_ = wide[0]
                items.append(['row', [squash(''.join((' ' if g > 3 else '') + t for t, _, g in L.runs[a:b])) for a, b in ((0, cut_), (cut_, None))], page])
            elif centred:
                flush()
                if items and items[-1][0] == 'h' and prev is not None and step < 1.7 * (L.size + 6) and len(w) > 6 and not re.match(r'(Decided|[IVX]+\.|[A-Z]\.|In |A[- ]?\d|U\.S\.|Office|BEFORE)', w):
                    items[-1][1] += [[' ', False]]
                    add(items[-1][1], L)
                else:
                    items.append(['h', [], page])
                    add(items[-1][1], L)
            else:
                new = cur is None
                if cur:
                    d = L.left - cur[1]
                    if re.match(r'(CHARGES?|ON BEHALF|BY|BEFORE)\b\s*:?', w) or scanned and L.left > margin + 10 and prev is not None and prev.right < right - 60:
                        new = True
                    elif re.match(r'\(\d{1,2}\)\s', w) and L.left <= margin + 14 and re.match(r'\(\d', ''.join(r[0] for r in cur[0]).strip()):
                        new = True
                    elif prev is not None and step > 1.75 * max(prev.size + 4, 14) and L.left > margin + 12:
                        new = True
                    elif cur[2] == 1:       # second line: either back at the margin, level (a quotation) or hanging
                        new = d > 14 and not re.match(r'(\(\d|[A-Z][A-Za-z ]+:|CHARGE)', ''.join(r[0] for r in cur[0]).strip())
                        cur[3] = L.left
                    else:
                        new = abs(L.left - cur[3]) > 14 and not (prev is None and abs(L.left - margin) < 14)
                        if prev is None:    # over a page break the margin may shift a little
                            new = L.left > margin + 14 and not cur[5] == 'q'
                if new:
                    flush()
                    cur = [[], L.left, 0, L.left, page, 'p']
                add(cur[0], L)
                cur[2] += 1
                if cur[2] == 2 and min(cur[1], cur[3]) > margin + 18 and L.right < right - 12:
                    cur[5] = 'q'
            prev = L
        number += 1
    flush()
    return items, notes, scanned


# ---------------------------------------------------------------- links
def ident(v, p, second=False):
    return f'{v}-{p}' + ('b' if second else '')


class Links:
    """Marks the citations in a decision. cite: the pattern for this agency's own decisions (volume, page); cfr: the first year whose
    C.F.R. citations are linked."""
    def __init__(self, rows, cases, cite=CITE, cfr=2004):
        self.RX = re.compile(cite + self.REST)
        self.cfr = cfr
        self.start = collections.defaultdict(list)
        for r in rows:
            if not r['id'].endswith('b'):
                self.start[r['v']].append((r['p'], r['id']))
        for v in self.start:
            self.start[v].sort()
        self.cases = cases

    def dec(self, v, p, exact=False):
        """The decision that page p of volume v is in (a pin cite points inside it)."""
        best = None
        for q, i in self.start.get(v, []):
            if q > p:
                break
            best = (q, i)
        if best and (best[0] == p or not exact and p - best[0] < 90):
            return best[1]

    def place(self, v, p):
        return self.dec(int(v), int(p))

    REST = (r'|(\d{1,3}) U\.\s?S\.\s(\d{1,4})(?!\d)|(\d{1,2}) U\.\s?S\.\s?C\.\s?(?:§§?|[Ss]ec(?:tion|\.))?\s?(\d+[a-z]{0,3}(?:-\d+)?)|(\d{1,2}) C\.\s?F\.\s?R\.\s?(?:§§?)?\s?(\d+)\.(\d+[a-z]?)')

    def mark(self, runs, year, here, cited):
        text = ''.join(t for t, _ in runs)
        text = re.sub(r'[ \t]+', ' ', text)
        flags = []
        pos = 0
        for t, i in runs:
            flags += [i] * len(re.sub(r'[ \t]+', ' ', t))
        flat = ''.join(t for t, _ in runs)
        if len(flat) != len(text):   # keep the italics in step with the squeezed spaces
            flags, last = [], ''
            for t, i in runs:
                for ch in t:
                    ch = ' ' if ch == '\t' else ch
                    if ch == ' ' and last == ' ':
                        continue
                    flags.append(i)
                    last = ch
        spans = []
        for m in self.RX.finditer(text):
            to = None
            if m.group(1):
                d = self.place(m.group(1), m.group(2))
                if d and d != here:
                    to = 'n:' + d
                    cited.append(d)
            elif m.group(3):
                c = self.cases.get(f'{m.group(3)} U.S. {m.group(4)}')
                to = 'u:' + c if c else None
            elif m.group(5):
                to = f'c:{m.group(5)}/{m.group(6)}' if int(m.group(5)) <= 54 else None
            elif m.group(7) and year >= self.cfr:   # older decisions use section numbers that have since moved
                to = f'r:{m.group(7)}/{m.group(8)}/{m.group(8)}.{m.group(9)}'
            if to:
                spans.append((m.start(), m.end(), to))
        out = []

        def put(a, b):
            while a < b:
                e = a + 1
                while e < b and flags[e] == flags[a]:
                    e += 1
                t = text[a:e]
                if flags[a] and t.strip():
                    out.append(['i', t])
                elif out and isinstance(out[-1], str):
                    out[-1] += t
                else:
                    out.append(t)
                a = e
        for a, b, to in spans:
            put(pos, a)
            out.append([to, text[a:b]])
            pos = b
        put(pos, len(text))
        if out and isinstance(out[0], str):
            out[0] = out[0].lstrip()
        if out and isinstance(out[-1], str):
            out[-1] = out[-1].rstrip()
        return [x for x in out if x]


# ---------------------------------------------------------------- later treatment, from later headnotes
VERB = r'(overruled|superseded|modified|vacated|reversed|receded from|withdrawn|disapproved|clarified|reaffirmed|abrogated)'
TREAT = re.compile(r'((?:(?:Matter of|In re) [^;()]{1,80}?,\s*' + r'\d{1,2}\s*I\s*&\s*N\.?\s*Dec\.?\s*\d{1,4}' + r'(?:,\s*[\d–-]+)*(?:\s*(?:&\s*)?nn?\.\s?\d+)?\s*(?:\([^()]*\)\s*)*[;,]?\s*(?:and\s+)?)+),?\s*(?:is|are|was|were)?\s*(?:hereby\s+)?' + VERB + r'(\s+in\s+(?:relevant\s+)?part|\s+to the extent)?', re.I)


def treatment(rows, L):
    found = collections.defaultdict(list)
    for r in rows:
        for h in r['notes']:
            for m in TREAT.finditer(h):
                what = m.group(2).lower() + (' in part' if m.group(3) else '')
                for v, p in re.findall(CITE, m.group(1)):
                    d = L.dec(int(v), int(p), True)
                    if d and d != r['id'] and [what, r['id']] not in found[d]:
                        found[d].append([what, r['id']])
    return found


def headnotes(items):
    """Older volumes print the headnotes only in the PDF: what stands between "Decided by ..." and the charge or the counsel."""
    out, on = [], False
    for kind, runs, _ in items[:40]:
        t = squash(''.join(x[0] for x in runs)) if kind != 'row' else ' '.join(runs)
        if re.search(r'\bDecided\b|Approved by', t) and len(t) < 160:
            on = True
            continue
        if on and re.match(r'(CHARGES?\b|ON BEHALF|BEFORE|BY\b|DISCUSSION|In a decision|This (case|matter)|The respondent|FOR (THE )?RESPONDENT|EXCLUDABLE|DEPORTABLE)|.{0,30}(BEHALF OF|Act of 19\d\d ?[—-])', t):
            break
        if on and kind != 'row' and len(t) > 25:
            out.append(t)
        if len(out) > 14:
            return []
    if not any(re.match(r'\(\d', t) for t in out):   # unnumbered: one headnote, and what follows is the opening of the text
        out = out[:1]
    return out if on and 0 < sum(map(len, out)) < 6000 else []


def supreme():
    """{'385 U.S. 276': the site's case id}"""
    with open(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), encoding='utf-8') as f:
        s = f.read()
    d = json.loads(s[s.index('=') + 1:].strip().rstrip(';'))
    cases = {}
    for c in (d['cases'] if isinstance(d, dict) else d):
        if c.get('cit') and not c.get('sp'):
            cases.setdefault(c['cit'], c['id'])
    return cases


def main():
    check = '--check' in sys.argv
    with open(os.path.join(RAW, 'list.json'), encoding='utf-8') as f:
        listed = json.load(f)
    cases = supreme()
    rows, seen = [], set()
    for v, p, name, by, year, no, url, notes in sorted(listed, key=lambda r: (r[0], r[1])):
        k = ident(v, p)
        if k in seen:
            k += 'b'
        if k in seen:
            continue
        seen.add(k)
        rows.append({'id': k, 'v': v, 'p': p, 'name': title(tidy(re.sub(r'\s*,?\s*(superseded|overruled|modified)\b.*$', '', name, flags=re.I))), 'by': by, 'y': year, 'no': no, 'url': url,
                     'notes': [tidy(n) for n in notes if len(n) > 15 and not re.match(r'^(Back to|Return to|Top)', n)], 'pdf': os.path.join(RAW, 'pdf', f'{v}-{p}-{no or 0}.pdf')})
    L = Links(rows, cases)

    def one(r):
        if not os.path.exists(r['pdf']):
            return None
        try:
            return parse(r['pdf'], r['p'], r['y'] < 1997)
        except (subprocess.SubprocessError, ValueError, IndexError) as e:
            print('  unreadable:', r['id'], type(e).__name__, e)
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(one, rows))
    texts, citedby = {}, collections.defaultdict(list)
    for r, g in zip(rows, got):
        if not g or sum(len(x[0]) for i in g[0] if i[0] != 'row' for x in i[1]) < 300:
            continue
        items, notes, scanned = g
        if not r['notes']:
            r['notes'] = headnotes(items)
        cited, out, last = [], [], 0
        for kind, runs, page in items:
            if kind == 'row':
                out.append(['row', runs])
                continue
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if not pcs:
                continue
            if kind == 'h':
                out.append(['h', pcs])
            else:
                out.append(['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
                last = page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        cites = list(dict.fromkeys(cited))
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': cites, 'scan': 1 if scanned else 0}
        for c in cites:
            citedby[c].append(r['id'])
    treat = treatment(rows, L)
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(1 for r in rows if r['notes']), 'with headnotes;', len(treat), 'with later treatment;',
          sum(len(t['cites']) for t in texts.values()), 'links between decisions')
    if check:
        return rows, texts, treat
    os.makedirs(OUT, exist_ok=True)

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    vols = []
    for v in sorted({r['v'] for r in rows}):
        rs = [r for r in rows if r['v'] == v]
        vols.append([v, len(rs), min(r['y'] for r in rs), max(r['y'] for r in rs)])
        write(f'v/{v}.json', [[r['id'], r['name'], r['by'], r['y'], r['no'], r['url'], r['notes'], treat.get(r['id'], []), len(citedby[r['id']]), 1 if r['id'] in texts else 0] for r in rs])
    for k, t in texts.items():
        t['by'] = citedby[k]
        write(f'tx/{k}.json', t)
    with open(os.path.join(RAW, 'got.txt')) as f:
        got_ = f.read().strip()
    write('names.json', {r['id']: [r['name'], r['by'], r['y']] for r in rows})
    write('index.json', {'got': got_, 'total': len(rows), 'texts': len(texts), 'vols': vols})
    return rows, texts, treat


def upload(out=OUT, prefix='agency/bia/'):
    """Send the changed files of a folder to R2, its index last."""
    import boto3
    from botocore.config import Config
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto',
                      config=Config(max_pool_connections=32, retries={'max_attempts': 5, 'mode': 'standard'}))
    have = {}
    for page in s3.get_paginator('list_objects_v2').paginate(Bucket='opinions', Prefix=prefix):
        have.update((o['Key'], o['ETag'].strip('"')) for o in page.get('Contents', []))
    files = [os.path.join(d, f) for d, _, fs in os.walk(out) for f in fs]

    def put(path):
        key = prefix + os.path.relpath(path, out).replace(os.sep, '/')
        with open(path, 'rb') as f:
            data = f.read()
        if path.endswith('.json'):
            data = mask(data.decode('utf-8')).encode()
        data = gzip.compress(data, 9, mtime=0)
        if have.get(key) == hashlib.md5(data).hexdigest():
            return 0
        s3.put_object(Bucket='opinions', Key=key, Body=data, ContentEncoding='gzip', ContentType='application/json; charset=utf-8',
                      CacheControl='public, max-age=600' if key.endswith('index.json') else 'public, max-age=86400')
        return 1
    # the index last, so that it never names a file that isn't there yet
    files.sort(key=lambda p: p.endswith('index.json'))
    with ThreadPoolExecutor(24) as ex:
        sent = sum(ex.map(put, files[:-1]))
    sent += put(files[-1])
    print(len(files), 'files,', sent, 'uploaded')


if __name__ == '__main__':
    upload() if '--upload' in sys.argv else main()
