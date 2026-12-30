"""Upload court opinions to the R2 bucket "opinions" (public https://opinions.lexconstitutio.com).

Opinion text shards are gzipped (mtime 0, so unchanged files give identical bytes) into data/raw/gzop/<part> and
uploaded with "Content-Encoding: gzip", which browsers unpack themselves; PDFs are uploaded as they are (already
compressed). The bucket keeps lex-audio's old layout, so only the host in the site's URLs changed.

    python scripts/r2_opinions_sync.py                 # all parts
    python scripts/r2_opinions_sync.py circuit         # one part: circuit, state, state-cite, state-cited, argtext, scotus-op, scotus-pdf, words or search

Parts:
    circuit     data/raw/circuits/shards/**.js      -> r2:opinions/circuit/op/   (build_circuits.py --upload)
    state       data/raw/statecourts/shards/**.js   -> r2:opinions/state/op/     (build_state_cases.py --upload; state supreme courts)
    district    data/raw/district/shards/**.js      -> r2:opinions/district/op/  (district_courts.py --upload; federal district courts)
    scotus-op   data/raw/op_r2/*.js                 -> r2:opinions/scotus/op/    (build_opinions_r2.py --upload)
    scotus-pdf  ../pdf-mirror/scotus/**.pdf         -> r2:opinions/scotus/       (mirror_pdfs.py)
    words       data/raw/fws/*.js                   -> r2:opinions/site/words/ (build_word_search.py --upload; founding-era word index)
    search      data/raw/optext/*.js                -> r2:opinions/search/optext/ (build_fulltext_index.py; words inside the opinions)
"""
import gzip, os, subprocess, sys, shutil

from private_numbers import mask

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.dirname(ROOT)
STAGE = os.path.join(ROOT, 'data', 'raw', 'gzop')
RCLONE = os.path.join(PARENT, 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
if not os.path.exists(RCLONE):   # elsewhere (e.g. the GitHub Actions refresh): rclone on PATH, remote "r2" set by RCLONE_CONFIG_R2_* variables
    RCLONE = shutil.which('rclone') or 'rclone'
BASE = 'https://opinions.lexconstitutio.com/'
PARTS = {
    'circuit': (os.path.join(ROOT, 'data', 'raw', 'circuits', 'shards'), 'r2:opinions/circuit/op/', True),
    'state': (os.path.join(ROOT, 'data', 'raw', 'statecourts', 'shards'), 'r2:opinions/state/op/', True),   # scripts/build_state_cases.py
    'state-cite': (os.path.join(ROOT, 'docs', 'data', 'state-court-cite'), 'r2:opinions/state/cite/', True),   # build_state_cases.py --index (gitignored)
    'state-cited': (os.path.join(ROOT, 'data', 'raw', 'state_cited'), 'r2:opinions/state/cited/', True),   # build_state_cited_by.py (state-cited.yml)
    'district': (os.path.join(ROOT, 'data', 'raw', 'district', 'shards'), 'r2:opinions/district/op/', True),   # district_courts.py --build
    'argtext': (os.path.join(ROOT, 'docs', 'data', 'argtext'), 'r2:opinions/argtext/', True),   # build_argument_analysis.py turn texts (gitignored)
    'scotus-op': (os.path.join(ROOT, 'data', 'raw', 'op_r2'), 'r2:opinions/scotus/op/', True),
    'scotus-pdf': (os.path.join(PARENT, 'pdf-mirror', 'scotus'), 'r2:opinions/scotus/', False),
    'words': (os.path.join(ROOT, 'data', 'raw', 'fws'), 'r2:opinions/site/words/', True),
    'search': (os.path.join(ROOT, 'data', 'raw', 'optext'), 'r2:opinions/search/optext/', True),
}
FLAGS = ['--s3-no-check-bucket', '--transfers', '16', '--checkers', '16', '--stats-one-line', '--stats', '60s']


def stage(src, dst):
    n = 0
    for d, _, files in os.walk(src):
        for fn in files:
            if not fn.endswith('.js'):
                continue
            a = os.path.join(d, fn)
            b = os.path.join(dst, os.path.relpath(a, src))
            if os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(a, 'rb') as f:
                data = f.read()
            if b'window.OPINIONS' in data[:40]:       # an opinion's text
                data = mask(data.decode('utf-8')).encode()
            data = gzip.compress(data, 9, mtime=0)
            with open(b + '.part', 'wb') as f:
                f.write(data)
            os.replace(b + '.part', b)
            st = os.stat(a)
            os.utime(b, ns=(st.st_atime_ns, st.st_mtime_ns))   # keep the shard's own age: --update below compares it with the copy on R2
            n += 1
    return n


def main(parts=None):
    parts = parts or [p for p in sys.argv[1:] if p in PARTS] or list(PARTS)
    if os.environ.get('LC_NO_UPLOAD'):   # test runs (GitHub Actions without R2 keys): build everything, upload nothing
        print('LC_NO_UPLOAD set: R2 upload skipped for', ', '.join(parts), flush=True)
        return
    for p in parts:
        src, remote, gz = PARTS[p]
        if gz:
            dst = os.path.join(STAGE, p)
            print(f'{p}: {stage(src, dst)} files gzipped', flush=True)
            if not os.path.isdir(dst):   # nothing built (a small new court has no citing lists yet)
                continue
            # opinion shards are also repaired or built on GitHub Actions (opinion-text.yml, circuit-refresh.yml, state-courts.yml):
            # never put an older copy back over a newer one. For the two big sets the upload time in the bucket listing is the
            # copy's age, so rclone needs no request per file (and does not rewrite an
            # identical file just to change its date).
            newer = {'scotus-op': ['--update'], 'circuit': ['--update', '--use-server-modtime', '--no-update-modtime'],
                     'state': ['--update', '--use-server-modtime', '--no-update-modtime']}.get(p, ['--checksum'])
            subprocess.run([RCLONE, 'copy', dst, remote, '--include', '*.js', *newer, *FLAGS,
                            '--header-upload', 'Content-Encoding: gzip',
                            '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)
        else:
            subprocess.run([RCLONE, 'copy', src, remote, '--include', '*.pdf', '--size-only', *FLAGS,
                            '--header-upload', 'Content-Type: application/pdf'], check=True)


if __name__ == '__main__':
    main()
