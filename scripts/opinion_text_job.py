"""Rebuild or repair the Supreme Court opinion files on R2, from GitHub Actions (.github/workflows/opinion-text.yml), which holds the
upload keys. Only files whose text changed are uploaded.

    python scripts/opinion_text_job.py [--slip] [--repair] [--upload]

  --slip     read the 2014-on opinions again from the Court's PDFs (build_opinions_slip.py, pdf_layout.py)
  --repair   apply the checked scan repairs in data/ocr/ (ocr_repair.py) to the older opinions
  --upload   copy the files it replaces to backup/scotus-op/<time>/ on R2, then put the changed files up; without it the run only reports and leaves samples in data/raw/changed
"""
import collections
import glob
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPS, CHANGED, STAGE = 'data/raw/op_r2', 'data/raw/changed', 'data/raw/changed_gz'
REMOTE = 'r2:opinions/scotus/op/'


def sums():
    return {os.path.basename(f): hashlib.md5(open(f, 'rb').read()).hexdigest() for f in glob.glob(OPS + '/*.js')}


def run(*a):
    print('+', ' '.join(a), flush=True)
    subprocess.run(a, check=True)


def main():
    os.chdir(ROOT)
    os.makedirs(OPS, exist_ok=True)
    run('rclone', 'copy', REMOTE, OPS, '--s3-decompress', '--ignore-checksum', '--ignore-size', '--include', '*.js', '--transfers', '48', '--checkers', '48',
        '--s3-no-check-bucket', '--stats-one-line', '--stats', '60s')
    before = sums()
    print(len(before), 'opinion files on R2', flush=True)
    if len(before) < 13000:
        sys.exit('fewer files than expected: nothing done')
    if '--slip' in sys.argv:
        run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--fetch')
        run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--build', '--force')
    if '--repair' in sys.argv:
        run(sys.executable, '-u', 'scripts/ocr_repair.py', '--apply', OPS)
    after = sums()
    changed = sorted(k for k in after if before.get(k) != after[k])
    new = [k for k in changed if k not in before]
    print(len(changed), 'files changed;', 'new files (not uploaded; build_opinions_r2.py --upload lists them):', new)
    changed = [k for k in changed if k in before]
    for d in (CHANGED, STAGE):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    size = collections.Counter()
    for k in changed:
        b = open(f'{OPS}/{k}', 'rb').read()
        size['bytes'] += len(b)
        if len(os.listdir(CHANGED)) < 60:
            shutil.copy(f'{OPS}/{k}', CHANGED)
        with open(f'{STAGE}/{k}', 'wb') as f:
            f.write(gzip.compress(b, 9, mtime=0))
    print(size['bytes'] // 1000000, 'MB of text')
    if '--upload' in sys.argv and changed:
        # the files being replaced are copied aside first; to undo: rclone copy <backup> r2:opinions/scotus/op/
        backup = 'r2:opinions/backup/scotus-op/' + time.strftime('%Y%m%d-%H%M%S')
        with open('data/raw/changed.txt', 'w') as f:
            f.write('\n'.join(changed) + '\n')
        run('rclone', 'copy', REMOTE, backup, '--files-from', 'data/raw/changed.txt', '--s3-no-check-bucket', '--transfers', '32', '--checkers', '32')
        have = subprocess.run(['rclone', 'lsf', backup], capture_output=True, text=True, check=True).stdout.split()
        if set(changed) - set(have):
            sys.exit(f'backup incomplete ({len(have)} of {len(changed)}): nothing replaced')
        print('backup of', len(have), 'files at', backup, flush=True)
        # the runner's rclone reports "501 Not Implemented" for files that R2 has in fact stored, so what counts is the listing afterwards
        want = {k: hashlib.md5(open(f'{STAGE}/{k}', 'rb').read()).hexdigest() for k in changed}
        for attempt in range(4):
            with open('data/raw/changed.txt', 'w') as f:
                f.write('\n'.join(want) + '\n')
            subprocess.run(['rclone', 'copy', STAGE, REMOTE, '--ignore-times', '--files-from', 'data/raw/changed.txt', '--s3-no-check-bucket', '--transfers', '32',
                            '--checkers', '32', '--retries', '1', '--low-level-retries', '3', '-q', '--header-upload', 'Content-Encoding: gzip',
                            '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], stderr=subprocess.DEVNULL)
            out = subprocess.run(['rclone', 'lsf', REMOTE, '--format', 'hp', '--hash', 'MD5', '--separator', ' ', '--checkers', '48'],
                                 capture_output=True, text=True, check=True).stdout
            have = dict(reversed(line.split(' ', 1)) for line in out.splitlines() if ' ' in line)
            want = {k: v for k, v in want.items() if have.get(k) != v}
            print('attempt', attempt + 1, '-', len(want), 'files not there yet', flush=True)
            if not want:
                break
        else:
            sys.exit(f'{len(want)} files were not stored: {sorted(want)[:10]}')
        print('uploaded', len(changed))


if __name__ == '__main__':
    main()
