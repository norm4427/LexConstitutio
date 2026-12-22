"""Work out what changed in a state's administrative code since the copy on R2, and keep the earlier text.

Runs in the "State regulations" workflow after build_state_regs.py and before r2_state_regs.py, while R2 still has the
previous build. Reads and writes, beside the reader's files in regs/<st>/ :
  digest.json        {v, got, since, s: {section: [fingerprint, heading, chapter, 1 if no longer in force]}}
  log.json           newest first: [{from, to, c: [[kind, section, heading, chapter, new section]]}]
                     kind: a added, m amended, r repealed or removed, n renumbered with the same words
  old/<chapter>.json {section: [[date of the first copy with new words, heading, body]]}, newest first
The fingerprint covers a section's words, not its notes, links or punctuation. "v" is a fingerprint of the code that reads
that state's pages: when that code has changed, differences may be ours, so the build becomes the new starting point and
nothing is recorded. The same happens when more than a fifth of the code seems to differ.
    python scripts/track_state_regs.py nv [mn sd ...] [--check]      --check: read R2 by its public address, write nothing
"""
import ast, gzip, hashlib, json, os, re, sys, urllib.error, urllib.request
from collections import Counter

import build_state_regs as B

PUBLIC = 'https://opinions.lexconstitutio.com/'
CHECK = '--check' in sys.argv
MOST = 0.2


class Store:
    """The published files: read through the S3 interface in the workflow, by public address otherwise."""
    def __init__(self):
        self.s3 = None
        if os.environ.get('R2_ENDPOINT'):
            import boto3
            self.s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                                   aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')

    def get(self, key):
        """The file's contents, or None when there is no such file. Any other failure stops the run."""
        if self.s3:
            from botocore.exceptions import ClientError
            try:
                data = self.s3.get_object(Bucket='opinions', Key=key)['Body'].read()
            except ClientError as e:
                if e.response['Error']['Code'] in ('NoSuchKey', '404'):
                    return None
                raise
        else:
            req = urllib.request.Request(PUBLIC + urllib.request.quote(key), headers={'User-Agent': 'legal-research-index/1.0', 'Accept-Encoding': 'gzip'})
            try:
                data = urllib.request.urlopen(req, timeout=60).read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                raise
        return json.loads(gzip.decompress(data) if data[:2] == b'\x1f\x8b' else data)


def version(st, path=B.__file__):
    """A fingerprint of the parser for one state: its function and every function or table of the builder that it uses."""
    with open(path, encoding='utf-8') as f:
        src = f.read()
    defs = {}
    for node in ast.parse(src).body:
        names = [node.name] if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else \
            [t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)]
        for n in names:
            defs[n] = node
    skip = {'INFO', 'PARSE', 'WHOLE', 'build'}   # these name every state
    todo, seen = [(B.PARSE.get(st) or B.WHOLE[st]).__name__, 'once'], {}
    while todo:
        n = todo.pop()
        if n in seen or n in skip or n not in defs:
            continue
        seen[n] = ast.dump(defs[n])
        todo += [x.id for x in ast.walk(defs[n]) if isinstance(x, ast.Name)]
    return hashlib.sha1('\n'.join(seen[n] for n in sorted(seen)).encode()).hexdigest()[:12]


def words(heading, body):
    out = [heading]
    for x in body:
        if x[0] == 'p':
            out.append(B.plain(x[1]))
        elif x[0] == 'h':
            out.append(x[1])
        elif x[0] == 'row':
            out += [c if isinstance(c, str) else str(c[0]) for c in x[1]]
        else:
            out.append(x[0])
    return re.sub(r'[\W_]+', '', ' '.join(out)).lower()


def mark(heading, body):
    return hashlib.sha1(words(heading, body).encode()).hexdigest()[:12]


def name(c):
    return c.replace(':', '-')


def digest(out, st, got):
    """The new build's sections."""
    def load(*p):
        with open(os.path.join(out, *p), encoding='utf-8') as f:
            return json.load(f)
    res = {}
    for _, rows in load('toc.json'):
        for c, *_ in rows:
            ch = load('ch', name(c) + '.json')
            info = {x[0]: x for x in ch['s']}
            for i in range(ch['n']):
                for n, a, body, notes in load('tx', f'{name(c)}.{i}.json'):
                    res[n] = [mark(info[n][1], body), info[n][1], c, info[n][3]]
    return {'v': version(st), 'got': got, 's': res}


