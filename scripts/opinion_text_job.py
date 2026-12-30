"""Rebuild or repair the Supreme Court opinion files on R2, from GitHub Actions (.github/workflows/opinion-text.yml), which holds the
upload keys. Only files whose text changed are uploaded.

    python scripts/opinion_text_job.py [--slip] [--repair] [--split] [--circuit] [--moves] [--upload] [--restore NAME/TIME]

  --slip     read the 2014-on opinions again from the Court's PDFs (build_opinions_slip.py, pdf_layout.py)
  --repair   apply the checked scan repairs in data/ocr/ (ocr_repair.py) to the older opinions, read the long s of the 1790s (long_s.py), and take
             the Supreme Court Reporter's page numbers out of U.S. Reports paging (page_marks.py)
  --split    put in the cases read again from print (data/opinions_from_print) and give each dissent and concurrence that runs on inside
             another opinion its own place (split_opinions.py), and the Court's words filed under a dissent theirs (court_text.py); join words cut at a line end in the recent opinions (line_hyphens.py)
  --circuit  repair bracketed letters and cut words in the courts of appeals opinions (circuit_text_fix.py)
  --moves    copy the decisions data/circuit_fixes.json moves to another court to their new address (fix_circuit_courts.py)
  --upload   copy the files it replaces to backup/scotus-op/<time>/ on R2, then put the changed files up; without it the run only reports and leaves samples in data/raw/changed
  --restore  first put back the files of one backup, e.g. scotus-op/20261222-110512

The search inside opinions follows with the "Opinion-text index" workflow (optext_job.py).
"""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

from private_numbers import mask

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
        if b'window.OPINIONS' in b[:40]:
            b = mask(b.decode('utf-8')).encode()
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
    print(len(changed), 'files changed;', 'new files (sent only when in data/opinions_from_print; build_opinions_r2.py --upload sends others):', new)
    # a case with no text on R2 yet is sent when its file was read from the print and checked in
    added = [k for k in new if os.path.exists(f'data/opinions_from_print/{k}')]
    changed = [k for k in changed if k in before]
    stage(d, changed + added, 60)
    if '--upload' not in sys.argv or not changed + added:
        return
    if not changed:
        return put(remote, added)
    # to undo: rclone copy <backup> <remote>
    backup = f'r2:opinions/backup/{name}/' + time.strftime('%Y%m%d-%H%M%S')
    with open('data/raw/changed.txt', 'w') as f:
        f.write('\n'.join(changed) + '\n')
    run('rclone', 'copy', remote, backup, '--files-from', 'data/raw/changed.txt', '--s3-no-check-bucket', '--transfers', '48', '--checkers', '48')
    have = subprocess.run(['rclone', 'lsf', '-R', '--files-only', backup], capture_output=True, text=True, check=True).stdout.split()
    if set(changed) - set(have):
        sys.exit(f'backup incomplete ({len(have)} of {len(changed)}): nothing replaced')
    print('backup of', len(have), 'files at', backup, flush=True)
    put(remote, changed + added)
    print('uploaded', len(changed + added), flush=True)


def moves():
    """copy each decision data/circuit_fixes.json moves to another court to its new address (the old file stays for open pages)"""
    M = json.load(open('data/circuit_fixes.json', encoding='utf-8'))['move']
    for i, (frm, to) in M.items():
        a, b = (f'{CIRCUIT_REMOTE}{k.replace("-", "/")}/{i}.js' for k in (frm, to))
        if '--upload' not in sys.argv:
            print('would copy', a, '->', b)
            continue
        subprocess.run(['rclone', 'copyto', a, b, '--s3-no-check-bucket', '--retries', '3', '-q'])     # judged by the listing below
    if '--upload' in sys.argv:
        there = {d: subprocess.run(['rclone', 'lsf', f'{CIRCUIT_REMOTE}{d}'], capture_output=True, text=True).stdout.split()
                 for d in {t.replace('-', '/') for _, t in M.values()}}
        lost = [i for i, (_, t) in M.items() if f'{i}.js' not in there[t.replace('-', '/')]]
        print(len(M) - len(lost), 'of', len(M), 'moved decisions in place')
        if lost:
            sys.exit(f'not copied: {lost}')


def main():
    os.chdir(ROOT)
    if '--moves' in sys.argv:
        moves()
    shutil.rmtree(CHANGED, ignore_errors=True)
    os.makedirs(CHANGED)
    if '--restore' in sys.argv and '--upload' in sys.argv:
        name = sys.argv[sys.argv.index('--restore') + 1]
        remote = {'scotus-op': REMOTE, 'circuit-op': CIRCUIT_REMOTE}[name.split('/')[0]]
        if name.count('/') != 1 or not name.split('/')[1]:
            sys.exit('--restore takes one backup, such as scotus-op/20261222-110512')
        run('rclone', 'copy', f'r2:opinions/backup/{name}', remote, '--ignore-times', '--s3-no-check-bucket', '--transfers', '48', '--checkers', '48')
    if {'--slip', '--repair', '--split'} & set(sys.argv):
        before = pull(REMOTE, OPS, 13000)
        if '--slip' in sys.argv:
            run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--fetch')
            run(sys.executable, '-u', 'scripts/build_opinions_slip.py', '--build', '--force')
        if '--repair' in sys.argv:
            run(sys.executable, '-u', 'scripts/ocr_repair.py', '--apply', OPS)
            run(sys.executable, '-u', 'scripts/long_s.py', OPS, '--write')
            run(sys.executable, '-u', 'scripts/page_marks.py', OPS, '--write')
            run(sys.executable, '-u', 'scripts/justice_names.py', OPS, '--write')
        if '--split' in sys.argv:
            for f in glob.glob('data/opinions_from_print/*.js'):
                shutil.copy(f, OPS)
            run(sys.executable, '-u', 'scripts/split_opinions.py', OPS, '--write')
            run(sys.executable, '-u', 'scripts/court_text.py', OPS, '--write')
            run(sys.executable, '-u', 'scripts/line_hyphens.py', OPS, '--write')
        publish(OPS, REMOTE, before, 'scotus-op')
    if '--circuit' in sys.argv:
        before = pull(CIRCUIT_REMOTE, CIRCUIT, 100000)
        run(sys.executable, '-u', 'scripts/circuit_text_fix.py', CIRCUIT, '--write', '--show', '40')
        publish(CIRCUIT, CIRCUIT_REMOTE, before, 'circuit-op')


if __name__ == '__main__':
    main()
