"""Fetch immigration precedent decisions: the Attorney General's and the Board of Immigration Appeals' (I&N Dec.), volumes 8 on.

    python scripts/fetch_bia.py [--lists] [--max N]     # -> data/raw/agency/bia/  (build with scripts/build_bia.py)

Source: www.justice.gov/eoir/ag-bia-decisions (Executive Office for Immigration Review), one page a volume with each decision's
name, citation and headnotes, and one PDF a decision. U.S. government works, public domain. robots.txt allows these pages and
asks for ten seconds between requests, which this keeps: the first full run takes about nine hours, in as many sittings as
it needs (everything is cached; a decision is fetched once). A 401, 403 or 429 stops the run.
    --lists   only the volume pages (read again every time: new decisions are added to the last ones)
    --max N   stop after N new PDFs
"""
import html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'bia')
HOST = 'https://www.justice.gov'
UA = {'User-Agent': 'LexConstitutio-build/1.0 (non-commercial legal-text index; 1 request every 10 seconds)'}
_last = [0.0]


def get(url, path, force=False):
    if not force and os.path.exists(path):
        with open(path, 'rb') as f:
            return f.read()
    if not force and os.path.exists(path + '.404'):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(6):
        time.sleep(max(0, 10 - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(url, safe="%/:?=&#+,;@!~*'()"), headers=UA), timeout=120) as r:
                data = r.read()
            with open(path + '.part', 'wb') as f:
                f.write(data)
            os.replace(path + '.part', path)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                with open(path + '.404', 'w') as f:
                    f.write(url)
                return None
            if e.code in (401, 403, 429):
                sys.exit(f'STOP: HTTP {e.code} from {url}')
            print('  retry', e, url, flush=True)
        except OSError as e:
            print('  retry', e, url, flush=True)
        time.sleep(10 * (attempt + 1))
    sys.exit('giving up on ' + url)


def squash(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s)).replace('\xa0', ' ')).strip()


HEAD = re.compile(r'(\d+)\s*I\s*&\s*N\.?\s*Dec\.?\s*(\d+)\s*\(([^()]*?)\s*(\d{4})\)')


def listing(v, page):
    """[[volume, page, name, decided by, year, interim decision number, PDF address, [headnotes]]] of a volume's page."""
    page = re.sub(r'<script.*?</script>|<!--.*?-->', '', page, flags=re.S)
    # each decision is a table row (name and citation, then the PDF link); its headnotes are the paragraphs up to the next one
    marks = []
    for tr in re.finditer(r'<tr\b.*?</tr>', page, re.S):
        words = squash(tr.group(0))   # "BECERRA-MIRANDA, superseded, 23 I&N Dec. 462 ..., 12 I&N Dec. 358 (BIA 1967)": take this volume's citation
        cites = list(HEAD.finditer(words))
        m = next((x for x in cites if int(x.group(1)) == v), None)
        a = re.search(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', tr.group(0), re.S)
        if m and a:
            marks.append((tr.start(), tr.end(), m, a, words))
    out = []
    for i, (_, end, m, a, words) in enumerate(marks):
        after = page[end:marks[i + 1][0] if i + 1 < len(marks) else None]
        notes = [squash(x) for x in re.findall(r'<(?:p|li)\b[^>]*>(.*?)</(?:p|li)>', after, re.S)]
        if i + 1 == len(marks):   # the page's footer follows the last one
            notes = [n for n in notes if re.match(r'\(\d', n)] or (notes[:1] if out and sum(1 for r in out if r[7]) > len(out) / 2 else [])
        no = re.search(r'(?:ID|Interim Decision)\s*#?\s*(\d{3,4})', words) or re.search(r'/(\d{4})\.pdf$', a.group(1))
        out.append([int(m.group(1)), int(m.group(2)), HEAD.sub('', words[:m.start()]).strip(' ,'), m.group(3).strip(' ,'), int(m.group(4)),
                    no.group(1) if no else '', urllib.parse.urljoin(HOST, html.unescape(a.group(1))), [n for n in notes if n]])
    return out


def main():
    front = get(HOST + '/eoir/ag-bia-decisions', os.path.join(RAW, 'index.html'), True).decode('utf-8', 'replace')
    vols = {}
    for u, v in re.findall(r'href="([^"]+)"[^>]*>\s*Volume\s+(\d+)\s*\(', front):
        vols[int(v)] = urllib.parse.urljoin(HOST, u)
    rows, last = [], max(vols)
    for v in sorted(vols, reverse=True):
        t = get(vols[v], os.path.join(RAW, 'vol', f'{v}.html'), v >= last - 1).decode('utf-8', 'replace')
        got = listing(v, t)
        print('volume', v, len(got), 'decisions', sum(1 for r in got if r[7]), 'with headnotes', flush=True)
        rows += got
    with open(os.path.join(RAW, 'list.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=0)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(time.strftime('%Y-%m-%d', time.gmtime()))
    print(len(rows), 'decisions in', len(vols), 'volumes', flush=True)
    if '--lists' in sys.argv:
        return
    cap = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 10 ** 9
    new = 0
    for r in rows:
        path = os.path.join(RAW, 'pdf', f'{r[0]}-{r[1]}-{r[5] or 0}.pdf')
        if os.path.exists(path) or os.path.exists(path + '.404'):
            continue
        if new >= cap:
            break
        get(r[6], path)
        new += 1
        if new % 50 == 0:
            print(new, 'new PDFs, at', r[0], 'I&N Dec.', r[1], flush=True)
    print('done:', new, 'new PDFs', flush=True)


if __name__ == '__main__':
    main()
