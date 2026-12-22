#!/usr/bin/env python3
"""Decisions of California's Public Employment Relations Board, for #/code/state-agency/caperb (docs/app-agency-text.js).

Source: the Board's own decision table (perb.ca.gov/wp-json/perb/v2/decisions, every decision since 1976 with its date, case
number, type and PDF), its published descriptions (wp-json/wp/v2/decision) and the PDFs. The site says its information is in
the public domain unless marked otherwise, and decisions of a state board are government edicts. Its robots.txt closes
nothing and asks for ten seconds between requests, so the first download takes several runs.

    python scripts/ca_perb.py --fetch [--minutes 290]   # the table, the descriptions and the PDFs, newest first
    python scripts/ca_perb.py [--check]                 # build data/raw/agency/caperb-out/; --check: only read and count
    python scripts/ca_perb.py --upload                  # to R2, agency/caperb/
Runs weekly on GitHub (.github/workflows/ca-perb.yml). Needs poppler and tesseract. An id is <year>-<the Board's number>.
"""
import collections, datetime, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

import lxml.html

from build_bia import Links, parse, squash, supreme, upload
from wv_grievances import shape, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'caperb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'caperb-out')
SITE = 'https://perb.ca.gov/'
PACE = 10.5   # robots.txt: Crawl-delay: 10


