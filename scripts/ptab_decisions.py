"""Precedential and informative decisions of the Patent Trial and Appeal Board (#/code/agency/ptab, docs/app-agency-text.js).

    python scripts/ptab_decisions.py --fetch     # the Office's own list at www.uspto.gov, and each decision's PDF
    python scripts/ptab_decisions.py [--check]   # build the reader files (needs pdftohtml); --check: report only
    python scripts/ptab_decisions.py --upload    # send them to r2:opinions/agency/ptab/ (needs boto3 and the R2_* keys)

The list gives each decision's subject, status, dates and the Office's own short description, which the page shows as the digest.
Output, data/raw/agency/ptab-out/: the files scripts/build_bia.py describes, with all rows in v/all.json. Rows end with
[date, designated on, '', citation, [subjects]]; index.json also has the subjects in the Office's order.
"""
import collections, datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

import lxml.html

from build_bia import Links, parse, squash, supreme, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ptab')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'ptab-out')
SITE = 'https://www.uspto.gov'
LIST = SITE + '/patents/ptab/precedential-informative-decisions'
DATE = r'(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan\.?|Feb\.?|Mar\.?|Apr\.?|Aug\.?|Sept?\.?|Oct\.?|Nov\.?|Dec\.?)\.? ?\d{1,2}, ?\d{4}'
AIA = r'(?:IPR|PGR|CBM|DER)\s?20\d\d-\d{5}'
CITE = r'(' + AIA + r'|(?<![\d/-])20\d\d-00\d{4}(?!\d))(?:[^.;()]{0,70}?,? Paper (?:No\. ?)?(\d+))?'


HEAD = re.compile(r'^(?:(?:Case |Cases |Appeal |Application |Patent |Interference |U\.S\. Patent )*(?:No\.? )?(?:' + AIA + r'|\(?Patent (?:No\. )?[\d,RE]+|Appeal \d|Application \d\d/|(?:Reexamination )?Control \d|Technology Center|Int(?:erference)?\.? (?:No\. )?\d)|Paper (?:No\. )?\d+$)')
CP1252 = {i: bytes([i]).decode('cp1252', 'ignore') or ' ' for i in range(0x80, 0xa0)}
CAPS = r'(?:[A-Z]{3,}|[IVX]+\.|[A-Z]\.|\d+\.|\([a-z0-9]\))'


def join(items):
    """A paragraph's indented first line can look like a centred heading when it is short: put it back. What stands above the
    first full paragraph (the caption and the title) is set as headings."""
    text = lambda x: squash(''.join(r[0] for r in x[1])) if x[0] != 'row' else ' '.join(x[1])
    its = []
    for how, runs, page in items:
        if how != 'row':
            runs = [(re.sub(r'_{4,}|\S+@\S+\.\w+', '', t.translate(CP1252)), i) for t, i in runs]   # rules, and counsel's e-mail addresses
        if text([how, runs]) and not (len(its) < 4 and re.search(r'571[-.]272|^Paper \d+$', text([how, runs])) and len(text([how, runs])) < 160):
            its.append([how, runs, page])
    judges = next((i for i, x in enumerate(its[:22]) if re.match(r'Before:? ', text(x))), None)
    start = 0
    if judges is not None:
        start = judges + 1
        while start < len(its) and start < judges + 6 and not (len(text(its[start])) > 130 and text(its[start])[-1] in '.:;?!”') and not re.match(r'(?:I|A|1)\. |[A-Z ]+$', text(its[start]) if start > judges + 1 else 'x x'):
            start += 1
    out = []
    for n, (how, runs, page) in enumerate(its):
        if n < start and n != judges and how != 'row' and len(text(its[n])) < 400:
            two = re.match(r'((?:DECISION|OPINION|ORDER|MEMORANDUM)[A-Z ,&-]*?) (?=[A-Z][a-z]+ [a-z]+ [a-z]+ )', text(its[n]))
            if two and how == 'h' and len(runs) and runs[0][0].startswith(two.group(1)):
                out.append(['h', [(two.group(1), False)], page])
                its[n][1] = runs = [(runs[0][0][two.end():], runs[0][1])] + list(runs[1:])
                out.append(['h', runs, page])
            elif out and n > (judges or 0) + 1 and out[-1][0] == 'h' and judges is not None and n > judges:
                out[-1][1] = list(out[-1][1]) + [(' ', False)] + list(runs)
            else:
                out.append(['h', runs, page])
            continue
        if how == 'p' and out and out[-1][0] == 'h' and n:
            h, t = text(out[-1]), text([how, runs])
            low = re.findall(r'\b[a-z]{2,}', h)
            prose = len(h) > 40 and len(low) >= 5 and not re.match(CAPS + r'(?=\s)', h) and len(low) > 0.5 * len(h.split())
            if prose or t[0].islower() and n > start:
                out[-1] = ['p', list(out[-1][1]) + [(' ', False)] + list(runs), page]
                continue
        if n > start and how == 'h' and (re.match(r'\((?:quoting|citing|see)\b', text(its[n]), re.I) or text(its[n]).count('(') > text(its[n]).count(')')):
            how = 'p'
        if how == 'p' and n > start and out and out[-1][0] in 'pq' and text([how, runs])[0].islower() and text(out[-1])[-1] not in '.:;?!”':
            out[-1][1] = list(out[-1][1]) + [(' ', False)] + list(runs)
            continue
        out.append([how, runs, page])
    return out


