#!/usr/bin/env python3
"""Who cites a state decision outside its own court: the courts below it, other states, the courts of appeals, the U.S. Supreme Court.

A citation ("661 S.W.2d 497") counts when site-data/state-cites has it, so it names one decision only; parallel citations side by
side count once. Citing decisions are read whether or not they are on the site: one that isn't links to CourtListener. A court's
citations of its own decisions are left to state/cite/ (build_state_cases.py --index), which the page lists beside these.

    python scripts/build_state_cited_by.py --read ST      every decision of the court (data/raw/statecourts/cl/ST) -> data/raw/statecourts/xc/ST.jsonl.gz
    python scripts/build_state_cited_by.py --read-us DIR  Supreme Court opinions (r2:opinions/scotus/op) -> xc/us.jsonl.gz
    python scripts/build_state_cited_by.py --read-ca DIR  courts of appeals opinions (r2:opinions/circuit/op) -> xc/appeals.jsonl.gz
    python scripts/build_state_cited_by.py --build        -> data/raw/state_cited/<st>/<year>-<id % 4>.js for r2:opinions/state/cited/:
        window.STATE_CITED["mo/1983-1"] = {id: [n, {court: decisions}, [[court, year, id, name, cite, mentions, on the site], ...]]}
Runs on GitHub: .github/workflows/state-cited.yml. Run it after build_state_cite_index.py.
"""
import argparse, collections, glob, gzip, json, multiprocessing, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402
from case_names import Names  # noqa: E402
from state_filings import is_filing  # noqa: E402
from build_state_cite_index import OUT as CITES, bucket, table  # noqa: E402

XC = os.path.join(S.ROOT, 'xc')
OUT = 'data/raw/state_cited'
KEEP, PER_COURT = 40, 15          # rows a page lists, and at most this many of one court while others wait
RX = re.compile(r"\b(\d{1,4})[ -]([A-Z][A-Za-z.’' ]{0,22}?(?:\d(?:d|th)\.?)?)[ -](?:No\. )?(\d{1,6})\b(?!\d* ?(?:U\.S\.C|C\.F\.R))(?!\.\d)")
ALIAS = dict(re.findall(r"(\w+): '(\w+)'", re.search(r'const ALIAS = \{(.*?)\};', open('docs/app-state-cites.js', encoding='utf-8').read(), re.S)[1]))
_files, _reps = {}, set()


def target(vol, raw, page):
    """'mo/1983/1619317' or '': the same reading as scan() in docs/app-state-cites.js"""
    rep = re.sub(r'[^a-z0-9]', '', raw.lower())
    rep = ALIAS.get(rep, rep)
    if len(rep) <= 3 and '.' not in raw and not re.match(r'[A-Z]{2}', raw):
        return ''
    if not _reps:
        _reps.update(f.rsplit('-', 1)[0] for f in os.listdir(CITES))
    if rep not in _reps:
        return ''
    k = f'{rep}-{bucket(int(vol))}'
    if k not in _files:
        p = f'{CITES}/{k}.js'
        _files[k] = table(p) if os.path.exists(p) else {}
    return _files[k].get(f'{int(vol)}|{int(page)}', '')


def cited(texts):
    """{decision: mentions} for the texts of one decision"""
    out = collections.Counter()
    for t in texts:
        i, last, end = 0, '', -99
        while True:
            m = RX.search(t, i)
            if not m:
                break
            to = target(m[1], m[2], m[3])
            if not to:
                i = m.end(1)                         # "in 1983, 661 S.W.2d 497": the citation may start at a later number
                continue
            if not (to == last and m.start() - end < 40):
                out[to] += 1
            last, end, i = to, m.end(), m.end()
    return out


def write(name, rows):
    os.makedirs(XC, exist_ok=True)
    n = 0
    with gzip.open(os.path.join(XC, name + '.jsonl.gz'), 'wt', encoding='utf-8') as f:
        for r in rows:
            if r and r[5]:
                n += 1
                f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{name}: {n} decisions cite a state decision on the site', flush=True)


def state_file(a):
    st, p = a
    out = []
    for r in S.read_cases(p):
        c = cited(S.bc().clean_text(o.get('text') or '') for o in r['ops'])
        c = {k: n for k, n in c.items() if not k.startswith(st + '/')}
        if c:
            out.append([st, str(r['id']), r.get('date') or '', S.short_name(r.get('name') or ''), r.get('cite') or '', c])
    return out


def read_state(st):
    with multiprocessing.Pool() as pool:
        for rows in pool.imap_unordered(state_file, [(st, p) for p in S.case_files(st)]):
            yield from rows


def op_texts(path):
    d = json.loads(re.search(r'\]=(\{.*\});?\s*$', open(path, encoding='utf-8').read(), re.S)[1])
    return [' '.join(p[0] for p in o.get('p') or [] if p and isinstance(p[0], str)) for o in d.get('ops') or []]


def us_one(a):
    path, (i, name, cite, year) = a
    return ['us', i, str(year), name, cite, dict(cited(op_texts(path)))]


def ca_one(a):
    path, (ct, e) = a
    return [ct, str(e['i']), e.get('d') or '', e['n'], e.get('c') or '', dict(cited(op_texts(path)))]


