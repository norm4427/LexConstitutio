"""The site's own ideology scores: yearly ideal points for every justice since the 1946 Term, from Supreme Court Database votes.

Why: the published Martin-Quinn scores stop at the 2021 Term (their 2021 release), so they have no score for Justice Jackson
or for the 2022-2025 Terms. This fits the same kind of model to the same votes and extends it to the latest Term the
Supreme Court Database covers.

Model (a dynamic one-dimensional item-response model in the spirit of Martin & Quinn 2002, fitted by maximum a posteriori
rather than MCMC):
    P(justice j casts the liberal vote in case c, Term t) = logistic(b_c - a_c * x[j, t])
  - votes coded liberal / conservative by the Supreme Court Database's "direction" variable (unspecifiable votes left out);
    cases where every justice voted the same way carry no information about positions and are left out;
  - a_c = exp(alpha_c) > 0 (the coding already points every case the same way), alpha_c ~ N(0, 1), b_c ~ N(0, 2^2);
  - each justice's position moves as a random walk from Term to Term: x[j, first] ~ N(0, 1), x[j, t] - x[j, t-1] ~ N(0, 0.1)
    (the variance Martin & Quinn use);
  - negative = liberal, positive = conservative, as with Martin-Quinn scores.
  Intervals: 95% intervals from the curvature of the posterior at its peak for each justice-Term, holding the case
  parameters at their estimates (narrower than full Bayesian intervals; labelled as approximate).
Check: the correlation with the Martin-Quinn scores over the justice-Terms both cover (1946-2021) is printed and stored.

Inputs: data/raw/scdb/csv/SCDB_2026_01_justiceCentered_Citation.csv; data/raw/mq/justices.csv (Martin-Quinn, 2021 release,
for the check only); docs/data/ratings.js (justice codes -> site ids).
Output: docs/data/ideal.js (window.IDEAL).  Needs numpy and scipy: run with Python 3.10 (Python310), from the repo root:
    python scripts/build_ideal_points.py
"""
import csv, datetime, json, math, os, sys
import numpy as np
from scipy.optimize import minimize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCDB = os.path.join(ROOT, 'data', 'raw', 'scdb', 'csv', 'SCDB_2026_01_justiceCentered_Citation.csv')
MQ = os.path.join(ROOT, 'data', 'raw', 'mq', 'justices.csv')
OUT = os.path.join(ROOT, 'docs', 'data', 'ideal.js')
FIRST = 1946
TAU2 = 0.1


