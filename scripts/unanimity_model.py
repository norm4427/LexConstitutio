"""Case-level unanimity model for the vote-split step (PLANS/prediction-text-features.md, phases 0-1).

Predicts "unanimous in judgment" (no dissenting vote) for an argued case from what is known before the decision:
  text      the question presented and docket summary (TF-IDF + logistic regression, fitted on earlier terms only),
            plus phrase flags: circuit split, overruling asked, constitutional / statutory / procedural question,
            habeas, number of questions;
  argument  how the justices' questioning divides (oral-argument transcripts, OT2004 on): spread of the justices'
            word ratios, how many pressed each side, and whether the side each justice pressed lines up with that
            justice's ideology (an ideological split points to a divided vote);
  context   United States side and role, CVSG, amicus totals and imbalance, issue area (estimated), lower-court group,
            the Court's unanimity rate in the three previous terms.
Every prediction for term T comes from models fitted on terms before T (rolling origin), so nothing about a case's
own outcome or opinion enters its prediction.

Inputs: data/raw/models_dev/cases.pkl and split_arrays.npz (scripts/models_dump.py), data/raw/transcripts/features.json.
Output: data/raw/models_dev/unanimity.json (per-case out-of-time P(unanimous) and the evaluation) and, with --pending,
the pending docket cases' estimates for build_models.py.
Run from the repo root (Python 3.10, which has pandas and scikit-learn):  python scripts/unanimity_model.py
"""
import json, os, pickle, re, sys
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scdb_lib import justice_ids, load_votes, FULL

DEV = os.path.join('data', 'raw', 'models_dev')
TEXT_START = 1995           # question-presented text exists for nearly every case from OT1995
EVAL_START = 2006
SEED = 20261211

FLAGS = {
    'split': r'circuit split|split (among|between|in) the (circuits|courts)|conflict (among|between|with) (the )?(courts of appeals|circuits|federal courts|state courts)|circuits? (are|is) (divided|split)|courts of appeals (are|have) (divided|split)|divided courts',
    'overrule': r'\boverrul|\breconsider\b|\babrogat|should be (overruled|reconsidered)|stare decisis',
    'const': r'Amendment|Constitution|Due Process|Equal Protection|Commerce Clause|Establishment Clause|Free Exercise|Supremacy Clause|Appointments Clause|separation of powers',
    'stat': r'U\.\s?S\.\s?C\.|§|\bAct\b|statut|\bCode\b|regulation',
    'proc': r'jurisdiction|standing|\bRule \d|Federal Rules|removal|preclu|class action|arbitrat|limitations period|statute of limitations|venue|mootness|\bmoot\b',
    'habeas': r'habeas|AEDPA|§ ?2254|§ ?2255',
    'speech': r'First Amendment|free speech|freedom of speech',
    'crim': r'sentenc|convict|criminal|Fourth Amendment|Sixth Amendment|Miranda',
    'agency': r'Chevron|agency|administrative|Administrative Procedure Act',
}


def label_frame():
    C = pickle.load(open(os.path.join(DEV, 'cases.pkl'), 'rb'))
    C = C[(C.term >= TEXT_START)].copy()
    C['unan'] = (C.minVotes == 0).astype(int)
    C['nine'] = (C.majVotes + C.minVotes == 9).astype(int)
    return C


def justice_lean_table():
    """(justice code, term) -> share of liberal votes in EARLIER terms (shrunk); used to read ideology in questioning."""
    d = load_votes()
    d = d[d.decisionType.isin(FULL) & d.direction.isin([1, 2])]
    g = d.assign(lib=(d.direction == 2).astype(int)).groupby(['justiceName', 'term']).lib.agg(['sum', 'count'])
    out = {}
    for j, gj in g.groupby(level=0):
        ts = gj.index.get_level_values(1).values
        s, n = gj['sum'].values, gj['count'].values
        for t in range(int(ts.min()), 2028):
            m = ts < t
            out[(j, t)] = (s[m].sum() + 10) / (n[m].sum() + 20)
    return out


def arg_case_feats(rec, term, sur2code, lean):
    """[has, spread, consensus, share pressing majority side, ideological alignment (|corr|), signed alignment,
    n justices with clear lean]"""
    if not rec:
        return [0, 0, 0, 0, 0, 0, 0]
    xs, ls = [], []
    for k, v in rec.items():
        if k.startswith('_') or v[0] + v[1] < 50:
            continue
        x = np.log1p(v[1]) - np.log1p(v[0])      # positive = pressed the respondent harder (leans petitioner)
        xs.append(x)
        code = sur2code.get(k)
        ls.append(lean.get((code, term), np.nan) if code else np.nan)
    if len(xs) < 3:
        return [0, 0, 0, 0, 0, 0, 0]
    xs, ls = np.array(xs), np.array(ls)
    spread = float(np.std(xs))
    cons = float(abs(np.mean(np.sign(xs))))
    share = float(max((xs > 0).mean(), (xs < 0).mean()))
    ok = ~np.isnan(ls)
    al = 0.0
    if ok.sum() >= 4 and np.std(xs[ok]) > 0 and np.std(ls[ok]) > 0:
        al = float(np.corrcoef(xs[ok], ls[ok])[0, 1])
    clear = int((np.abs(xs) > 0.5).sum())
    return [1, spread, cons, share, abs(al), al, clear]


