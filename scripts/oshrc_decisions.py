"""Decisions of the Occupational Safety and Health Review Commission (#/code/agency/oshrc, docs/app-agency-text.js).

    python scripts/oshrc_decisions.py --fetch     # from the open data interface of www.oshrc.gov, 10 seconds a request (robots.txt)
    python scripts/oshrc_decisions.py [--check]   # build the reader files; --check: report only
    python scripts/oshrc_decisions.py --upload    # send them to r2:opinions/agency/oshrc/ (needs boto3 and the R2_* keys)

The Commission's web copies lost their line ends (words run together), and marks such as section signs and curly quotes became
question marks. tidy() and Spaces put back what can only be one thing; paragraphs are partly made here, and the page says so.
Entries whose page holds no text are left out. Needs a word list at /usr/share/dict/words (apt: wamerican).
Output, data/raw/agency/oshrc-out/: the files scripts/build_bia.py describes, with an id "<year>-<post number>" and years in place
of volumes. Decisions are cited by docket number and year: "(No. 9295, 1977)".
"""
import bisect, collections, datetime, difflib, glob, gzip, html, json, multiprocessing, os, re, sys, time, urllib.error, urllib.request

from build_bia import Links, squash, supreme, title, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'oshrc-out')
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'oshrc')
API = 'https://www.oshrc.gov/wp-json/wp/v2/decisions?per_page=100&orderby=id&order=asc&_fields=id,date,modified,link,title,content,parent,decision-categories'


def fetch():
    """All decisions once, page by page into pages/; after that only what changed since the last read."""
    os.makedirs(os.path.join(RAW, 'pages'), exist_ok=True)
    got = os.path.join(RAW, 'got.txt')
    since = open(got).read().strip() if os.path.exists(got) else ''
    today = datetime.date.today().isoformat()
    n, last = 1, 1
    while n <= last:
        p = os.path.join(RAW, 'pages', f'{since and since + "-to-" + today + "-"}{n:03d}.json.gz')
        size = os.path.join(RAW, 'size.txt')
        if not since and os.path.exists(p) and os.path.exists(size):
            last = int(open(size).read())
            n += 1
            continue
        url = f'{API}&page={n}' + (f'&modified_after={since}T00:00:00' if since else '')
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=180) as r:
                d, last = r.read(), int(r.headers['X-WP-TotalPages'])
        except urllib.error.HTTPError as e:
            raise SystemExit(f'{url}: refused ({e.code}); stopping')
        rows = json.loads(d)
        with gzip.open(p, 'wb') as f:
            f.write(d)
        if not since:
            with open(size, 'w') as f:
                f.write(str(last))
        print(f'page {n} of {last}: {len(rows)}', flush=True)
        n += 1
        time.sleep(10)
    with open(got, 'w') as f:
        f.write(today)


MONTHS = 'January February March April May June July August September October November December'.split()
WHEN = re.compile(r'\b(' + '|'.join(MONTHS) + r')\.? ?(\d{1,2}), ?((?:19[78]|199|20[012])\d)(?!\d)|\b(\d{1,2}) ?(' + '|'.join(m[:3].upper() for m in MONTHS) + r')[A-Z]*\.? ?((?:19[789]|20[012])\d)\b', re.I)
DASHES = r'(?:[–—-] ?){8,}'


def day(m):
    if not m:
        return ''
    mon, d, y = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(5), m.group(4), m.group(6))
    mon = [x[:3].lower() for x in MONTHS].index(mon[:3].lower()) + 1
    return f'{y}-{mon:02d}-{int(d):02d}' if 1 <= int(d) <= 31 else ''


