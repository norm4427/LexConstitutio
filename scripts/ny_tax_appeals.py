#!/usr/bin/env python3
"""Decisions of the New York State Tax Appeals Tribunal, for #/code/state-agency/nytax (docs/app-agency-text.js).

Source: the Tribunal's own lists of decisions and orders (www.dta.ny.gov/decisions/, since May 2018, with a few older orders)
and their PDFs. The site's robots.txt closes nothing. Decisions of a state tribunal are government edicts, free to reuse.
Determinations of the administrative law judges are left out: the Tribunal says they may not be cited or used as precedent.

    python scripts/ny_tax_appeals.py --fetch     # the lists and the new PDFs into data/raw/agency/nytax/
    python scripts/ny_tax_appeals.py             # data/raw/agency/nytax-out/   (--check: only read and count)
    python scripts/ny_tax_appeals.py --upload    # to R2, agency/nytax/
Runs weekly on GitHub (.github/workflows/ny-tax-appeals.yml). Needs poppler. A decision that leaves the list stays here.
"""
import collections, datetime, json, multiprocessing, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

import lxml.html

from build_bia import Links, parse, squash, supreme, upload
from build_state_regs import CODE
from wv_grievances import cut, shape, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'nytax')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'nytax-out')
SITE = 'https://www.dta.ny.gov/'
MISDATED = {'pdf/decisions/827209.dec.pdf': '2020-11-05'}   # the list says May 29, 2019; the decision is dated November 5, 2020
LISTS = {'Decision': 'decisions/', 'Order': 'decisions/orders.htm'}
MONTH = '(?:January|February|March|April|May|June|July|August|September|October|November|December)'


def get(url):
    time.sleep(1.5)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
        return r.read()


def fetch():
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    p = os.path.join(RAW, 'list.json')
    rows = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for kind, page in LISTS.items():
        n = 0
        for tr in lxml.html.fromstring(get(SITE + page)).xpath('//table//tr'):
            c = [squash(x.text_content()) for x in tr.xpath('./*')]
            a = tr.xpath('.//a/@href')
            if len(c) != 3 or not a or not re.fullmatch(MONTH + r' \d{1,2}[.,] \d{4}', c[2]):
                if c[:1] != ['Name']:
                    print('left out:', c, a, flush=True)
                continue
            rows[urllib.parse.urljoin(SITE, urllib.parse.quote(urllib.parse.unquote(a[0]), safe='/:&'))] = [c[0], c[1], datetime.datetime.strptime(c[2].replace('.', ','), '%B %d, %Y').strftime('%Y-%m-%d'), kind]
            n += 1
        print(kind, n, 'listed', flush=True)
        if n < (200 if kind == 'Decision' else 5):
            raise SystemExit('the list looks wrong: stopping')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=0)
    for r in listed():
        q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
        if not os.path.exists(q):
            try:
                d = get(r['url'])
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise SystemExit(f"{r['url']}: refused ({e.code}); stopping")
                d = b''
            if b'%PDF' not in d[:1024]:
                print('NO PDF', r['url'], flush=True)
                continue
            with open(q, 'wb') as f:
                f.write(d)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


def listed():
    with open(os.path.join(RAW, 'list.json'), encoding='utf-8') as f:
        rows = json.load(f)
    out = {}
    for url, (name, no, day, kind) in sorted(rows.items(), key=lambda x: (x[1][2], x[0])):
        day = next((d for x, d in MISDATED.items() if url.endswith(x)), day)
        nos = re.findall(r'\d{6}', no)
        k = f'{day[:4]}-{nos[0]}'
        while k in out:   # an order and a decision, or two orders, in one matter in one year
            k += '.2'
        out[k] = {'id': k, 'name': name, 'nos': nos, 'day': day, 'y': int(day[:4]), 'kind': kind, 'url': url}
    return list(out.values())


