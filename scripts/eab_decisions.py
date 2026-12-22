"""Published decisions of the EPA's Environmental Appeals Board, E.A.D. volumes 4 on (#/code/agency/eab, docs/app-agency-text.js).

    python scripts/eab_decisions.py --fetch     # the Board's list by citation at yosemite.epa.gov, each decision's page and PDF
    python scripts/eab_decisions.py [--check]   # build the reader files (needs pdftohtml); --check: report only
    python scripts/eab_decisions.py --upload    # send them to r2:opinions/agency/eab/ (needs boto3 and the R2_* keys)

A decision's page gives the statute, the kind of case, the result and the "significant case history", which names the federal
courts that reviewed it. One decision may be listed under several appeal numbers; they are put together here.
Output, data/raw/agency/eab-out/: the files scripts/build_bia.py describes. tx/<id>.json also has "later": [court review].
"""
import collections, datetime, html, json, multiprocessing, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

from build_bia import Links, parse, squash, supreme, title, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'eab')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'eab-out')
HOST = 'https://yosemite.epa.gov'
BASE = HOST + '/oa/EAB_Web_Docket.nsf/'
LIST = BASE + 'Published%20Decisions%20By%20Citation?OpenView&Count=1000'
flat = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def listed():
    """[[citation, date, name, appeal number, page address]]"""
    with open(os.path.join(RAW, 'list.html'), encoding='utf-8', errors='replace') as f:
        s = f.read()
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S | re.I):
        td = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S | re.I)
        a = re.search(r'href="([^"]+!OpenDocument)"', tr)
        if len(td) == 4 and a:
            out.append([flat(x) for x in td] + [HOST + html.unescape(a.group(1))])
    return out


def key(url):
    return re.search(r'([0-9a-f]{32})!OpenDocument', url).group(1)


def pdf(page):
    m = re.search(r'href="([^"]+/\$FILE/[^"]+)"', page, re.I)
    return HOST + urllib.parse.quote(html.unescape(m.group(1)), safe='/%$') if m else ''


def fetch():
    os.makedirs(os.path.join(RAW, 'page'), exist_ok=True)
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)

    def get(url):
        for wait in (20, 60, 0):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=60) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code in (404, 500):
                    print('no answer', e.code, url, flush=True)
                    return b''
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
            except OSError:
                if not wait:
                    raise
                time.sleep(wait)
            finally:
                time.sleep(1.2)
    d = get(LIST)
    with open(os.path.join(RAW, 'list.html'), 'wb') as f:
        f.write(d)
    rows = listed()
    print(len(rows), 'listed', flush=True)
    done = set()
    newest = max(int(r[1][-4:]) for r in rows)
    for n, r in enumerate(rows):
        p = os.path.join(RAW, 'page', key(r[4]) + '.html')
        old = os.path.exists(p) and (int(r[1][-4:]) < newest - 4 or time.time() - os.path.getmtime(p) < 86400)   # courts review recent ones
        if not old:
            d = get(r[4])
            if d:
                with open(p, 'wb') as f:
                    f.write(d)
        if os.path.exists(p) and (r[0], r[1]) not in done:
            with open(p, encoding='utf-8', errors='replace') as f:
                url = pdf(f.read())
            q = os.path.join(RAW, 'pdf', key(r[4]) + '.pdf')
            if url:
                done.add((r[0], r[1]))
                if not os.path.exists(q):
                    d = get(url)
                    if d[:4] == b'%PDF':
                        with open(q, 'wb') as f:
                            f.write(d)
                    else:
                        print('NO PDF', r[0], r[2], flush=True)
        if n % 50 == 0:
            print(n, flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())
    d = os.path.join(RAW, 'pdf')
    with multiprocessing.Pool() as pool:
        n = sum(pool.imap_unordered(ocr, [os.path.join(d, x) for x in sorted(os.listdir(d)) if not x.endswith('.ocr.pdf')]))
    print(n, 'page pictures read by software', flush=True)