def get(url):
    for wait in (60, 180, 0):
        try:
            time.sleep(PACE)
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b''
            raise SystemExit(f'{url}: refused ({e.code}); stopping')
        except OSError:
            if not wait:
                raise
            time.sleep(wait)


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 290)
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    data = json.loads(get(SITE + 'wp-json/perb/v2/decisions'))['data']
    print(len(data), 'listed', flush=True)
    if len(data) < 4000:
        raise SystemExit('the list looks wrong: stopping')
    with open(os.path.join(RAW, 'list.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    p = os.path.join(RAW, 'about.json')
    about = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for n in range(1, len(data) // 100 + 2):   # newest changes first; once all are here, the last three hundred are enough
        rows = json.loads(get(f'{SITE}wp-json/wp/v2/decision?per_page=100&page={n}&orderby=modified&_fields=slug,content') or b'[]')
        about.update((r['slug'], r['content']['rendered']) for r in rows)
        if len(rows) < 100 or n == 3 and len(about) >= len(data) - 5:
            break
    print(len(about), 'descriptions', flush=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(about, f, ensure_ascii=False)
    n = 0
    for r in reversed(listed()):
        q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
        if os.path.exists(q) or not r['url'].startswith(SITE + 'wp-content/'):
            continue
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = get(r['url'])
        if b'%PDF' not in d[:1024]:   # remembered as missing until the cache is thrown away
            print('NO PDF', r['id'], r['url'], flush=True)
            d = b''
        with open(q, 'wb') as f:
            f.write(d)
        n += 1
        if n % 100 == 0:
            print(n, r['id'], flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


HISTORY = re.compile(r'(?:PARTIALLY |PARTLY )?(?:OVERRULED|VACATED|SUPERSEDED|ANNULLED|REVERSED|DISAPPROVED|MODIFIED|CLARIFIED|AFFIRMED|JUDICIAL APPEAL PENDING)', re.I)


def listed():
    """Every decision. The Board writes later history after the name: "X * * * OVERRULED IN PART by Y (2023) PERB Decision No. 2855 * * *"."""
    with open(os.path.join(RAW, 'list.json'), encoding='utf-8') as f:
        data = json.load(f)
    out = []
    for d in data:
        d = {k[5:] if k.startswith('wpcf_') else k: str(v or '').strip() for k, v in d.items()}
        parts = [x for x in (squash(x).strip(' ,;') for x in re.split(r'\*[\s*]*\*', d['decision_organization_name'])) if x]
        name = next((x for x in parts if not HISTORY.match(x)), '')   # a pending appeal comes before the name
        more = [x for x in parts if x != name]
        day = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=int(d['decision_date']))).strftime('%Y-%m-%d')
        m = re.fullmatch(r'([AIJ]?)0*(\d+)([A-Z]?)([a-z]?)', d['decision_number'])
        kind = d['decision_type']
        if not m or not name:
            print('left out:', d['decision_number'], name)
            continue
        num = f"{m.group(2)}{m.group(4)}-{m.group(3)}" if m.group(3) not in ('', 'E') else m.group(2) + m.group(4)   # the Board writes no letter for school cases
        what = {'A': 'PERB Order No. Ad-', 'I': 'PERB Order No. IR-', 'J': 'PERB Order No. JR-'}.get(m.group(1), 'PERB Decision No. ')
        out.append({'id': f"{day[:4]}-{d['post_name']}", 'slug': d['post_name'], 'name': name, 'later': [x for x in more if HISTORY.match(x)], 'day': day, 'y': int(day[:4]),
                    'cite': what + num, 'key': (m.group(1), m.group(2) + m.group(4)), 'case': squash(d['decision_description']), 'np': 'Non-Prec' in kind,
                    'url': urllib.parse.quote(urllib.parse.unquote(urllib.parse.urljoin(SITE, d['decision_file_pdf'])), safe=':/') if d['decision_file_pdf'] else ''})
    return sorted(out, key=lambda r: (r['day'], r['id']))


def history(x):
    """"OVERRULED IN PART BY X (2023)" as a sentence would say it."""
    x = re.sub(HISTORY.pattern + r'(,? IN PART)?( BY)?\b', lambda m: m.group().lower(), x, flags=re.I)
    return re.sub(r'\bby by\b', 'by', x[:1].upper() + x[1:])


def told(s):
    """The Board's description and disposition of a decision, as plain text."""
    if not s:
        return '', ''
    t = squash(lxml.html.fromstring('<div>' + re.sub(r'</(p|li|div)>', r' </\1>', s) + '</div>').text_content().replace('\u2011', '-'))
    a, _, b = re.sub(r'^Description:\s*', '', t).partition('Disposition:')
    return a.strip(), b.strip()


# ---------------------------------------------------------------- text
def scanned(q):
    """A picture of a page fills the second sheet."""
    rows = subprocess.run(['pdfimages', '-list', '-f', '2', '-l', '3', q], capture_output=True).stdout.decode('utf-8', 'replace').splitlines()[2:]
    return any(int(x.split()[3]) > 1000 and int(x.split()[4]) > 1000 for x in rows if len(x.split()) > 5)


def doubled(q):
    """Some scans carry two layers of text, one over the other: "DECISION OF DECISION OF THE"."""
    w = subprocess.run(['pdftotext', '-l', '6', q, '-'], capture_output=True).stdout.decode('utf-8', 'replace').split()
    again = sum(w[n:n + 3] in [w[k:k + 3] for k in range(n + 3, n + 16)] for n in range(len(w) - 20))   # three words, and the same three just after
    return len(w) > 200 and again > .05 * len(w)


STOP = time.time() + 60 * float(os.environ.get('OCR_MINUTES') or 1e6)   # the rest are read by the next run


def ocr(q):
    """Read a scan that has no text, or two layers of it, into <name>.ocr.pdf."""
    out = q[:-4] + '.ocr.pdf'
    if os.path.exists(out) or not os.path.getsize(q) or time.time() > STOP:
        return 0
    try:
        if len(subprocess.run(['pdftotext', q, '-'], capture_output=True).stdout) > 800 and not doubled(q):
            return 0
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['pdftoppm', '-r', '300', '-gray', q, os.path.join(t, 'p')], check=True, capture_output=True)
            with open(os.path.join(t, 'list'), 'w') as f:
                f.write('\n'.join(os.path.join(t, x) for x in sorted(os.listdir(t)) if x.endswith('.pgm')))
            subprocess.run(['tesseract', os.path.join(t, 'list'), os.path.join(t, 'out'), '-l', 'eng', 'pdf'], check=True, capture_output=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
            with open(os.path.join(t, 'out.pdf'), 'rb') as a, open(out, 'wb') as b:
                b.write(a.read())
        return 1
    except subprocess.CalledProcessError as e:
        print('cannot read', q, str(e)[:120], flush=True)
        return 0


BEGIN = re.compile(r'Appearances?\s?[:;.]|Before[:,]? .{3,120}(?:Member|Chair)|D ?E ?C ?I ?S ?I ?O ?N$|(?:PROPOSED )?ORDER$')


def one(r):
    q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
    if not os.path.exists(q) or not os.path.getsize(q):
        return r['id'], None
    pic = scanned(q)
    own = os.path.exists(q[:-4] + '.ocr.pdf')
    try:
        items, notes, _ = parse(q[:-4] + '.ocr.pdf' if own else q, 1, own or pic)
    except Exception as e:
        print('cannot read', r['id'], type(e).__name__, str(e)[:100], flush=True)
        return r['id'], None
    at = next((n for n, x in enumerate(items[:40]) if BEGIN.match(' '.join(x[1]) if x[0] == 'row' else text(x[1]))), 0)
    items = shape(items[at:], False) if at else shape(items)
    return (r['id'], None) if sum(len(text(i[1])) for i in items) < 500 else (r['id'], (items, notes, own or pic))


class Board(Links):
    """Links "(2001) PERB Decision No. 1432-E" to that decision, whatever letter follows the number."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'[EP]ERB (Decision|Order) Nos?\. ?((?:(?:Ad|AD|IR|JR)-)?\d+[a-z]?)(?:-[A-Z])?(?![\w])', 1980)
        self.by = {}
        for r in rows:
            self.by.setdefault(r['key'], r['id'])

    def place(self, kind, no):
        m = re.fullmatch(r'(?:([AIJ])[A-Za-z]-)?0*(\d+[a-z]?)', no)
        return self.by.get((m.group(1) or '', m.group(2))) if m and (kind == 'Decision') == (not m.group(1)) else None


def main():
    check, rows = '--check' in sys.argv, listed()
    with open(os.path.join(RAW, 'about.json'), encoding='utf-8') as f:
        about = json.load(f)
    L, texts, by = Board(rows), {}, collections.defaultdict(list)
    with multiprocessing.Pool() as pool:
        d = os.path.join(RAW, 'pdf')
        print(sum(pool.imap_unordered(ocr, [os.path.join(d, x) for x in sorted(os.listdir(d)) if x.endswith('.pdf') and not x.endswith('.ocr.pdf')])), 'read by software', flush=True)
        got = dict(pool.imap_unordered(one, rows, 20))
    for r in rows:
        if not got[r['id']]:
            continue
        items, notes, scan = got[r['id']]
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        later = [history(x) for x in r['later']]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 3 if scan else 0, 'later': later}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', sum(bool(r['url']) for r in rows), 'with a PDF;', len(texts), 'with text;', sum(t['scan'] > 0 for t in texts.values()), 'from pictures;', sum(bool(about.get(r['slug'])) for r in rows), 'described;',
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum(bool(r['later']) for r in rows), 'with later history')
    if check:
        return rows, texts, about
    if len(rows) < 4000 or len(texts) < 400:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    chip = lambda x: re.sub(r'^partially (\w+)', r'\1 in part', HISTORY.match(x).group().lower()) + (' in part' if re.match(r',? in part', x[HISTORY.match(x).end():], re.I) else '')
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], r['name'], '', y, ' · '.join(x for x in ('Not precedential' if r['np'] else '', 'Case ' + r['case'] if r['case'] else '') if x), r['url'] or f"{SITE}decision/{r['slug']}/",
                               list(told(about.get(r['slug']))), [[chip(x), ''] for x in r['later']], len(by[r['id']]), 1 if r['id'] in texts else 0, r['day'], '', '', r['cite']] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y'], r['cite']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/caperb/')
    else:
        main()