def tidy(t):
    t = re.sub(r'<style.*?</style>|<[^>]+>', '', t, flags=re.S)
    t = html.unescape(t)
    t = re.sub(r'\\u([0-9a-f]{4})', lambda m: chr(int(m.group(1), 16)), t)
    t = re.sub(r'\\[tnr]', '   ', t).replace('\\', '').replace('\xad', '').replace('\u2011', '-')
    t = re.sub(r'[\xa0\t\r\n\u2000-\u200b]', ' ', t).strip().strip('“”″"').strip()
    t = re.sub(r'\w+\.(?:gif|jpe?g)|OSHRC Home *$|\ufeff', ' ', t)
    if '{' in t:                                                    # the old page's own code
        t = re.sub(r'\{sec\}', '§', t)
        t = re.sub(r'\{para\}', '¶', t)
        t = re.sub(r'\{([\d,]+)\}', r'\1', t)
        t = re.sub(r'(?:p\.hiddenParagraph|var useragent).{0,9000}?document\.write\(code2\);\s*\}', '   ', t, count=1, flags=re.S)
        t = re.sub(r'(?:if ?\( ?b\w+ ?\))?\s*\{[^{}]*document\.write[^{}]*\}', ' ', t)
        t = re.sub(r'var gAgent.{0,3000}?(?=[A-Z]{4,}[ ,]|UNITED STATES)', '   ', t, count=1, flags=re.S)
        t = re.sub(r'(?:[a-z@][\w.:*#, -]{0,60})? ?\{[^{}]{0,400}:[^{}]{0,400}\}|(?<=\s)(?:p|span|table|div|body)?\.?[\w. ]{0,50}\{\s*\}', '   ', t)
    k = re.search(r'request one from ?our Public ?Information ?Office', t)
    if k:                                                           # a notice about paper copies
        a = max(t.rfind(x, 0, k.start()) for x in ('This document', 'If you', '. '))
        b = re.search(r'606-5386\)?\.?', t[k.end():k.end() + 400])
        t = t[:a if k.start() - a < 500 else k.start()] + '   ' + (t[k.end() + b.end():] if b else t[k.end() + 200:])
    t = re.sub(r'\s?\??\s?\[\*\d+\]\??', '', t)                      # page marks of another publisher's print
    t = re.sub(r'\?{3,}', ' ', t)
    t = re.sub(r'(?<=\d{4})\?\s*(?=[A-Z])|(?<=DECISION)\??(?=(?:BEFORE|Before)\b)|(?<=BEFORE)(?=[A-Z]{4,},)', ' ', t)
    t = re.sub(r'(?<=\d)\?(?=\d)', '–', t)
    t = re.sub(r'(?<=OSHD) ?\? ?(?=[\d,]{4,})', ' ¶ ', t)
    t = re.sub(r'(?<=[a-z])\?s(?=[a-z]{4,})', '’s ', t)
    t = re.sub(r'(?<=[A-Za-z,.])\?(?=\))', '”', t)
    t = re.sub(r'(?<=\s)\?(?=\. \. \.)', '“', t)
    t = re.sub(r'\d+ of \d+ DOCUMENTS.*?(\S+(?: \S+)*)\s{2,}(?=OSHRC Docket)', r'\1   ', t, count=1, flags=re.S)   # a list of other cases above the caption
    t = re.sub(r'(?:\? ?\? ?|(?<=C\.F\.R\. )\? ?|(?<=CFR )\? ?|(?<=U\.S\.C\. )\? ?|(?<=[Ss]ection )\? ?)(?=\d)', '§ ', t)
    t = re.sub(r'(?<=[.,;:)\]”"\d])\?(?=\s|$)', '', t)
    t = re.sub(r'(?<=[a-z])\?(?=(?:s|t|re|ll|ve|d)\b)', '’', t)
    t = re.sub(r'(?<=[a-z]s)\? (?=[a-z])', '’ ', t)
    t = re.sub(r'(?<=[\s(])\?(?=\w)', '“', t)
    t = re.sub(r'(?<=[a-z,.])\?(?= [a-z(])', '”', t)
    t = re.sub(r'(?<=\d)\?(?= ?(?:F\b|C\b|angle|slope))', '°', t)
    t = re.sub(r'(^|[\s("“\[—-])([/_*])(?=[^\s/_*])([^/_*]{1,120}?)\2(?=[\s.,;:)\]”"’—-]|$)', r'\1\3', t)   # /emphasis/, _emphasis_
    t = re.sub(r'(?<=[a-z,])(?=(?:' + '|'.join(MONTHS) + r') \d)', ' ', t)
    t = re.sub(r'(^|[\s(\[—])” ?(?=[\w$§.])', r'\1“', t)                       # an opening mark turned the wrong way
    t = re.sub(r'_{3,}|(?<=\s):(?=\s)|\*{2,}', ' ', t)
    return t


