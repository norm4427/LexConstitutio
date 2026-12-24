"""The Court of Federal Claims before 2014 and the courts it came from, for scripts/federal_claims.py.

    python scripts/claims_older.py --make DIR    # DIR: the case files of "State courts build" (build_state_cases.py --extract uscfc,cc)
    python scripts/claims_older.py --send        # keep what --make wrote on R2, opinions/claims-src/
    python scripts/claims_older.py --get         # bring it back, for the weekly build

Source: CourtListener's bulk data (Free Law Project), the court's opinions alone (public domain): the Court of Claims from 1863, the
Claims Court of 1982-1992 and the Court of Federal Claims to 2013. Left out: vaccine cases, notes of under 400 letters ("Dismissed.",
"Certiorari denied"), Supreme Court opinions reprinted in the reports, headnotes, and citations of Lexis and Westlaw. One opinion
printed in two reporters is kept once. Also left out: the few with no name or a date that can't be right. Kept in data/raw/claims-older/:
    rows.json     [[id, name, judge, date, docket, [our citation, other citation], [subjects]]]; an id is "<year>-c<CourtListener's number>"
    cites.json    {"<docket>|<date>": "126 Fed. Cl. 1"} for the opinions since 2014, which federal_claims.py takes from GovInfo
    t/<year>.json {id: {p: items, f: footnotes}} in the form build_bia.parse gives
"""
import collections, glob, gzip, html.parser, json, os, re, shutil, statistics, sys, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from build_bia import squash, title, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'claims-older')
R2 = 'https://opinions.lexconstitutio.com/claims-src/'
OWN = re.compile(r'^(\d+) (Fed\. Cl\.|Cl\. Ct\.|Ct\. Cl\.) (\d+)$')
ALSO = re.compile(r'^\d+ (?:F\.(?:2d|3d)?|F\. Supp\.(?: 2d)?) \d+$')
SMALL = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
SKIP = {'headnotes', 'citation', 'docketnumber', 'decisiondate', 'otherdate', 'summary', 'syllabus', 'parties', 'court', 'img'}
BLOCK = {'p', 'author', 'judges', 'div', 'h1', 'h2', 'h3', 'h4', 'center', 'pre', 'attorneys', 'li', 'tr', 'section'}


class Read(html.parser.HTMLParser):
    """An opinion's markup -> items [kind, [[words, italic]], printed page] and footnotes"""
    def __init__(self, page=0):
        super().__init__(convert_charrefs=True)
        self.items, self.notes, self.runs = [], [], []
        self.page = self.at = page
        self.first = page
        self.kind, self.italic, self.quote, self.skip, self.star, self.mark, self.note, self.pre = '', 0, 0, 0, 0, None, None, False

    def flush(self):
        out = []
        for t, i in self.runs:
            if not self.pre:
                t = re.sub(r'\s+', ' ', t)
            if out and out[-1][1] == i:
                out[-1][0] += t
            else:
                out.append([t, i])
        self.runs = []
        if out:
            out[0][0], out[-1][0] = out[0][0].lstrip(), out[-1][0].rstrip()
        out = [r for r in out if r[0]]
        t = ''.join(r[0] for r in out)
        if re.search(r'\w', t):
            if self.note is not None:
                if len(self.note) < 2:
                    out[0][0] = re.sub(r'^[.\s]+', '', out[0][0])
                self.note += ([[' ', False]] if len(self.note) > 1 else []) + out
            else:
                self.items.append([self.kind or ('q' if self.quote else 'p'), out, self.at])
        self.at = self.page

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cl = a.get('class') or ''
        if self.skip:
            self.skip += tag not in ('br', 'img', 'hr')
            return
        if tag in SKIP or tag == 'p' and cl in ('docket', 'date', 'case_cite', 'parties', 'court') or cl == 'prelims':
            self.skip = tag not in ('br', 'img', 'hr')
            return
        if tag == 'page-number' or 'star-pagination' in cl:
            n = re.sub(r'\D', '', a.get('label') or '')
            if n and self.first and self.page <= int(n) <= self.first + 500:
                self.page = int(n)
                if not any(r[0].strip() for r in self.runs):
                    self.at = self.page
            self.skip = 1
        elif tag == 'footnotemark' or tag == 'a' and cl == 'footnote':
            self.mark = tag
        elif tag == 'footnote' or tag == 'div' and cl == 'footnote':
            self.flush()
            label = (a.get('label') or '').strip()
            self.note = [[label.translate(SMALL) + ' ', False]] if label else []
            self.depth = 1
        elif cl == 'indent' and self.runs:                    # a numbered paragraph: its number came first
            self.runs[-1][0] = self.runs[-1][0].rstrip() + '. '
        elif tag in BLOCK:
            if self.note is not None and tag == 'div':
                self.depth += 1
            self.flush()
            self.kind = 'a' if tag == 'author' else 'h' if tag in ('h1', 'h2', 'h3', 'h4', 'center') else ''
            self.pre = tag == 'pre' or self.pre
        elif tag == 'blockquote':
            self.flush()
            self.quote += 1
        elif tag in ('em', 'i'):
            self.italic += 1
        elif tag == 'br':
            self.runs.append([' ', bool(self.italic)])

    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= tag not in ('br', 'img', 'hr')
            return
        if tag == self.mark:
            self.mark = None
        elif self.note is not None and (tag == 'footnote' or tag == 'div'):
            self.flush()
            self.depth -= 1
            if not self.depth or tag == 'footnote':
                t = ''.join(r[0] for r in self.note)
                if len(t) > 3:
                    self.notes.append([r for r in self.note if r[0]])
                self.note = None
        elif tag in BLOCK or tag == 'opinion':
            self.flush()
            self.kind = ''
            self.pre = self.pre and tag != 'pre'
        elif tag == 'blockquote':
            self.flush()
            self.quote = max(0, self.quote - 1)
        elif tag in ('em', 'i'):
            self.italic = max(0, self.italic - 1)

    def handle_data(self, d):
        if self.skip:
            return
        if self.mark:
            d = d.strip(' \n[]*')
            if d:
                while self.runs and not self.runs[-1][0].strip():
                    self.runs.pop()
                if self.runs:
                    self.runs[-1][0] = self.runs[-1][0].rstrip()
                self.runs.append([d.translate(SMALL) if d.isdigit() else f'[{d}]', False])
            return
        self.runs.append([d, bool(self.italic)])