def ocr(path):
    """Volumes 4 to 6 are pictures of the printed pages: read them with Tesseract into <name>.ocr.pdf beside the original."""
    out = path[:-4] + '.ocr.pdf'
    if os.path.exists(out) or len(subprocess.run(['pdftotext', path, '-'], capture_output=True).stdout) > 800:
        return 0
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', '300', '-gray', path, os.path.join(t, 'p')], check=True)
        pages = sorted(x for x in os.listdir(t) if x.endswith('.pgm'))
        with open(os.path.join(t, 'list'), 'w') as f:
            f.write('\n'.join(os.path.join(t, x) for x in pages))
        subprocess.run(['tesseract', os.path.join(t, 'list'), os.path.join(t, 'out'), '-l', 'eng', 'pdf'], check=True, capture_output=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
        shutil.copy(os.path.join(t, 'out.pdf'), out)
    return 1


CITE = r'(?<![\d-])(\d{1,2}) E\.\s?A\.\s?D\.\s(?:at )?(\d{1,4})(?!\d)'
HEAD = re.compile(r'^(?:VOLUME \d+|(?:\d+ )?ENVIRONMENTAL ADMINISTRATIVE DECISIONS(?: \d+)?|(?!IN RE)[A-Z][A-Z0-9 ,.&’\'()/-]{3,80} \d{1,4}|\d{1,4} [A-Z][A-Z0-9 ,.&’\'()/-]{3,80})$')
FURN = re.compile(r'\s*\b(?:VOLUME \d+(?: \d+)?(?: ENVIRONMENTAL ADMINISTRATIVE DECISIONS)?|\d+ ENVIRONMENTAL ADMINISTRATIVE DECISIONS)\s*')
text = lambda runs: squash(''.join(t for t, _ in runs))
STATUTES = {'Resource Conversation and Recovery Act': 'Resource Conservation and Recovery Act'}


def facts(page):
    """What a decision's page says: {name, statute, kind, result, later}"""
    t = flat(re.sub(r'<(style|script).*?</\1>', '', page[page.find('<main'):page.find('<footer')], flags=re.S))
    get = lambda a, b: (re.search(a + r'\s*(.*?)\s*(?=' + b + ')', t) or [None, ''])[1].strip(' ,')
    later = []
    for m in re.finditer(r'\d\d/\d\d/\d{4} FEDERAL COURT REVIEW (.*?)(?= \d\d/\d\d/\d{4} |$| Environmental Appeals Board EAB Home)', t):
        if m.group(1) not in later:
            later.append(m.group(1))
    st = get(r'Statut ?e(?: ?\(?s\)?)?', 'Type|Permit Program|File Date|Decision Date')
    return {'name': (re.search(r'Filing: .*\((.*?) docket\)', t) or [None, ''])[1], 'statute': STATUTES.get(st, st), 'kind': get(r' Type', 'Permit Program|File Date|Decision Date'),
            'result': re.sub(r'\s*\(PDF.*$', '', get(r'Result', r'\(PDF|Significant case history|No other significant|Environmental Appeals Board')), 'later': later}


def shape(items):
    """Capitals with nothing after them are headings; a short first line of a paragraph is not."""
    dots = [n for n, x in enumerate(items[:260]) if x[0] != 'row' and re.search(r'\.{6,} ?\d*$', text(x[1]))]
    if len(dots) > 2:   # the table of contents
        top = next((n for n, x in enumerate(items[:dots[0]]) if x[0] != 'row' and re.match(r'table of contents', text(x[1]), re.I)), dots[0])
        items = items[:top] + items[dots[-1] + 1:]
    out = []
    for how, runs, page in items:
        if how == 'row':
            out.append([how, runs, page])
            continue
        if text(runs) and FURN.search(text(runs)):
            two = [(FURN.sub(' ', t), i) for t, i in runs]
            runs = two if not FURN.search(text(two)) else [(FURN.sub(' ', text(runs)), False)]
        if not out and re.match(r'.{3,90}? \d{1,4} IN RE ', text(runs)):
            runs = [(re.sub(r'^.*? \d{1,4} (?=IN RE )', '', text(runs)), False)]
        t = text(runs)
        if not t or HEAD.match(t):
            continue
        if how == 'h' and len(t) > 160 and re.search(r'[a-z]\. ', t):
            how = 'q'
        if how != 'h' and t.isupper() and len(t) < 200 and t[-1] not in '.;,”':
            how = 'h'
        if out and out[-1][0] != 'row':
            last = text(out[-1][1])
            low = re.findall(r'\b[a-z]{2,}', last)
            if how == 'h' and out[-1][0] == 'h' and t.isupper() and last.isupper() and len(out) < 8 and not re.search(r'Appeal No', t + last):
                out[-1][1] = list(out[-1][1]) + [(' ', False)] + list(runs)
                continue
            if how != 'h' and (out[-1][0] == 'h' and (len(last) > 40 and len(low) >= 5 and len(low) > 0.5 * len(last.split()) and not re.match(r'(?:[IVX]+|[A-Z]|\d+)\. ', last))
                               or out[-1][0] != 'h' and t[0].islower() and last[-1] not in '.:;?!”'):
                out[-1] = ['p', list(out[-1][1]) + [(' ', False)] + list(runs), out[-1][2]]
                continue
        out.append([how, runs, page])
    return out


def main():
    check = '--check' in sys.argv
    rows = {}
    for cite, d, name, no, url in listed():
        m = re.match(r'(\d+) E\.A\.D\. (\d+)$', cite)
        p = os.path.join(RAW, 'page', key(url) + '.html')
        if not m or not os.path.exists(p):
            continue
        with open(p, encoding='utf-8', errors='replace') as f:
            x = facts(f.read())
        iso = f'{d[6:]}-{d[:2]}-{d[3:5]}'
        full = x['name'] if name.endswith('...') and len(x['name']) > len(name) else name
        if full.endswith('...') or name.endswith('...') and full.startswith(name[:-3]) and len(full) < len(name):   # the site cuts long names short
            full = re.sub(r'(?:,| and| &) [^,]*$', '', full.rstrip('.')) + ' and others'
        k = (int(m.group(1)), int(m.group(2)), iso)
        r = rows.setdefault(k, {'v': k[0], 'p': k[1], 'day': iso, 'y': int(d[6:]), 'names': [], 'nos': [], 'url': url, 'pdf': '', 'later': [], **{f: x[f] for f in ('statute', 'kind', 'result')}})
        r['names'] += [full] if full not in r['names'] else []
        r['nos'] += [no] if no not in r['nos'] else []
        r['later'] += [q for q in x['later'] if q not in r['later']]
        if os.path.exists(os.path.join(RAW, 'pdf', key(url) + '.pdf')):
            r['pdf'] = r['pdf'] or key(url)
    rows = [rows[k] for k in sorted(rows)]
    seen = collections.Counter()
    for r in rows:
        k = f'{r["v"]}-{r["p"]}'
        r['id'] = k + ('b' if seen[k] else '')
        seen[k] += 1
        r['name'] = 'In re ' + (r['names'][0] if len(r['names']) == 1 else '; '.join(r['names'][:2]) + (' and others' if len(r['names']) > 2 else ''))
    L = Links(rows, supreme(), CITE, 2005)
    texts, by = {}, collections.defaultdict(list)
    for r in rows:
        q = os.path.join(RAW, 'pdf', r['pdf'] + '.pdf')
        read = os.path.exists(q[:-4] + '.ocr.pdf')
        items, notes, scanned = parse(q[:-4] + '.ocr.pdf' if read else q, r['p'], read, HEAD) if r['pdf'] else ([], [], False)
        scanned = scanned or read
        if sum(len(text(i[1])) for i in items if i[0] != 'row') < 800:
            continue
        cited, out, page = [], [], 0
        for how, runs, pg in shape(items):
            if how == 'row':
                out.append(['row', runs])
                continue
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 1 if scanned else 0, 'later': r['later']}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(t['scan'] for t in texts.values()), 'scans;', sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum(bool(r['later']) for r in rows), 'reviewed by a court; without text:', [r['id'] for r in rows if r['id'] not in texts])
    if check:
        return rows, texts
    if len(rows) < 380 or len(texts) < 400:
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    vols = collections.defaultdict(list)
    for r in rows:
        vols[r['v']].append(r)
    for v, rs in vols.items():
        write(f'v/{v}.json', [[r['id'], r['name'], '', r['y'], ', '.join(r['nos']), r['url'], [' · '.join(x for x in (r['statute'], r['result']) if x)], [], len(by[r['id']]), 1 if r['id'] in texts else 0, r['day']] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], '', r['y']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[v, len(rs), rs[0]['y'], rs[-1]['y']] for v, rs in sorted(vols.items())]})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/eab/')
    else:
        main()
