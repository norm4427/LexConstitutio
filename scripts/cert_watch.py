"""Cert watch: every petition for certiorari on the Supreme Court's docket (paid and in forma pauperis), what the Court did
with it (denied, granted, granted-vacated-remanded, dismissed), the cert-stage signals (relists, calls for the views of the
Solicitor General, responses the Court requested, amicus briefs), and a backtested chance of full review for pending
petitions. Petitions from a federal court of appeals are linked to the decision below in the site's circuit index.

Sources (public domain, U.S. government works):
  docket pages  https://www.supremecourt.gov/docket/docketfiles/html/public/<yy>-<n>.html
                (paid petitions number from <yy>-1, in forma pauperis from <yy>-5001; walked in order until MISSES numbers in a
                row have no page). The Court's /rss/ JSON is disallowed by its robots.txt and is not used.
  order lists   https://www.supremecourt.gov/orders/ordersofthecourt/<yy> (index) and /orders/courtorders/<mmddyy>zor_*.pdf
                (regular order lists) and *zr*.pdf (miscellaneous orders). Read with pypdf; they say which petitions each order
                day disposed of, so only those dockets are fetched again.
Politeness: supremecourt.gov robots.txt asks for a 1 s crawl delay; requests here are at least 1.5 s apart. A 403 stops the run.

Caches (resumable): data/raw/certwatch/dockets/<docket>.html, data/raw/certwatch/orders/, data/raw/certwatch/state.json.
A disposed petition's page is never fetched again. A pending petition's page is fetched again when an order list names it,
when a conference it was distributed for has passed, or after REFETCH_DAYS days.

Run from the repo root:
    python scripts/cert_watch.py --fetch [--terms 24 25 26] [--max N]   # docket pages (first full walk is ~1.5 h a Term)
    python scripts/cert_watch.py --orders [--terms 25 26]                # order-list index and PDFs
    python scripts/cert_watch.py --build                                 # parse, score, write docs/data/certwatch*.js
    python scripts/cert_watch.py --daily                                 # orders + fetch (current Terms) + build; used by scotus_daily.py
    python scripts/cert_watch.py --parse FILE                            # print what the parser reads from one docket page
"""
import argparse, collections, datetime, glob, html, io, json, math, os, re, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emergency_fetch import strip, iso, info, proceedings  # same docket-page layout

RAW = 'data/raw/certwatch'
DK = os.path.join(RAW, 'dockets')
ORD = os.path.join(RAW, 'orders')
STATE = os.path.join(RAW, 'state.json')
LOG = os.path.join(RAW, 'run.log')
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}
URL = 'https://www.supremecourt.gov/docket/docketfiles/html/public/{}.html'
ORD_INDEX = 'https://www.supremecourt.gov/orders/ordersofthecourt/{}'
BASE = 'https://www.supremecourt.gov'
MISSES = 40          # numbers in a row with no page before a walk stops (withdrawn numbers leave small gaps)
REFETCH_DAYS = 14
DELAY = 1.5
OLD_CACHES = ['data/raw/lowercourts/dockets', 'data/raw/docket/hist']

_last = [0.0]


def log(*a):
    s = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a)
    print(s, flush=True)
    os.makedirs(RAW, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(s + '\n')


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(o, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, p)


def get(url, binary=False):
    """GET with the crawl delay. Returns bytes/str, None for 404. A 403 stops the run; other errors are retried."""
    for attempt in range(6):
        wait = DELAY - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
            return b if binary else b.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 403:
                log('403 from', url, '- stopping (never bypass a block)')
                raise SystemExit(3)
            time.sleep(15 * (attempt + 1))
        except Exception:
            time.sleep(15 * (attempt + 1))
    log('network errors on', url, '- stopping; rerun resumes from the cache')
    raise SystemExit(4)


# ---------------------------------------------------------------- docket pages

def cache_path(dk):
    return os.path.join(DK, dk + '.html')


def is_docket(h):
    return bool(h) and len(h) > 3000 and ('Docketed' in h or 'DOCKETED' in h)


FINAL = re.compile(r'^(?:Petition (?:GRANTED|DENIED|DISMISSED)|Petition for (?:a )?writ of certiorari (?:is )?(?:granted|denied|dismissed)|'
                   r'Petition Dismissed - Rule 46|.*judgment (?:is )?VACATED,? and (?:the )?case (?:is )?REMANDED|'
                   r'.*GRANTED\. The judgment is VACATED|Judgment REVERSED|Petition .*DISMISSED|Case removed from Docket|'
                   r'.*DENIED\. Justice .*would grant)', re.I)


def page_state(h):
    """(disposed, latest conference date distributed for) from a cached page."""
    rows = proceedings(h)
    import cert_build
    disposed = any(cert_build.disposition(t) for _, t, _ in rows)
    confs = [conf_date(t) for _, t, _ in rows if t.upper().startswith('DISTRIBUTED')]
    confs = [c for c in confs if c]
    return disposed, max(confs) if confs else ''


def conf_date(t):
    m = re.search(r'Conference of (\d{1,2})/(\d{1,2})/(\d{4})', t)
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}' if m else ''


