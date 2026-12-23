#!/usr/bin/env python3
"""State court decisions citing each Supreme Court case, for the "State courts" list on case pages (docs/app-citator.js).

Read from site-data/state-court-index: every constitutional decision there lists the Supreme Court cases it cites, as linked in its text.
A state's most-cited decisions come first (cb: later decisions of the same court citing it), its highest court before the others.

    python scripts/build_state_sc_cites.py
        -> site-data/sts/n<year>.js      window.STS_N[case id] = decisions citing it         (small: read with the page)
        -> site-data/sts/<year>-<part>.js  window.STS[case id] = [n, {state: [decisions, {decade: decisions}, [[court, year, id, name, cite, cb], ...]]}]
           read when the list is opened; part = the sum of the id's character codes % PARTS
Run after build_state_cases.py --collect.
"""
import collections, glob, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402
from build_state_cite_index import table  # noqa: E402

OUT = 'site-data/sts'
PER_STATE = 20
PARTS = 8                                    # keep equal to STS_PARTS in docs/app-citator.js


def main():
    s = open('docs/data/caseindex.js', encoding='utf-8').read()
    year = {r[0]: r[3] for r in json.loads(s[s.index('={') + 1:].rstrip().rstrip(';'))['n']}
    courts = json.loads(open('docs/data/state-courts.js', encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))['courts']
    by, n = collections.defaultdict(lambda: collections.defaultdict(list)), collections.Counter()
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        st = os.path.basename(p)[:-8]
        o = courts[st]
        for e in table(p):
            n['decisions'] += 1
            for c in e.get('sc') or []:
                if c not in year:
                    n['case not on the site'] += 1
                elif int(e['d'][:4]) < int(year[c]):
                    n['too early'] += 1
                else:
                    by[c][o['state']].append((o.get('level') == 'app', -(e.get('cb') or 0), -int(e['d'][:4]), st, e))
    if n['decisions'] < 400000 or len(by) < 15000:
        sys.exit(f'{dict(n)}, {len(by)} cases: too few, nothing written')
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    tot, parts = collections.defaultdict(dict), collections.defaultdict(dict)
    for c, states in by.items():
        rec = {}
        for state, rows in states.items():
            rows.sort(key=lambda r: r[:4])
            dec = collections.Counter(r[4]['d'][:3] + '0' for r in rows)
            rec[state] = [len(rows), dict(sorted(dec.items())), [[r[3], int(r[4]['d'][:4]), r[4]['i'], r[4]['n'], r[4].get('c') or '', -r[1]] for r in rows[:PER_STATE]]]
        k = sum(x[0] for x in rec.values())
        n['pairs'] += k
        tot[year[c]][c] = k
        parts[year[c], sum(map(ord, c)) % PARTS][c] = [k, dict(sorted(rec.items(), key=lambda x: -x[1][0]))]
    size = []
    for name, var, T in [*((f'n{y}', 'STS_N', t) for y, t in tot.items()), *((f'{y}-{k}', 'STS', t) for (y, k), t in parts.items())]:
        s = f'window.{var}=Object.assign(window.{var}||{{}},' + json.dumps(T, ensure_ascii=False, separators=(',', ':')) + ');'
        open(f'{OUT}/{name}.js', 'w', encoding='utf-8').write(s)
        size.append((len(s) // 1000, name))
    n['cases'], n['files'], n['MB'] = len(by), len(size), sum(x[0] for x in size) // 1000
    print(dict(n), 'largest (KB):', sorted(size)[-4:])


if __name__ == '__main__':
    main()