class Spaces:
    """Puts back the space where two lines were joined: "itssuccessors" -> "its successors", when the whole is not a word and
    both halves are common ones."""
    def __init__(self, texts):
        self.n = collections.Counter(w for t in texts for w in set(re.findall(r"[a-z]+|[A-Z][a-z]+", t)))
        with open('/usr/share/dict/words', encoding='utf-8') as f:
            self.dict = {w.strip() for w in f}
        self.seen = {}
        self.done = collections.Counter()

    def good(self, w):
        return self.n[w] + (self.n[w.lower()] if w[:1].isupper() else 0)

    def word(self, m):
        w = m.group(0)
        if w in self.seen:
            r = self.seen[w]
        else:
            r = self.seen[w] = self.split(w)
        if r != w:
            self.done[f'{w} > {r}'] += 1
        return r

    def split(self, w):
        two = re.fullmatch(r'([A-Za-z]*[a-z]{2})([A-Z][a-z]+|[A-Z]{2,})', w)
        if two and not re.match(r'(Mc|Mac|De|Di|La|Le|Du|Van|O)$', two.group(1)) and self.n[two.group(1)] >= 5 and (two.group(2).isupper() or self.good(two.group(2)) >= 5):
            return two.group(1) + ' ' + two.group(2)
        if not re.fullmatch(r'[A-Za-z][a-z]+', w) or w in self.dict or w.lower() in self.dict:
            return w
        if len(w) < 5:
            return next((f'{w[:i]} {w[i:]}' for i in range(1, len(w)) if w[:i].lower() in TWO and w[i:] in TWO and self.n[w[i:]] > 4 * self.n[w]), w)
        have, best = self.n[w], (0, w)
        for i in range(1, len(w)):
            a, b = w[:i], w[i:]
            if i == 1 and a not in 'aAI' or len(b) == 1 and b != 'a':
                continue
            if a.lower() not in self.dict and a not in self.dict or b not in self.dict or len(a) == 2 and a.lower() not in TWO or len(b) == 2 and b not in TWO:
                continue
            k = min(self.good(a), self.n[b])
            if k > best[0]:
                best = (k, a + ' ' + b)
        a, b = best[1].split() if best[0] else (w, '')
        if best[0] < 25 or a in ('non', 'Non'):
            return w
        if w[0].isupper():      # the start of a sentence joined to the next word, or a name
            ok = best[0] > 4 * have and (a in FIRST and (b in SMALL or len(b) > 3 and self.n[b] >= 200) or b in SMALL and len(b) > 1 and len(a) > 5 and best[0] >= 200) or have <= 1 and best[0] >= 40
        elif a in SMALL or b in SMALL:
            ok = best[0] > 4 * have
        else:                   # two words of substance: perhaps a compound such as "loadline"
            ok = have <= 1 and best[0] >= 40 or best[0] >= 500 and best[0] > 12 * have
        return best[1] if ok else w

    def __call__(self, t):
        t = re.sub(r"(?<=[a-z]’s)(?=[a-z]{4,})", " ", t)
        t = re.sub(r"[A-Za-z]{3,}", self.word, t)
        t = re.sub(r'(?<=[a-z]{2})(?=\((?:the|a|“|§|Tr)\b)|(?<=[a-z]{3}[,;:.])(?=[A-Za-z]{2,})(?!(?:com|gov|org|net|htm|pdf)\b)|(?<=[a-z]{3})(?=“)|(?<=”)(?=[a-z]{2,})|(?<=[A-Z]{4})(?=\d{4}\b)|(?<=[a-z]{4})(?=\d{4}\b)|(?<=\b(?:19|20)\d\d)(?=[A-Z][a-z]{3})|(?<=-\d{4})(?=[A-Z][A-Za-z]{2})|(?<=, (?:19|20)\d\d)(?=[A-Z]{3})|(?<=[A-Z]{5})(?=(?:Before|BY|The|This|On)\b)|(?<=AMERICA)(?=OCC)|(?<=COMMISSION)(?=[A-Z])', ' ', t)
        t = re.sub(r'(?<=[A-Z]{2}[,;.])(?=[A-Z][a-z]|v\.)|(?<=[a-z]{3}[,;.])(?=v\.)|(?<=\bv\.)(?=[A-Z])', ' ', t)
        t = re.sub(r'(?<=\d\.)(?=[A-Z][a-z]+ )|(?<=[a-z\d]\)\.)(?=[A-Z])|(?<=\w\()\s+', ' ', t)
        t = re.sub(r'\b(of|to|in|at|is|and)(?=\d{2})', r'\1 ', t)
        return re.sub(r'\b(OSHC|OSHD|OSAHRC|No\.|Nos\.|C\.F\.R\.|U\.S\.C\.|F\.2d|§)(?=[\d§])', r'\1 ', t)


