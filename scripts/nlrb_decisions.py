"""The index of National Labor Relations Board decisions (#/code/agency/nlrb, docs/app-agency-nlrb.js).

    python scripts/nlrb_decisions.py --fetch [--all]   # read the Board's own list (www.nlrb.gov), a volume at a time, one request
                                                       # a second; volumes read before are kept, except the two newest
    python scripts/nlrb_decisions.py                   # build the site's files from it
    python scripts/nlrb_decisions.py --upload          # send them to r2:opinions/agency/nlrb/ (needs boto3 and the R2_* keys)

Index only: the decisions themselves are on apps.nlrb.gov, whose robots file closes them to programs, so each entry links there.
Output, data/raw/agency/nlrb-out/:
    index.json  {got, total, vols: [[volume, decisions, first year, last year]] newest first}
    v/<n>.json  [[citation ("351 NLRB 1243" or "375 NLRB No. 78"), date, name, [case numbers], document id]], as listed: latest first
    find.json   {"<volume>": [[citation tail, date, name, [case numbers], document id]]}: all of it, for searching across volumes
"""
import datetime, html, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'nlrb')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'nlrb-out')
LIST = 'https://www.nlrb.gov/cases-decisions/decisions/board-decisions'
last = 0.0


def get(url):
    global last
    for n in range(4):
        time.sleep(max(0, last + 1 - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio/1.0 (legal research site)'}), timeout=90) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
        except OSError:
            pass
        finally:
            last = time.time()
        time.sleep(10 * (n + 1))
    raise SystemExit(f'{url}: no answer')


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def rows(page):
    out = []
    m = re.search(r'<table class="[^"]*case-decisions-table.*?</table>', page, re.S)
    for tr in re.findall(r'<tr>\s*<td>.*?</tr>', m.group(0) if m else '', re.S):
        d, cite, name, case = re.findall(r'<td>(.*?)</td>', tr, re.S)[:4]
        doc = re.search(r'https://apps\.nlrb\.gov/link/document\.aspx/(\w+)', name)
        k = re.match(r'(\d\d)/(\d\d)/(\d{4})$', text(d))
        out.append([re.sub(r'^0+(?=\d)', '', text(cite)), f'{k.group(3)}-{k.group(1)}-{k.group(2)}' if k else '', text(name), re.findall(r'/case/([\w-]+)"', case) or [x for x in [text(case)] if x], doc.group(1) if doc else ''])
    return out


def fetch(every):
    os.makedirs(os.path.join(RAW, 'v'), exist_ok=True)
    first = get(LIST)
    vols = sorted({int(v) for v in re.findall(r'<option value="(\d+)"', re.search(r'<select[^>]*name="volume".*?</select>', first, re.S).group(0))}, reverse=True)
    pages = max(map(int, re.findall(r'[?&;]page=(\d+)', first)), default=0) + 1
    for v in vols:
        p = os.path.join(RAW, 'v', f'{v}.json')
        if os.path.exists(p) and not every and v not in vols[:2]:
            continue
        got, n = [], 0
        while True:
            page = get(f'{LIST}?volume={v}&items_per_page=100&page={n}')
            r = rows(page)
            got += r
            n += 1
            if len(r) < 100 or n > 60:
                break
        if not got:
            print('volume', v, 'is empty', flush=True)
            continue
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(got, f, ensure_ascii=False)
        print(v, len(got), flush=True)
    with open(os.path.join(RAW, 'got.json'), 'w') as f:
        json.dump({'got': datetime.date.today().isoformat(), 'vols': vols, 'pages': pages}, f)


def build():
    with open(os.path.join(RAW, 'got.json')) as f:
        G = json.load(f)
    os.makedirs(os.path.join(OUT, 'v'), exist_ok=True)
    vols, find, total, odd = [], {}, 0, 0
    for v in G['vols']:
        p = os.path.join(RAW, 'v', f'{v}.json')
        if not v or not os.path.exists(p):   # "volume 0" is the list's place for decisions without a citation
            continue
        with open(p, encoding='utf-8') as f:
            listed = json.load(f)
        seen, keep = {}, []
        for cite, day, name, cases, doc in listed:
            if not re.match(rf'{v} NLRB\b', cite) or not name:
                odd += 1
                continue
            k = (cite, doc or name)
            if k in seen:   # a decision with several case numbers can be listed once for each
                seen[k][3] += [c for c in cases if c not in seen[k][3]]
                continue
            seen[k] = [cite, day, name, list(cases), doc]
            keep.append(seen[k])
        years = sorted(r[1][:4] for r in keep if r[1])   # a few dates in the list are mistyped: leave the stray ends out
        cut = len(years) // 25
        vols.append([v, len(keep), years[cut], years[-1 - cut]])
        find[v] = [[r[0].split('NLRB', 1)[1].strip()] + r[1:] for r in keep]
        total += len(keep)
        with open(os.path.join(OUT, 'v', f'{v}.json'), 'w', encoding='utf-8') as f:
            json.dump(keep, f, ensure_ascii=False, separators=(',', ':'))
    if total < 50000 or len(vols) < 370:
        raise SystemExit(f'only {total} decisions in {len(vols)} volumes: not publishing')
    for name, x in (('find', find), ('index', {'got': G['got'], 'total': total, 'vols': vols})):
        with open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8') as f:
            json.dump(x, f, ensure_ascii=False, separators=(',', ':'))
    print(total, 'decisions in', len(vols), 'volumes;', odd, 'rows left out; the Board\'s list has about', G['pages'] * 20)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch('--all' in sys.argv)
    elif '--upload' in sys.argv:
        from build_bia import upload
        upload(OUT, 'agency/nlrb/')
    else:
        build()