def day(s):
    m = re.match(r'([A-Z][a-z]{2})[a-z.]* ?(\d+), ?(\d{4})', s or '')
    return f'{m.group(3)}-{"JanFebMarAprMayJunJulAugSepOctNovDec".index(m.group(1)) // 3 + 1:02d}-{int(m.group(2)):02d}' if m else ''


def entries():
    """The list, one row a decision, with every subject it stands under."""
    root = lxml.html.parse(os.path.join(RAW, 'list.html')).getroot()
    rows, order, odd = collections.OrderedDict(), [], []
    for li in root.xpath('//details//li[.//a[contains(@href, ".pdf")]]'):
        if li.xpath('ancestor::li'):
            continue
        subject = [squash(s.text_content()) for s in (d.find('summary') for d in li.iterancestors('details')) if s is not None][::-1]
        head = li.xpath('preceding::*[self::h2 or self::h3 or self::h4 or self::h5][1]')
        kind = squash(head[0].text_content()) if head else ''
        t = squash(li.text_content().replace('\xa0', ' '))
        url = urllib.parse.urljoin(SITE, li.xpath('.//a[contains(@href, ".pdf")]/@href')[0].strip()).split('?')[0]
        front = t.split('[')[0]
        no = re.search(r'(' + AIA + r')|Int\. ?(\d{3},(?:\d{3}|[A-Z]{3}))|(?<![\d-])((?:19|20)?\d\d-\d{4,6})', front)
        paper = re.search(r'Papers? (?:No\. )?(\d+)', front)
        on = re.search(DATE, front[no.start():] if no else front)
        said = re.search(r'[Dd]esignated:? ?(' + DATE + ')', t)
        year = re.search(r'\((\d{4})\)', front)
        note = re.search(r'\[(.*)\]', t)
        name = squash(re.split(r',? \(?(?:§|Case |Appeal |Int\. |No\. )|,? ?\(?' + AIA + r'|,? (?:19|20)?\d\d-\d{4,6}', front)[0]).strip(' ,')
        if not no or kind not in ('Precedential', 'Informative') or not (on or year) or not name:
            odd.append(t[:160])
            continue
        d = day(on.group(0)) if on else ''
        num = no.group(1) or ('Int. ' + no.group(2) if no.group(2) else no.group(3))
        num = num.replace(' ', '') if no.group(1) else num
        key = re.sub(r'[^a-z0-9-]', '', num.lower()) + (f'-p{paper.group(1)}' if paper else '')
        r = rows.setdefault(key, {'id': key, 'no': num, 'paper': paper.group(1) if paper else '', 'name': name, 'day': d, 'y': int((d or year.group(1))[:4]),
                                  'kind': kind, 'said': day(said.group(1)) if said else '', 'url': url, 'notes': [], 'subjects': []})
        if kind == 'Precedential':
            r['kind'] = kind
        if subject and subject[0].startswith('Archive'):
            r['kind'] = 'No longer designated'
        elif subject and subject[0] != 'Recently designated decisions':
            s = re.sub(r'^Issues specific to ', '', ' › '.join(subject))
            s = s[0].upper() + s[1:]
            if s not in order:
                order.append(s)
            if s not in r['subjects']:
                r['subjects'].append(s)
        n = squash(note.group(1)) if note else ''
        n = re.sub(r'^AIA\s*[-–](?:\s*[-–])*\s*', '', n)   # "AIA - ": a trial proceeding, which the case number shows
        n = n[:1].upper() + n[1:]
        bare = lambda x: re.sub(r'\W', '', x.lower())
        if n and not any(bare(n) in bare(x) for x in r['notes']):
            r['notes'] = [x for x in r['notes'] if bare(x) not in bare(n)] + [n]
    return list(rows.values()), order, odd