# ---------------------------------------------------------------- text
CAPTION = re.compile(r'STATE OF NEW YORK|TAX APPEALS TRIBUNAL|In the Matter|DTA NO|^\W*(?:of|DECISION|ORDER)\W*$|_{8}|^\W*for (?:Rede|Revi|Refund|a |Reda)|under Articles? ')


def tax(path):
    """What the petition was about, from the caption: "for Redetermination of a Deficiency ... for the Year 2017"."""
    t = re.sub(r'[:_\s]+', ' ', subprocess.run(['pdftotext', '-l', '2', '-layout', path, '-'], capture_output=True).stdout.decode('utf-8', 'replace')[:3500])
    m = re.search(r'\b([Ff]or (?:Redetermination|Revision|Review|Refund|a |Redemption).{20,420}?(?:19|20)\d\d(?: and (?:19|20)\d\d)?)\s?\.', t)
    if not m:
        return ''
    s = re.sub(r'\s*\b(?:DECISION|ORDER|REMAND|DTA NOS?[.:]?)', '', m.group(1))
    s = re.sub(r'(?:,? ?\b(?:AND|and))?(?: 8\d{5}\b,?)+(?: \d(?= for the))?', '', s)   # the numbers printed beside the caption
    s = re.sub(r'\band AND\b|\band and\b|\bAND\b', 'and', re.sub(r'\.? Petitioners?,.*', '', s))
    return re.sub(r'\band and\b', 'and', s)


START = re.compile(r'(?:The )?(?:Petitioner|Division of Tax|Administrative Law Judge|On |Upon |In (?!the Matter))')


def orders(x):
    """"it is ORDERED ... that: 1. The exception is denied; 2. ..." begins its numbered part on a new line, where shape() splits it."""
    m = x[0] != 'row' and re.search(r'DECREED that:\s+(?=1\.)', ''.join(t for t, _ in x[1]))
    return [[x[0], before(x[1], m.end()), x[2]], [x[0], cut(x[1], m.end()), x[2]]] if m else [x]


def body(items):
    """Without the caption and the block of signatures. -> (items, the issue)"""
    items = [x for x in items if not re.fullmatch(r'[\s−–-]*\d{0,3}[\s−–-]*', x[1] if isinstance(x[1], str) else ' '.join(x[1]) if x[0] == 'row' else text(x[1]))]
    last = -1
    for n, x in enumerate(items[:16]):
        t = ' '.join(x[1]) if x[0] == 'row' else text(x[1])
        if n > last + 4 or len(t) > 900:
            break
        if CAPTION.search(t) and not re.match(r'(?:The )?(?:Petitioner|Division of Tax|On )', t):
            last = n
    items = items[last + 1:]
    start = next((n for n, x in enumerate(items[:6]) if x[0] != 'row' and START.match(text(x[1]))), 0)
    if sum(len(text(x[1])) for x in items[:start] if x[0] != 'row') < 300:   # what is left of the caption
        items = items[start:]
    items = shape([y for x in items for y in orders(x)])
    end, out = '', []
    for how, runs, page in items:
        t = text(runs)
        m = re.search(r'\b(?:DATED|Dated): ?Albany', t)
        if m and not end:
            end = t[m.start():]
            if m.start():
                out.append([how, before(runs, m.start()), page])
        elif end and len(t) < 200 and not re.search(r'[a-z]{3,} [a-z]{3,} [a-z]{3,}', t):   # the signatures, each printed twice
            end += ' ' + t
        else:
            out.append(['p' if how == 'h' and re.search(r'[a-z]', t) and len(t) > 60 else how, runs, page])
    m = re.match(r'(?:DATED|Dated): ?Albany, New York\W*(' + MONTH + r' \d{1,2}, \d{4})', end)
    if m:
        out.append(['p', [(f'Dated: Albany, New York, {m.group(1)}', False)], out[-1][2] if out else 1])
    issue, on = [], False
    for how, runs, _ in out[:40]:
        t = text(runs)
        if re.fullmatch(r'ISSUES?', t):
            on = True
        elif on and t.isupper():
            break
        elif on:
            issue.append(t)
    s = ' '.join(issue)
    return out, s if len(s) <= 700 else s[:s.rfind(' ', 0, 700)] + ' …'


