"""How later courts describe a decision, in the parentheticals of their own citations ("holding that ...").

  python scripts/build_parentheticals.py --extract   (GitHub Actions, parentheticals.yml) one pass over CourtListener's public bulk files
                                      (Free Law Project; opinions public domain): the parentheticals, and for every opinion they
                                      come from or describe its decision, court, date, name and cites -> data/raw/paren/

  python scripts/build_parentheticals.py --build [--show ID]   from data/raw/paren (the workflow's artifact): site-data/described/<0-511>.js

  python scripts/build_parentheticals.py --circuit-list       (GitHub Actions) the appeals decisions described, data/raw/paren/circuit-files.txt
  python scripts/build_parentheticals.py --circuits DIR       (GitHub Actions) the same for them, from their opinion files in DIR
                                      -> data/raw/paren/points-circuits.json

The dumps are read as they download; no copy is kept. The text of the opinions is not kept either.

What is kept of a decision's descriptions: a sentence that opens with a verb such as "holding" or "explaining"; every quotation in it
found word for word in the decision; its numbers and at least 7 in 10 of its other words there too (a description hung on the wrong
case fails this). Descriptions that say the same are put together, and the one shown is the most typical of its group, from the
highest court. When some of a group say a thing is so and others that it is not, only the larger side is kept.

window.DESCRIBED[<shard>] = {case id: [number of descriptions kept, [[description, decisions saying so, [[court, year, name, cite, link id], ...]], ...]]}
"""
import collections, gzip, json, math, os, re, sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit_bulk as cb  # noqa: E402

RAW = 'data/raw/paren'


def out(name, rows):
    """Rows as a gzipped tab-separated file, under its own name only once complete."""
    p, n = f'{RAW}/{name}.tsv.gz', 0
    with gzip.open(p + '.part', 'wt', compresslevel=6, encoding='utf-8') as f:
        for r in rows:
            f.write('\t'.join(' '.join(str(x or '').split()) for x in r) + '\n')
            n += 1
    os.replace(p + '.part', p)
    cb.log(name, n)


def do_extract():
    os.makedirs(RAW, exist_ok=True)
    want, clusters, dockets, court = set(), {}, set(), {}

    def paren():
        for r in cb.records('parentheticals', ('text', 'score', 'described_opinion_id', 'describing_opinion_id'), True):
            want.update((int(r['described_opinion_id']), int(r['describing_opinion_id'])))
            yield r['described_opinion_id'], r['describing_opinion_id'], r['score'][:5], r['text']
    out('paren', paren())

    def ops():
        n = 0
        for r in cb.records('opinions', ('id', 'cluster_id', 'type'), True):
            n += 1
            if n % 1000000 == 0:
                cb.log(n, 'opinions read')
            if int(r['id']) in want:
                clusters[int(r['cluster_id'])] = None
                yield r['id'], r['cluster_id'], r['type']
    out('opinions', ops())
    want.clear()
    for r in cb.records('opinion-clusters', ('id', 'docket_id', 'precedential_status', 'date_filed', 'case_name'), True):
        if int(r['id']) in clusters:
            clusters[int(r['id'])] = (int(r['docket_id']), r['date_filed'], r['precedential_status'], r['case_name'])
            dockets.add(int(r['docket_id']))
    cb.log('clusters', len(clusters))
    for r in cb.records('dockets', ('id', 'court_id'), True):
        if int(r['id']) in dockets:
            court[int(r['id'])] = r['court_id']
    out('clusters', ((k, court.get(v[0], '')) + v[1:] for k, v in clusters.items() if v))
    out('cites', ((r['cluster_id'], r['volume'], r['reporter'], r['page']) for r in
                  cb.records('citations', ('cluster_id', 'volume', 'reporter', 'page'), True) if int(r['cluster_id']) in clusters))



# ---------------------------------------------------------------- build

VERBS = ('holding|concluding|explaining|recognizing|finding|rejecting|observing|reasoning|declaring|upholding|striking down|invalidating|'
         'deciding|ruling|stating|noting|describing|construing|interpreting|requiring|applying|declining|refusing|affirming|reversing|'
         'establishing|articulating|adopting|permitting|allowing|limiting|clarifying|extending|emphasizing|setting forth|vacating')
OPENS = re.compile(rf'^(?:{VERBS})\b', re.I)
STOP = set(('the a an of to in on for and or that by with as is are was were be been at from its it this these those his her their he she they '
            'which who whom not no nor never when where whether if than then there such any all may must can could would should will shall '
            'has have had do does did but under upon into only also so because while court courts supreme case held one other').split())