def read_us(d):
    s = open('docs/data/caseindex.js', encoding='utf-8').read()
    rows = json.loads(s[s.index('={') + 1:].rstrip().rstrip(';'))['n']
    by = {r[0].replace('/', '_'): r[:4] for r in rows}
    jobs = [(p, by[k]) for p in glob.glob(d + '/**/*.js', recursive=True) for k in [os.path.relpath(p, d)[:-3].replace('/', '_')] if k in by]
    print(len(jobs), 'Supreme Court opinions of', len(rows), 'cases')
    assert len(jobs) > 25000
    with multiprocessing.Pool() as pool:
        write('us', pool.imap_unordered(us_one, jobs, chunksize=50))


def read_ca(d):
    jobs = []
    for p in glob.glob('docs/data/circuit-index/ca*.js'):
        ct = os.path.basename(p).split('-')[0]
        for e in table(p):
            f = f"{d}/{ct}/{(e.get('d') or '')[:4]}/{e['i']}.js"
            if os.path.exists(f):
                jobs.append((f, (ct, e)))
    print(len(jobs), 'appeals decisions')
    assert len(jobs) > 90000
    with multiprocessing.Pool() as pool:
        write('appeals', pool.imap_unordered(ca_one, jobs, chunksize=50))


def pick(rows, con):
    """The rows a page lists: the Supreme Court, then the courts of appeals and constitutional decisions, by mentions and date; no court fills the list alone"""
    rows.sort(key=lambda r: (r[0] != 'us', not (r[6] or r[0].startswith('ca') and r[0] in con), -r[5], -int(r[1] or 0)))
    n, first, rest = collections.Counter(), [], []
    for r in rows:
        n[r[0]] += 1
        (first if n[r[0]] <= PER_COURT else rest).append(r)
    return (first + rest)[:KEEP]


def do_build():
    at, moved = {}, {}
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        st = os.path.basename(p)[:-8]
        for e in table(p):
            at[st, str(e['i'])] = (e['d'][:4], e['n'], e.get('c') or '')
    for p in glob.glob(os.path.join(S.MOVED, '*.js')):
        st = os.path.basename(p)[:-3]
        moved.update({(st, a): b.split('/')[1] for a, b in table(p).items()})
    N = Names(e[1] for e in at.values())
    files = sorted(glob.glob(os.path.join(XC, '**', '*.jsonl.gz'), recursive=True))
    circ = {f'ca{i}' for i in range(1, 12)} | {'cadc', 'cafc'}
    by, seen, n = collections.defaultdict(list), set(), collections.Counter()
    for p in files:
        for line in gzip.open(p, 'rt', encoding='utf-8'):
            ct, i, d, name, cite, c = json.loads(line)
            here, y = 1, d[:4]
            if is_filing(ct, i):
                continue
            if ct != 'us' and ct not in circ:
                i = moved.get((ct, i), i)
                e = at.get((ct, i))
                here = int(bool(e))
                if e:
                    y, name, cite = e
                else:
                    name = N.fix(name)
            one = (ct, i) if here else (ct, name.lower(), d)
            if one in seen:                          # a second copy of the same decision
                n['second copies'] += 1
                continue
            seen.add(one)
            n['citing decisions'] += 1
            for to, k in c.items():
                ty = to.split('/')[1]
                if y and int(y) < int(ty):           # cited before it was decided: the citation is misread
                    n['too early'] += 1
                    continue
                by[to].append((ct, y, i, name, cite, k, here))
    if len(files) < 100 or len(by) < 100000:
        sys.exit(f'{len(files)} courts, {len(by)} cited decisions: too few, nothing written')
    out = collections.defaultdict(dict)
    for to, rows in by.items():
        st, y, i = to.split('/')
        cts = collections.Counter(r[0] for r in rows)
        out[f'{st}/{y}-{int(i) % 4}'][i] = [len(rows), dict(cts.most_common()), pick(rows, circ)]
        n['pairs'] += len(rows)
    shutil.rmtree(OUT, ignore_errors=True)
    size = []
    for k, t in out.items():
        p = f'{OUT}/{k}.js'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        s = f'window.STATE_CITED=window.STATE_CITED||{{}};window.STATE_CITED["{k}"]=' + json.dumps(t, ensure_ascii=False, separators=(',', ':')) + ';'
        open(p, 'w', encoding='utf-8').write(s)
        size.append(len(s))
    n['cited decisions'], n['files'], n['MB'], n['largest KB'] = len(by), len(out), sum(size) // 10**6, max(size) // 1000
    print(dict(n))
    with open('docs/data/state-cited-meta.js', 'w', encoding='utf-8') as f:
        f.write('window.STATE_CITED_META=' + json.dumps({'cited': len(by), 'citing': n['citing decisions'], 'pairs': n['pairs']}) + ';')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--read')
    a.add_argument('--read-us')
    a.add_argument('--read-ca')
    a.add_argument('--build', action='store_true')
    a = a.parse_args()
    if a.read:
        write(a.read, read_state(a.read))
    if a.read_us:
        read_us(a.read_us)
    if a.read_ca:
        read_ca(a.read_ca)
    if a.build:
        do_build()


if __name__ == '__main__':
    main()