def text_flags(s):
    s = s or ''
    f = [int(bool(re.search(p, s, re.I if k not in ('const', 'stat') else 0))) for k, p in FLAGS.items()]
    nq = len(re.findall(r'(?:^|\s)(?:\d\.|\(\d\)|\([a-z]\))\s', s)) or 1
    return f + [min(nq, 4), np.log1p(len(s))]


FLAG_COLS = list(FLAGS) + ['nQ', 'textLen']
ARG_F = ['argHas2', 'argSpread2', 'argCons', 'argShare', 'argAlign', 'argAlignS', 'argClear']


def features(C, ARG, sur2code, lean, court_unan):
    F = pd.DataFrame(index=C.index)
    tf = np.array([text_flags(s) for s in C.text])
    for i, c in enumerate(FLAG_COLS):
        F[c] = tf[:, i]
    af = np.array([arg_case_feats(ARG.get(k), int(t), sur2code, lean) for k, t in zip(C.argKey, C.term)])
    for i, c in enumerate(ARG_F):
        F[c] = af[:, i]
    F['usParty'] = ((C.usSide != 0) & (C.usAmicus == 0)).astype(int)
    F['usAmicus'] = C.usAmicus.astype(int)
    F['usAny'] = (C.usSide != 0).astype(int)
    F['cvsg'] = C.cvsg.astype(float)
    F['amKnown'] = C.amKnown.astype(float)
    F['amTot'] = np.log1p(np.expm1(C.amPetL) + np.expm1(C.amResL))
    F['amImb'] = np.abs(C.amDiff)
    F['amCert'] = C.amCertL
    F['state'] = (C.srcGroup == 'State courts').astype(int)
    F['fedPet'] = (C.petParty == 'federal').astype(int)
    F['statePet'] = (C.petParty == 'state').astype(int)
    F['courtUnan'] = [court_unan.get(int(t), 0.4) for t in C.term]
    for a in sorted(C.issueD.astype(str).unique()):
        F['ia' + a] = (C.issueD.astype(str) == a).astype(int)
    return F


def court_unan_table(C):
    g = C.groupby('term').unan.agg(['sum', 'count'])
    return {t: float((g[(g.index >= t - 3) & (g.index < t)]['sum'].sum() + 4) / (g[(g.index >= t - 3) & (g.index < t)]['count'].sum() + 10))
            for t in range(TEXT_START, 2028)}


def text_clf():
    return (TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, stop_words='english', max_features=30000),
            LogisticRegression(C=1.0, max_iter=2000, solver='liblinear'))


def rolling(C, F, cols, start=EVAL_START, text=True, C_reg=0.3):
    """Out-of-time P(unanimous) for terms >= start (text model probability for each term fitted on earlier terms)."""
    ptxt = pd.Series(np.nan, index=C.index)
    terms = sorted(C.term.unique())
    for T in terms:
        if T < TEXT_START + 4:
            continue
        tr, te = C.term < T, C.term == T
        v, m = text_clf()
        Xtr = v.fit_transform(C.text[tr])
        m.fit(Xtr, C.unan[tr])
        ptxt[te] = m.predict_proba(v.transform(C.text[te]))[:, 1]
    F = F.copy()
    F['txt'] = np.log(np.clip(ptxt, 1e-3, 1 - 1e-3) / (1 - np.clip(ptxt, 1e-3, 1 - 1e-3)))
    use = cols + (['txt'] if text else [])
    out = pd.Series(np.nan, index=C.index)
    coefs = None
    for T in [t for t in terms if t >= start]:
        tr = (C.term < T) & F.txt.notna()
        te = C.term == T
        sc = StandardScaler().fit(F.loc[tr, use])
        lr = LogisticRegression(C=C_reg, max_iter=2000).fit(sc.transform(F.loc[tr, use]), C.unan[tr])
        out[te] = lr.predict_proba(sc.transform(F.loc[te, use]))[:, 1]
        coefs = dict(zip(use, np.round(lr.coef_[0], 3)))
    return out, ptxt, coefs


def metrics(p, y):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y)
    return {'n': int(len(y)), 'auc': round(float(roc_auc_score(y, p)), 4), 'brier': round(float(np.mean((p - y) ** 2)), 4),
            'll': round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 4)}


