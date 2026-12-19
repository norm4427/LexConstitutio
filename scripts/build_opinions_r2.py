"""The rest of the integrated opinions (see PLANS/opinion-reader.md): every site case that Caselaw Access Project text covers and
that is not already in docs/data/op/: U.S. Reports vols 1-572 and, for 2014-2020 cases, the S. Ct. reports (vols 134-140).
Shards are written outside the repo (data/raw/op_r2/) and uploaded to the Cloudflare R2 mirror (public-domain Supreme Court
opinions only): r2:opinions/scotus/op/ (gzip-encoded, via r2_opinions_sync.py). The site loads them with <script> tags, so CORS is not involved.

  python scripts/build_opinions_r2.py --fetch    cache CAP volume HTML for the targets (data/raw/opinions_html/<rep>-<vol>.json.gz)
  python scripts/build_opinions_r2.py --build    parse into data/raw/op_r2/<id>.js (resumable; --force redoes)
  python scripts/build_opinions_r2.py --upload   rclone the shards to R2 and write docs/data/op-index.js (local ids + r2 ids + base)
  python scripts/build_opinions_r2.py --all      all three, resumable; run it detached, output to data/raw/op_r2.log
  --vols 150-199,384   limit --fetch to these volume numbers (U.S. and S. Ct.)
A cached volume is kept only if it holds every wanted case (or CAP is known to lack it: <vol>.absent.json); failed downloads
get one slow retry and are listed in data/raw/opinions_html/fetch_failed.json. scripts/opinion_coverage.py reports what is left.
Run from the repo root.
"""
import collections, gzip, io, json, os, re, subprocess, sys, time, urllib.request, zipfile, shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_opinions as b  # noqa: E402
import build_case_impact as bci  # noqa: E402