TWO = {'a', 'an', 'as', 'at', 'be', 'by', 'do', 'he', 'if', 'in', 'is', 'it', 'me', 'my', 'no', 'of', 'on', 'or', 'so', 'to', 'up', 'us', 'we'}


FIRST = {'The', 'This', 'That', 'These', 'With', 'A', 'In', 'It', 'We', 'As', 'If', 'On', 'At', 'By', 'An', 'He', 'His', 'Its', 'And', 'But', 'Thus', 'When', 'There', 'Its', 'All'}
SMALL = TWO | {'the', 'and', 'for', 'that', 'this', 'with', 'from', 'was', 'were', 'has', 'had', 'have', 'his', 'her', 'its', 'not', 'any', 'all', 'are', 'but', 'who', 'which', 'would', 'their', 'there',
               'been', 'than', 'when', 'they', 'these', 'those', 'such', 'other', 'each', 'one', 'two', 'did', 'may', 'can', 'she', 'our', 'also', 'into', 'upon', 'under', 'between'}


def cut(y, size=1100):
    """A long stretch without breaks, a few sentences at a time."""
    if len(y) <= size:
        return [y]
    out, run = [], ''
    for s in re.split(r'(?<=[a-z\d)”"’\]][.?!”]) (?=[A-Z“"])', y):
        if len(run) > 650 and not re.search(r'\b(?:v|vs|No|Nos|Id|Cir|Dept|U\.S|Co|Inc|Corp|Mr|Mrs|Ms|Dr|See|Fed|Reg|Tr|Ex|p|pp|seq|al|[A-Z])\.$', run):
            out.append(run)
            run = ''
        run += (' ' if run else '') + s
    return out + [run]


TOP = r'(?:DECISIONS? AND ORDER|DECISION AND REMAND|ORDER OF REMAND|REMAND ORDER|DIRECTION FOR REVIEW[A-Z ]*|FINAL ORDER|DECISION|OPINION|ORDER)'
LOUD = re.compile(r'(?:(?<=[.:;?!”")\]] )|(?<=  )|^)((?:[IVX]+\.|[A-Z]\.|\d\.)? ?(?:Background|BACKGROUND|Discussion|DISCUSSION|Analysis|ANALYSIS|Conclusions? of Law|CONCLUSIONS? OF LAW|Findings? of Facts?|FINDINGS? OF FACTS?|ORDER|Order|JURISDICTION|Jurisdiction|THE CITATION|Penalty|PENALTY|Penalties|PENALTIES|DISSENT|Findings of Fact and Conclusions of Law|FINDINGS OF FACT AND CONCLUSIONS OF LAW))(?=\s{2,}|\s+[A-Z][a-z]+ [a-z]| (?:The|On|In|For|Based|This|A|At)\b)')


