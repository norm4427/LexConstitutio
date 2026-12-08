"""Fetch the Revised Code of Washington (RCW) and the Washington Constitution from the
Washington State Legislature's public file server (lawfilesext.leg.wa.gov, Code Reviser's office).

Source facts (checked Dec 2026): lawfilesext.leg.wa.gov serves no robots.txt (404) and offers open directory
listings; app.leg.wa.gov's robots.txt disallows everything, so it is never touched. The per-section HTML would need
~50,000 requests, so this fetches one "COMBINEDCHAPTER" PDF per chapter (all sections of the chapter, text and
history lines, from /law/RCWPDF/), one title page per title, and the one-file Constitution.

Polite and resumable: one request a second, everything cached under data/raw/statecodes/wa/, a timeout or
connection error is retried (never recorded as a skip), a real 404 leaves a '.404' marker.

  python scripts/fetch_washington_code.py [--titles 9A,26]
"""
import os, re, sys, time, urllib.request, urllib.error, urllib.parse, json

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'wa')
HOST = 'https://lawfilesext.leg.wa.gov'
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
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            _last[0] = time.time()
            if data[:200].lstrip().lower().startswith(b'<!doctype html public "-//w3c//dtd xhtml 1.0 strict') and b'404 - File or directory not found' in data[:3000]:
                open(path + '.404', 'w').write(url)
                return None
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


def hrefs(data):
    return re.findall(r'HREF="([^"]+)"', data.decode('utf-8', 'replace'))


def main():
    only = None
    if '--titles' in sys.argv:
        only = set(sys.argv[sys.argv.index('--titles') + 1].upper().split(','))
    os.makedirs(RAW, exist_ok=True)
    get(HOST + '/law/LawPublishInfo/RcwPublishInfo.xml', os.path.join(RAW, 'RcwPublishInfo.xml'), force=True)
    get(HOST + '/law/Constitution/State%20Constitution%20Articles%20and%20Amendments%20Combined/WA%20CONSTITUTION.htm',
        os.path.join(RAW, 'WA_CONSTITUTION.htm'))
    root = get(HOST + '/Law/RCW/', os.path.join(RAW, 'listing-root.html'), force=True)
    tdirs = [h for h in hrefs(root) if h.endswith('%20TITLE/') and h.count('/') == 4]
    print(len(tdirs), 'titles', flush=True)
    n = 0
    for th in tdirs:
        tname = urllib.parse.unquote(th.rstrip('/').split('/')[-1])         # "RCW   9A TITLE"
        tkey = tname[3:].replace('TITLE', '').strip().upper()
        if only and tkey not in only:
            continue
        lst = get(HOST + th, os.path.join(RAW, 'listings', tkey + '.html'))
        if lst is None:
            continue
        subs = hrefs(lst)
        for h in subs:
            if not h.endswith('/') or h.count('/') != 5:
                continue
            leaf = urllib.parse.unquote(h.rstrip('/').split('/')[-1])
            if leaf.endswith('  TITLE'):                                    # title information page
                get(HOST + h + h.rstrip('/').split('/')[-1] + '.htm', os.path.join(RAW, 'titles', tkey + '.htm'))
            elif leaf.endswith('CHAPTER'):
                ckey = re.sub(r'\s+', '', leaf[3:].replace('CHAPTER', ''))  # "9A.36"
                comb = h.replace('/Law/RCW/', '/law/RCWPDF/', 1) + h.rstrip('/').split('/')[-1].replace('%20CHAPTER', '%20COMBINEDCHAPTER') + '.pdf'
                get(HOST + comb, os.path.join(RAW, 'chapters', tkey, ckey + '.pdf'))
                n += 1
                if n % 100 == 0:
                    print(n, 'chapters; last', ckey, flush=True)
    print('done', n, 'chapters', flush=True)


if __name__ == '__main__':
    main()