OUT = 'data/raw/op_r2'
PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RCLONE = os.path.join(os.path.dirname(PARENT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
if not os.path.exists(RCLONE):   # elsewhere (e.g. the GitHub Actions refresh): rclone on PATH, remote "r2" set by RCLONE_CONFIG_R2_* variables
    RCLONE = shutil.which('rclone') or 'rclone'
REMOTE = 'r2:opinions/scotus/op'
BASE = 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/scotus/op/'   # R2 bucket "opinions", gzip-encoded


def parse_vols(spec):
    out = set()
    for part in (spec or '').split(','):
        if '-' in part:
            a, z = part.split('-', 1)
            out.update(range(int(a), int(z) + 1))
        elif part.strip():
            out.add(int(part))
    return out


VOLS = parse_vols(sys.argv[sys.argv.index('--vols') + 1]) if '--vols' in sys.argv else set()


def local_ids():
    s = open('docs/data/op-index.js', encoding='utf-8').read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    return set(d['ids'])


def targets():
    cases = b.load_js('docs/data/scotus.js', 'cases')
    have = local_ids()
    T, rest = [], []
    for c in cases:
        if c['id'] in have:
            continue
        u = b.us_cite_of(c)
        if u and 1 <= u[0] <= 572:
            T.append((c, 'us', u[0], f'{u[0]} U.S. {u[1]}'))
        else:
            rest.append(c)
    capm = bci.match(rest, bci.load_cap())
    for c in rest:
        r = capm.get(c['id'])
        for ct in (r or {}).get('cites', []):
            m = re.match(r'^(\d{3}) S\. ?Ct\. (\d{1,4})$', b.norm_cite(ct))
            if m and 134 <= int(m.group(1)) <= 140:
                T.append((c, 's-ct', int(m.group(1)), f'{m.group(1)} S. Ct. {m.group(2)}'))
                break
    return T


def read_cache(path):
    """A volume cache as {cite: {'name', 'html'}} (a bare html string is read too). build_opinions.py (batch 1) writes the
    same path with only its own cases, so a cache can exist and still lack the cases this script wants."""
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            recs = json.load(f)
    except (OSError, ValueError, EOFError):
        return {}
    return {k: (v if isinstance(v, dict) else {'name': '', 'html': v}) for k, v in recs.items()}


def absent_path(path):
    return path[:-len('.json.gz')] + '.absent.json'


def cache_gap(path, wanted):
    """Wanted cites that the cached volume neither holds nor is known to lack (CAP has no such case)."""
    if not os.path.exists(path):
        return set(wanted)
    have = set(read_cache(path))
    known = set()
    if os.path.exists(absent_path(path)):
        with open(absent_path(path), encoding='utf-8') as f:
            known = set(json.load(f))
    return set(wanted) - have - known


def fetch_volume(rep, vol, wanted):
    """Download the CAP volume zip and keep the wanted cases. A cache that already holds every wanted case is kept.
    Dec 18 2026 fix: before, any existing cache counted as done, so the 337 volumes that batch 1 had cached with only its
    own cases were never downloaded again and about 14,600 opinions were never built (PLANS/duet-opinion-coverage.md)."""
    path = f'{b.HTML_DIR}/{rep}-{vol}.json.gz'
    if not cache_gap(path, wanted):
        return 'cached'
    old = read_cache(path) if os.path.exists(path) else {}
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://static.case.law/{rep}/{vol}.zip', headers=b.UA), timeout=300) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            break
        except Exception as e:
            if getattr(e, 'code', None) == 404:
                return 'missing'
            time.sleep(10 * (attempt + 1))
    else:
        return 'failed'
    out, names = {}, set(z.namelist())
    for nme in z.namelist():
        if not (nme.startswith('json/') and nme.endswith('.json')):
            continue
        d = json.loads(z.read(nme))
        if (d.get('court') or {}).get('id') != 9009:
            continue
        cite = next((c['cite'] for c in d.get('citations') or [] if c.get('type') == 'official'), '')
        h = 'html/' + nme[5:-5] + '.html'
        if cite not in wanted or h not in names:
            continue
        if cite in out and not set(re.findall(r'[a-z]{4,}', wanted[cite].lower())) & set(re.findall(r'[a-z]{4,}', (d.get('name_abbreviation') or '').lower())):
            continue
        out[cite] = {'name': d.get('name_abbreviation') or '', 'html': re.sub(r" data-blocks='[^']*'", '', z.read(h).decode('utf-8'))}
    merged = dict(old)
    merged.update(out)
    with gzip.open(path + '.tmp', 'wt', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False)
    os.replace(path + '.tmp', path)
    lacking = sorted(set(wanted) - set(merged))
    with open(absent_path(path), 'w', encoding='utf-8') as f:   # CAP has no such case in this volume: not re-downloaded next run
        json.dump(lacking, f)
    return len(out)


def do_fetch():
    os.makedirs(b.HTML_DIR, exist_ok=True)
    byv = collections.defaultdict(dict)
    for c, rep, v, key in targets():
        byv[(rep, v)][key] = c['n']
    print(len(byv), 'volumes to fetch', flush=True)
    keys = [k for k in byv if not VOLS or k[1] in VOLS]
    bad = {}
    with ThreadPoolExecutor(3) as ex:
        for i, (k, r) in enumerate(zip(keys, ex.map(lambda k: fetch_volume(k[0], k[1], byv[k]), keys))):
            if r in ('failed', 'missing'):
                bad[k] = r
                print(k, r, flush=True)
            elif (i + 1) % 40 == 0:
                print(i + 1, '/', len(keys), flush=True)
    for k in [k for k, r in bad.items() if r == 'failed']:      # one slow retry pass, one volume at a time
        time.sleep(30)
        r = fetch_volume(k[0], k[1], byv[k])
        print(k, 'retry:', r, flush=True)
        if r not in ('failed', 'missing'):
            del bad[k]
        else:
            bad[k] = r
    with open(f'{b.HTML_DIR}/fetch_failed.json', 'w', encoding='utf-8') as f:
        json.dump(sorted(f'{rep}-{v}: {r}' for (rep, v), r in bad.items()), f, indent=0)
    gaps = sum(len(cache_gap(f'{b.HTML_DIR}/{k[0]}-{k[1]}.json.gz', byv[k])) for k in keys)
    print('fetch done:', len(keys), 'volumes,', len(bad), 'failed or missing (data/raw/opinions_html/fetch_failed.json),',
          gaps, 'wanted cases still not cached', flush=True)


def do_build(force):
    os.makedirs(OUT, exist_ok=True)
    lk = b.Linker()
    want = {}
    for c, rep, v, key in targets():
        want.setdefault(key, c)
    stats, nlinks, tot, skipped = collections.Counter(), collections.Counter(), 0, collections.Counter()
    import glob
    for f in sorted(glob.glob(f'{b.HTML_DIR}/*.json.gz')):
        recs = read_cache(f)
        for cite, rec in recs.items():
            c = want.get(cite)
            if not c:
                continue
            path = f"{OUT}/{c['id'].replace('/', '_')}.js"
            if os.path.exists(path) and not force:
                stats['kept'] += 1
                continue
            try:
                ops = b.parse_case(rec['html'], c, lk)
            except Exception as e:
                skipped['error'] += 1
                print('parse error', c['id'], e, flush=True)
                continue
            if not ops or sum(len(o['p']) for o in ops) < 3:
                skipped['empty'] += 1
                continue
            first = int(cite.rsplit(' ', 1)[1])
            d = {'v': 1, 'cite': cite, 'first': first, 'src': b.SRC, 'ops': ops}
            __import__('opinion_cleanup').clean_doc(d, 'scotus')   # formatting fixes (PLANS/opinion-text-cleanup.md)
            s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(c['id']) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
            with open(path, 'w', encoding='utf-8', newline='') as fh:
                fh.write(s)
            stats['built'] += 1
            tot += len(s.encode('utf-8'))
            for o in ops:
                for pp in o['p']:
                    for ct in pp[4]:
                        nlinks[ct[2]] += 1
        print(os.path.basename(f), dict(stats), flush=True)
    print('build done', dict(stats), dict(skipped), dict(nlinks), round(tot / 1e6, 1), 'MB new', flush=True)


def do_upload():
    import r2_opinions_sync; r2_opinions_sync.main(['scotus-op'])   # gzipped, to the "opinions" bucket
    r2 = []
    for fn in os.listdir(OUT):
        if fn.endswith('.js'):
            with open(f'{OUT}/{fn}', encoding='utf-8') as fh:
                head = fh.read(200)
            m = re.search(r'window\.OPINIONS\[("(?:[^"\\]|\\.)*")\]=', head)
            r2.append(json.loads(m.group(1)))
    # keep ids already on R2 whose shard is not in this checkout's data/raw/op_r2 (a fresh cache, e.g. the GitHub Actions
    # refresh): an upload only ever adds shards, so the index never loses one
    try:
        s0 = open('docs/data/op-index.js', encoding='utf-8').read()
        r2 = sorted(set(r2) | set(json.loads(s0[s0.index('=') + 1:].rstrip().rstrip(';')).get('r2', [])))
    except (OSError, ValueError):
        r2.sort()
    loc = sorted(local_ids())
    with open('docs/data/op-index.js', 'w', encoding='utf-8', newline='') as f:
        f.write('window.OPINION_INDEX=' + json.dumps({'v': 2, 'ids': loc, 'r2': r2, 'base': BASE}, separators=(',', ':')) + ';')
    print('uploaded', len(r2), 'shards; index has', len(loc), 'local +', len(r2), 'r2', flush=True)


if __name__ == '__main__':
    a = sys.argv
    if '--fetch' in a or '--all' in a:
        do_fetch()
    if '--build' in a or '--all' in a:
        do_build('--force' in a)
    if '--upload' in a or '--all' in a:
        do_upload()
    if len(a) == 1:
        print(__doc__)
