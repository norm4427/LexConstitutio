"""Precedential decisions of the Merit Systems Protection Board since 1979 (#/code/agency/mspb, docs/app-agency-text.js).

    python scripts/mspb_decisions.py --fetch     # the Board's own search files from www.mspb.gov, and the PDFs of listed
                                                 # decisions they leave out
    python scripts/mspb_decisions.py [--check]   # build the reader files; --check: report only
    python scripts/mspb_decisions.py --upload    # send them to r2:opinions/agency/mspb/ (needs boto3 and the R2_* keys)

The search files hold each decision's text without line breaks. Paragraphs come from the Board's own numbers (since about 2000);
in older decisions they are made here, a few sentences each, and the page says so. A decision dated 2022 or later is kept only if
the Board's public list has it: the newest search file also holds test documents.
Output, data/raw/agency/mspb-out/: the files scripts/build_bia.py describes, with an id "<year>-<document number>" and years in
place of volumes. Rows end with the citation; names.json rows are [name, kind, year, citation, other citation].
"""
import collections, datetime, difflib, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

from build_bia import Links, squash, supreme, title, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'mspb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'mspb-out')
HOST = 'https://www.mspb.gov/decisions/precedential/'
SPANS = ['1975-1979', '1980-1984', '1985-1989', '1990-1994', '1995-1999', '2000-2004', '2005-2009', '2010-2014', '2015-2019', '2020-2024', '2025-PRESENT']
CITE = r'(?<![\d-])(\d{1,4})\s*(M\s?\.?\s?S\s?\.?\s?P\s?\.?\s?[RB]\s?\.?\s*\d{1,4})(?!\d)'


def load(n):
    with open(os.path.join(RAW, n + '.json'), 'rb') as f:
        return json.loads(f.read().decode('utf-8-sig'))['data']


def missing():
    """Listed decisions without text in the search files. (The Board gives many recent decisions one document number, so a
    decision is known by its file name.)"""
    have = {x['FILE_NAME'] for s in SPANS for x in load(s) if len(x.get('DOCUMENT_CONTENT') or '') > 300 and '<<' not in x['DOCUMENT_CONTENT'][:400]}
    return [x['FILE_NAME'] for x in load('list') if x['FILE_NAME'] not in have]


def pdftext(name):
    """A PDF's text as the search files give it: two spaces at a line's end, more before a page number or a footnote."""
    p = os.path.join(RAW, 'pdf', name)
    if not os.path.exists(p):
        return ''
    t, note = '', 1
    pages = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, timeout=120).stdout.decode('utf-8', 'replace').split('\f')
    for n, page in enumerate(pages):
        if not page.strip():
            continue
        lines = page.split('\n')
        if n:
            t += f'      {n + 1} '
        for i, x in enumerate(lines):
            if not x.strip() or re.fullmatch(rf'\s*{n + 1}\s*', x):
                continue
            m = re.match(r'\s{0,8}(\d{1,2})(?:\s+[A-Z“(]|\s*$)', x)
            if m and int(m.group(1)) == note and i > 4 and (len(x.strip()) < 3 or not lines[i - 1].strip()):
                t += ' ' * 40 + x.strip() + ' '
                note += 1
                continue
            t += x.strip() + '  '
    return t


def fetch():
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)

    def get(url):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b''
            raise SystemExit(f'{url}: refused ({e.code}); stopping')
        finally:
            time.sleep(2)
    for name in ['PrecedentialDecisions_Manifest'] + ['SEARCH_MANIFESTS/PrecedentialDecisions_Manifest_' + s for s in SPANS]:
        p = os.path.join(RAW, name.split('Manifest')[-1].strip('_') or 'list') + '.json'
        if os.path.exists(p) and re.search(r'/(19|20[01])', p.replace(RAW, '')):
            continue   # closed years
        d = get(HOST + name + '.json')
        n = len(json.loads(d.decode('utf-8-sig'))['data'])
        with open(p, 'wb') as f:
            f.write(d)
        print(name, n, flush=True)
    for name in missing():
        p = os.path.join(RAW, 'pdf', name)
        if not os.path.exists(p) and '/' not in name:
            d = get(HOST + urllib.parse.quote(name))
            print('pdf' if d[:4] == b'%PDF' else 'NO PDF', name, flush=True)
            if d[:4] == b'%PDF':
                with open(p, 'wb') as f:
                    f.write(d)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


class Own(Links):
    """96 M.S.P.R. 425 is a page of the printed reporter; 2007 MSPB 80 and 3 MSPB 427 are the Board's own numbers."""
    board = {}

    def place(self, v, p):
        n = int(re.search(r'(\d+)$', p).group(1))
        if 'R' in p.upper():
            return self.dec(int(v), n)
        return self.board.get((int(v), n))


def agency(s):
    s = squash(s)
    s = re.sub(r'^DEPT\.? OF|^(?:U\. ?S\. )?Dept\.? of', 'Department of', s, flags=re.I)
    s = title(s) if s.isupper() else s
    s = re.sub(r'^Department of (?=(Army|Navy|Air Force|Treasury|Interior)\b)', 'Department of the ', s)
    s = re.sub(r'\bTransp\.', 'Transportation', s)
    s = re.sub(r'\bSec\. (?=Admin)', 'Security ', s).replace('#', ', ')
    return re.sub(r'^(U\.S\.|United States) Postal Service', 'U.S. Postal Service', s)


