"""Build the Supreme Court positional index for #/scotus/opinions from the reader's own files.

Run without arguments to stage a build under data/raw/op-search/. Review it, then
use --upload to copy that build to a content-addressed R2 directory and install
the matching manifest in docs. A failed upload leaves the live manifest alone.

Each opinion starts at a paragraph number. Paragraph lengths and each word's
successive token-position deltas are unsigned base-128 integers in base64.
Only the search manifest and queried words are needed to find every match.
Snippets are read from the original case files, never from a second text copy.
"""
import argparse
import base64
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from build_word_search import TOK
from r2_opinions_sync import BASE, FLAGS, RCLONE, ROOT

DATA = Path(ROOT) / 'docs' / 'data'
STAGE = Path(ROOT) / 'data' / 'raw' / 'op-search'
REMOTE = 'scotus/search/'
SHARDS = 256
LEAD = re.compile(r'^(delivered|announced|dissenting|concurring|filed|in which|with whom|per curiam)', re.I)
FOLD = str.maketrans({'ſ': 's', 'æ': 'ae', 'Æ': 'Ae', 'œ': 'oe', 'Œ': 'Oe', '’': "'", '‘': "'"})
MARKS = re.compile('[\u0300-\u036f]')


def words(text):
    # Same normalization as app-opinion-search.js and the founding-era word search.
    if not text.isascii():
        text = MARKS.sub('', unicodedata.normalize('NFD', text.translate(FOLD)))
    return TOK.findall(text.lower())


def paragraphs(op):
    # Mirror app-opinion.js lead(). Keep empty slots for suppressed headings
    # so that the unmodified source index is always the reader's ?para=N.
    body, author = op['p'], op.get('a') or ''
    trim = lambda s: re.sub(r'[,.:;\s]+$', '', s)
    heading = author and body and trim(author) == trim(body[0][0])
    for i, p in enumerate(body):
        skip = heading and (i == 0 or (i == 1 and len(p[0]) < 140 and LEAD.match(p[0])))
        yield '' if skip else p[0]
    for _, foot in op['fn']:
        for p in foot:
            yield p[0]


def put(buf, n):
    while n >= 128:
        buf.append((n & 127) | 128)
        n >>= 7
    buf.append(n)


def b64(buf):
    return base64.b64encode(buf).decode('ascii')


def shard(word):
    h = 0
    for c in word:
        h = (h * 31 + ord(c)) & 0xffffffff
    return 'h' + str(h % SHARDS)


def read(path, assignment):
    raw = path.read_text(encoding='utf-8')
    return json.loads(raw.split(assignment + '=', 1)[1].strip().removesuffix(';'))


def inputs():
    ix = read(DATA / 'op-index.js', 'window.OPINION_INDEX')
    local = set(ix['ids'])
    ids = local | set(ix['r2'])
    cases = [c for c in read(DATA / 'scotus.js', 'window.SCOTUS')['cases'] if c['id'] in ids]
    if not ids or len(ids) != len(cases) or {c['id'] for c in cases} != ids:
        raise ValueError('Opinion index and Supreme Court case IDs do not agree')
    for c in sorted(cases, key=lambda c: (c.get('dec') or str(c['y']), c['id']), reverse=True):
        cid = c['id']
        folder = DATA / 'op' if cid in local else STAGE.parent / 'op_r2'
        path = folder / (cid.replace('/', '_') + '.js')
        yield c, read(path, f'window.OPINIONS["{cid}"]')


def js(name, obj):
    return ('window.' + name + '=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';\n').encode()


def build():
    pos = count = 0
    lens = bytearray()
    last = defaultdict(int)
    posts = defaultdict(bytearray)
    rows, kinds = [], Counter()
    for c, text in inputs():
        ops = []
        for o in text['ops']:
            author = re.split(r',? with whom|,? joined by| delivered |, dissenting|, concurring',
                              ' '.join((o.get('a') or '').split()), flags=re.I)[0].rstrip(',.:; ')
            ops.append([count, o['k'], author])
            kinds[o['k']] += 1
            for paragraph in paragraphs(o):
                tokens = words(paragraph)
                put(lens, len(tokens))
                count += 1
                for w in tokens:
                    put(posts[w], pos - last[w])
                    last[w] = pos
                    pos += 1
        rows.append([c['id'], c['n'], c.get('cit') or text['cite'], c.get('dec') or str(c['y']), ops])
    # Common terms get their own shard so a search for a rare word never
    # downloads the millions of positions for "the" or "of".
    top = {w: 'w' + str(n) for n, w in enumerate(sorted(w for w, b in posts.items() if len(b) > 180000))}
    parts = defaultdict(dict)
    for w, b in posts.items():
        parts[top.get(w) or shard(w)][w] = b64(b)
    meta = dict(cases=rows, lengths=b64(lens), words=pos, nshard=SHARDS, top=top)
    digest = hashlib.sha256(js('OP_SEARCH', meta))
    files = {}
    for key, obj in sorted(parts.items()):
        raw = js(f'OP_POSTS["{key}"]', obj)
        digest.update(raw)
        files[key] = gzip.compress(raw, compresslevel=4, mtime=0)
    version = digest.hexdigest()[:16]
    folder = STAGE / version
    folder.mkdir(parents=True, exist_ok=True)
    for key, data in files.items():
        (folder / (key + '.js')).write_bytes(data)
    meta['base'] = BASE + REMOTE + version + '/'
    manifest = js('OP_SEARCH', meta)
    (STAGE / 'index.js').write_bytes(manifest)
    print(f'{version}: {len(rows):,} cases, {sum(kinds.values()):,} opinions, {count:,} paragraph slots, '
          f'{pos:,} tokens, {len(posts):,} distinct. {dict(kinds)}')
    print(f'{len(manifest):,} bytes manifest, {len(files)} gzip shards, {sum(map(len, files.values())):,} bytes')


def upload():
    index = STAGE / 'index.js'
    meta = read(index, 'window.OP_SEARCH')
    version = meta['base'].rstrip('/').split('/')[-1]
    if not re.fullmatch('[0-9a-f]{16}', version) or meta['base'] != BASE + REMOTE + version + '/':
        raise ValueError('Invalid staged opinion search version')
    folder = STAGE / version
    keys = {f'h{i}' for i in range(meta['nshard'])} | set(meta['top'].values())
    if {f.stem for f in folder.glob('*.js')} != keys:
        raise ValueError('Incomplete shard set')
    digest = hashlib.sha256(js('OP_SEARCH', {k: v for k, v in meta.items() if k != 'base'}))
    for key in sorted(keys):
        digest.update(gzip.decompress((folder / (key + '.js')).read_bytes()))
    if digest.hexdigest()[:16] != version:
        raise ValueError('Shard checksum mismatch')
    subprocess.run([RCLONE, 'copy', str(folder), 'r2:opinions/' + REMOTE + version + '/',
                    '--include', '*.js', '--checksum', *FLAGS, '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)
    target = DATA / 'op-search' / 'index.js'
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(index.read_bytes())
    print(f'Installed {version} manifest after upload')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upload', action='store_true', help='publish an already staged index')
    if parser.parse_args().upload:
        upload()
    else:
        build()