def compare(old, new, unread=()):
    """[[kind, section, heading, chapter, new section]]; unread: chapters the state lists but the download missed"""
    a, b = old['s'], new['s']
    out, came, went = [], [n for n in b if n not in a and not b[n][3]], [n for n in a if n not in b and not a[n][3] and a[n][2] not in unread]
    once = lambda ns, s: {k for k, v in Counter(s[n][0] for n in ns).items() if v == 1}
    same = once(came, b) & once(went, a)
    to = {b[n][0]: n for n in came if b[n][0] in same}
    for n in went:
        out.append(['n', n, a[n][1], a[n][2], to[a[n][0]]] if a[n][0] in same else ['r', n, a[n][1], a[n][2], ''])
    out += [['a', n, b[n][1], b[n][2], ''] for n in came if b[n][0] not in same]
    for n in a:
        if n in b and a[n][2] not in unread:
            if a[n][3] != b[n][3]:
                out.append(['r' if b[n][3] else 'a', n, (a if b[n][3] else b)[n][1], b[n][2], ''])
            elif a[n][0] != b[n][0] and not b[n][3]:
                out.append(['m', n, b[n][1], b[n][2], ''])
    order = {n: i for i, n in enumerate([*b, *(n for n in a if n not in b)])}
    return sorted(out, key=lambda x: order[x[1]])


def track(st, store):
    out, pre = os.path.join(B.OUT, st), f'regs/{st}/'
    with open(B.INDEX, encoding='utf-8') as f:
        index = json.load(f)
    new, old, log = digest(out, st, index[st]['got']), store.get(pre + 'digest.json'), store.get(pre + 'log.json') or []
    found = []
    if not old:
        why = 'first copy'
    elif old['v'] != new['v']:
        why = 'the pages are read by newer code'
    else:
        with open(os.path.join(B.RAW, st, 'chapters.json'), encoding='utf-8') as f:
            listed = {str(r[0]) for r in json.load(f)}
        listed |= {c.lstrip('0') for c in listed}
        unread = listed - {x[2] for x in new['s'].values()}
        found, why = compare(old, new, unread), ''
        if len(found) > MOST * max(len(old['s']), 1):
            print(f'{st}: {len(found)} of {len(old["s"])} sections seem to differ, too many to be real', found[:5])
            found, why = [], 'too much differs'
        for n, x in old['s'].items():   # still there as far as we know
            if x[2] in unread and n not in new['s']:
                new['s'][n] = x
    print(f'{st}: ' + (f'new starting point ({why})' if why else ', '.join(f'{k} {v}' for k, v in Counter(x[0] for x in found).items()) or 'no changes'), len(new['s']), 'sections')
    for x in found[:15]:
        print('  ', *x)
    keep = {}
    for kind, n, h, c, _ in found:
        if kind in 'mrn':
            keep.setdefault(old['s'][n][2], []).append(n)
    olds = {}
    for c, ns in keep.items():
        ch = store.get(f'{pre}ch/{name(c)}.json')
        info = {x[0]: x for x in ch['s']}
        kept = store.get(f'{pre}old/{name(c)}.json') or {}
        pages = {i: {r[0]: r for r in store.get(f'{pre}tx/{name(c)}.{i}.json')} for i in {info[n][2] for n in ns if n in info}}
        for n in ns:
            row = pages.get(info[n][2], {}).get(n) if n in info else None
            if not row or mark(info[n][1], row[2]) != old['s'][n][0]:   # R2 holds other words than the ones compared
                print('   earlier words not found:', n)
                continue
            kept[n] = [[new['got'], info[n][1], row[2]]] + [x for x in kept.get(n, []) if x[0] != new['got']]
        olds[c] = kept
    if found:
        log = [{'from': old['got'], 'to': new['got'], 'c': found}] + log
    index[st]['since'] = new['since'] = new['got'] if why and not log else old.get('since', old['got'])
    if log:
        index[st]['changes'] = log[0]['to']
    if CHECK:
        return
    B.write(os.path.join(out, 'digest.json'), new)
    if log:
        B.write(os.path.join(out, 'log.json'), log)
    for c, kept in olds.items():
        B.write(os.path.join(out, 'old', name(c) + '.json'), kept)
    B.write(B.INDEX, index)


if __name__ == '__main__':
    store = Store()
    for st in [a for a in sys.argv[1:] if not a.startswith('-')]:
        track(st, store)
