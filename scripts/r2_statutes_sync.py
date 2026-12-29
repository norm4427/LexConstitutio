"""Upload the statutes shards to the R2 bucket "statutes", gzip-compressed.

Every --upload flag of build_uscode.py, build_state_codes.py and build_usc_cites.py calls this. Each shard under
data/raw/uscode/{shards,cites,bycase} and docs/data/usc (outlines, search index, counts) is gzipped (mtime 0, so unchanged files give identical bytes) into
data/raw/uscode/gz/{text,cites,bycase}, then rclone copies that tree to r2:statutes/usc/ with
"Content-Encoding: gzip": browsers unpack it themselves, and the stored size drops by about three quarters.

    python scripts/r2_statutes_sync.py            # gzip what changed, upload what differs
    python scripts/r2_statutes_sync.py text       # only one part (text, cites, bycase or data)

docs/data/usc is not committed (gitignored): the site reads it from r2:statutes/usc/data/, so run this (or any
statutes --upload) after rebuilding it, then stamp.sh so the ?v= cache key changes.
"""
import gzip, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'uscode')
REMOTE_OF = {'find': 'data'}   # the acts' names alone, for the Acts workflow, which has no other file of data/
STAGE = os.path.join(RAW, 'gz')
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
REMOTE = 'r2:statutes/usc/'
PARTS = {'text': 'shards', 'cites': 'cites', 'bycase': 'bycase', 'acts': 'acts', 'acts-terms': 'acts-terms', 'acts-t3': 'acts-t3', 'find': 'find', 'enacted': 'enacted', 'state-laws': 'state-laws', 'bills': 'bills', 'data': '../../../docs/data/usc'}


def stage(part):
    src, dst = os.path.join(RAW, PARTS[part]), os.path.join(STAGE, part)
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
                data = gzip.compress(f.read(), 9, mtime=0)
            with open(b + '.part', 'wb') as f:   # a run cut off here must not leave half a file for the next one to upload
                f.write(data)
            os.replace(b + '.part', b)
            n += 1
    return n


def main(parts=None):
    parts = parts or [p for p in sys.argv[1:] if p in PARTS] or [p for p in PARTS if p not in REMOTE_OF]
    for p in parts:
        print(f'{p}: {stage(p)} files gzipped', flush=True)
        subprocess.run([RCLONE if os.path.exists(RCLONE) else shutil.which('rclone') or RCLONE, 'copy', os.path.join(STAGE, p), REMOTE + REMOTE_OF.get(p, p) + '/', '--include', '*.js', '--checksum',
                        '--s3-no-check-bucket', '--transfers', '16', '--checkers', '16',
                        '--header-upload', 'Content-Encoding: gzip',
                        '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


if __name__ == '__main__':
    main()
