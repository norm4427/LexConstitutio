"""Opinion-author forecast for argued cases of the current Term: docs/data/authors.js (window.AUTHORS).

The Court spreads majority opinions evenly within each sitting: a justice who has already written for the Court from a sitting
seldom writes a second before every colleague has one (when a sitting has more than nine cases some justices write two).
For each argued, undecided case this script gives each justice a weight

    P(justice in the majority) x (1 if the justice has written fewer than q majority opinions from the sitting, else eps)

and normalizes the weights over the nine justices. q = ceil(cases argued in the sitting / 9). eps is fitted on past Terms.

P(justice in the majority) comes from the site's vote model (docs/data/models.js): each justice's chance of voting to reverse
(p) and the chance the Court reverses (R). Votes on the Court move together, so the script takes the most correlated
reading those two numbers allow: a justice with p <= R votes to reverse only when the Court reverses (with chance p/R then),
and a justice with p > R always does then and sometimes dissents from an affirmance. That gives
    P(in majority) = R * min(1, p/R) + (1 - R) * (1 - max(0, (p - R) / (1 - R))).

Backtest (Supreme Court Database, justice-centered, signed opinions of the Court in argued cases): sittings are runs of argument
dates with gaps under 12 days; cases are taken in order of decision. Given the actual majority (so only the even-spread rule is
tested), the rule is compared with a uniform pick among the majority. eps is chosen on the fit Terms and scored on the test
Terms. Output keeps the backtest numbers for the page.

Inputs: data/raw/scdb/csv/SCDB_2026_01_justiceCentered_Citation.csv, docs/data/{docket,models,votes,justices}.js.
Run from the repo root:  python scripts/build_author_forecast.py   (also safe to rerun daily; output changes only with data)
"""
import csv, datetime, itertools, json, math, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCDB = os.path.join(ROOT, 'data', 'raw', 'scdb', 'csv', 'SCDB_2026_01_justiceCentered_Citation.csv')
OUT = os.path.join(ROOT, 'docs', 'data', 'authors.js')
FIT, TEST = (2005, 2014), (2015, 2030)
GAP = 12