NEG = re.compile(r"\b(?:not|no|never|cannot|nor|neither|without|un(?:constitutional|lawful|reasonable)|invalid|\w+n[’']t|violat\w+)\b", re.I)
SHARDS, MOST, SHOW, LONG = 512, 40, 10, 330
_G = {}


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower().replace('’', "'").replace("'s ", ' ')).strip()


def stem(w):
    return re.sub(r'(?:ations?|ments?|ingly|edly|ings?|ies|ied|ers?|ors?|ally|ly|ed|es|s|al|e|y)$', '', w) if len(w) > 4 else w


def content(s):
    return [stem(w) for w in norm(s).split() if w not in STOP and not w.isdigit() and len(w) > 1]


def tidy(t):
    """The description ready to print, or '' when it isn't a whole, clean sentence."""
    t = ' '.join(t.replace('``', '“').replace("''", '”').split())
    t = re.sub(r'(?:\s*\((?:[^()]*(?:omitted|added|cleaned up|original|per curiam)[^()]*)\))+\s*$', '', t).rstrip(' .;,')
    if '"' in t:                             # straight quotation marks: opening and closing in turn
        n = iter(range(999))
        t = re.sub('"', lambda m: '“”'[next(n) % 2], t)
    t = re.sub(r"(?<=\w)'(?=\w)|(?<=s)'(?= )", '’', t).replace(' ”', '”').replace('“ ', '“')
    t = re.sub(r'^(\w+) (?:also|further|instead|likewise|similarly|additionally),? ', r'\1 ', t)
    if not (45 <= len(t) <= LONG) or not OPENS.match(t) or t.count('“') != t.count('”') or t.count('(') != t.count(')') or t.count('[') != t.count(']'):
        return ''
    if re.search(r'[a-z]- [a-z]|\b(?:quoting|citing|internal quotation|id\.|supra|infra)\b|[\^~<>|\\©®■□•{}_=*]|\?\?| [,.;]|\.\.\.$|…$|\b(?:the|of|and|to|a|that|in|is)$', t, re.I):
        return ''
    if re.search(r'\b\d+ (?:U\.|S\.|F\.)', t):
        return ''
    return t[0].upper() + (t[1:-2] + '.”' if t.endswith('.”') else t[1:-1] + '.”' if t.endswith('”') else t[1:] + '.')


def supported(t, text, stems):
    """The description's quotations, numbers and words are the decision's own."""
    for q in re.findall(r'“([^”]*)”', t):
        for piece in re.split(r'\[[^\]]*\]|\. ?\. ?\.(?: ?\.)?|…', q):
            n = norm(piece)
            if n and (' ' + n + ' ') not in text and not (len(n.split()) < 3 and n in text):
                return False
    if any(d not in text for d in re.findall(r'\d+', t)):
        return False
    if any(f' {d} {w.lower()} ' not in text for d, w in re.findall(r'(?<=[A-Za-z] )(\d{1,2}) ([A-Za-z]+)\b', t)):      # a line number of the page
        return False
    if any(a + b in stems or stem(a + b) in stems for a, b in re.findall(r'\b([a-z]{2,})-([a-z]{2,})\b', t)):        # "corpo-rator", broken at a line's end
        return False
    w = content(OPENS.sub('', t))
    return len(set(w)) >= 4 and sum(x in stems for x in w) / len(w) >= .7


def rank(court):
    return _G['rank'].get(court, 0)


def group(rows):
    """rows: [(text, describing cluster, court rank, score)] -> groups, largest first: [(rows of the kept side, best row)]."""
    uniq = {}
    for r in rows:
        uniq.setdefault(norm(r[0]), []).append(r)
    items = sorted(uniq.values(), key=lambda v: (-len(v), -max(r[2] for r in v), -v[0][3]))[:1500]
    toks = [set(content(OPENS.sub('', v[0][0]))) for v in items]
    df = collections.Counter(w for t in toks for w in t)
    idf = {w: math.log(1 + (len(items) + 1) / (n + .5)) for w, n in df.items()}
    size = [math.sqrt(sum(idf[w] ** 2 for w in t)) or 1 for t in toks]
    heads, groups, where = [], [], collections.defaultdict(list)
    for i, t in enumerate(toks):
        hit = collections.Counter()
        for w in t:
            for g in where[w]:
                hit[g] += idf[w] ** 2
        best = max(((v / (size[i] * size[heads[g]]), g) for g, v in hit.items()), default=(0, 0))
        if best[0] >= .43:
            groups[best[1]].append(i)
        else:
            for w in t:
                where[w].append(len(heads))
            heads.append(i)
            groups.append([i])
    out = []
    for g in groups:
        sides = collections.defaultdict(list)
        for i in g:
            sides[bool(NEG.search(items[i][0][0]))].append(i)
        side = max(sides.values(), key=lambda s: sum(len(items[i]) for i in s))
        mem = collections.Counter(w for i in side for w in toks[i] for _ in items[i])
        total = sum(len(items[i]) for i in side)
        typical = lambda i: sum(mem[w] * idf[w] for w in toks[i]) / total / size[i]  # noqa: E731
        top = max(side, key=lambda i: typical(i) * (1 + .15 * max(r[2] for r in items[i])) * (1 if len(items[i][0][0]) < 230 else .85))
        out.append(([r for i in side for r in items[i]], max(items[top], key=lambda r: r[2])))
    # a group's weight: the decisions in it, and the courts they come from
    return sorted(out, key=lambda g: -sum({r[1]: 1 + r[2] for r in g[0]}.values()))


