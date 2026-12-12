"""Fetch the Nevada Revised Statutes (NRS, one HTML file per chapter) and the Nevada Constitution from the Legislative
Counsel Bureau's site (www.leg.state.nv.us).

Source facts (checked Dec 2026): robots.txt for '*' disallows only *.axd, */Reports/*, /App/Opinions/*, ExhibitDocument
and two fiscal-note paths; there is no crawl-delay. The pages carry "Copyright (c) by State of Nevada" (law library page)
but no terms forbidding automated use. The chapter list is the NRS table of titles and chapters (/NRS/), which links
/NRS/NRS-<ch>.html (letter chapters like 29A included); the constitution is one page, /Const/NvConst.html.
Files are Word-exported HTML in windows-1252, saved as served.

Polite and resumable: one request a second, cached under data/raw/statecodes/nv/, timeouts and connection errors are
retried (never recorded as skips), a real 404 leaves a '.404' marker, 401/403/429 stops the job. DONE is written when
everything is cached.

  python scripts/fetch_nevada_code.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'nv')
HOST = 'https://www.leg.state.nv.us'
UA = 'LexConstitutio-research/1.0 (non-commercial legal-text index; 1 request/second)'
_last = [0.0]


def get(url, path, force=False):
    """Download url to path (cached). Returns bytes, or None for a real 404."""
    if not force and os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, 'rb').read()
    if os.path.exists(path + '.404'):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(8):
        wait = 1.05 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            _last[0] = time.time()
            with open(path + '.part', 'wb') as f:
                f.write(data)
            os.replace(path + '.part', path)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                open(path + '.404', 'w').write(url)
                return None
            if e.code in (403, 401, 429):
                sys.exit('STOP: HTTP %d from %s' % (e.code, url))
            time.sleep(5 * (attempt + 1))
        except Exception as e:  # timeout, connection reset
            print('  retry %d: %s' % (attempt + 1, e), flush=True)
            time.sleep(5 * (attempt + 1))
    sys.exit('giving up on ' + url)


def main():
    os.makedirs(RAW, exist_ok=True)
    idx = get(HOST + '/NRS/', os.path.join(RAW, 'nrs_index.html')).decode('utf-8', 'replace')
    files = sorted(set(re.findall(r'href="(NRS-[0-9]+[A-Z]?\.html)"', idx)))
    print(len(files), 'chapters', flush=True)
    json.dump(files, open(os.path.join(RAW, 'chapters.json'), 'w'))
    get(HOST + '/Const/NvConst.html', os.path.join(RAW, 'NvConst.html'))
    for n, f in enumerate(files, 1):
        d = get('%s/NRS/%s' % (HOST, f), os.path.join(RAW, 'chapters', f))
        if n % 25 == 0:
            print(n, 'of', len(files), flush=True)
        if d is not None and b'NRS' not in d[:5000] and b'<title>NRS' not in d[:5000]:
            print('  odd content in', f, flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d chapters\n' % len(files))
    print('done', flush=True)


if __name__ == '__main__':
    main()