def need_fetch(dk, st, today, named):
    p = cache_path(dk)
    if not os.path.exists(p):
        return True
    s = st.get(dk) or {}
    if s.get('disposed'):
        return False
    got = s.get('got', '')
    if dk in named and (named[dk] > got or (named[dk] == got and time.time() - s.get('ts', 0) > 3 * 3600)):
        return True
    if s.get('conf') and s['conf'] < today and s['conf'] >= got:
        return True
    return not got or (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(got)).days >= REFETCH_DAYS


def fetch_one(dk, st, today):
    h = None
    if not os.path.exists(cache_path(dk)):
        for c in OLD_CACHES:            # pages other scripts already saved
            q = os.path.join(c, dk + '.html')
            if os.path.exists(q) and os.path.getsize(q) > 3000:
                h0 = open(q, encoding='utf-8', errors='replace').read()
                if is_docket(h0) and page_state(h0)[0]:
                    h = h0
                    break
    if h is None:
        h = get(URL.format(dk))
    if not is_docket(h):
        return False
    os.makedirs(DK, exist_ok=True)
    open(cache_path(dk), 'w', encoding='utf-8').write(h)
    disposed, conf = page_state(h)
    st[dk] = {'got': today, 'ts': int(time.time()), 'disposed': disposed, 'conf': conf}
    return True


def order_named():
    """docket -> latest order-list date naming it (from parsed order lists)."""
    out = {}
    for o in jload(os.path.join(ORD, 'parsed.json'), {}).values():
        for k in ('all',):
            for dk in o.get(k, []):
                out[dk] = max(out.get(dk, ''), o['date'])
    return out


def do_fetch(terms, maxn):
    st = jload(STATE, {})
    today = datetime.date.today().isoformat()
    named = order_named()
    n = 0
    for yy in terms:
        for start in (1, 5001):
            num, miss, seen_hi = start, 0, start
            known = [int(k.split('-')[1]) for k in st if k.startswith(f'{yy}-') and (int(k.split('-')[1]) >= 5001) == (start == 5001)]
            hi_known = max(known) if known else start
            log(f'walk {yy}-{start}..: {len(known)} known pages')
            while miss < MISSES or num <= hi_known:
                dk = f'{yy}-{num}'
                if need_fetch(dk, st, today, named):
                    if maxn and n >= maxn:
                        jdump(st, STATE)
                        log('stopped at --max', maxn)
                        return
                    ok = fetch_one(dk, st, today)
                    n += 1
                    if n % 20 == 0:
                        touch_lock()
                    if n % 100 == 0:
                        jdump(st, STATE)
                        log(f'{n} fetched, at {dk}')
                else:
                    ok = True
                miss = 0 if ok else miss + 1
                num += 1
            jdump(st, STATE)
    log('fetch done:', n, 'requests')


LOCK = os.path.join(RAW, 'LOCK')


def take_lock():
    """One fetching run at a time (the first walk and the daily run share state.json). The fetch loop touches LOCK as it goes;
    a LOCK untouched for 30 minutes is left by a run that died."""
    os.makedirs(RAW, exist_ok=True)
    if os.path.exists(LOCK) and time.time() - os.path.getmtime(LOCK) < 1800:
        return False
    open(LOCK, 'w').write(str(os.getpid()))
    return True


def touch_lock():
    try:
        os.utime(LOCK)
    except OSError:
        pass


def drop_lock():
    try:
        if open(LOCK).read().strip() == str(os.getpid()):
            os.remove(LOCK)
    except OSError:
        pass


