"""Fetch the North Carolina General Statutes and the North Carolina Constitution from the General Assembly's website (ncleg.gov).

Source facts (checked Dec 2026): robots.txt disallows only /WHPTest/ and /Ethics/ and asks for Crawl-delay: 2; the site's
Disclaimer page puts no limit on reuse (it says the pages are not the official source). The General Statutes Table of
Contents (/Laws/GeneralStatutesTOC) links one HTML file per chapter
(/EnactedLegislation/Statutes/HTML/ByChapter/Chapter_<n>.html, about 400 files) and the Constitution is one HTML file
(/EnactedLegislation/Constitution/NCConstitution.html). Polite and resumable: one request every 2.1 seconds, everything cached
under data/raw/statecodes/nc/, a timeout or connection error is retried (never recorded as a skip), a real 404 leaves a '.404'
marker, any 401/403/429 stops the job.

  python scripts/fetch_nc_code.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'nc')
HOST = 'https://www.ncleg.gov'
UA = 'LexConstitutio-research/1.0 (non-commercial legal-text index; 1 request per 2 seconds)'
DELAY = 2.1
_last = [0.0]


def get(url, path, force=False):
    """Download url to path (cached). Returns bytes, or None for a real 404."""
    if not force and os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, 'rb').read()
    if os.path.exists(path + '.404'):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(8):
        wait = DELAY - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            _last[0] = time.time()
            with open(path, 'wb') as f:
                f.write(data)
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
    toc = get(HOST + '/Laws/GeneralStatutesTOC', os.path.join(RAW, 'toc.html')).decode('utf-8', 'replace')
    chaps = []
    for m in re.finditer(r'href="/EnactedLegislation/Statutes/HTML/ByChapter/Chapter_(\w+)\.html"', toc):
        if m.group(1) not in chaps:
            chaps.append(m.group(1))
    print(len(chaps), 'chapters', flush=True)
    json.dump(chaps, open(os.path.join(RAW, 'chapters.json'), 'w'))
    get(HOST + '/EnactedLegislation/Constitution/NCConstitution.html', os.path.join(RAW, 'NCConstitution.html'))
    for i, c in enumerate(chaps):
        get(f'{HOST}/EnactedLegislation/Statutes/HTML/ByChapter/Chapter_{c}.html', os.path.join(RAW, 'chapters', f'Chapter_{c}.html'))
        if i % 25 == 0:
            print(i, 'of', len(chaps), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('done')
    print('done', flush=True)


if __name__ == '__main__':
    main()