def one(job):
    cid, path, rows = job
    import build_case_passages as P
    d = P.load_op(path)[1]
    text = ' ' + norm(' '.join(p[0] for o in d['ops'] for p in list(o['p']) + [x if isinstance(x, list) else [x] for x in fn_text(o)])) + ' '
    stems = {stem(w) for w in set(text.split())}
    good, seen = [], set()
    for t, by, score in rows:
        t = tidy(t)
        if t and (by, norm(t)) not in seen and supported(t, text, stems):
            seen.add((by, norm(t)))
            c = _G['clusters'].get(by)
            good.append((t, by, rank(c[0]) if c else 0, score))
    out = []
    for mem, best in group(good) if good else []:
        srcs = {r[1]: r for r in sorted(mem, key=lambda r: r[2])}
        if len(srcs) == 1 and len(rows) > 30 and best[2] < 2:
            continue
        rest = sorted((k for k in srcs if k != best[1]), key=lambda k: (-srcs[k][2], -int((_G['clusters'].get(k) or ('', '0'))[1][:4] or 0)))
        out.append([best[0], len(srcs), [source(k) for k in [best[1]] + rest[:3]]])
        if len(out) == MOST:
            break
    return cid, len(good), out


def fn_text(o):
    fn = o.get('fn') or []
    return [str(x) for x in (fn.values() if isinstance(fn, dict) else fn)]


def source(k):
    c = _G['clusters'].get(k)
    return [_G['courts'].get(c[0], c[0]), int(c[1][:4] or 0), c[3], _G['cites'].get(k, ''), _G['link'].get(k, k)] if c else ['', 0, '', '', k]


def table(name):
    with gzip.open(f'{RAW}/{name}.tsv.gz', 'rt', encoding='utf-8') as f:
        for line in f:
            yield line.rstrip('\n').split('\t')


def load():
    """The names behind the ids: courts (CourtListener's courts file), decisions, their cites, and the site's page for each."""
    import build_case_passages as P
    jur, name = {}, {}
    for r in cb.records('courts', ('id', 'citation_string', 'short_name', 'jurisdiction'), True):
        jur[r['id']], name[r['id']] = r['jurisdiction'], r['citation_string'] or r['short_name']
    name['scotus'] = 'U.S.'
    _G['courts'] = name
    _G['rank'] = {k: 3 if k == 'scotus' else 2 if j == 'F' else 1 if j == 'S' else 0 for k, j in jur.items()}
    _G['clusters'] = {r[0]: r[1:] for r in table('clusters')}
    cites = collections.defaultdict(list)
    for c, v, rep, pg in table('cites'):
        cites[c].append(f'{v} {rep} {pg}')
    first = ('U.S.', 'S. Ct.', 'F.4th', 'F.3d', 'F.2d', 'F. Supp. 3d', 'F. Supp. 2d', 'F. Supp.')
    order = lambda x: next((i for i, k in enumerate(first) if re.fullmatch(r'\d+ ' + re.escape(k) + r' \d+', x)), 50 + ('LEXIS' in x or ' WL ' in x))  # noqa: E731
    _G['cites'] = {k: min(v, key=order) for k, v in cites.items()}
    # the site's Supreme Court cases, by U.S. or S. Ct. cite and a shared name; a second case on one page is never meant by its cite
    S = P.load_js('docs/data/scotus-lite.js')['cols']
    at = {}
    for i, n, c, u, dup in zip(S['id'], S['n'], S['cit'], S['citUS'], S['sp']):
        for x in (c, u):
            if x and not dup:
                at.setdefault(x, (i, set(content(n))))
    link = {}
    for k, c in _G['clusters'].items():
        if c[0] == 'scotus':
            hit = next((at[x] for x in cites.get(k, ()) if x in at), None)
            if hit and hit[1] & set(content(c[3])):
                link[k] = hit[0]
    _G['link'] = link