ROMAN = re.compile(r'^(?:[IVX]{1,5}|[A-H]|\d{1,2})\.?(?: [A-Z].{0,90})?$')


def heading(t):
    big = re.sub(r'[^A-Za-z]', '', t)
    return len(t) < 110 and bool(big) and (big.isupper() and not re.search(r'\d{3}|§', t) or bool(ROMAN.match(t)) and not re.search(r'[a-z]\.$|;$|, ', t))


def paras(raw):
    """Plain text from a PDF (<pre>): its lines, put into paragraphs"""
    out = []
    for block in re.split(r'\n\s*\n', raw):
        lines = [x.strip() for x in block.split('\n') if x.strip() and not re.fullmatch(r'[\d\s_-]{1,8}|Case.{0,90}Page \d+ of \d+.*', x.strip())]
        t = re.sub(r'(?<=[a-z])- (?=[a-z])', '', squash(' '.join(lines)))
        if t and out and (re.search(r'[a-z,]$', out[-1]) and re.match(r'[a-z(]', t)):
            out[-1] += ' ' + t
        elif t:
            out.append(t)
    return out


KIND = {'040dissent': 'Dissenting opinion', '030concurrence': 'Concurring opinion', '035concurrenceinpart': 'Opinion concurring in part and dissenting in part', '070rehearing': 'On rehearing'}


def text(r, reporter=OWN):
    """All the opinions of a decision -> items, footnotes. reporter: whose page numbers the text carries"""
    ops = r['ops']
    if any(o['type'] == '020lead' for o in ops):            # the same opinion again, from another reporter
        ops = [o for o in ops if o['type'] != '010combined']
    own = next((reporter.match(c) for c in r['cites'] if reporter.match(c)), None)
    items, notes = [], []
    for o in sorted(ops, key=lambda o: o['type']):
        x = Read(int(own.group(3)) if own else 0)
        x.feed(re.sub(r"\bPis\.(?=[’' ])", 'Pls.', re.sub(r'<\?xml[^>]*\?>', '', o['text'] or '')))    # "Pls.’ Br.", misread everywhere
        x.close()
        x.flush()
        got, name = [], (o['author'] or '').strip()
        for kind, runs, page in x.items:
            t = ''.join(a for a, _ in runs)
            if '\n' in t and len(t) > 600:                   # <pre>
                got += [['h' if heading(p) else 'p', [[p, False]], 0] for p in paras(t)]
                continue
            if kind == 'a':
                if name and t.lower().startswith(name.lower()):
                    runs = [[name + t[len(name):], False]]
                got.append(['a', runs, page])
            elif got and got[-1][0] == 'a' and re.match(r'[a-z]', t):      # "Loring, J.," "delivered the opinion of the court:"
                got[-1] = ['p', got[-1][1] + [[' ', False]] + runs, got[-1][2]]
            elif got and got[-1][0] in 'pq' and kind in 'pq' and re.search(r'[a-z]$', ''.join(a for a, _ in got[-1][1])) and re.match(r'[a-z]', t) and len(t) > 30:
                got[-1][1] += [[' ', False]] + runs             # a paragraph cut by the page
            else:
                got.append(['h' if kind in 'ph' and heading(t) else 'p' if kind == 'h' else kind, runs, page])
        got = [['p' if k == 'a' else k, runs, page] for k, runs, page in got]
        if o['type'] in KIND and got and not re.search(r'concur|dissent|rehearing', ''.join(a for _, rs, _ in got[:2] for a, _ in rs)[:300], re.I):
            got.insert(0, ['h', [[KIND[o['type']], False]], got[0][2]])
        items += got
        notes += x.notes
    return items, notes


