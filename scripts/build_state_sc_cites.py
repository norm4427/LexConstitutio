#!/usr/bin/env python3
"""State court decisions citing each Supreme Court case, for the "State courts" list on case pages (docs/app-citator.js).

Read from site-data/state-court-index: every constitutional decision there lists the Supreme Court cases it cites, as linked in its text.
A state's most-cited decisions come first (cb: later decisions of the same court citing it), its highest court before the others.
Under a clause, a decision that only mentions it is no leading one however often it is cited, so there the order is
log(cb) x how much the Supreme Court cases it cites belong to the clause: the share of state decisions citing a case that are filed
under the clause, less the clause's share of all decisions (Terry for the Fourth Amendment: 0.95 less 0.13).
An intermediate court's decisions count for less than the highest court's.

    python scripts/build_state_sc_cites.py
        -> site-data/sts/n<year>.js      window.STS_N[case id] = decisions citing it         (small: read with the page)
        -> site-data/sts/<year>-<part>.js  window.STS[case id] = [n, {state: [decisions, {decade: decisions}, [[court, year, id, name, cite, cb], ...]]}]
           read when the list is opened; part = the sum of the id's character codes % PARTS
        -> site-data/sts/c-<unit>.js     window.STS_C[unit] = the same record for a clause of the Constitution ("am4", "a1s8c3"): the decisions
           filed under it, each row ending in the score above, for the clause pages (docs/app-clause-hub.js)
Run after build_state_cases.py --collect.
"""
import collections, glob, json, math, os, shutil, sys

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
    by, units, n = *(collections.defaultdict(lambda: collections.defaultdict(list)) for _ in 'ab'), collections.Counter()
    share, joint, seen = collections.Counter(), collections.Counter(), collections.Counter()
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        st = os.path.basename(p)[:-8]
        o = courts[st]
        for e in table(p):
            n['decisions'] += 1
            row = (o.get('level') == 'app', -(e.get('cb') or 0), -int(e['d'][:4]), st, e)
            for u in e.get('k') or []:
                units[u][o['state']].append(row)
                share[u] += 1
                for c in set(e.get('sc') or []):
                    joint[c, u] += 1
            seen.update(set(e.get('sc') or []))
            for c in e.get('sc') or []:
                if c not in year:
                    n['case not on the site'] += 1
                elif int(e['d'][:4]) < int(year[c]):
                    n['too early'] += 1
                else:
                    by[c][o['state']].append(row)
    base = {u: k / n['decisions'] for u, k in share.items()}

    def leading(u, e, app):
        w = sorted((joint[c, u] / seen[c] - base[u] for c in set(e.get('sc') or []) if seen[c] >= 5), reverse=True)[:4]
        return round((60 if app else 100) * math.log(2 + (e.get('cb') or 0)) * sum(x for x in w if x >= 0.25))

    if n['decisions'] < 400000 or len(by) < 15000:
        sys.exit(f'{dict(n)}, {len(by)} cases: too few, nothing written')
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    tot, parts = collections.defaultdict(dict), collections.defaultdict(dict)
    def record(states, u=None):
        rec = {}
        for state, rows in states.items():
            rows = [(r, leading(u, r[4], r[0]) if u else 0) for r in rows]
            rows.sort(key=lambda x: (-x[1], x[0][:4]))
            dec = collections.Counter(r[4]['d'][:3] + '0' for r, _ in rows)
            rec[state] = [len(rows), dict(sorted(dec.items())), [[r[3], int(r[4]['d'][:4]), r[4]['i'], r[4]['n'], r[4].get('c') or '', -r[1], *([w] if u else [])] for r, w in rows[:PER_STATE]]]
        return [sum(x[0] for x in rec.values()), dict(sorted(rec.items(), key=lambda x: -x[1][0]))]

    for c, states in by.items():
        rec = record(states)
        n['pairs'] += rec[0]
        tot[year[c]][c] = rec[0]
        parts[year[c], sum(map(ord, c)) % PARTS][c] = rec
    size = []
    for name, var, T in [*((f'n{y}', 'STS_N', t) for y, t in tot.items()), *((f'{y}-{k}', 'STS', t) for (y, k), t in parts.items()),
                         *((f'c-{u}', 'STS_C', {u: record(states, u)}) for u, states in units.items())]:
        s = f'window.{var}=Object.assign(window.{var}||{{}},' + json.dumps(T, ensure_ascii=False, separators=(',', ':')) + ');'
        open(f'{OUT}/{name}.js', 'w', encoding='utf-8').write(s)
        size.append((len(s) // 1000, name))
    n['cases'], n['clauses'], n['files'], n['MB'] = len(by), len(units), len(size), sum(x[0] for x in size) // 1000
    print(dict(n), 'largest (KB):', sorted(size)[-4:])


if __name__ == '__main__':
    main()