def load_js(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def day(s):
    for fmt in ('%m/%d/%Y', '%Y-%m-%d'):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def sittings(dates):
    """Split sorted argument dates into sittings (runs with gaps under GAP days). Returns {date: sitting index}."""
    out, k, prev = {}, 0, None
    for d in sorted(set(dates)):
        if prev and (d - prev).days >= GAP:
            k += 1
        out[d] = k
        prev = d
    return out


def weights(maj, written, q, eps):
    """maj: {justice: P(in majority)}; written: {justice: opinions from this sitting so far}."""
    w = {j: p * (1.0 if written.get(j, 0) < q else eps) for j, p in maj.items()}
    s = sum(w.values())
    return {j: (v / s if s else 0) for j, v in w.items()}


# ------------------------------------------------------------------ backtest
def scdb_cases():
    cases = {}
    with open(SCDB, encoding='latin-1') as f:
        for r in csv.DictReader(f):
            t = int(r['term'])
            if t < FIT[0] or r['decisionType'] not in ('1', '7'):
                continue
            arg = day(r['dateRearg'] or r['dateArgument'] or '')
            dec = day(r['dateDecision'] or '')
            if not arg or not dec:
                continue
            c = cases.setdefault(r['caseId'], {'t': t, 'arg': arg, 'dec': dec, 'w': r['majOpinWriter'], 'maj': set(), 'all': set()})
            if r['justice']:
                c['all'].add(r['justice'])
                if r['majority'] == '2':
                    c['maj'].add(r['justice'])
    return [c for c in cases.values() if c['w'] and c['w'] in c['maj']]


def backtest(cases, eps, terms):
    by = defaultdict(list)
    for c in cases:
        if terms[0] <= c['t'] <= terms[1]:
            by[c['t']].append(c)
    n = hit_u = hit_n = 0
    ll_u = ll_n = pa_u = pa_n = 0.0
    last = [0, 0, 0]     # cases where only one majority justice had not yet written: count, hits by the rule, hits uniform
    for t, cs in by.items():
        sm = sittings([c['arg'] for c in cs])
        groups = defaultdict(list)
        for c in cs:
            groups[sm[c['arg']]].append(c)
        for g in groups.values():
            q = math.ceil(len(g) / 9)
            written = defaultdict(int)
            for dec, same in itertools.groupby(sorted(g, key=lambda c: c['dec']), key=lambda c: c['dec']):
                same = list(same)
                for c in same:          # same-day decisions are scored before any of them counts as written
                    maj = {j: 1.0 for j in c['maj']}
                    pu = 1 / len(maj)
                    pn = weights(maj, written, q, eps)
                    a = c['w']
                    n += 1
                    pa_u += pu
                    pa_n += pn[a]
                    ll_u += math.log(pu)
                    ll_n += math.log(max(pn[a], 1e-9))
                    top = max(pn.values())
                    tops = [j for j, v in pn.items() if v == top]
                    hit_n += (a in tops) / len(tops)
                    hit_u += pu
                    free = [j for j in c['maj'] if written.get(j, 0) < q]
                    if len(free) == 1:
                        last[0] += 1
                        last[1] += a == free[0]
                        last[2] += pu
                for c in same:
                    written[c['w']] += 1
    return {'n': n, 'top': hit_n / n, 'topUniform': hit_u / n, 'pAuthor': pa_n / n, 'pAuthorUniform': pa_u / n,
            'll': ll_n / n, 'llUniform': ll_u / n, 'oneLeft': last[0], 'oneLeftHit': (last[1] / last[0]) if last[0] else None,
            'oneLeftUniform': (last[2] / last[0]) if last[0] else None, 'terms': [min(by), max(by)]}


# ------------------------------------------------------------------ current Term
def p_majority(p, R):
    a = min(1.0, p / R) if R > 0 else 0.0
    b = max(0.0, (p - R) / (1 - R)) if R < 1 else 0.0
    return R * a + (1 - R) * (1 - b)


def main():
    cases = scdb_cases()
    grid = [0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3, 0.5, 1.0]
    fit = {e: backtest(cases, e, FIT)['ll'] for e in grid}
    eps = max(fit, key=fit.get)
    bt = backtest(cases, eps, TEST)
    print('eps', eps, 'fit log lik', {e: round(v, 4) for e, v in fit.items()})
    print('test', json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in bt.items()}))

    D, M, V, J = load_js('docket.js'), load_js('models.js'), load_js('votes.js'), load_js('justices.js')
    term = int(D['term'])
    names = {j['id']: (j.get('last') or j['name']) for j in J['justices']}
    vslug = [x[1] for x in V['j']]
    mcase = {c['d']: c for c in M['cases']}
    pred = {jid: {r[0]: r[1] for r in (M['j'][jid].get('pred') or [])} for jid in M['order']}
    scases = {c['d']: c for c in load_js('scotus.js')['cases'] if str(c.get('t')) == str(term)}
    dk = {c['d']: c for c in D['cases']}
    today = datetime.date.today().isoformat()
    out_s = []
    for s in D['sittings']:
        ds = [(d['date'], x) for d in s['days'] for x in d['cases']]
        q = math.ceil(len(ds) / 9)
        written, done, pending = defaultdict(int), [], []
        for date, d in ds:
            v = V['c'].get(f'{term}/{d}')
            au = [vslug[i] for i, f in (v[2] if v else []) if f == 1]
            if au:
                written[au[0]] += 1
                done.append({'d': d, 'n': (scases.get(d) or dk.get(d) or {}).get('n', d), 'a': au[0]})
            elif (scases.get(d) or {}).get('dec'):
                done.append({'d': d, 'n': scases[d].get('n', d), 'a': None})     # per curiam or not yet in votes.js
            else:
                pending.append((date, d))
        rows = []
        for date, d in pending:
            c = mcase.get(d)
            if not c or c.get('pRev') is None:
                continue
            maj = {jid: p_majority(pred[jid].get(c['id'], 0.5), c['pRev']) for jid in M['order']}
            w = weights(maj, written, q, eps)
            rows.append({'d': d, 'id': c['id'], 'n': c['n'], 'argued': date, 'past': date <= today,
                         'p': sorted([[jid, round(v, 3)] for jid, v in w.items()], key=lambda x: -x[1])})
        out_s.append({'label': s['label'], 'n': len(ds), 'q': q, 'done': done,
                      'left': [j for j in M['order'] if written.get(j, 0) < q], 'cases': rows})
    out = {'term': term, 'generated': today, 'eps': eps, 'backtest': bt, 'names': names, 'order': M['order'], 'sittings': out_s,
           'src': 'Supreme Court Database (Spaeth et al.), Version 2026 Release 01, for the backtest; the Court’s opinions for this Term’s authors; the site’s vote model'}
    open(OUT, 'w', encoding='utf-8', newline='\n').write('window.AUTHORS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    for s in out_s:
        print(s['label'], 'n', s['n'], 'done', [(x['d'], x['a']) for x in s['done']], 'left', len(s['left']))
        for r in s['cases'][:3]:
            print('  ', r['d'], r['n'][:40], [(names.get(j, j), p) for j, p in r['p'][:3]])


if __name__ == '__main__':
    sys.exit(main())