def circuit_ids():
    """{cluster id: 'court/year'} of the appeals decisions the site has a page for."""
    out = {}
    for f in os.listdir('docs/data/circuit-index'):
        m = re.fullmatch(r'(\w+)-(\d{4})\.js', f)
        if m:
            t = open('docs/data/circuit-index/' + f, encoding='utf-8').read()
            for r in json.loads(t[t.index(']=[') + 2:].rstrip().rstrip(';')):
                out[str(r['i'])] = f'{m.group(1)}/{m.group(2)}'
    return out


def shard(cid):
    """Same sum as pageShard() in docs/app-opinion.js and docs/app-described.js."""
    h = 0
    for ch in cid:
        h = (h * 31 + ord(ch)) % 65521
    return h % SHARDS


def write(folder, var, data):
    os.makedirs(folder, exist_ok=True)
    shards = collections.defaultdict(dict)
    for cid in sorted(data):
        shards[shard(cid)][cid] = data[cid]
    for n in range(SHARDS):
        with open(f'{folder}/{n}.js', 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'window.{var}=window.{var}||{{}};window.{var}[{n}]=' + json.dumps(shards.get(n, {}), ensure_ascii=False, separators=(',', ':')) + ';')


def described(circuits):
    """{decision: [(description, describing cluster, score)]} for the site's Supreme Court cases, or its appeals decisions."""
    load()
    circ = circuit_ids()
    _G['link'].update({k: f'{v}/{k}' for k, v in circ.items() if k in _G['clusters']})
    cl = {r[0]: r[1] for r in table('opinions')}
    rows = collections.defaultdict(list)
    for to, by, score, text in table('paren'):
        a, b = cl.get(to), cl.get(by)
        if a in _G['link'] and (a in circ) == circuits and b and a != b and OPENS.match(text):
            rows[_G['link'][a]].append((text, b, float(score or 0)))
    return rows


def do_circuits(where, only_list):
    rows = described(True)
    if only_list:
        with open(RAW + '/circuit-files.txt', 'w', encoding='utf-8') as f:
            f.writelines(k + '.js\n' for k in sorted(rows))
        return print(f'{len(rows):,} appeals decisions described, {sum(map(len, rows.values())):,} descriptions')
    jobs = [(i, f'{where}/{i}.js', v) for i, v in rows.items() if os.path.exists(f'{where}/{i}.js')]
    with Pool() as p:
        got = {i: [n, out] for i, n, out in p.imap_unordered(one, sorted(jobs, key=lambda j: -len(j[2])), 32) if out}
    with open(RAW + '/points-circuits.json', 'w', encoding='utf-8') as f:
        json.dump(got, f, ensure_ascii=False)
    print(f'{len(jobs):,} of {len(rows):,} with text; {len(got):,} decisions, {sum(len(v[1]) for v in got.values()):,} descriptions, {sum(v[0] for v in got.values()):,} kept')


def do_build(show=''):
    rows = described(False)
    path = lambda i: next((d + i.replace('/', '_') + '.js' for d in ('docs/data/op/', 'data/raw/op_cache/')  # noqa: E731
                           if os.path.exists(d + i.replace('/', '_') + '.js')), None)
    jobs = [(i, path(i), v) for i, v in rows.items() if path(i) and (not show or i == show)]
    if show:
        for i, n, out in map(one, jobs):
            print(i, n, *(json.dumps(x, ensure_ascii=False) for x in out), sep='\n')
        return
    with Pool() as p:
        got = {i: [n, out] for i, n, out in p.imap_unordered(one, sorted(jobs, key=lambda j: -len(j[2])), 8) if out}
    with open(RAW + '/points.json', 'w', encoding='utf-8') as f:             # all of them, for scripts/build_points_index.py
        json.dump(got, f, ensure_ascii=False)
    write('site-data/described', 'DESCRIBED', {i: [n, out[:SHOW]] for i, (n, out) in got.items()})
    print(f'{len(got):,} decisions, {sum(len(v[1]) for v in got.values()):,} descriptions shown of {sum(v[0] for v in got.values()):,} kept and {sum(map(len, rows.values())):,} read')


if __name__ == '__main__':
    if '--extract' in sys.argv:
        do_extract()
    elif '--circuit-list' in sys.argv or '--circuits' in sys.argv:
        do_circuits(sys.argv[-1], '--circuit-list' in sys.argv)
    elif '--build' in sys.argv:
        do_build(sys.argv[sys.argv.index('--show') + 1] if '--show' in sys.argv else '')
    else:
        sys.exit(__doc__)
