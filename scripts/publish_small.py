"""Makes the published copy of the site smaller to load; publish.yml runs it on its checkout just before the upload.

Nothing here is committed: the repository keeps its 256 article files and its readable scripts, and removing the step from
publish.yml undoes it. Two parts (publish.yml runs only the first), each all or nothing; one that fails leaves its files as they were, so the site still publishes:
  articles  splits docs/data/art/<xx>.js (build_article_shards.py; one article's page downloads a whole file, about 155 KB
            gzipped) into 4,096 files data/art/<xxx>.js of about 10 KB, by three hex digits of the same hash, and sets LC_ART
            to 3 in index.html, which tells index.html and app.js articleFile which name to ask for. The records are copied as
            they stand; the new files are read back and compared with the old before they take their place.
  minify    (only with --minify; off since the Dec 29, 2026 review, so that no code from npm runs in the job that publishes)
            comments and spacing out of docs/*.js and docs/*.css with esbuild, at a pinned version through npx. File names
            and ?v= versions stay. Data files, vendor/ and fonts are left alone.
    python scripts/publish_small.py <docs folder> [--keep] [--minify]
--keep leaves the 256 old files beside the new ones, for pages opened before the site was first published this way (113 MB
more; without it such a page finds no small file and downloads the article list). Exit code 1 if a part failed.
"""
import glob, json, os, re, shutil, subprocess, sys

ESBUILD = 'esbuild@0.28.2'
FLAG = re.compile(r'(?<=window\.LC_ART = )2(?=;)')


def text(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def bucket(aid):
    """build_article_shards.py bucket(), three digits: the last two are the old file's name"""
    h = 0x811c9dc5
    b = aid.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h = ((h ^ (b[i] | b[i + 1] << 8)) * 0x01000193) & 0xffffffff
    return format(h % 4096, '03x')


def records(path):
    """article id -> its record, exactly as written in the file"""
    k = os.path.basename(path)[:-3]
    s = text(path)
    head, read, out = f'window.ART_S_{k}={{', json.JSONDecoder().raw_decode, {}
    if not s.startswith(head) or not s.endswith('};\n'):
        raise ValueError(f'{path}: not in the expected form')
    i, end = len(head), len(s) - 3
    while i < end:
        aid, j = read(s, i)
        rec, i = read(s, j + 1)
        if s[j] != ':' or s[i] != (',' if i < end else '}') or not isinstance(rec, dict) or aid in out:
            raise ValueError(f'{path}: not in the expected form at {aid}')
        out[aid] = s[j + 1:i]
        i += 1
    return out


def split(docs, work, keep=False):
    art, new, old, index = os.path.join(docs, 'data', 'art'), os.path.join(work, 'art'), os.path.join(work, 'old'), os.path.join(docs, 'index.html')
    html = text(index)
    if len(FLAG.findall(html)) != 1:
        raise ValueError('index.html: expected one "window.LC_ART = 2;"')
    files = sorted(glob.glob(os.path.join(art, '*.js')))
    if len(files) != 256 or len(os.listdir(art)) != 256:
        raise ValueError(f'data/art: expected 256 files, found {len(os.listdir(art))}')
    R, parts = {}, {format(i, '03x'): [] for i in range(4096)}
    for f in files:
        for aid, rec in records(f).items():
            k = bucket(aid)
            if k[1:] + '.js' != os.path.basename(f) or aid in R:
                raise ValueError(f'{f}: {aid} is in the wrong file or in two')
            R[aid] = rec
            parts[k].append(f'{json.dumps(aid, ensure_ascii=False)}:{rec}')
    os.mkdir(new)
    for k, rows in parts.items():      # an empty one too, so an unknown id gets an answer
        with open(os.path.join(new, k + '.js'), 'w', encoding='utf-8', newline='') as f:
            f.write(f'window.ART_S_{k}={{' + ','.join(rows) + '};\n')
    back = [records(os.path.join(new, k + '.js')) for k in parts]
    if sum(map(len, back)) != len(R) or any(R.get(aid) != rec for b in back for aid, rec in b.items()):
        raise ValueError('the new files do not hold the same records')
    if keep:
        for f in files:
            os.link(f, os.path.join(new, os.path.basename(f)))
    with open(os.path.join(work, 'index.html'), 'w', encoding='utf-8', newline='') as f:
        f.write(FLAG.sub('3', html))
    os.rename(art, old)
    try:
        os.rename(new, art)
        os.replace(os.path.join(work, 'index.html'), index)
    except OSError:
        if os.path.isdir(art):
            os.rename(art, new)
        os.rename(old, art)
        raise
    return f'{len(R)} articles in 4,096 files' + (', the 256 old ones kept' if keep else '')


def minify(docs, work, esbuild=('npx', '--yes', '--ignore-scripts', ESBUILD)):
    out, src = os.path.join(work, 'min'), sorted(glob.glob(os.path.join(docs, '*.js')) + glob.glob(os.path.join(docs, '*.css')))
    subprocess.run([*esbuild, *src, '--minify', '--target=es2021', '--charset=utf8', '--log-level=warning', '--outdir=' + out], check=True, timeout=180)
    size = lambda paths: sum(map(os.path.getsize, paths))
    made = [os.path.join(out, os.path.basename(f)) for f in src]
    if not all(map(os.path.getsize, made)):      # a missing one raises
        raise ValueError('an empty file came back')
    before, after = size(src), size(made)
    for a, b in zip(made, src):
        os.replace(a, b)
    return f'{len(src)} scripts and stylesheets, {before / 1e6:.2f} MB to {after / 1e6:.2f} MB'


def main(docs, keep=False, small=False):
    docs, failed = os.path.abspath(docs), 0
    work = docs + '.small'      # beside docs/, on the same disk, so moving into place is a rename
    for name, part in (('articles', lambda: split(docs, work, keep)), ('minify', lambda: minify(docs, work)))[:2 if small else 1]:
        shutil.rmtree(work, ignore_errors=True)
        os.mkdir(work)
        try:
            print(f'{name}: {part()}')
        except Exception as e:      # whatever it was, the site publishes with the files as they are
            failed = 1
            print(f'::warning::publish_small.py {name}: left as it was ({type(e).__name__}: {e})')
        shutil.rmtree(work, ignore_errors=True)
    return failed


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x not in ('--keep', '--minify')]
    if len(a) != 1:
        sys.exit(__doc__)
    sys.exit(main(a[0], '--keep' in sys.argv, '--minify' in sys.argv))
