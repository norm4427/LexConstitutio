"""Fetch the Oregon Revised Statutes (ORS) and the Oregon Constitution from the Oregon Legislature's website
(oregonlegislature.gov), published by the Legislative Counsel Committee.

Source facts (checked Dec 2026): robots.txt disallows only /_layouts/, /_vti_bin/ and /_catalogs/; the site's disclaimer
page puts no limit on reuse; the 2025 Edition is offered as one HTML file per chapter (/bills_laws/ors/ors<ccc>.html, all
sections of the chapter with their history lines), the table of titles and chapters as a PDF, and the Constitution as one
page. That is about 600 chapter files instead of tens of thousands of section requests.

The chapter list is the Table of Titles (ORS_TitlesChapters.pdf): every whole number in a title's chapter range is
tried, and letter chapters (286A, 475C) are tried by suffix until one is missing. Polite and resumable: one request a
second, everything cached under data/raw/statecodes/or/, a timeout or connection error is retried (never recorded as a
skip), a real 404 leaves a '.404' marker.

  python scripts/fetch_oregon_code.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'or')
HOST = 'https://www.oregonlegislature.gov'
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


def titles(pdf_path):
    """[(title number, name, first chapter, last chapter)] from the Table of Titles PDF."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    with pymupdf.open(pdf_path) as doc:
        text = '\n'.join(p.get_text() for p in doc)
    text = re.sub(r'[ \t]*\n[ \t]*', ' ', text)
    text = re.sub(r'Volume\s+\d+', ' ', text)
    out = []
    for m in re.finditer(r'(?:Title\s+)?(\d{1,2}[A-Z]?)\s+([A-Z][^–]{3,120}?)\s+–\s+Chs?\.\s*(\d+[A-Z]?)(?:\s*-\s*(\d+[A-Z]?))?', text):
        out.append((m.group(1), m.group(2).strip(), m.group(3), m.group(4) or m.group(3)))
    return out


def main():
    os.makedirs(RAW, exist_ok=True)
    get(HOST + '/bills_laws/BillsLawsEDL/ORS_TitlesChapters.pdf', os.path.join(RAW, 'ORS_TitlesChapters.pdf'))
    get(HOST + '/bills_laws/Pages/OrConst.aspx', os.path.join(RAW, 'OrConst.html'))
    ts = titles(os.path.join(RAW, 'ORS_TitlesChapters.pdf'))
    print(len(ts), 'titles', flush=True)
    json.dump(ts, open(os.path.join(RAW, 'titles.json'), 'w'))
    found = []
    for tnum, tname, lo, hi in ts:
        a, b = int(re.match(r'\d+', lo).group(0)), int(re.match(r'\d+', hi).group(0))
        for n in range(a, b + 1):
            # letters: 286A, 475C ... (also the bare number)
            cands = [str(n)] + [f'{n}{c}' for c in 'ABCDEFGHIJ']
            miss_letters = 0
            for i, c in enumerate(cands):
                fn = f'ors{int(re.match(r"\d+", c).group(0)):03d}{c[len(str(n)):]}'
                d = get(f'{HOST}/bills_laws/ors/{fn}.html', os.path.join(RAW, 'chapters', fn + '.html'))
                if d is None:
                    if i > 0:
                        break          # letter chapters run A, B, C... without gaps
                    continue
                found.append([tnum, c, fn])
        print('title', tnum, len(found), 'chapters so far', flush=True)
    json.dump(found, open(os.path.join(RAW, 'chapters.json'), 'w'))
    print('done', len(found), 'chapters', flush=True)


if __name__ == '__main__':
    main()