def surname_map():
    code2id, jinfo = justice_ids()
    sur2code = {re.sub(r'[^A-Z]', '', jinfo[j]['last'].upper().replace('’', "'")): c for c, j in code2id.items() if j in jinfo}
    sur2code.update({k.replace("'", ''): v for k, v in list(sur2code.items())})
    sur2code["O'CONNOR"] = sur2code.get('OCONNOR', 'SDOConnor')
    return sur2code


CTX = ['usParty', 'usAmicus', 'usAny', 'cvsg', 'amKnown', 'amTot', 'amImb', 'amCert', 'state', 'fedPet', 'statePet']


def estimates(C_all, ARG, start):
    """For build_models.py. Returns (out-of-time P(unanimous) by caseId for terms >= start, a function giving P for a
    frame of pending cases from models fitted on every term, evaluation dict)."""
    C = C_all[C_all.term >= TEXT_START].copy()
    C['unan'] = (C.minVotes == 0).astype(int)
    C['issueD'] = C.issueD.astype(str)
    sur2code, lean = surname_map(), justice_lean_table()
    cu = court_unan_table(C)
    F = features(C, ARG, sur2code, lean, cu)
    cols = ['courtUnan'] + CTX + [c for c in F if c.startswith('ia')] + FLAG_COLS + ARG_F
    p, ptxt, coefs = rolling(C, F, cols, start=start)
    ev = C.term >= start
    tst = C.term >= 2022
    base = pd.Series([cu.get(int(t), 0.4) for t in C.term], index=C.index)
    e = {'model': metrics(p[ev], C.unan[ev]), 'trend': metrics(base[ev], C.unan[ev]),
         'modelTest': metrics(p[tst], C.unan[tst]), 'trendTest': metrics(base[tst], C.unan[tst]), 'coef': {k: float(v) for k, v in coefs.items()}}
    v, m = text_clf()
    m.fit(v.fit_transform(C.text), C.unan)
    F['txt'] = np.log(np.clip(ptxt, 1e-3, 1 - 1e-3) / (1 - np.clip(ptxt, 1e-3, 1 - 1e-3)))
    ok = F.txt.notna()
    use = cols + ['txt']
    sc = StandardScaler().fit(F.loc[ok, use])
    lr = LogisticRegression(C=0.3, max_iter=2000).fit(sc.transform(F.loc[ok, use]), C.unan[ok])

    def pending(P):
        P = P.copy()
        P['issueD'] = P.issueD.astype(str)
        FP = features(P, ARG, sur2code, lean, cu).reindex(columns=F.columns, fill_value=0)
        pt = np.clip(m.predict_proba(v.transform(P.text.fillna('')))[:, 1], 1e-3, 1 - 1e-3)
        FP['txt'] = np.log(pt / (1 - pt))
        return lr.predict_proba(sc.transform(FP[use]))[:, 1]
    return p[ev], pending, e


def main():
    C = label_frame()
    ARG = json.load(open('data/raw/transcripts/features.json', encoding='utf-8'))
    sur2code = surname_map()
    lean = justice_lean_table()
    cu = court_unan_table(C)
    F = features(C, ARG, sur2code, lean, cu)
    base_cols = ['courtUnan']
    ctx = CTX + [c for c in F if c.startswith('ia')]
    sets = {
        'trend only (previous 3 terms)': (base_cols, False),
        'context (SG, amicus, issue, court)': (base_cols + ctx, False),
        '+ text flags': (base_cols + ctx + FLAG_COLS, False),
        '+ text model': (base_cols + ctx + FLAG_COLS, True),
        '+ argument division (full)': (base_cols + ctx + FLAG_COLS + ARG_F, True),
    }
    ev = C.term >= EVAL_START
    res, preds = {}, {}
    for nm, (cols, tx) in sets.items():
        p, ptxt, coefs = rolling(C, F, cols, text=tx)
        preds[nm] = p
        res[nm] = {'all': metrics(p[ev], C.unan[ev]), 'test2022': metrics(p[C.term >= 2022], C.unan[C.term >= 2022]),
                   'val2016': metrics(p[(C.term >= 2016) & (C.term < 2022)], C.unan[(C.term >= 2016) & (C.term < 2022)])}
        if nm.startswith('+ argument'):
            res[nm]['coef'] = {k: float(v) for k, v in coefs.items()}
            res['text model alone'] = {'all': metrics(ptxt[ev], C.unan[ev]), 'test2022': metrics(ptxt[C.term >= 2022], C.unan[C.term >= 2022])}
        print(f'{nm:38}', res[nm]['all'], '| 2022-25', res[nm]['test2022'], flush=True)
    print('text model alone', res['text model alone'], flush=True)
    full = preds['+ argument division (full)']
    out = {'eval': res, 'p': {str(k): round(float(v), 4) for k, v in full[ev].items()},
           'pCtx': {str(k): round(float(v), 4) for k, v in preds['+ text flags'][ev].items()}}
    with open(os.path.join(DEV, 'unanimity.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh)
    print('wrote', os.path.join(DEV, 'unanimity.json'))


if __name__ == '__main__':
    main()