# ---------------------------------------------------------------- order lists

def do_orders(terms):
    import pypdf
    os.makedirs(ORD, exist_ok=True)
    idx = jload(os.path.join(ORD, 'index.json'), {})
    parsed = jload(os.path.join(ORD, 'parsed.json'), {})
    for yy in terms:
        h = get(ORD_INDEX.format(yy))
        if not h:
            continue
        for href in re.findall(r"href=['\"]?(/orders/courtorders/(\d{6})(zor|zr\d*)_[^'\" >]+\.pdf)", h, re.I):
            path, mdy, kind = href
            date = f'20{mdy[4:6]}-{mdy[0:2]}-{mdy[2:4]}'
            idx[path] = {'date': date, 'kind': 'list' if kind.lower() == 'zor' else 'misc', 'url': BASE + path}
    jdump(idx, os.path.join(ORD, 'index.json'))
    for path, o in sorted(idx.items(), key=lambda x: x[1]['date']):
        if path in parsed:
            continue
        p = os.path.join(ORD, os.path.basename(path))
        if not os.path.exists(p):
            b = get(o['url'], binary=True)
            if not b:
                continue
            open(p, 'wb').write(b)
        try:
            text = '\n'.join((pg.extract_text() or '') for pg in pypdf.PdfReader(p).pages)
        except Exception as e:
            log('unreadable order PDF', p, e)
            continue
        parsed[path] = dict(o, **parse_order_text(text))
        touch_lock()
    jdump(parsed, os.path.join(ORD, 'parsed.json'))
    log('orders:', len(idx), 'on the index pages,', len(parsed), 'parsed')


SECTIONS = [('gvr', r'CERTIORARI\s*--?\s*SUMMARY DISPOSITIONS'), ('gr', r'CERTIORARI GRANTED'), ('den', r'CERTIORARI DENIED'),
            ('dis', r'CERTIORARI DISMISSED'), ('other', r'(?:HABEAS CORPUS DENIED|MANDAMUS DENIED|REHEARINGS DENIED|'
            r'ORDERS IN PENDING CASES|PROHIBITION DENIED|ATTORNEY DISCIPLINE|APPEALS? DISMISSED|ORIGINAL)')]


def parse_order_text(text):
    """Docket numbers by section of an order list. Lines look like '25-1234 SMITH, JOHN V. JONES, WARDEN'."""
    heads = []
    for k, rx in SECTIONS:
        for m in re.finditer(rx, text):
            heads.append((m.start(), k))
    heads.sort()
    out = {k: [] for k, _ in SECTIONS}
    for i, (pos, k) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        for m in re.finditer(r'(?m)^\s*(\d{2}-\d{1,5})\s+\)?\s*[A-Z]', text[pos:end]):
            if m.group(1) not in out[k]:
                out[k].append(m.group(1))
        if k == 'den':     # the denied list is also written as runs of numbers: "25-1234 25-1240 ..."
            for dk in re.findall(r'(?<![\d-])(\d{2}-\d{1,5})(?![\d-])', text[pos:end]):
                if dk not in out[k]:
                    out[k].append(dk)
    out['all'] = sorted(set(re.findall(r'(?<![\d-])(\d{2}-\d{1,5})(?![\d-])', text)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--orders', action='store_true')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--daily', action='store_true')
    ap.add_argument('--terms', nargs='*')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--parse')
    a = ap.parse_args()
    yy = datetime.date.today().year % 100 - (0 if datetime.date.today().month >= 7 else 1)
    terms = a.terms or [str(yy - 1), str(yy)]
    if a.parse:
        import cert_build
        print(json.dumps(cert_build.parse_page(open(a.parse, encoding='utf-8', errors='replace').read(), os.path.basename(a.parse)[:-5]), indent=1, ensure_ascii=False))
        return
    if (a.orders or a.fetch or a.daily) and not take_lock():
        log('another cert_watch.py run is fetching (LOCK is fresh); this run only builds')
    else:
        try:
            if a.orders or a.daily:
                do_orders(terms)
            if a.fetch or a.daily:
                do_fetch(terms, a.max)
        finally:
            if a.orders or a.fetch or a.daily:
                drop_lock()
    if a.build or a.daily:
        import cert_build
        cert_build.build()


if __name__ == '__main__':
    main()
