"""Adoption test for the case-level unanimity model in the vote-split step (PLANS/prediction-text-features.md).

Compares, on the validation terms (2-fold cross-validation, 2016-2018 vs 2019-2021) and the locked test terms 2022-2025:
  current   the shipped joint model (unanimity share from the spread of the nine predictions, the Court's lean,
            amicus participation and argument spread; constant or case-dependent, chosen by cross-validation);
  +u        the same with the unanimity model's out-of-time log-odds as one more input to the unanimity share;
  u only    the unanimity share driven only by the unanimity model's log-odds.
Margins (each justice's probability) are identical in all three; check_splits() is asserted for every test case.
Paired bootstrap over test cases (2,000 draws) for the differences in split log likelihood and unanimity Brier.
Inputs: data/raw/models_dev/split_arrays.npz (models_dump.py), unanimity.json (unanimity_model.py).
Run from the repo root (Python 3.10):  python scripts/unanimity_eval.py
"""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_models as B

DEV = os.path.join('data', 'raw', 'models_dev')


def fit(p, ln, S, k, free):
    """Joint model with len(S[0]) salience columns; free = indices of th to fit (others 0, factor scales start)."""
    nS = S.shape[1]
    n = 1 + 2 + nS + 2
    start = np.zeros(n); start[0] = 1.0; start[-2:] = [np.log(1.5), np.log(0.5)]

    def full(x):
        th = start.copy(); th[free] = x
        return th
    nll = lambda x: -np.mean(np.log(np.maximum(B.joint_dist(full(x), p, ln, S)[np.arange(len(k)), k], 1e-12)))
    bounds = [((-6, 8) if i == 0 else (-3, 2.5) if i == n - 2 else (-4, 2.5) if i == n - 1 else (-4, 4)) for i in free]
    r = minimize(nll, start[free], method='L-BFGS-B', bounds=bounds)
    return full(r.x)


def main():
    npz = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DEV, 'split_arrays.npz')
    z = np.load(npz, allow_pickle=True)
    lo, ln, S, Y, terms, cid = z['lo'], z['ln'], z['S'], z['Yv'], z['terms'], z['cid']
    U = json.load(open(os.path.join(DEV, 'unanimity.json'), encoding='utf-8'))
    pu = np.array([U['p'].get(str(c), np.nan) for c in cid])
    print('cases', len(cid), 'missing unanimity estimate', int(np.isnan(pu).sum()))
    pu = np.where(np.isnan(pu), np.nanmean(pu), pu)
    lu = np.log(pu / (1 - pu))
    k = Y.sum(1)
    VAL = sorted(int(t) for t in set(terms) if t < B.TEST[0])
    mu, sd = lu[np.isin(terms, VAL)].mean(), lu[np.isin(terms, VAL)].std()
    u = ((lu - mu) / sd)[:, None]
    iv, it = np.isin(terms, VAL), np.isin(terms, B.TEST)
    h = len(VAL) // 2
    h1, h2 = np.isin(terms, VAL[:h]), np.isin(terms, VAL[h:])
    print('validation terms', VAL[0], '-', VAL[-1], int(iv.sum()), 'cases; test', int(it.sum()))
    # margins: raw per-justice probabilities (the shipped build chose 'raw' calibration in this run; see dump.log)
    pv = lo
    cands = {
        'current (constant share)': (S, [0, 5, 6]),
        'current (case-dependent share)': (S, list(range(7))),
        '+u (case-dependent share)': (np.c_[S, u], list(range(8))),
        'u only': (np.c_[np.zeros_like(S), u], [0, 5, 6, 7]),
        'u + prediction spread': (np.c_[np.zeros_like(S), u], [0, 1, 5, 6, 7]),
    }
    res, dists = {}, {}
    for nm, (SS, fr) in cands.items():
        cv = 0
        for a, b in ((h1, h2), (h2, h1)):
            th = fit(pv[a], ln[a], SS[a], k[a], fr)
            cv += np.mean(np.log(np.maximum(B.joint_dist(th, pv[b], ln[b], SS[b])[np.arange(b.sum()), k[b]], 1e-12))) / 2
        roll = []          # forward chaining over the validation terms: fit on earlier terms (at least 3), score the next
        for j in range(3, len(VAL)):
            a, b = np.isin(terms, VAL[:j]), terms == VAL[j]
            th = fit(pv[a], ln[a], SS[a], k[a], fr)
            roll.append(np.log(np.maximum(B.joint_dist(th, pv[b], ln[b], SS[b])[np.arange(b.sum()), k[b]], 1e-12)))
        e_roll = float(np.mean(np.concatenate(roll))) if roll else float('nan')
        th = fit(pv[iv], ln[iv], SS[iv], k[iv], fr)
        d = B.joint_dist(th, pv[it], ln[it], SS[it])
        for i in range(len(d)):
            B.check_splits(d[i], pv[it][i], f'test {cid[it][i]}')
        e = B.split_eval(d, pv[it], Y[it], B.joint_lik(th, pv[it], ln[it], SS[it], Y[it]))
        un = d[:, 0] + d[:, 9]
        ua = ((k[it] == 0) | (k[it] == 9)).astype(int)
        from sklearn.metrics import roc_auc_score
        e['unanAUC'] = round(float(roc_auc_score(ua, un)), 4)
        e['cvSplitLL'] = round(float(cv), 4)
        e['rollSplitLL'] = round(e_roll, 4)
        e['rollN'] = int(sum(len(r) for r in roll))
        e['theta'] = [round(float(x), 3) for x in th]
        res[nm], dists[nm] = e, d
        print(f"{nm:32} cv {e['cvSplitLL']} roll {e['rollSplitLL']} (n={e['rollN']}) | test splitLL {e['splitLL']} unanBrier {e['unanBrier']} unanAUC {e['unanAUC']} topHit {e['topHit']} "
              f"win {e['win']} vectorLL {e['vectorLL']} top {e['topFold']}", flush=True)
    print('actual', res['current (constant share)']['actFold'])
    # paired bootstrap: candidate minus current (constant share, the shipped choice)
    rng = np.random.default_rng(B.SEED)
    kt = k[it]; ua = ((kt == 0) | (kt == 9)).astype(float); N = len(kt)
    base = dists['current (constant share)']
    boot = {}
    for nm in ('+u (case-dependent share)', 'u only', 'u + prediction spread'):
        d = dists[nm]
        dl = np.log(np.maximum(d[np.arange(N), kt], 1e-12)) - np.log(np.maximum(base[np.arange(N), kt], 1e-12))
        db = ((d[:, 0] + d[:, 9]) - ua) ** 2 - ((base[:, 0] + base[:, 9]) - ua) ** 2
        idx = rng.integers(0, N, (2000, N))
        bl, bb = dl[idx].mean(1), db[idx].mean(1)
        boot[nm] = {'dSplitLL': [round(float(dl.mean()), 4), [round(float(x), 4) for x in np.percentile(bl, [5, 95])]],
                    'dUnanBrier': [round(float(db.mean()), 4), [round(float(x), 4) for x in np.percentile(bb, [5, 95])]]}
        print('bootstrap 90%', nm, boot[nm], flush=True)
    json.dump({'res': res, 'boot': boot}, open(npz.replace('.npz', '_eval.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
