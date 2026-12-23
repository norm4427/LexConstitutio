"""The U.S. Code's citing lists (R2 bucket "statutes": usc/cites, usc/bycase, usc/data/cc.js) follow the corrections made to the courts of
appeals index after the last full build (build_usc_cites.py, on the PC): a decision listed twice becomes one row with the larger
number of mentions, a decision moved to its right court gets that court, and rows of joined decisions take the index's name and cite.
Reads the published files over the web and changes only the sections those decisions cite.

    python scripts/join_usc_cites.py            build into data/raw/uscode/join/ and print the counts
    python scripts/join_usc_cites.py --upload   and put the changed files on R2, the counts last (workflow usc-cites-join.yml)
Safe to run again: a second run finds nothing to join. Run it after find_circuit_doubles.py / fix_circuit_courts.py found more.
"""
import concurrent.futures as cf, glob, gzip, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from fix_circuit_courts import MOVE, SAME  # noqa: E402

BASE = 'https://statutes.lexconstitutio.com/usc/'
OUT = 'data/raw/uscode/join'
CHUNK = 400
CV = str(int(time.time()))
new = {}         # path under usc/ -> text


def get(path):
    if path in new:
        return new[path]
    url = BASE + urllib.parse.quote(path, safe='/~') + '?cv=' + CV
    for n in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'LexConstitutio static site build'}), timeout=60) as r:
                b = r.read()
            return (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** n)
        except OSError:
            time.sleep(2 ** n)
    sys.exit('not read: ' + path)


def value(s):
    return json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))


def js(var, key, obj):
    return f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';'


def cite_path(k, chunk=0):       # as build_usc_cites.cite_path
    t, key = k.split('/', 1)
    return f'cites/{t}/' + key.replace('~', '~~').replace(':', '~3A') + (f'.{chunk}' if chunk else '') + '.js'


def join_rows(rows, sn, to, info):
    """rows and their sentences with second copies joined; order as the build's: Supreme Court first, then mentions, then newest"""
    at, out = {}, []
    for r, s in zip(rows, sn):
        i = str(r[1])
        if r[0] != 'sc' and i in to:
            k, i = to[i]
            e = info[i]
            r = [k.split('-')[0], int(i) if i.isdigit() else i, e['d'], e['n'], e.get('c') or ''] + r[5:]
        elif r[0] != 'sc' and i in info and i in to.values_kept:
            r = r[:3] + [info[i]['n'], info[i].get('c') or ''] + r[5:]
        key = (r[0] == 'sc', i)
        if key in at:
            a, b = out[at[key]][0], r
            if b[5] > a[5]:
                out[at[key]][1] = s or out[at[key]][1]
            a[5], a[6], a[7], a[8] = max(a[5], b[5]), sorted(set(a[6]) | set(b[6]))[:8], a[7] | b[7], max(a[8], b[8])
            continue
        at[key] = len(out)
        out.append([list(r), s])
    out.sort(key=lambda x: (x[0][0] != 'sc', -x[0][5], -int(x[0][2][:4] or 0)))
    return [r for r, _ in out], [s for _, s in out]


class Moves(dict):
    values_kept = frozenset()