def parse(t):
    """-> (items, notes)"""
    notes = []

    def block(m):
        for x in re.split(r'(?:(?<=\s)|^)(?=n\d{1,2}[a-z]? )', m.group(1)):
            k = re.match(r'n(\d{1,2}[a-z]?) +(.*)$', x.strip(), re.S)
            if k:
                notes.append([k.group(1), squash(k.group(2))])
            elif x.strip() and notes:
                notes[-1][1] += ' ' + squash(x)
        return '  '
    t = re.sub(r'(?:[–—-] ?){6,}Footnotes?-? ?(?:[–—-] ?)*(.*?)(?:[–—-] ?){4,}End Footnotes?-? ?(?:[–—-] ?)*', block, t, flags=re.S)
    if not notes:   # newer decisions keep them all at the end, as [1] ... [2] ...
        at = [m.start() for m in re.finditer(r'(?:FOOTNOTES?:? *)?\[1\](?= ?[A-Z“"§/])', t)]
        if at and at[-1] > len(t) * 0.4:
            tail, n = t[at[-1]:], 0
            for m in re.finditer(r'\[(\d{1,2})\] ?(.*?)(?=\[\d{1,2}\] ?[A-Z“"§/]|$)', tail, re.S):
                if int(m.group(1)) == n + 1:
                    n += 1
                    notes.append([m.group(1), squash(re.sub(DASHES, ' ', m.group(2)))])
                elif notes:
                    notes[-1][1] += ' ' + squash(m.group(0))
            t = t[:at[-1]]
    t = re.sub(DASHES, '  ', t)
    t = re.sub(r'\^?\[?\[(\d{1,2})/?\]\]?(?= |[.,;A-Z]|$)', lambda m: ''.join('⁰¹²³⁴⁵⁶⁷⁸⁹'[int(c)] for c in m.group(1)), t)
    items = []
    m = re.search(r'\bOPINION: ', t[:9000]) or re.search(TOP + r'(?=\s{2,}|\s+(?:BY THE COMMISSION|Before|[A-Z][a-z]+ [a-z]+|This|The|On|In)\b)', t[:3500])
    old = bool(m) and m.group(0) == 'OPINION: '
    if m:
        for x in re.split(r' {3,}', t[:m.start()]):
            x = squash(x).strip(': ')
            if not x or re.fullmatch(r'(?:OSHRC )?Docket Nos?\.? [\d;, -]+', x) and not items or re.search(r'\d+ of \d+ DOCUMENTS', x):
                continue
            how = 'p' if re.match(r'COUNSEL|OPINIONBY|(?:For |Before|BEFORE)', x) or len(x) > 160 else 'h'
            if how == 'h' and items and items[-1][0] == 'h' and (len(x) < 14 or len(items[-1][1]) < 14):
                items[-1][1] += ' ' + x
            else:
                items.append([how, x])
        if not old:
            items.append(['h', squash(m.group(0))])
        t = t[m.end():]
    own = 0
    for x in re.split(r'\s{2,}' if old else r'\s{4,}', t):
        parts, at = [], 0
        for h in LOUD.finditer(x):
            parts += [x[at:h.start(1)], ['h', squash(h.group(1))]]
            at = h.end(1)
        for y in parts + [x[at:]]:
            if isinstance(y, list):
                items.append(y)
                continue
            y = squash(y)
            if not y:
                continue
            if len(y) < 90 and y.isupper() and len(y) > 4 and y[-1] not in ',;':
                items.append(['h', y])
            elif items and items[-1][0] == 'p' and (y[0] in ',;)' or items[-1][1][-1] not in '.:;?!”")’' and (y[0].islower() or y[0] in '§(')):
                items[-1][1] += ('' if y[0] in ',;)' else ' ') + y
            else:
                items += [['p', z] for z in cut(y)]
    return items, notes


DOCKET = r'(?<![\d-])(\d{2}-\d{1,4}|\d{1,5})(?![\d-])'
CITE = r'\((?:OSHRC )?(?:Docket )?Nos?\.? ?((?:' + DOCKET.replace('(?<![\\d-])(', '(?:').replace('(?![\\d-])', '') + r')(?:[^()]{0,60}?))[,.] ?(?:[A-Z][a-z]+\.? ?\d{1,2}, )?((?:19[78]|199|20[012])\d)\)'


class Own(Links):
    """(No. 9295, 1977): the Commission's decision in that docket in that year, if there is one."""
    def place(self, nos, year):
        for no in re.findall(DOCKET, nos):
            d = self.known.get((no, int(year)))
            if d:
                return d


def fits(before, name):
    """Is the case named before the citation this one? Tried on the words just before it."""
    words = [w for w in re.findall(r'[a-z]{4,}', name.lower()) if w not in STOP]
    near = re.findall(r'[a-z]{4,}', before[-260:].lower())
    return not words or any(w in near for w in words) or any(difflib.SequenceMatcher(None, w, x).ratio() > 0.8 for w in words for x in near)


STOP = {'company', 'corp', 'corporation', 'construction', 'contractors', 'contracting', 'industries', 'services', 'service', 'brothers', 'products', 'manufacturing', 'steel', 'builders', 'electric', 'engineering'}