def vaccine(r):
    return r['date'] > '1988' and bool(re.search(r'\bHealth\b.{0,40}\bServ|\bHHS\b|Sec.{0,30}\bHealth', r['full'] + ' ' + r['name']) or re.search(r'\d-?\s?V\b', r['docket'] or ''))


def party(n):
    return re.sub(r'[^a-z]', '', re.split(r' v\.? ', re.sub(r'^the ', '', n.lower()))[0])[:8]


def dockets(s):
    return set(re.findall(r'\d{1,3}-\d{2,4}|\b\d{3,6}\b|\b[A-Z]-\d+', s or ''))


TAKING = re.compile(r'\b(?:just compensation|[Tt]akings? (?:[Cc]lause|claims?|cases?|liability)|(?:regulatory|physical|categorical|per se|temporary|permanent|Fifth Amendment) takings?|inverse condemnation|(?:a|the|constitute[sd]?|no) taking\b(?! (?:of testimony|of evidence|into|up|over|advantage))|eminent domain)')


def subjects(r, words):
    out, n = [], len(TAKING.findall(words))
    tax = re.search(r'\d-?\s?T\b', r['docket'] or '')
    if not tax and n >= 4 and (re.search(r'\d-?\s?L\b', r['docket'] or '') or n * 2500 > len(words)):
        out.append('Takings › Before 2014')
    elif n >= 12:
        out.append('Takings › Raised in another kind of case')
    if re.search(r'\b(?:Tribes?|Nation|Indians|Pueblo|Band|Rancheria)\b', r['full'] + ' ' + r['name']) and not re.search(r'Nation(?:al|wide)', r['name']):
        out.append('Tribal claims')
    if tax:
        out.append('Tax › Before 2014')
    return out


def one(r):
    items, notes = text(r)
    words = ' '.join(''.join(a for a, _ in x[1]) for x in items)
    if len(words) < 400 or re.search(r'opinion of the (?:United States )?Supreme Court|petition for (?:a )?writ of certiorari', words[:250], re.I) and len(words) < 1500:
        return None
    head = words[:400]
    by = squash(next((o['author'] for o in r['ops'] if o['type'] in ('020lead', '010combined') and o['author']), '') or (r['judges'] if r['date'] > '1982-10' and r['judges'] and ',' not in r['judges'] else ''))
    chief = by and re.search(re.escape(by) + r',?\s*(?:Senior )?C(?:h|hief)\.?\s+(J(?:ustice|udge)?)', head, re.I)
    if chief:
        by = 'Chief ' + ('Judge' if chief.group(1).lower() == 'judge' else 'Justice') + ' ' + by
    own = [c for c in r['cites'] if OWN.match(c)]
    return [f"{r['date'][:4]}-c{r['id']}", named(r), by, r['date'], re.sub(r'^Nos?\.\s*', '', squash(r['docket'] or '')).replace('; No. ', ', ')[:90],
            [own[0] if own else '', next((c for c in r['cites'] if ALSO.match(c)), '')], subjects(r, words)], {'p': items, 'f': notes}


def named(r):
    n = squash(r['name'] or r['full'])
    n = re.sub(r'\bv\. The United States\b', 'v. United States', n)
    n = re.sub(r'( v\. United States)\. .*', r'\1', n)         # cases decided together: the first
    one = n.split(' v. ')[0]
    if one.isupper() and len(one) > 6:
        n = re.sub(r'(?<= )(Or|Etc)\b', lambda m: m.group().lower(), title(one.replace("'", '’').replace('’CLUB', '’ CLUB'))) + n[len(one):]
    # the reports of short orders give the plaintiff alone; before 1920 the defendant could be the District of Columbia
    return n + ' v. United States' if n and r['date'] > '1920' and not re.search(r' v\.? |^(?:In re|Ex parte|In the Matter)\b', n) else n


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def misdated(rows):
    vol = collections.defaultdict(list)
    for r in rows:
        vol[r[5][0].rsplit(' ', 1)[0]].append(int(r[3][:4]))
    usual = {v: statistics.median(ys) for v, ys in vol.items() if v}
    return [r[0] for r in rows if not r[1] or abs(usual.get(r[5][0].rsplit(' ', 1)[0], int(r[3][:4])) - int(r[3][:4])) > 2]