def main():
    info = {}
    for f in glob.glob('docs/data/circuit-index/*.js'):
        s = open(f, encoding='utf-8').read()
        for e in json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';')):
            info[str(e['i'])] = e
    to, frm = Moves(), {}
    for i, m in MOVE.items():
        to[i], frm[i] = (m[1], i), m[0]
    for i, m in SAME.items():
        to[i], frm[i] = (m[1], m[2]), m[0]
    to.values_kept = {m[2] for m in SAME.values()}
    missing = [i for i, (_, j) in to.items() if j not in info]
    if missing:
        sys.exit(f'kept decisions not in the index: {missing[:5]}')
    # the sections those decisions cite, by decision
    groups = sorted(set(frm.values()) | {k for k, _ in to.values()})
    with cf.ThreadPoolExecutor(12) as ex:
        by = {g: value(s) if s else {} for g, s in zip(groups, ex.map(lambda g: get(f'bycase/{g}.js'), groups))}
    touched, changed, joined = set(), set(), 0
    for i, g in frm.items():
        hits = by[g].get(i)
        k, j = to[i]
        if hits is None or (k, j) == (g, i):
            continue
        del by[g][i]
        joined += 1
        both = dict(by[k].get(j) or [])
        for sec, n in hits:
            both[sec] = max(n, both.get(sec, 0))
        by[k][j] = sorted(([s, n] for s, n in both.items()), key=lambda x: -x[1])
        touched |= {s for s, _ in hits}
        changed |= {g, k}
    print(joined, 'decisions to join or move,', len(touched), 'sections', flush=True)
    if not joined:
        return
    head = get('data/cc.js')
    cc, _ = json.JSONDecoder().raw_decode(head.split('window.USC_CC=', 1)[1])
    top = json.loads(head.split('window.USC_TOP=', 1)[1].strip().rstrip(';'))
    before = sum(sum(v) for v in cc.values())

    def section(k):
        s = get(cite_path(k))
        if s is None:
            return k, None
        o = value(s)
        sn = list(o['sn'])
        for n in range(1, o['chunks']):
            sn += value(get(cite_path(k, n)))
        if len(sn) != len(o['rows']):      # the later parts are another build's: rows past the first 400 go without a sentence
            odd.append(k)
            sn = o['sn'] + [''] * (len(o['rows']) - len(o['sn']))
        return k, join_rows(o['rows'], sn, to, info) + (len(o['rows']),)
    lost, odd = 0, []
    with cf.ThreadPoolExecutor(12) as ex:
        for k, r in ex.map(section, sorted(touched)):
            if r is None:
                lost += 1
                continue
            rows, sn, n = r
            chunks = (len(rows) + CHUNK - 1) // CHUNK
            new[cite_path(k)] = js('USC_C', k, {'rows': rows, 'sn': sn[:CHUNK], 'chunks': chunks})
            for i in range(1, chunks):
                new[cite_path(k, i)] = js('USC_CS', f'{k}/{i}', sn[i * CHUNK:(i + 1) * CHUNK])
            cc[k] = [sum(1 for x in rows if x[0] == 'sc'), sum(1 for x in rows if x[0] != 'sc')]
    if odd:
        print(len(odd), 'sections with sentences that do not match their rows:', odd[:8], flush=True)
    for g in changed:
        new[f'bycase/{g}.js'] = js('USC_BC', g, by[g])
    names = {t[0]: t[1] for t in top}
    best = sorted(cc, key=lambda k: -(cc[k][0] * 5 + cc[k][1]))
    best = [k for k in best if k in names][:60]
    new['data/cc.js'] = (f'window.USC_CV="{time.strftime("%Y%m%d%H%M", time.gmtime())}";window.USC_CC=' + json.dumps(cc, separators=(',', ':')) + ';window.USC_TOP='
                         + json.dumps([[k, names[k]] + cc[k] for k in best], ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{before} citing references -> {sum(sum(v) for v in cc.values())}; {len(new)} files; {lost} sections without a file', flush=True)
    if before - sum(sum(v) for v in cc.values()) > before * .1:
        sys.exit('more than a tenth would go: nothing written')
    for p, s in new.items():
        os.makedirs(os.path.dirname(f'{OUT}/{p}'), exist_ok=True)
        open(f'{OUT}/{p}', 'w', encoding='utf-8', newline='\n').write(s)
    if '--upload' in sys.argv:
        upload()


def upload():
    import boto3
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')

    def put(p):
        s3.put_object(Bucket='statutes', Key='usc/' + p, Body=gzip.compress(new[p].encode('utf-8'), 9, mtime=0),
                      ContentEncoding='gzip', ContentType='application/javascript; charset=utf-8')
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(put, [p for p in new if p != 'data/cc.js']))
    put('data/cc.js')            # last: its version makes browsers fetch the others again
    print(len(new), 'files uploaded')


if __name__ == '__main__':
    main()