def main():
    check = '--check' in sys.argv
    posts = {}
    for p in sorted(glob.glob(os.path.join(RAW, 'pages', '*.gz')), key=lambda p: ('-to-' in p, p)):
        with gzip.open(p) as f:
            for x in json.load(f):
                posts[x['id']] = x
    rows, empty = [], 0
    for x in posts.values():
        t = tidy(x['content']['rendered'])
        if len(t) < 400 or re.search(r'document\.write|navigator\.|font-family:|function \w+\(', t):
            empty += 1
            continue
        rows.append({'post': x['id'], 'text': t, 'name': squash(html.unescape(x['title']['rendered'])), 'url': x['link'], 'alj': 28 in x['decision-categories']})
    space = Spaces([r['text'] for r in rows])
    with multiprocessing.Pool() as pool:
        done = pool.map(space, [r['text'] for r in rows], chunksize=40)
    for r, t in zip(rows, done):
        r['text'] = t
        head = t[:2500]
        m = re.search(r'Review Commission\s+(?=' + WHEN.pattern.split('|\\b(')[0] + ')', head, re.I)
        r['day'] = day(WHEN.match(t, m.end())) if m else ''
        if not r['day']:   # on a line of its own above the title
            for m in WHEN.finditer(head):
                if re.search(r'(?:\s{2,}|Respondent\.? *|[\d)] *)$', head[:m.start()]) and re.match(r'(?:\s{2,}|\W*(?:DECISION|ORDER|REMAND|Before|BEFORE|DIRECTION|FINAL|\())', head[m.end():]):
                    r['day'] = day(m)
                    break
        if not r['day']:   # signed before the footnotes, or before a judge's decision printed after it
            m = re.search(r'(?:Dated?|DATED?|Issued|ISSUED)(?: and [Ii]ssued)?: *(?=' + WHEN.pattern.split('|\\b(')[0] + r')|(?:Executive Secretary|EXECUTIVE SECRETARY|FOR THE COMMISSION)[^.]{0,60}? (?=' + WHEN.pattern.split('|\\b(')[0] + ')', t[800:])
            # the Commission's own decision: a bare "Dated" is the judge's date, on the decision printed after it
            if m and re.search(r'Commissioners?\b', head) and not re.search('Secretary|SECRETARY|COMMISSION', m.group(0)) and not re.search(
                    r'(?i)Chairman|Commissioner', t[max(0, 800 + m.start() - 160):800 + m.start()]):
                m = None
            r['day'] = day(WHEN.match(t, 800 + m.end())) if m else ''
            r['weak'] = bool(r['day'])
        nos = re.search(r'(?:DOCKET|Docket)\s+(?:NOS?|Nos?|Nr)\b\.?:?\s*((?:' + DOCKET + r'(?:[\s,;&]|and|through)*)+)', head)
        r['nos'] = list(dict.fromkeys(re.findall(DOCKET, nos.group(1)))) if nos else []
        r['name'] = re.sub(r'^ALJ Decision in (.*?) (?:becomes|became) a Final Order.*$', r'\1', r['name'])
        r['name'] = re.sub(r'\s+[–-]\s*(?:Final Order|Decision).*$', '', r['name'])
        if r['name'].isupper():
            r['name'] = title(r['name'])
        if not r['day']:
            sig = list(WHEN.finditer(t[-1500:])) if 'OPINION:' not in t else []
            said = re.search(r'(?:Dated?|DATED?|Issued|ISSUED):? *$', t[-1500:][:sig[-1].start()]) if sig else None
            near = re.search(r'(?:Judge|JUDGE|Commissioner|Chairman|OSHRC|Secretary|D\.? ?C\.?)[^.]{0,120}$', t[-1500:][:sig[-1].start()]) if sig else None
            if re.search(r'Commissioners?\b', head) and re.search('Judge|JUDGE', t[-400:]):
                sig = said = near = None
            r['day'] = day(sig[-1]) if said or near else ''
            r['weak'] = bool(r['day'])
    # no date on the page: the year that other decisions give when they cite it by name and docket number
    asked, said = collections.defaultdict(list), collections.defaultdict(collections.Counter)
    for r in rows:
        if not r['day'] or r.get('weak'):
            for no in r['nos']:
                asked[no].append(r)
    for r in rows:
        for m in re.finditer(CITE, r['text']):
            for no in re.findall(DOCKET, m.group(1)):
                for x in asked.get(no, []):
                    if x is not r and fits(r['text'][max(0, m.start() - 260):m.start()], x['name']):
                        said[x['post']][int(m.group(2))] += 1
    for r in rows:
        if r.get('weak') and said[r['post']] and int(r['day'][:4]) not in said[r['post']]:
            r['day'] = ''
        if not r['day'] and not said[r['post']]:
            continue
        r['y'] = int(r['day'][:4]) if r['day'] else said[r['post']].most_common(1)[0][0]
    # most older decisions stand on the site twice, from two sets of files: keep the copy with its line ends, and its date
    groups = collections.defaultdict(list)
    for r in rows:
        w = re.findall(r'[a-z]+', re.sub(r'[^a-z ]', '', r['text'].lower()))
        r['set'] = {hash(' '.join(w[i:i + 3])) % 1000003 for i in range(len(w))}
        groups[r['nos'][0] if r['nos'] else r['name']].append(r)
    kept, twice = [], 0
    for g in groups.values():
        g.sort(key=lambda r: ('OPINION:' not in r['text'], not r['day'], r['post']))
        mine = []
        for r in g:
            for k in mine:
                small = min(len(r['set']), len(k['set']))
                if small and len(r['set'] & k['set']) > 0.6 * small and max(len(r['set']), len(k['set'])) < 3 * small:
                    twice += 1
                    if not k['day'] and r['day']:
                        k['day'], k['y'] = r['day'], r['y']
                    break
            else:
                mine.append(r)
        kept += mine
    # and some a second time without a docket number
    named = collections.defaultdict(list)
    for r in kept:
        if r['nos']:
            named[squash(r['name'])].append(r)
    again = {id(r) for r in kept if not r['nos'] and r['set'] and any(
        len(r['set'] & k['set']) > 0.6 * min(len(r['set']), len(k['set'])) for k in named[squash(r['name'])])}
    twice += len(again)
    kept = [r for r in kept if id(r) not in again]
    undated = [r for r in kept if 'y' not in r]
    rows = [r for r in kept if 'y' in r]
    for r in rows:
        r['id'] = f'{r["y"]}-{r["post"]}'
    print(len(posts), 'entries;', empty, 'without text;', len(undated), 'without a year;', twice, 'posted twice')
    rows = sorted(rows, key=lambda r: (r['y'], r['day'], r['post']))
    L = Own([], supreme(), CITE, 2005)
    L.known = {}
    for r in rows:
        for no in r['nos']:
            if not r['alj'] or (no, r['y']) not in L.known:
                L.known[(no, r['y'])] = r['id']
    names = {r['id']: r['name'] for r in rows}
    texts, by = {}, collections.defaultdict(list)
    off = 0
    for r in rows:
        items, notes = parse(r['text'])
        cited, out = [], []

        def mark(t):
            nonlocal off
            here = []
            pcs = L.mark([(t, False)], r['y'], r['id'], here)
            for i, x in enumerate(pcs):
                if x[0][:2] == 'n:' and not isinstance(x, str) and i and isinstance(pcs[i - 1], str) and not fits(pcs[i - 1], names[x[0][2:]]):
                    here.remove(x[0][2:])
                    pcs[i] = x[1]
                    off += 1
            cited.extend(here)
            return pcs
        for how, t in items:
            pcs = mark(t)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, 0, 0])
        foot = [mark(f'{n} {t}') for n, t in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 3}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', sum(not r['alj'] for r in rows), 'of the Commission;', sum(not r['nos'] for r in rows), 'without a docket number;', sum(len(t['cites']) for t in texts.values()), 'links between decisions;', off, 'dropped, name does not match')
    if check:
        return rows, texts, space, undated
    if len(rows) < 2200:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    cite = lambda r: ('Nos. ' if len(r['nos']) > 1 else 'No. ') + ', '.join(r['nos'][:3]) + (' and others' if len(r['nos']) > 3 else '') if r['nos'] else ''
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], r['name'], 'Judge' if r['alj'] else '', y, '', r['url'], [], [], len(by[r['id']]), 1, r['day'], '', '', cite(r) or 'No docket number'] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], 'Judge' if r['alj'] else '', r['y'], cite(r) or r['day']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/oshrc/')
    else:
        main()
