"""New York Consolidated Laws and the New York Constitution from the NY Senate's Open Legislation API (v3).

Needs NYSENATE_API_KEY in .keys.env (free key from legislation.nysenate.gov; the owner made it Dec 11, 2026).
The API allows 10 requests a second per key; this takes one a second. The key is never printed or logged.

    python scripts/fetch_newyork_code.py          # data/raw/statecodes/ny/laws.json + <LAWID>.json (full tree with text)
    python scripts/fetch_newyork_code.py --all    # also the unconsolidated laws, court acts and rules

Resumable: a law already cached is skipped unless --refresh. Timeouts and server errors are retried.
"""
import json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'ny')
API = 'https://legislation.nysenate.gov/api/3/'
_last = [0.0]


def get(path):
    key = os.environ.get('NYSENATE_API_KEY', '')
    if not key:
        sys.exit('NYSENATE_API_KEY is missing from .keys.env')
    sep = '&' if '?' in path else '?'
    for tries in range(1, 9):
        wait = _last[0] + 1.0 - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(f'{API}{path}{sep}key={key}', timeout=300) as r:
                d = json.loads(r.read())
            if not d.get('success'):
                raise RuntimeError(d.get('message') or 'request failed')
            return d['result']
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                sys.exit(f'refused ({e.code}) on {path.split("?")[0]}: check the key')
            err = f'HTTP {e.code}'
        except Exception as e:
            err = type(e).__name__
        print(f'  retry {tries} {path.split("?")[0]}: {err}', flush=True)
        time.sleep(min(300, 15 * tries))
    sys.exit(f'gave up on {path.split("?")[0]}')


def main():
    local_keys.load()
    os.makedirs(RAW, exist_ok=True)
    laws = get('laws?limit=1000')['items']
    with open(os.path.join(RAW, 'laws.json'), 'w', encoding='utf-8') as f:
        json.dump(laws, f, ensure_ascii=False)
    want = [x for x in laws if '--all' in sys.argv or x['lawType'] == 'CONSOLIDATED' or x['lawId'] == 'CNS']
    print(f'{len(laws)} laws listed; fetching {len(want)}', flush=True)
    for i, x in enumerate(want, 1):
        dest = os.path.join(RAW, x['lawId'] + '.json')
        if os.path.exists(dest) and '--refresh' not in sys.argv:
            continue
        tree = get(f"laws/{x['lawId']}?full=true")
        with open(dest + '.part', 'w', encoding='utf-8') as f:
            json.dump(tree, f, ensure_ascii=False)
        os.replace(dest + '.part', dest)
        print(f"{i}/{len(want)} {x['lawId']} {x['name']}", flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    main()