def day(s):
    m = re.match(r'(\d{4})/(\d{1,2})/(\d{1,2})$', s)
    if m:
        return f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})$', s)
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}' if m else ''


def fits(before, name):
    """Is the case named just before a citation the decision the citation leads to? (A misread digit leads elsewhere.)"""
    m = re.search(r"([A-Z][\w'’-]+)[\W_]+v\.? [^;()]{3,90},\s*$", before)
    if not m:
        return True
    a = re.sub(r'\W', '', m.group(1).lower())
    return any(difflib.SequenceMatcher(None, a, re.sub(r'\W', '', w)).ratio() > 0.6 for w in name.lower().split(' v. ')[0].split() + [name.lower().split(' v. ')[0]])


HEADS = r'(?:OPINION AND ORDER|FINAL ORDER|DECISION AND ORDER|OPINION|ORDER|DECISION)'
LOUD = re.compile(r'(?:^|(?<=[.:;?!”")\d] )|(?<=  ))((?:[A-Z][A-Z’\'&,/-]*|I+V?|OF|A)(?: +(?:[A-Z][A-Z’\'&,/-]*|A))*)(?=\s+(?:[A-Z][a-z]|¶|On |In |\d\.|I ))')


def parse(t):
    """-> (items, notes, own): own is true if the paragraphs are the Board's."""
    t = t.replace('\xad', '').replace('\u2011', '-').replace('\r', ' ').replace('\n', ' ').replace('\t', ' ')
    own = len(re.findall(r'¶ ?\d+ ', t)) > 2
    # page numbers left between the pages, and the footnotes that stand before them
    notes, page, at, body = [], 1, 0, ''
    for m in re.finditer(r'( {3,})(\d{1,3})(?= )', t):
        n = int(m.group(2))
        if n == page + 1 and len(m.group(1)) < 20:
            piece = t[at:m.start()]
            cut = re.search(r' {20,}(?:\d{1,2}|\*) ', piece)
            if cut:
                for x in re.split(r' {2,}(?=\d{1,2} [A-Z“])', piece[cut.start():].strip()):
                    k = re.match(r'(\d{1,2}|\*)\s+(.*)$', x.strip(), re.S)
                    if k:
                        notes.append([k.group(1), squash(k.group(2))])
                    elif notes:
                        notes[-1][1] += ' ' + squash(x)
                piece = piece[:cut.start()]
            body += piece + '  '
            page, at = n, m.end()
    body += t[at:]
    m = re.search(r'(?<=[a-z\d.) ] )' + HEADS + r'(?=\s+(?:¶|[A-Z][a-z]|[A-Z] [a-z]|\d))', body[:3000])
    m = m or re.search(r'\bOPINION AND ORDER(?=\s+[A-Z][a-z])', body[:1500])
    items = []
    if m:
        for x in (re.split(r' {2,}', body[:m.start()]) if body[:m.start()].count('  ') > 3 else [body[:m.start()]]):
            x = squash(x)
            if items and len(x) < 12 or items and len(items[-1][1]) < 12:
                items[-1][1] += ' ' + x
            elif x:
                items.append(['h', x])
        items.append(['h', squash(m.group(0))])
        body = body[m.end():]
    # headings in capitals
    parts, at = [], 0
    for h in LOUD.finditer(body):
        w = h.group(1).strip()
        if len(w) < 5 or len(w) > 140 or not re.search(r'[A-Z]{4}', w) or re.fullmatch(r'(DENY|GRANT|AFFIRM|REVERSE|VACATE|REMAND|MSPB|EEOC|AFGE|DISMISS)[A-Z ,]*', w):
            continue
        if not own and not re.match(r'(BACKGROUND|ANALYSIS|ORDER|DISCUSSION|JURISDICTION|CONCLUSION|FINDINGS|FACTS|NOTICE|DISSENT|CONCURR|SEPARATE|ISSUES?|TIMELINESS|THE MERITS|FOR THE BOARD)\b', w):
            continue
        parts += [body[at:h.start(1)], ['h', squash(w)]]
        at = h.end(1)
    parts.append(body[at:])
    for x in parts:
        if isinstance(x, list):
            items.append(x)
            continue
        for y in re.split(r'(?=¶ ?\d+ )', x) if own else [x]:
            tail = re.search(r'[.?!”)]\s{2,}([A-Z][^.?!:;]{8,150})\s*$', y) if own else None
            if tail:
                y = y[:tail.start(1)]
            y = squash(y)
            if y and not own and len(y) > 1100:
                run = ''
                for s in re.split(r'(?<=[a-z\d)”"][.?!]) (?=[A-Z“"])', y):
                    if len(run) > 700 and not re.search(r'\b(?:v|vs|No|Nos|Id|Cir|Cl|Dept|Dep\'t|U\.S|e\.g|See|Fed|Reg|seq|al)\.$', run):
                        items.append(['p', run])
                        run = ''
                    run += (' ' if run else '') + s
                y = run
            if y:
                items.append(['p', y])
            if tail:
                items.append(['h', squash(tail.group(1))])
    return items, notes, own