def load_js(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def votes():
    seen, rows = set(), []
    with open(SCDB, encoding='latin-1') as f:
        for r in csv.DictReader(f):
            t = int(r['term'])
            if t < FIRST or r['direction'] not in ('1', '2') or not r['justiceName']:
                continue
            k = (r['caseId'], r['justiceName'])
            if k in seen:          # one vote per justice per case (the first issue)
                continue
            seen.add(k)
            rows.append((r['caseId'], t, r['justiceName'], 1 if r['direction'] == '2' else 0))
    by = {}
    for c, t, j, y in rows:
        by.setdefault(c, []).append((t, j, y))
    keep = [(c, t, j, y) for c, t, j, y in rows if 0 < sum(v[2] for v in by[c]) < len(by[c])]
    return keep


def main():
    V = votes()
    cases = sorted({c for c, *_ in V})
    ci = {c: i for i, c in enumerate(cases)}
    jt = sorted({(j, t) for _, t, j, _ in V})
    jti = {k: i for i, k in enumerate(jt)}
    C = np.array([ci[c] for c, *_ in V])
    X = np.array([jti[(j, t)] for _, t, j, _ in V])
    Y = np.array([y for *_, y in V], dtype=float)
    # random-walk links: consecutive Terms of the same justice
    prev = [(jti[(j, t)], jti[(j, t2)]) for (j, t) in jt for t2 in [t + 1] if (j, t2) in jti]
    P0 = np.array([a for a, _ in prev]); P1 = np.array([b for _, b in prev])
    firsts = np.array([jti[(j, t)] for (j, t) in jt if (j, t - 1) not in jti])
    nC, nX = len(cases), len(jt)
    print(f'{len(V):,} votes, {nC:,} divided cases, {nX} justice-Terms, {len({j for j, _ in jt})} justices')

    # start: x from each justice-Term's conservative share
    share = np.zeros(nX); cnt = np.zeros(nX)
    np.add.at(share, X, 1 - Y); np.add.at(cnt, X, 1)
    x0 = (share / np.maximum(cnt, 1) - 0.5) * 4
    theta0 = np.concatenate([x0, np.zeros(nC), np.zeros(nC)])

    def f(theta):
        x, al, b = theta[:nX], theta[nX:nX + nC], theta[nX + nC:]
        a = np.exp(al)
        eta = b[C] - a[C] * x[X]
        p = 1 / (1 + np.exp(-eta))
        ll = np.sum(Y * eta - np.logaddexp(0, eta))
        r = Y - p                         # d ll / d eta
        gx = np.zeros(nX); np.add.at(gx, X, -r * a[C])
        gal = np.zeros(nC); np.add.at(gal, C, -r * a[C] * x[X])
        gb = np.zeros(nC); np.add.at(gb, C, r)
        d = x[P1] - x[P0]
        lp = -np.sum(d ** 2) / (2 * TAU2) - np.sum(x[firsts] ** 2) / 2 - np.sum(al ** 2) / 2 - np.sum(b ** 2) / 8
        gx_p = np.zeros(nX); np.add.at(gx_p, P1, -d / TAU2); np.add.at(gx_p, P0, d / TAU2); gx_p[firsts] -= x[firsts]
        g = np.concatenate([gx + gx_p, gal - al, gb - b / 4])
        return -(ll + lp), -g

    res = minimize(f, theta0, jac=True, method='L-BFGS-B', options={'maxiter': 3000})
    print('fit:', res.message, 'iterations', res.nit, 'neg log posterior', round(res.fun, 1))
    th = res.x
    x, a, b = th[:nX], np.exp(th[nX:nX + nC]), th[nX + nC:]
    # approximate intervals: curvature in x (likelihood + random-walk prior), case parameters held fixed
    eta = b[C] - a[C] * x[X]; p = 1 / (1 + np.exp(-eta))
    h = np.zeros(nX); np.add.at(h, X, a[C] ** 2 * p * (1 - p))
    np.add.at(h, P0, 1 / TAU2); np.add.at(h, P1, 1 / TAU2); h[firsts] += 1
    se = 1 / np.sqrt(h)

    # orientation and scale check against Martin-Quinn (2021 release)
    mq = {}
    if os.path.exists(MQ):
        with open(MQ, encoding='utf-8-sig') as fh:
            for r in csv.DictReader(fh):
                mq[(r['justiceName'], int(r['term']))] = float(r['post_mn'])
    both = [(x[jti[k]], mq[k]) for k in jt if k in mq]
    corr = float(np.corrcoef(np.array(both).T)[0, 1]) if len(both) > 10 else None
    if corr is not None and corr < 0:     # orientation: Martin-Quinn's conservative = positive
        x, corr = -x, -corr
    # per-Term rank agreement with Martin-Quinn (who sits where on that Term's Court)
    taus = []
    for t in sorted({t for _, t in jt}):
        ks = [k for k in jt if k[1] == t and k in mq]
        if len(ks) >= 7:
            ours = np.argsort(np.argsort([x[jti[k]] for k in ks])); theirs = np.argsort(np.argsort([mq[k] for k in ks]))
            taus.append(float(np.corrcoef(ours, theirs)[0, 1]))
    print('correlation with Martin-Quinn:', round(corr, 3) if corr else None, '| mean within-Term rank correlation:', round(float(np.mean(taus)), 3) if taus else None, f'({len(both)} justice-Terms)')

    R = load_js('ratings.js')
    code2id = {v['code']: k for k, v in R['j'].items() if v.get('code')}
    out = {}
    for (j, t), i in sorted(jti.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        sid = code2id.get(j)
        if not sid:
            continue
        out.setdefault(sid, []).append([t, round(float(x[i]), 3), round(float(x[i] - 1.96 * se[i]), 3), round(float(x[i] + 1.96 * se[i]), 3)])
    last = max(t for _, t in jt)
    court = {}
    for (j, t), i in jti.items():
        court.setdefault(t, []).append(float(x[i]))
    median = [[t, round(float(np.median(v)), 3)] for t, v in sorted(court.items())]
    doc = {'src': 'Supreme Court Database (Spaeth et al.), Version 2026 Release 01: votes in divided cases, coded liberal or conservative',
           'first': FIRST, 'last': last, 'generated': datetime.date.today().isoformat(), 'nVotes': len(V), 'nCases': nC,
           'corrMQ': round(corr, 3) if corr else None, 'rankMQ': round(float(np.mean(taus)), 3) if taus else None, 'nBoth': len(both),
           'median': median, 'j': out}
    open(OUT, 'w', encoding='utf-8', newline='\n').write('window.IDEAL=' + json.dumps(doc, separators=(',', ':')) + ';\n')
    cur = [(sid, s[-1]) for sid, s in out.items() if s[-1][0] == last]
    for sid, r in sorted(cur, key=lambda z: z[1][1]):
        print(f'  {last} {sid:26} {r[1]:+.2f}  [{r[2]:+.2f}, {r[3]:+.2f}]')


if __name__ == '__main__':
    sys.exit(main())
