#!/usr/bin/env python3
"""Which state decision a reporter citation means: "661 S.W.2d 497" -> the Missouri decision on this site.

Every citation CourtListener gives a decision counts, so a decision is found by its regional cite as well as by its official one.
A page on which two decisions begin names neither, also when only one of them is on the site; those citations are left out.
Used by docs/app-state-cites.js: links in opinions, the search box and Check a brief.

    python scripts/build_state_cite_index.py      # data/raw/statecourts/ct/*.jsonl.gz (build_state_citator.py --read) +
                                                  # site-data/state-court-index, state-court-moved
        -> site-data/state-cites/<reporter>-<bucket>.js      window.STATE_CITES["sw2d-66"] = {"661|497": "mo/1983/1234567"}
        -> docs/data/state-cites.js                             window.STATE_CITE_REPS = {reporter: "ranges of the files there are"}
Run after build_state_cases.py --collect.
"""
import collections, glob, gzip, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402
from state_filings import is_filing  # noqa: E402

OUT = 'site-data/state-cites'
# databases and newspapers, not reporters a reader cites by; and the federal reporters, which name federal decisions
SKIP = re.compile(r'lexis|^wl$|daily|journal|countydrep|fulton|^(?:us|sct|led|led2d|f|f2d|f3d|f4th|fsupp|fsupp2d|fsupp3d|fappx|br|usla|uslw|uslawweek)$|lawwkly|alr')


def table(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[re.search(r'\]=', s).end():].rstrip().rstrip(';'))


def bucket(vol):
    """Ten volumes to a file; a year to a file where the year is the volume ("2010-Ohio-4607")"""
    return vol if vol >= 1500 else vol // 10


def main():
    at, moved = {}, {}
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        st = os.path.basename(p)[:-8]
        for e in table(p):
            at[st, str(e['i'])] = f"{st}/{e['d'][:4]}/{e['i']}"
    for p in glob.glob(os.path.join(S.MOVED, '*.js')):
        st = os.path.basename(p)[:-3]
        moved.update({(st, a): f'{st}/{b}' for a, b in table(p).items()})
    held = collections.defaultdict(set)
    files = glob.glob(os.path.join(S.ROOT, 'ct', '*.jsonl.gz'))
    for p in files:
        st = os.path.basename(p)[:-9]
        for line in gzip.open(p, 'rt', encoding='utf-8'):
            r = json.loads(line)
            if is_filing(st, r[0]):
                continue
            k = st, str(r[0])
            to = at.get(k) or moved.get(k) or (r[1], r[3])       # not on the site: its name and date, so that second copies count once
            for c in r[4]:
                if not SKIP.search(c.split('|')[1]):
                    held[c].add(to)
    out, n = collections.defaultdict(dict), collections.Counter()
    for c, to in held.items():
        ours = [x for x in to if isinstance(x, str)]
        if not ours:
            continue
        if len(to) > 1:
            n['two decisions on the page'] += 1
            continue
        vol, rep, pg = c.split('|')
        out[rep, bucket(int(vol))][f'{vol}|{pg}'] = ours[0]
        n['citations'] += 1
    size = collections.Counter()
    for (rep, _), t in out.items():
        size[rep] += len(t)
    out = {k: t for k, t in out.items() if size[k[0]] >= 30}         # old reporters named after a person: too few to be worth a mistaken link
    if len(files) < 95 or n['citations'] < 400000:
        sys.exit(f"{len(files)} courts, {n['citations']} citations: too few, nothing written")
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    reps = collections.defaultdict(list)
    for (rep, b), t in sorted(out.items()):
        reps[rep].append(b)
        with open(f'{OUT}/{rep}-{b}.js', 'w', encoding='utf-8') as f:
            f.write(f'window.STATE_CITES=window.STATE_CITES||{{}};window.STATE_CITES["{rep}-{b}"]=' + json.dumps(t, separators=(',', ':')) + ';')
    ranges = {}
    for rep, bs in reps.items():
        run = []
        for b in bs:
            if run and run[-1][1] == b - 1:
                run[-1][1] = b
            else:
                run.append([b, b])
        ranges[rep] = ','.join(str(a) if a == z else f'{a}-{z}' for a, z in run)
    with open('docs/data/state-cites.js', 'w', encoding='utf-8') as f:
        f.write('window.STATE_CITE_REPS=' + json.dumps(ranges, separators=(',', ':')) + ';')
    n['files'], n['reporters'] = len(out), len(reps)
    print(dict(n))


if __name__ == '__main__':
    main()