def fetch():
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)

    def get(url):
        for wait in (20, 60, 0):
            try:
                with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(url, safe=':/%'), headers={'User-Agent': 'legal-research-index/1.0'}), timeout=60) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return b''
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
            except (OSError, TimeoutError):
                if not wait:
                    raise
                time.sleep(wait)
    d = get(LIST)
    with open(os.path.join(RAW, 'list.html'), 'wb') as f:
        f.write(d)
    for r in entries()[0]:
        p = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
        if not os.path.exists(p):
            time.sleep(1.5)
            d = get(r['url'])
            if d[:4] != b'%PDF':
                print('NO PDF', r['id'], r['url'], flush=True)
                continue
            with open(p, 'wb') as f:
                f.write(d)
    print(len(os.listdir(os.path.join(RAW, 'pdf'))), 'PDFs')
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


class Own(Links):
    """A trial paper is known by its case and paper number, an appeal by its number alone."""
    def place(self, no, paper):
        no = no.replace(' ', '').lower()
        return self.known.get(f'{no}-p{paper}' if no[0].isalpha() else no) if paper or not no[0].isalpha() else None


def main():
    check = '--check' in sys.argv
    rows, order, odd = entries()
    print(len(rows), 'decisions; not understood:', len(odd), *odd, sep='\n  ')
    L = Own([], supreme(), CITE, 2012)
    L.known = {r['id']: r['id'] for r in rows}
    texts, by = {}, collections.defaultdict(list)
    for r in rows:
        p = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
        items, notes, scanned = parse(p, 1, False, HEAD) if os.path.exists(p) else ([], [], False)
        if sum(len(x[0]) for i in items if i[0] != 'row' for x in i[1]) < 1500:
            continue
        cited, out = [], []
        for how, runs, page in join(items):
            if how == 'row':
                out.append(['row', runs])
                continue
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, 0, 1 if how == 'q' else 0])
        foot = [L.mark([(t.translate(CP1252), i) for t, i in n], r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 1 if scanned else 0}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(texts), 'with text;', sum(t['scan'] for t in texts.values()), 'scans;', sum(len(t['cites']) for t in texts.values()), 'links between decisions; without text:', [r['id'] for r in rows if r['id'] not in texts])
    if check:
        return rows, texts
    if len(rows) < 250 or len(texts) < 200:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    rows.sort(key=lambda r: (r['y'], r['day'], r['id']))
    cite = {r['id']: r['no'] + (f', Paper {r["paper"]}' if r['paper'] else '') for r in rows}
    write('v/all.json', [[r['id'], r['name'], r['kind'], r['y'], '', r['url'], r['notes'], [], len(by[r['id']]), 1 if r['id'] in texts else 0, r['day'], r['said'], '', cite[r['id']], r['subjects']] for r in rows])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], r['kind'], r['y'], cite[r['id']]] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        years = collections.Counter(r['y'] for r in rows)
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, n, y, y] for y, n in sorted(years.items())], 'subjects': order})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/ptab/')
    else:
        main()
