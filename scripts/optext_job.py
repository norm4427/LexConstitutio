"""Rebuild the opinion-text index on GitHub Actions (.github/workflows/opinion-index.yml), so new decisions become searchable.

  1. Copies every opinion the site shows from R2 (circuit/op, scotus/op) and unpacks it where build_fulltext_index.py looks.
  2. Builds the index with its address set to a folder of its own, search/optext-<date>-<time>/, and the word list
     (build_optext_vocab.py), so pages open on the old index keep working until they reload.
  3. Uploads the folder and reads a few files back from the public address.
Nothing is deleted from R2: older index folders stay (Jack, Dec 22).
The workflow then commits docs/data/optext-meta.js and docs/data/optext-words/.

    python scripts/optext_job.py [--no-upload]
    python scripts/optext_job.py --state [--no-upload]     the state courts' opinions (state/op) -> search/statetext-<date>-<time>/ and
                                                           docs/data/statetext-meta.js; run after the state courts are rebuilt
Needs rclone with a remote "r2" (RCLONE_CONFIG_R2_* variables). About 15 GB of disk.
"""
import concurrent.futures, datetime, gzip, hashlib, json, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
OUT = os.path.join(RAW, 'optext')
PUBLIC = 'https://opinions.lexconstitutio.com/'
FLAGS = ['--s3-no-check-bucket', '--transfers', '64', '--checkers', '64', '--stats', '60s', '--stats-one-line']
HEAD = ['--header-upload', 'Content-Encoding: gzip', '--header-upload', 'Content-Type: application/javascript; charset=utf-8',
        '--header-upload', 'Cache-Control: public, max-age=86400']


def run(*a, **k):
    print('$', ' '.join(a[:6]), flush=True)
    return subprocess.run(a, check=True, **k)


def files(d):
    return [os.path.join(p, f) for p, _, fs in os.walk(d) for f in fs if f.endswith('.js')]


def unpack(p):
    b = open(p, 'rb').read()
    if b[:2] == b'\x1f\x8b':
        open(p, 'wb').write(gzip.decompress(b))


def pack(p):
    b = gzip.compress(open(p, 'rb').read(), 9, mtime=0)
    open(p, 'wb').write(b)


def each(f, paths):
    with concurrent.futures.ProcessPoolExecutor() as ex:
        for _ in ex.map(f, paths, chunksize=200):
            pass


def put(d, remote):
    """upload d. The runner's rclone reports "501 Not Implemented" for files that R2 has in fact stored, so what counts is the listing
    afterwards; files that are missing or differ are sent again"""
    want = {os.path.relpath(p, d).replace(os.sep, '/'): hashlib.md5(open(p, 'rb').read()).hexdigest() for p in files(d)}
    todo = os.path.join(RAW, 'optext-todo.txt')
    for attempt in range(4):
        with open(todo, 'w', encoding='utf-8') as f:
            f.write('\n'.join(sorted(want)) + '\n')
        subprocess.run(['rclone', 'copy', d, remote, '--ignore-times', '--files-from', todo, '--retries', '1', '--low-level-retries', '3', '-q', *HEAD, *FLAGS],
                       stderr=subprocess.DEVNULL)
        out = subprocess.run(['rclone', 'lsf', '-R', '--files-only', remote, '--format', 'hp', '--hash', 'MD5', '--separator', ' ', '--checkers', '48'],
                             capture_output=True, text=True, check=True).stdout
        have = dict(reversed(line.split(' ', 1)) for line in out.splitlines() if ' ' in line)
        want = {k: v for k, v in want.items() if have.get(k) != v}
        print('upload', attempt + 1, '-', len(want), 'files not there yet', flush=True)
        if not want:
            return
    sys.exit(f'{len(want)} files were not stored: {sorted(want)[:10]}')


def read_back(base, names):
    for f in names:
        with urllib.request.urlopen(urllib.request.Request(base + f, headers={'User-Agent': 'LexConstitutio-build/1.0'}), timeout=60) as r:
            b = r.read()
            assert r.headers.get('Content-Encoding') == 'gzip' or not b.startswith(b'\x1f\x8b'), f
        print('read back', f, len(b), flush=True)


def state(up):
    """The state courts' index. The opinions stay packed on disk: there are 470,000 of them."""
    src, out, meta = os.path.join(RAW, 'state_op'), os.path.join(RAW, 'statetext'), os.path.join(ROOT, 'docs', 'data', 'statetext-meta.js')
    run('rclone', 'copy', 'r2:opinions/state/op', src, '--include', '*.js', '--size-only', *FLAGS)
    print(len(files(src)), 'opinion files', flush=True)
    subprocess.run(['df', '-h', ROOT])
    name = 'statetext-' + datetime.datetime.utcnow().strftime('%Y%m%d-%H%M')
    base = f'{PUBLIC}search/{name}/'
    run(sys.executable, '-u', os.path.join(ROOT, 'scripts', 'build_fulltext_index.py'), '--state', '--base', base, '--workers', str(os.cpu_count() or 2))
    new = json.loads(open(meta, encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    due = sum(c['nc'] for c in json.loads(open(os.path.join(ROOT, 'docs', 'data', 'state-courts.js'), encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))['courts'].values())
    if new['N'] < due * 0.985:
        sys.exit(f"only {new['N']} opinions; the site lists {due}: stopping")
    run(sys.executable, os.path.join(ROOT, 'scripts', 'build_optext_vocab.py'), '--state')
    if not up:
        return
    each(pack, files(out))
    put(out, f'r2:opinions/search/{name}')
    read_back(base, ('p-0.js', f"p-{new['shards'] - 1}.js", 'd-0.js', 'f/liberty.js', 'w/index.js'))


def main():
    up = '--no-upload' not in sys.argv
    if '--state' in sys.argv:
        return state(up)
    old = json.loads(open(os.path.join(ROOT, 'docs', 'data', 'optext-meta.js'), encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    for src, dst in (('circuit/op', os.path.join(RAW, 'circuits', 'shards')), ('scotus/op', os.path.join(RAW, 'op_r2'))):
        run('rclone', 'copy', 'r2:opinions/' + src, dst, '--include', '*.js', '--size-only', *FLAGS)
        each(unpack, files(dst))
        print(src, len(files(dst)), 'opinions', flush=True)
    name = 'optext-' + datetime.datetime.utcnow().strftime('%Y%m%d-%H%M')
    base = f'{PUBLIC}search/{name}/'
    run(sys.executable, '-u', os.path.join(ROOT, 'scripts', 'build_fulltext_index.py'), '--base', base, '--workers', str(os.cpu_count() or 2))
    new = json.loads(open(os.path.join(ROOT, 'docs', 'data', 'optext-meta.js'), encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    cov = json.loads(open(os.path.join(ROOT, 'docs', 'data', 'coverage.js'), encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    due = sum(v[1] for v in cov['sc'].values()) + sum(sum(c.values()) for c in cov['ca'].values())      # decisions with text on the site now
    if new['N'] < min(old['N'], due) * 0.995:
        sys.exit(f"only {new['N']} opinions; the published index has {old['N']} and the site lists {due}: stopping")
    run(sys.executable, os.path.join(ROOT, 'scripts', 'build_optext_vocab.py'))
    if not up:
        return
    each(pack, files(OUT))
    put(OUT, f'r2:opinions/search/{name}')
    read_back(base, ('p-0.js', f"p-{new['shards'] - 1}.js", 'd-0.js', 'f/liberty.js'))


if __name__ == '__main__':
    main()