def before(runs, n):
    out = []
    for t, i in runs:
        if n > 0:
            out.append((t[:n], i))
        n -= len(t)
    return out


def taxlaw():
    """The sections of the Tax Law on the site."""
    req = urllib.request.Request(CODE + 'tnytax.js', headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=120) as r:
        s = r.read()
    if s[:2] == b'\x1f\x8b':
        import gzip
        s = gzip.decompress(s)
    s = s.decode('utf-8')
    stack, out = list(json.loads(s[re.search(r'\["nytax"\]\s*=\s*', s).end():].strip().rstrip(';'))['tree']), set()
    while stack:
        n = stack.pop()
        if isinstance(n[3], list):
            stack.extend(n[3])
        else:
            out.add(n[0])
    return out


WORDS = lambda s: set(re.findall(r'[a-z0-9]{3,}', s.lower())) - {'inc', 'corp', 'llc', 'the', 'and', 'new', 'york', 'company', 'matter', 'for'}


class Matters(Links):
    """Links "Matter of Lukacs, Tax Appeals Tribunal, November 8, 2007" by its date and a shared word of the name, and Tax Law sections."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'Matter of ((?:(?!Matter of)[^;()]){2,90}?),? \(?Tax Appeals Tribunal, (' + MONTH + r' \d{1,2}, \d{4})', 2005)
        self.by = collections.defaultdict(list)
        for r in rows:
            self.by[r['day']].append(r)
        self.law = taxlaw()

    def place(self, name, date):
        try:
            d = datetime.datetime.strptime(date, '%B %d, %Y').strftime('%Y-%m-%d')
        except ValueError:
            return None
        hit = [r['id'] for r in self.by.get(d, []) if WORDS(name) & WORDS(r['name'])]
        return hit[0] if len(hit) == 1 else None

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark(runs, year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in re.finditer(r'(?<!Internal Revenue )\bTax Law §§? ?(\d+(?:-[a-z]{1,2})?)(?![\w-])', p):
                if m.group(1) in self.law:
                    out += [p[at:m.start()], [f'c:nytax/{m.group(1)}', m.group()]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


def one(r):
    q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
    if not os.path.exists(q):
        return r['id'], None
    try:
        items, notes, scanned = parse(q, 1, False)
        items, issue = body(items)
    except Exception as e:
        print('cannot read', r['id'], type(e).__name__, str(e)[:100], flush=True)
        return r['id'], None
    return r['id'], (items, notes, issue, tax(q)) if sum(len(text(i[1])) for i in items) > 500 else None


def main():
    check, rows = '--check' in sys.argv, listed()
    L, texts, by, about = Matters(rows), {}, collections.defaultdict(list), {}
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 4))
    for r in rows:
        if not got[r['id']]:
            print('no text', r['id'], r['url'])
            continue
        items, notes, issue, about[r['id']] = got[r['id']]
        r['issue'] = issue
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(bool(x) for x in about.values()), 'with the tax;', sum(bool(r.get('issue')) for r in rows), 'with the issue;',
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:nytax' in json.dumps(t['p']) for t in texts.values()), 'link to the Tax Law')
    if check:
        return rows, texts, about
    if len(rows) < 230 or len(texts) < .95 * len(rows):
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    cite = lambda r: f"DTA No{'s' if len(r['nos']) > 1 else ''}. " + ', '.join(r['nos'][:3]) + (' and others' if len(r['nos']) > 3 else '')
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], r['name'], '', y, '' if r['kind'] == 'Decision' else 'Order', r['url'],
                               [f"{about[r['id']][:1].upper()}{about[r['id']][1:]}." if about.get(r['id']) else '', r.get('issue') or ''], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', cite(r)] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], cite(r)] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/nytax/')
    else:
        main()
