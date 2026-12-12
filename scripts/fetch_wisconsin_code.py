"""Fetch the Wisconsin Statutes (per-chapter PDFs) and the Annotated Wisconsin Constitution from the Legislature's
docs site (docs.legis.wisconsin.gov), published by the Legislative Reference Bureau.

Source facts (checked Dec 2026): robots.txt disallows only /frame, /scroll/, /feed/, /doc/feed/, /breadcrumbs/,
/preferences, /search and one LRB report; no terms page forbids automated use or reuse. The HTML statute pages are
per-section (tens of thousands of requests, each ~90 KB with annotations; the chapter HTML is only a table of
contents), so the cleanest per-chapter source is the chapter PDF /document/statutes/<ch>.pdf (section numbers,
subsection labels, history notes, annotations). The constitution is one PDF (/document/wisconsinconstitution/top.pdf)
plus its table-of-contents page /constitution/wi. The chapter list comes from /statutes/statutes.

Polite and resumable: one request a second, cached under data/raw/statecodes/wi/, timeouts and connection errors are
retried (never recorded as skips), a real 404 leaves a '.404' marker, 401/403/429 stops the job. DONE is written when
everything is cached.

  python scripts/fetch_wisconsin_code.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'wi')
HOST = 'https://docs.legis.wisconsin.gov'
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
    idx = get(HOST + '/statutes/statutes', os.path.join(RAW, 'statutes_index.html')).decode('utf-8', 'replace')
    chs = sorted(set(re.findall(r'/document/statutes/([0-9]+[A-Za-z]*)\.pdf', idx)),
                 key=lambda c: (int(re.match(r'\d+', c).group(0)), c))
    print(len(chs), 'chapters', flush=True)
    json.dump(chs, open(os.path.join(RAW, 'chapters.json'), 'w'))
    get(HOST + '/constitution/wi', os.path.join(RAW, 'constitution_toc.html'))
    get(HOST + '/document/wisconsinconstitution/top.pdf', os.path.join(RAW, 'constitution.pdf'))
    n = 0
    for c in chs:
        d = get('%s/document/statutes/%s.pdf' % (HOST, c), os.path.join(RAW, 'chapters', c + '.pdf'))
        n += 1
        if n % 25 == 0:
            print(n, 'of', len(chs), flush=True)
        if d is not None and not d.startswith(b'%PDF'):
            os.remove(os.path.join(RAW, 'chapters', c + '.pdf'))
            sys.exit('STOP: chapter %s did not return a PDF' % c)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d chapters\n' % len(chs))
    print('done', flush=True)


if __name__ == '__main__':
    main()
