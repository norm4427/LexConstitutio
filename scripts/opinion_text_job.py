"""Rebuild or repair the Supreme Court opinion files on R2, from GitHub Actions (.github/workflows/opinion-text.yml), which holds the
upload keys. Only files whose text changed are uploaded.

    python scripts/opinion_text_job.py [--slip] [--repair] [--circuit] [--index] [--upload]

  --slip     read the 2014-on opinions again from the Court's PDFs (build_opinions_slip.py, pdf_layout.py)
  --repair   apply the checked scan repairs in data/ocr/ (ocr_repair.py) to the older opinions, read the long s of the 1790s (long_s.py), and take
             the Supreme Court Reporter's page numbers out of U.S. Reports paging (page_marks.py)
  --circuit  repair bracketed letters and cut words in the courts of appeals opinions (circuit_text_fix.py)
  --index    rebuild the search inside opinions (build_fulltext_index.py) from what R2 holds afterwards, into a new folder on R2; the site
             uses it once the docs/data/optext-meta.js it leaves in data/raw/changed is committed
  --upload   copy the files it replaces to backup/scotus-op/<time>/ on R2, then put the changed files up; without it the run only reports and leaves samples in data/raw/changed
"""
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
CIRCUIT, CIRCUIT_REMOTE = 'data/raw/circuits/shards', 'r2:opinions/circuit/op/'


def sums(d):
    return {os.path.relpath(f, d).replace(os.sep, '/'): hashlib.md5(open(f, 'rb').read()).hexdigest() for f in glob.glob(d + '/**/*.js', recursive=True)}


def run(*a):
    print('+', ' '.join(a), flush=True)
    subprocess.run(a, check=True)


def pull(remote, d, least):
    os.makedirs(d, exist_ok=True)
    run('rclone', 'copy', remote, d, '--s3-decompress', '--ignore-checksum', '--ignore-size', '--include', '*.js', '--transfers', '64', '--checkers', '64',
        '--s3-no-check-bucket', '--stats-one-line', '--stats', '60s')
    before = sums(d)
    print(len(before), 'files from', remote, flush=True)
    if len(before) < least:
        sys.exit('fewer files than expected: nothing done')
    return before


def put(remote, names):
    """send the gzipped files in STAGE. The runner's rclone reports "501 Not Implemented" for files that R2 has in fact stored, so what
    counts is the listing afterwards"""
    want = {k: hashlib.md5(open(f'{STAGE}/{k}', 'rb').read()).hexdigest() for k in names}
    for attempt in range(4):
        with open('data/raw/changed.txt', 'w') as f:
            f.write('\n'.join(want) + '\n')
        subprocess.run(['rclone', 'copy', STAGE, remote, '--ignore-times', '--files-from', 'data/raw/changed.txt', '--s3-no-check-bucket', '--transfers', '32',
                        '--checkers', '32', '--retries', '1', '--low-level-retries', '3', '-q', '--header-upload', 'Content-Encoding: gzip',
                        '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], stderr=subprocess.DEVNULL)
        out = subprocess.run(['rclone', 'lsf', '-R', '--files-only', remote, '--format', 'hp', '--hash', 'MD5', '--separator', ' ', '--checkers', '48'],
                             capture_output=True, text=True, check=True).stdout
        have = dict(reversed(line.split(' ', 1)) for line in out.splitlines() if ' ' in line)
        want = {k: v for k, v in want.items() if have.get(k) != v}
        print('attempt', attempt + 1, '-', len(want), 'files not there yet', flush=True)
        if not want:
            return
    sys.exit(f'{len(want)} files were not stored: {sorted(want)[:10]}')


def stage(d, names, samples=0):
    shutil.rmtree(STAGE, ignore_errors=True)
    n = 0
    for i, k in enumerate(names):
        b = open(f'{d}/{k}', 'rb').read()
        n += len(b)
        if i < samples:
            shutil.copy(f'{d}/{k}', f"{CHANGED}/{k.replace('/', '_')}")
        os.makedirs(os.path.dirname(f'{STAGE}/{k}'), exist_ok=True)
        with open(f'{STAGE}/{k}', 'wb') as f:
            f.write(gzip.compress(b, 9, mtime=0))
    print(n // 1000000, 'MB of text', flush=True)


def publish(d, remote, before, name):
    """the files of d that changed since `before`: samples aside, and with --upload the old copies backed up and the new ones sent"""
    after = sums(d)
    changed = sorted(k for k in after if before.get(k) != after[k])
    new = [k for k in changed if k not in before]
    print(len(changed), 'files changed;', 'new files (not uploaded; build_opinions_r2.py --upload lists them):', new)
    changed = [k for k in changed if k in before]
    stage(d, changed, 60)
    if '--upload' not in sys.argv or not changed:
        return
    # to undo: rclone copy <backup> <remote>
    backup = f'r2:opinions/backup/{name}/' + time.strftime('%Y%m%d-%H%M%S')
    with open('data/raw/changed.txt', 'w') as f:
        f.write('\n'.join(changed) + '\n')
    run('rclone', 'copy', remote, backup, '--files-from', 'data/raw/changed.txt', '--s3-no-check-bucket', '--transfers', '48', '--checkers', '48')
    have = subprocess.run(['rclone', 'lsf', '-R', '--files-only', backup], capture_output=True, text=True, check=True).stdout.split()
    if set(changed) - set(have):
        sys.exit(f'backup incomplete ({len(have)} of {len(changed)}): nothing replaced')
    print('backup of', len(have), 'files at', backup, flush=True)
    put(remote, changed)
    print('uploaded', len(changed), flush=True)


def index():
    out, day = 'data/raw/optext', time.strftime('%Y%m%d')
    run(sys.executable, '-u', 'scripts/build_fulltext_index.py', '--workers', str(os.cpu_count() or 2), '--base', f'https://opinions.lexconstitutio.com/search/optext-{day}/')
    shutil.copy('docs/data/optext-meta.js', CHANGED + '/optext-meta.js')
    if '--upload' in sys.argv:
        names = sorted(os.path.basename(f) for f in glob.glob(out + '/*.js'))
        stage(out, names)
        put(f'r2:opinions/search/optext-{day}/', names)
        print('index uploaded:', len(names), 'files', flush=True)


def main():
    os.chdir(ROOT)
    shutil.rmtree(CHANGED, ignore_errors=True)
    os.makedirs(CHANGED)
    if {'--slip', '--repair', '--index'} & set(sys.argv):
        before = pull(REMOTE, OPS, 13000)
        if '--slip' in sys.argv:
            run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--fetch')
            run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--build', '--force')
        if '--repair' in sys.argv:
            run(sys.executable, '-u', 'scripts/ocr_repair.py', '--apply', OPS)
            run(sys.executable, '-u', 'scripts/long_s.py', OPS, '--write')
            run(sys.executable, '-u', 'scripts/page_marks.py', OPS, '--write')
        if '--slip' in sys.argv or '--repair' in sys.argv:
            publish(OPS, REMOTE, before, 'scotus-op')
    if {'--circuit', '--index'} & set(sys.argv):
        before = pull(CIRCUIT_REMOTE, CIRCUIT, 100000)
        if '--circuit' in sys.argv:
            run(sys.executable, '-u', 'scripts/circuit_text_fix.py', CIRCUIT, '--write', '--show', '40')
            publish(CIRCUIT, CIRCUIT_REMOTE, before, 'circuit-op')
    if '--index' in sys.argv:
        index()


if __name__ == '__main__':
    main()
