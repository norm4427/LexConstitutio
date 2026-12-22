"""Which cases every Supreme Court opinion on the site cites, and which cases later opinions cite together.
Feeds "Often cited together" on a case page's Citations tab and the page that compares two cases (docs/app-compare.js).

Reads the opinion text the site shows (docs/data/op/ and the R2 mirror, docs/data/op-index.js), and finds every U.S. Reports
cite (or its old reporter: 1 Cranch 137), full or short ("384 U. S., at 444", read as the case of that volume the opinion has
already cited in full).

Writes docs/data/cited/<xx>.js, 256 files named by the same hash of the case id as docs/data/case/:
  CITED_<xx> = {case id: {c: [ids it cites, most mentioned first], b: [ids of later decisions citing it, newest first],
                          t: [[id, n], ...]}}
  t: cases cited in the same paragraph as this one, n the number of later decisions that do so (two at least), at most 20.
     Ranked by n against how often the other case is cited at all, so that cases cited everywhere don't fill the list.

Also writes data/op_article_ids.json, the articles the opinions link to (for build_article_shortrefs.py).

Run: python scripts/build_cited_together.py [folder of opinion files, or a cache to fill] [--show ID]
(after new opinions are on R2; about 5 minutes the first time)
"""
import collections, concurrent.futures, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_case_shards import N, bucket, load_js
from build_citator import cite_hits, site_cites
from build_citing_parts import fetch

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DATA, OUT = os.path.join(ROOT, 'docs', 'data'), os.path.join(ROOT, 'docs', 'data', 'cited')
ARGS = [a for a in sys.argv[1:] if not a.startswith('--') and sys.argv[sys.argv.index(a) - 1] != '--show']
CACHE = ARGS[0] if ARGS else os.path.join(ROOT, 'data', 'raw', 'op_cache')
SHORT = re.compile(r'\b(\d{1,3}) U\. ?S\.,? (?:\[?at\]?|supra,? at) (\d{1,4})\b')
TOP, LONG = 20, 400        # opinions in one paragraph with more cites than this are lists, not discussion


def fname(cid):
    return cid.replace('/', '_') + '.js'


def read(job):
    """one opinion: (id, [set of cites per paragraph], the law review articles it links to)"""
    cid, path, own = job
    with open(path, encoding='utf-8') as f:
        t = f.read()
    d = json.loads(re.search(r'\]\s*=\s*(\{.*\})\s*;?\s*$', t, re.S).group(1))
    paras, seen, arts = [], collections.defaultdict(list), set()
    for o in d.get('ops') or []:
        for p in (o.get('p') or []) + [q for n in o.get('fn') or [] for q in n[1]]:
            arts |= {x[3] for x in (p[4] if len(p) > 4 else None) or () if x[2] == 'a'}
        for text in [p[0] for p in o.get('p') or []] + [q[0] for n in o.get('fn') or [] for q in n[1]]:
            got = set()
            for _, _, c in cite_hits(text):
                if c != own:
                    got.add(c)
                    if ' U.S. ' in c:                    # "133 S. Ct. 2321" has no short form here
                        v, p = c.split(' U.S. ')
                        seen[v].append(int(p))
            for m in SHORT.finditer(text):
                before = [p for p in seen.get(m.group(1), ()) if p <= int(m.group(2))]
                if before and int(m.group(2)) - max(before) < 300:
                    got.add(f'{m.group(1)} U.S. {max(before)}')
            if got:
                paras.append(sorted(got))
    return cid, paras, arts


def main():
    ix = load_js(os.path.join(DATA, 'op-index.js'))
    local, r2 = set(ix['ids']), set(ix['r2'])
    cases = load_js(os.path.join(DATA, 'scotus.js'))
    cases = cases if isinstance(cases, list) else cases['cases']
    byid = {c['id']: c for c in cases}
    bycite = collections.defaultdict(list)
    for i, cs in site_cites(cases).items():
        for c in cs:
            bycite[c].append(i)
    ids = {}
    for k, v in bycite.items():
        if len(v) > 1:                                   # several orders on one page: only when one of them has an opinion
            v = [i for i in v if i in local or i in r2]
        if len(v) == 1:
            ids[k] = v[0]
    os.makedirs(CACHE, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(24) as ex:
        list(ex.map(lambda i: fetch(ix['base'] + fname(i), os.path.join(CACHE, fname(i))), sorted(r2 - local)))
    jobs = []
    for i in sorted(local | r2):
        p = os.path.join(DATA, 'op', fname(i)) if i in local else os.path.join(CACHE, fname(i))
        if i in byid and os.path.exists(p):
            jobs.append((i, p, byid[i].get('cit')))
    print(len(jobs), 'opinions', flush=True)
    linked = set()
    cites, by, pairs = {}, collections.defaultdict(list), collections.Counter()
    when = lambda i: byid[i].get('dec') or str(byid[i].get('y') or '')
    with concurrent.futures.ProcessPoolExecutor() as ex:
        for cid, paras, arts in ex.map(read, jobs, chunksize=100):
            linked |= arts
            n, together = collections.Counter(), set()
            for p in paras:
                xs = sorted({ids[c] for c in p if c in ids and ids[c] != cid and when(ids[c]) <= when(cid)})
                n.update(xs)
                if len(xs) <= LONG:
                    together.update((a, b) for k, a in enumerate(xs) for b in xs[k + 1:])
            if n:
                cites[cid] = [i for i, _ in sorted(n.items(), key=lambda x: (-x[1], when(x[0]), x[0]))]
            for i in n:
                by[i].append(cid)
            pairs.update(together)
    near = collections.defaultdict(list)
    for (a, b), n in pairs.items():
        if n >= 2:
            near[a].append((b, n))
            near[b].append((a, n))
    shards = {format(i, '02x'): {} for i in range(N)}
    for i in sorted(set(cites) | set(by)):
        rank = sorted(near.get(i, ()), key=lambda x: (-x[1] / (len(by[x[0]]) + 10) ** 0.5, x[0]))[:TOP]
        shards[bucket(i)][i] = {k: v for k, v in (('c', cites.get(i)), ('b', sorted(by.get(i, ()), key=lambda x: (when(x), x), reverse=True)),
                                                  ('t', [list(x) for x in rank])) if v}
    os.makedirs(OUT, exist_ok=True)
    for k, recs in shards.items():
        with open(os.path.join(OUT, k + '.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'window.CITED_{k}=' + json.dumps(recs, separators=(',', ':')) + ';\n')
    with open(os.path.join(ROOT, 'data', 'op_article_ids.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(sorted(linked), f, indent=0)
    print(sum(map(len, cites.values())), 'citations from', len(cites), 'opinions to', len(by), 'cases;',
          f'{sum(os.path.getsize(p) for p in glob.glob(OUT + "/*.js")) / 1e6:.1f} MB')
    if '--show' in sys.argv:
        for i in sys.argv[sys.argv.index('--show') + 1].split(','):
            r = shards[bucket(i)].get(i, {})
            print('\n' + byid[i]['n'], '- cites', len(r.get('c', [])), '- cited by', len(r.get('b', [])))
            print('   ' + '; '.join(f"{byid[j]['n']} ({n})" for j, n in r.get('t', [])[:12]))


if __name__ == '__main__':
    main()
