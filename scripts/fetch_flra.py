"""Download the Federal Labor Relations Authority's decisions from www.flra.gov for scripts/build_flra.py.

    python scripts/fetch_flra.py [--minutes N]   # the list, then any decision page not here yet, one request a second

Resumable: data/raw/agency/flra/ holds list.json, got.txt and h/<volume>-<number>.html (the page's main part). The list is read
newest first and reading stops at a page of decisions that are all known, once a full read has finished.
list.json rows: [volume, page or 0, issuance number, date, case number, arbitrator, name as listed, HTML address, PDF address, digest address]
"""
import datetime, html, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'flra')
HOST = 'https://www.flra.gov'
last = 0.0


def get(url):
    global last
    for n in range(4):
        time.sleep(max(0, last + 1 - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio/1.0 (legal research site)'}), timeout=90) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
            if e.code in (404, 410):
                return ''
        except OSError:
            pass
        finally:
            last = time.time()
        time.sleep(10 * (n + 1))
    return None


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def day(s):
    m = re.match(r'([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})$', s)
    return f"{m.group(3)}-{'JanFebMarAprMayJunJulAugSepOctNovDec'.index(m.group(1)) // 3 + 1:02d}-{int(m.group(2)):02d}" if m else ''


def rows(page):
    """A decision is two table rows: its numbers, then its files and name."""
    out, now = [], None
    for tr in re.findall(r'<tr.*?</tr>', page, re.S):
        cells = {k: text(re.sub(r'<div class="label">.*?</div>', '', v)) for k, v in re.findall(r'<td[^>]*class="[^"]*views-field-([\w-]+?)"[^>]*>(.*?)</td>', tr, re.S)}
        if 'ad-citation-number' in cells or 'issuance-number' in cells:
            now = cells
        elif now is not None:
            m = re.match(r'0*(\d+) FLRA (?:No\. )?0*(\d*)', now.get('ad-citation-number', ''))
            links = [html.unescape(u) for u in re.findall(r'<a[^>]*href="([^"]+)"', tr)]
            page_ = next((u for u in links if re.search(r'/decisions/v\d+/', u)), '')
            v = m.group(1) if m else (re.search(r'/v0*(\d+)/', page_) or [0, '0'])[1]
            pdf = next((u for u in links if u.endswith('.pdf') and '/digest/' not in u), '')
            digest = next((u for u in links if '/digest/' in u), '')
            name = re.sub(r'^(?:(?:PDF|HTML|Digest)(?: \([\d.]+ [KM]B\))?[\s|]*)+', '', text(tr))
            out.append([int(v), int(m.group(2) or 0) if m else 0, now.get('issuance-number', ''), day(now.get('issuance-date', '')), now.get('case-number', ''), now.get('arbitrator', ''), name] + [HOST + u if u.startswith('/') else u for u in (page_, pdf, digest)])
            now = None
    return out


def main():
    stop = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 10 ** 6)
    os.makedirs(os.path.join(RAW, 'h'), exist_ok=True)
    p = os.path.join(RAW, 'list.json')
    S = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'at': 0, 'full': False, 'rows': {}}

    def save():
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(S, f, ensure_ascii=False)
    n = 0 if S['full'] else S['at']
    while time.time() < stop:
        page = get(f'{HOST}/decisions/authority-decisions?page={n}')
        r = rows(page or '')
        if page is None:
            print('page', n, 'gave no answer', flush=True)
            break
        fresh = 0
        for x in r:
            k = x[7] or x[8] or f'{x[0]}-{x[2]}-{x[4]}'
            fresh += k not in S['rows']
            S['rows'][k] = x
        end = max(map(int, re.findall(r'[?&;]page=(\d+)', page)), default=0)
        n += 1
        if not S['full']:
            S['at'] = n
        if n % 25 == 0:
            save()
            print('list', n, 'of', end + 1, len(S['rows']), flush=True)
        if n > end and r:
            S['full'] = True
            break
        if S['full'] and not fresh and n > 3 or not r and n > end:
            break
    save()
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())
    want = [x for x in S['rows'].values() if x[7]]
    want.sort(key=lambda x: x[3], reverse=True)
    new = bad = 0
    for x in want:
        f = os.path.join(RAW, 'h', name(x))
        if os.path.exists(f):
            continue
        if time.time() > stop:
            break
        s = get(x[7])
        m = re.search(r'<main.*?</main>', s or '', re.S)
        if not m or len(m.group(0)) < 1000:
            bad += 1
            print('  no text:', x[7], flush=True)
            continue
        with open(f, 'w', encoding='utf-8') as h:
            h.write(m.group(0))
        new += 1
        if new % 200 == 0:
            print(new, 'decisions', x[3], flush=True)
    have = sum(os.path.exists(os.path.join(RAW, 'h', name(x))) for x in want)
    print(f'{len(S["rows"])} listed ({"all" if S["full"] else "not all yet"}); {have} of {len(want)} pages here; {new} new, {bad} without text')


def name(x):
    return re.sub(r'\W+', '-', re.sub(r'\.html?$', '', x[7].split('/decisions/')[1])) + '.html'


if __name__ == '__main__':
    main()
