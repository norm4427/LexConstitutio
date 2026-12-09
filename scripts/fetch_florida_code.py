"""Fetch the Florida Statutes and the Florida Constitution from the Legislature's Online Sunshine (leg.state.fl.us, the
Joint Legislative Management Committee) and the Florida Senate site (flsenate.gov).

Source facts (checked Dec 2026): leg.state.fl.us/robots.txt disallows only /employees/ (and two named bots); the Senate
site's robots.txt allows /Laws/ with a 10 s crawl delay (used for the one Constitution page below). Neither site's privacy
policy or footer restricts reuse; statute text is not copyrightable. The page "Statutes Download" offers only a Windows
application (FLLawDL2026.zip), which is not downloaded or run. Instead each chapter is one whole-chapter HTML page
(index.cfm?App_mode=Display_Statute&URL=0700-0799/0775/0775.html, every section with its history line and notes), listed by
the 49 title index pages. About 950 chapter requests.

Polite and resumable: one request a second (10 s for flsenate.gov), everything cached under data/raw/statecodes/fl/, a
timeout or connection error is retried (never recorded as a skip), a real 404 leaves a '.404' marker, 401/403/429 stops.

  python scripts/fetch_florida_code.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'fl')
HOST = 'https://www.leg.state.fl.us/statutes/index.cfm'
UA = 'LexConstitutio-research/1.0 (non-commercial legal-text index; 1 request/second)'
_last = [0.0]


def get(url, path, delay=1.05, force=False):
    """Download url to path (cached). Returns bytes, or None for a real 404."""
    if not force and os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, 'rb').read()
    if os.path.exists(path + '.404'):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(8):
        wait = delay - (time.time() - _last[0])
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
    first = get(HOST + '?App_mode=Display_Index&Title_Request=I', os.path.join(RAW, 'index', 'I.html'))
    codes = []
    for c in re.findall(r'Title_Request=([A-Z]+)', first.decode('utf-8', 'replace')):
        if c not in codes:
            codes.append(c)
    print(len(codes), 'titles', flush=True)
    chapters = []
    for c in codes:
        d = get(f'{HOST}?App_mode=Display_Index&Title_Request={c}', os.path.join(RAW, 'index', c + '.html'))
        s = d.decode('utf-8', 'replace')
        for m in re.finditer(r'URL=(\d{4}-\d{4})/(\d{4})/\2ContentsIndex\.html', s):
            if [c, m.group(1), m.group(2)] not in chapters:
                chapters.append([c, m.group(1), m.group(2)])
    print(len(chapters), 'chapters', flush=True)
    json.dump(chapters, open(os.path.join(RAW, 'chapters.json'), 'w'))
    for i, (c, rng, ch) in enumerate(chapters):
        get(f'{HOST}?App_mode=Display_Statute&URL={rng}/{ch}/{ch}.html', os.path.join(RAW, 'chapters', ch + '.html'))
        if i % 50 == 0:
            print('chapter', ch, i + 1, 'of', len(chapters), flush=True)
    # the Constitution: one page on the Senate site (its robots.txt asks for a 10 s crawl delay)
    get('https://www.flsenate.gov/Laws/Constitution', os.path.join(RAW, 'Constitution.html'), delay=10.5)
    print('done', len(chapters), 'chapters', flush=True)


if __name__ == '__main__':
    main()