def make(folder):
    cases, cites, tally = [], collections.defaultdict(list), collections.Counter()
    for p in sorted(glob.glob(os.path.join(folder, '**', 'cases-*.jsonl.gz'), recursive=True)):
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if vaccine(r):
                    tally['vaccine'] += 1
                elif r['date'] < '2014':
                    cases.append(r)
                else:
                    m, d = next((c for c in r['cites'] if OWN.match(c)), ''), re.findall(r'\b(\d\d)-(\d{1,5})', r['docket'] or '')
                    for a, b in d if m else []:
                        cites[f"{a}-{int(b)}|{r['date']}"].append(m)
    if len(cases) < 20000:
        raise SystemExit(f'only {len(cases)} cases: is the extract whole?')
    same = collections.defaultdict(list)
    for r in cases:
        same[r['date'], party(r['name'])].append(r)
    gone = set()
    for rs in same.values():                                  # one opinion from two reporters: the court's own reporter stays
        rs.sort(key=lambda r: (-any(OWN.match(c) for c in r['cites']), -sum(len(o['text'] or '') for o in r['ops'])))
        for i, r in enumerate(rs):
            for q in rs[:i]:
                a, b = ({c for c in x['cites'] if OWN.match(c) or ALSO.match(c)} for x in (q, r))
                ours = [{c for c in s if OWN.match(c)} for s in (a, b)]
                if q['id'] not in gone and (a & b or dockets(q['docket']) & dockets(r['docket']) and not (ours[0] and ours[1])):
                    q['cites'] += [c for c in r['cites'] if c not in q['cites']]
                    gone.add(r['id'])
                    break
    cases = [r for r in cases if r['id'] not in gone]
    rows, texts = [], collections.defaultdict(dict)
    with ProcessPoolExecutor() as ex:
        for x in ex.map(one, cases, chunksize=100):
            if x:
                rows.append(x[0])
                texts[x[0][0][:4]][x[0][0]] = x[1]
            else:
                tally['notes'] += 1
    # a date years away from the rest of its volume is wrong, and an opinion without a name can't be found: both are left out
    odd = misdated(rows)
    tally['no name or a wrong date'] = len(odd)
    rows = [r for r in rows if r[0] not in odd]
    for k in odd:
        del texts[k[:4]][k]
    n = collections.Counter(r[2].split()[-1] for r in rows if r[2])
    for r in rows:                                            # a judge met once or twice is a misreading
        if r[2] and n[r[2].split()[-1]] < 4:
            r[2] = ''
    rows.sort(key=lambda r: (r[3], r[0]))
    dump(os.path.join(RAW, 'rows.json'), rows)
    dump(os.path.join(RAW, 'cites.json'), {k: v[0] for k, v in cites.items() if len(set(v)) == 1})
    shutil.rmtree(os.path.join(RAW, 't'), ignore_errors=True)
    for y, t in texts.items():
        dump(os.path.join(RAW, 't', y + '.json'), t)
    print(len(rows), 'opinions;', len(gone), 'printed twice;', dict(tally), 'left out;', sum(not r[5][0] for r in rows), 'without our citation;', sum(not r[2] for r in rows), 'without a judge;',
          collections.Counter(s for r in rows for s in r[6]), len(cites), 'citations for 2014 on')


def fetch():
    def bring(name):
        q = urllib.request.Request(R2 + name, headers={'User-Agent': 'legal-research-index/1.0'})
        with urllib.request.urlopen(q, timeout=300) as r:
            d = r.read()
        d = gzip.decompress(d) if d[:2] == b'\x1f\x8b' else d
        p = os.path.join(RAW, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(d)
        return json.loads(d) if name == 'rows.json' else None
    rows = bring('rows.json')
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(bring, ['cites.json'] + [f't/{y}.json' for y in sorted({r[0][:4] for r in rows})]))
    print(len(rows), 'older opinions')


if __name__ == '__main__':
    if '--make' in sys.argv:
        make(sys.argv[sys.argv.index('--make') + 1])
    elif '--send' in sys.argv:
        upload(RAW, 'claims-src/')
    elif '--get' in sys.argv:
        fetch()
    else:
        print(__doc__)
