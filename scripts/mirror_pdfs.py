"""Mirrors the Supreme Court's own opinion PDFs (supremecourt.gov, public domain) to the Cloudflare R2 bucket, so the site's PDF
reader can draw them (supremecourt.gov does not allow cross-origin reads; the bucket's CORS rule allows the site).
Only public-domain court documents go to the bucket: never copy in-copyright articles there.

Reads the case PDFs in docs/data/scotus.js, downloads the missing ones to ../pdf-mirror/scotus/<path on supremecourt.gov>,
uploads that folder with rclone (r2:lex-audio/scotus), and writes docs/data/pdf_mirror.js with the paths that are in the
bucket. Rerun after new opinions are added; files already downloaded or uploaded are skipped.
    python scripts/mirror_pdfs.py            (add --no-upload to only download)"""
import json, os, re, subprocess, sys, time, urllib.request, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.dirname(ROOT)
DEST = os.path.join(PARENT, 'pdf-mirror', 'scotus')
RCLONE = os.path.join(PARENT, 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
REMOTE = 'r2:opinions/scotus'
BASE = 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/scotus/'   # R2 bucket "opinions"
OUT = os.path.join(ROOT, 'docs', 'data', 'pdf_mirror.js')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) LexConstitutio-mirror'


def load(path, key):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])[key]


def rel(u):
    m = re.match(r'^https?://(?:www\.)?supremecourt\.gov/(.+\.pdf)$', u or '', re.I)
    return m.group(1) if m and '..' not in m.group(1) else None


def fetch(r):
    path = os.path.join(DEST, *r.split('/'))
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return r, 'have'
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request('https://www.supremecourt.gov/' + r, headers={'User-Agent': UA}), timeout=60).read()
            if not data.startswith(b'%PDF'):
                return r, 'not a pdf'
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(data)
            time.sleep(1.5)
            return r, 'got'
        except Exception as e:
            err = str(e)[:80]
            time.sleep(3 * (attempt + 1))
    return r, 'error: ' + err


def main():
    cases = load(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), 'cases')
    want = sorted({r for c in cases for r in [rel(c.get('pdf'))] if r})
    print(len(want), 'supremecourt.gov PDFs in the case data')
    stats = {}
    # supremecourt.gov answers 403 to bursts: one download at a time, with a pause
    with cf.ThreadPoolExecutor(1) as ex:
        for i, (r, st) in enumerate(ex.map(fetch, want), 1):
            k = st.split(':')[0]; stats[k] = stats.get(k, 0) + 1
            if k not in ('have', 'got'): print(' ', r, st)
            if i % 50 == 0: print(' ', i, stats, flush=True)
    print('download:', stats)
    if '--no-upload' not in sys.argv:
        import r2_opinions_sync; r2_opinions_sync.main(['scotus-pdf'])   # to the "opinions" bucket
    listed = subprocess.run([RCLONE, 'lsf', REMOTE, '-R', '--files-only', '--s3-no-check-bucket'], capture_output=True, text=True, check=True).stdout.split()
    have = sorted(set(listed) & set(want))
    print(len(have), 'of', len(want), 'in the bucket')
    open(OUT, 'w', encoding='utf-8', newline='').write('window.PDF_MIRROR=' + json.dumps({'base': BASE, 'p': have}, separators=(',', ':')) + ';')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