# Some early decisions print an employee's Social Security number; an appropriation's number has the same form and stays
SSN = re.compile(r'(?<![\w-])(?<!Account No\. )(?<!account number )\d{3}\s?[-–]\s*\d\d\s?[-–]\s*\d{4}(?![\w-])|(?:(?<=SSN )|(?<=SSN: )|(?<=SSAN )|(?<=Security Number )|(?<=security number ))\d{3}[ -]?\d\d[ -]?\d{4}\b')


def main():
    check = '--check' in sys.argv
    public = {x['FILE_NAME']: x for x in load('list')}
    rows, seen, used, out_ = [], set(), set(), 0
    for x in [x for s in SPANS for x in load(s)] + list(public.values()):
        known = public.get(x.get('FILE_NAME'))
        d = day((known or x)['ISSUED_DATE'])
        text = x.get('DOCUMENT_CONTENT') or ''
        if x.get('FILE_NAME') in seen:
            continue
        if known and not text:
            text = pdftext(x['FILE_NAME'])
        if not d or d >= '2022' and not known or '<<' in text[:400] or not x.get('FILE_NAME'):
            out_ += 1
            continue
        seen.add(x['FILE_NAME'])
        x = known or x
        rep = re.match(r'(\d+) M\.S\.P\.R\.+ ?(\d+)', x.get('LEGAL_CITATION') or '')
        num = re.match(r'(\d+) M ?S ?P ?B +(\d+)', x.get('DECISION_NUMBER') or '')
        last = squash(re.sub(r'\(.*?\)', '', x.get('APL_LAST_NAME') or '')) or 'Unnamed'
        last = title(last) if last.isupper() else last
        ag = agency(x.get('AGENCY') or '')
        if last == 'None' or last.startswith('Matter of'):
            last, ag = (ag if last == 'None' and ag else last), ''
        dk = squash(x.get('DOCKET_NBR') or '')
        c1 = f'{int(rep.group(1))} M.S.P.R. {int(rep.group(2))}' if rep else ''
        c2 = f'{int(num.group(1))} {"MSPB" if len(num.group(1)) == 4 else "M.S.P.B."} {int(num.group(2))}' if num and len(num.group(1)) in (1, 2, 4) else ''
        key = f'{d[:4]}-{x["DOCNUMBER"]}'
        if key in used:
            key = f'{d[:4]}-n{num.group(2)}' if num else next(k for k in (f'{key}{c}' for c in 'abcdefghijklmnop') if k not in used)
        used.add(key)
        rows.append({'id': key, 'v': int(rep.group(1)) if rep else 0, 'p': int(rep.group(2)) if rep else 0, 'num': (int(num.group(1)), int(num.group(2))) if c2 else None,
                     'name': last if re.match(r'(In re|Matter of|Special Counsel)', last) and not ag else f'{last} v. {ag}' if ag else last, 'day': d, 'y': int(d[:4]), 'cite': c1 or c2 or 'Docket ' + dk, 'other': c2 if c1 else '',
                     'dk': dk, 'kind': '' if c1 or c2 else 'Not in the printed reporter', 'url': HOST + urllib.parse.quote(x['FILE_NAME']), 'text': text})
    rows.sort(key=lambda r: (r['y'], r['v'] or 999, r['p'], r['day']))
    L = Own([r for r in rows if r['v']], supreme(), CITE, 2010)
    L.board = {r['num']: r['id'] for r in rows if r['num']}
    names = {r['id']: r['name'] for r in rows}
    texts, by = {}, collections.defaultdict(list)
    for r in rows:
        if len(r['text']) < 300:
            continue
        items, notes, own = parse(SSN.sub('[number left out]', r['text']))
        cited, out = [], []
        for how, t in items:
            here = []
            pcs = L.mark([(t, False)], r['y'], r['id'], here)
            for i, x in enumerate(pcs):
                if x[0][:2] == 'n:' and i and isinstance(pcs[i - 1], str) and not fits(pcs[i - 1], names[x[0][2:]]):
                    here.remove(x[0][2:])
                    pcs[i] = x[1]
            cited += here
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, 0, 0])
        foot = [L.mark([(f'{n} {t}', False)], r['y'], r['id'], cited) for n, t in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 0 if own else 2}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', out_, 'left out;', sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum(t['scan'] == 0 for t in texts.values()), 'with numbered paragraphs')
    if check:
        return rows, texts
    if len(rows) < 15500 or len(texts) < 15000:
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
        rs.sort(key=lambda r: (r['day'], r['v'], r['p']))
        write(f'v/{y}.json', [[r['id'], r['name'], r['kind'], r['y'], r['dk'], r['url'], [], [], len(by[r['id']]), 1 if r['id'] in texts else 0, r['day'], r['other'], '', r['cite']] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], r['kind'], r['y'], r['cite'], r['other']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/mspb/')
    else:
        main()
