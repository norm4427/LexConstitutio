"""Courts of appeals: how likely a published decision is to be decided by the Supreme Court within two years, and a watchlist
of recent decisions (Storyboard: circuit courts phase 4, "likely to go to the Supreme Court" score and watchlist;
PLANS/duet-circuit-cert-score.md).

  python scripts/build_cert_score.py --text [--shards DIR] [--since YEAR] [--workers N]
        signals from each decision's own opinion text -> data/raw/circuits/certscore/text.jsonl (resumable cache). Reads the
        reader shard from DIR (default data/raw/circuits/shards) when it is there, otherwise the public R2 mirror.
  python scripts/build_cert_score.py --fit
        fits the model on decisions whose two-year window has closed, backtests it year by year on held-out years, and writes
        docs/data/cert-score.js (model, backtest, watchlist) and data/raw/circuits/certscore/backtest.md. Needs numpy.
  python scripts/build_cert_score.py --score
        rescores the watchlist with the model already in docs/data/cert-score.js (no numpy; fetches text only for recent
        decisions). The daily circuit refresh runs this after it adds new opinions.
  python scripts/build_cert_score.py --test   unit checks

Outcome: a linked Supreme Court decision (scripts/scotus_lower.py links the decision below; circuit index "rv") within 730 days
of the circuit decision. Only decisions with a reporter cite outside the Federal Appendix are scored: scotus_lower.py finds the
decision below by its reporter cite, so unpublished decisions and decisions still without a cite can't be labelled reliably.
Inputs (the archived opinion can include later amendments): the court, the clauses and Supreme Court cases the opinion relies on (only cases
decided before it), the parties' kind (from the caption), the panel size (en banc), and phrases in its own text (a dissent, split language, "first impression", a law held unconstitutional).
CourtListener stopped separating dissents into their own opinion records from 2020, so dissents come from the text, not the
index's "op" list. Shown as a multiple of the usual rate, with the inputs that raise it, never as a bare probability.
"""
import argparse, datetime as dt, glob, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
RAW = os.path.join(ROOT, 'data', 'raw', 'circuits', 'certscore')
CACHE = os.path.join(RAW, 'text.jsonl')
OUT = os.path.join(DATA, 'cert-score.js')
MIRROR = 'https://opinions.lexconstitutio.com/circuit/op/'
MIRROR_ALT = 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/circuit/op/'   # the same bucket's public r2.dev address
START = 2010
DAYS = 730
WINDOW = 400          # watchlist: decisions from the last 400 days (90 days to petition, extensions, rehearing)
MIN_MULT = 2.0        # watchlist: at least twice the usual rate, or a petition pending or granted
MAX_LIST = 600
LAMBDA = 300.0        # ridge penalty on standardized inputs: held fixed for the directory-free rerun (PLANS/duet-circuit-cert-score.md)
TEXT_V = 1

# ---------------------------------------------------------------- inputs

PH = {
    'split': r'circuit split|split (?:among|between|in) the (?:circuits|courts of appeals|federal courts)|circuits (?:are|remain) (?:divided|split)|split of (?:authority|opinion)|courts of appeals (?:are|have) (?:divided|split)|conflict (?:among|between|with) (?:the|our) (?:circuits|sister)',
    'disagree': r'we (?:respectfully )?disagree with the (?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|d\.c\.|federal) circuit|part(?:s)? ways with|we decline to follow the|contrary to the (?:holdings?|decisions?) of (?:the|our)',
    'join': r'we join the (?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|d\.c\.|federal|majority|other|several)',
    'first_imp': r'first impression',
    'scnot': r'supreme court has (?:not|never|yet to) (?:yet )?(?:addressed|decided|resolved|considered|spoken)|has not had occasion',
    'unconst': r'(?:is|are|was) (?:facially )?unconstitutional|violates the (?:first|second|fourth|fifth|sixth|eighth|fourteenth) amendment|exceeds congress.s (?:power|authority)',
    'enbanc': r'en banc',
    'qi': r'qualified immunity',
    'sg': r'solicitor general',
    'cert': r'certiorari',
    'capital': r'sentence of death|death sentence|capital (?:case|murder|defendant)',
    'dissent': r'\bthe dissent\b|dissenting colleague|i respectfully dissent|,\s*dissenting\b|dissenting:|\bdissenting in part\b',
    'concur': r'\bthe concurrence\b|,\s*concurring\b|concurring:|\bi concur\b',
}
RX = {k: re.compile(v, re.I) for k, v in PH.items()}
CIRC = re.compile(r'\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|d\.c\.|federal) circuit', re.I)
IMM = re.compile(r'\b(garland|holder|barr|sessions|lynch|whitaker|bondi|mukasey|gonzales|ashcroft|attorney general|immigration and naturalization|wilkinson|rosen)\b')
HAB = re.compile(r'\b(warden|superintendent|secretary,? (?:florida |pennsylvania )?department of corrections|director,? .*corrections|commissioner of correction)')
AGENCY = re.compile(r'\b(n\.?l\.?r\.?b|national labor relations|securities and exchange|federal communications|environmental protection|federal energy|commissioner of internal revenue|commissioner of social security|secretary of|department of|food and drug|federal trade)')
UNPUB = re.compile(r"\b(?:F\. ?App'x|Fed\. ?Appx\.?)", re.I)
CLAUSES = ['am1', 'am2', 'am4', 'am5', 'am6', 'am8', 'am10', 'am11', 'am13', 'am14', 'a1', 'a2', 'a3', 'a6']
CLAUSE_NAME = {'am1': 'a First Amendment question', 'am2': 'a Second Amendment question', 'am4': 'a Fourth Amendment question',
               'am5': 'a Fifth Amendment question', 'am6': 'a Sixth Amendment question', 'am8': 'an Eighth Amendment question',
               'am10': 'a Tenth Amendment question', 'am11': 'an Eleventh Amendment question', 'am13': 'a Thirteenth Amendment question',
               'am14': 'a Fourteenth Amendment question', 'a1': 'a question of Congress\u2019s powers (Article I)',
               'a2': 'a question of the President\u2019s powers (Article II)', 'a3': 'a question of the courts\u2019 power (Article III)',
               'a6': 'a Supremacy Clause question'}
COURT_NAME = {'ca1': 'First', 'ca2': 'Second', 'ca3': 'Third', 'ca4': 'Fourth', 'ca5': 'Fifth', 'ca6': 'Sixth', 'ca7': 'Seventh',
              'ca8': 'Eighth', 'ca9': 'Ninth', 'ca10': 'Tenth', 'ca11': 'Eleventh', 'cadc': 'D.C.', 'cafc': 'Federal'}
COURTS = sorted(COURT_NAME)

# reason shown for an input that raises the score (inputs that lower it are not listed)
LABEL = {
    'enbanc': 'Decided by the full court (en banc)', 'dissent': 'A judge dissented', 'concur': 'A judge wrote separately',
    'split_txt': 'The opinion says the circuits are split',
    'disagree': 'Disagrees with another circuit', 'join': 'Joins one side of other circuits', 'first_imp': 'A question of first impression',
    'scnot': 'Says the Supreme Court has not decided the question', 'unconst': 'Holds a law or action unconstitutional',
    'enbanc_txt': 'Discusses rehearing by the full court', 'qi': 'Qualified immunity', 'sg': 'Mentions the Solicitor General',
    'cert': 'Discusses Supreme Court review', 'capital': 'A death-penalty case', 'ncirc': 'Surveys other circuits\u2019 decisions',
    'words': 'A long opinion', 'nsc': 'Relies on many Supreme Court decisions', 'sc_recent': 'Relies on recent Supreme Court decisions',
    'cn': 'Turns on a constitutional question', 'nk': 'Raises several constitutional provisions', 'state_party': 'A state is a party',
    'agency': 'A federal agency is a party', 'corp': 'A company is a party', 'habeas': 'A habeas petition by a prisoner',
    'imm': 'An immigration case', 'us_crim': 'A federal prosecution', 'v_us': 'A case against the United States', 'inre': 'An "In re" case',
}
for c in CLAUSES:
    LABEL['k_' + c] = 'Raises ' + CLAUSE_NAME[c]
for c in COURTS:
    LABEL['court_' + c] = f'{COURT_NAME[c]} Circuit decisions reach the Court more often'


def read_js(path):
    text = open(path, encoding='utf-8').read().strip()
    sep = ']=' if text.startswith('window.CIRCUIT_IX=') else '='
    return json.loads(text.split(sep, 1)[1].rstrip(';'))


def njudges(j):
    j = re.sub(r'\b(chief|senior|circuit|district|judges?|justice|associate|retired|sitting by designation|u\.s\.|united states|for the|of the|court of international trade)\b', '', j or '', flags=re.I)
    return len([p for p in re.split(r',|;|\band\b|&', j) if re.search(r'[A-Za-z]{3,}', p)])


def text_signals(shard):
    """Counts of each phrase in a reader shard (every opinion of the decision, majority and separate writings alike)."""
    full = ' '.join(' '.join(p[0] for p in op.get('p', []) if p and isinstance(p[0], str)) for op in shard.get('ops', []))
    rec = {'v': TEXT_V, 'words': len(full.split()), 'ops': sorted({op.get('k', '') for op in shard.get('ops', [])})}
    for k, rx in RX.items():
        rec[k] = len(rx.findall(full))
    rec['ncirc'] = len({x.lower() for x in CIRC.findall(full)})
    return rec


def features(e, court, sc_dates, t):
    """Inputs for one index entry e (as of its decision date) and its text signals t (None when the text is missing)."""
    n, d = e['n'].lower(), e['d']
    y = int(d[:4])
    sd = [x for x in (sc_dates.get(i) for i in set(e.get('sc', []))) if x and x <= d]
    k = e.get('k', [])
    fams = {m.group(1) for m in (re.match(r'(am\d+|a\d+)', c) for c in k) if m}
    op = e.get('op', [])
    t = t or {}
    v = {'court_' + c: int(court == c) for c in COURTS}
    v['enbanc'] = int(njudges(e.get('j', '')) >= 6 or 'en banc' in n or 'en banc' in (e.get('j') or '').lower())
    v['cn'] = int(bool(e.get('cn')))
    v['nk'] = min(len(k), 5) / 5
    for c in CLAUSES:
        v['k_' + c] = int(c in fams)
    v['nsc'] = math.log1p(len(sd))
    v['sc_recent'] = math.log1p(sum(1 for x in sd if x >= str(y - 5)))
    v['us_crim'] = int(bool(re.match(r'(united states( of america)?|usa|u\.s\.a?\.?) v\.?\s', n)))
    v['v_us'] = int(bool(re.search(r'v\.? (the )?united states( of america)?$', n)))
    v['imm'] = int(bool(IMM.search(n)) or 'immigration' in (e.get('f') or '').lower())
    v['habeas'] = int(bool(HAB.search(n)))
    v['agency'] = int(bool(AGENCY.search(n)))
    v['state_party'] = int(bool(re.search(r'\b(state of|commonwealth of|people of the state)\b', n)) or bool(re.match(r'(state|commonwealth)\b', n)))
    v['inre'] = int(n.startswith('in re') or n.startswith('in the matter'))
    v['corp'] = int(bool(re.search(r'\b(inc|llc|corp|corporation|company|l\.l\.c|ltd|l\.p)\b', n)))
    # text (the index's op list carries dissents only before 2020, so take either)
    v['dissent'] = int('dissent' in op or 'part' in op or t.get('dissent', 0) > 0)
    v['concur'] = int('concurrence' in op or t.get('concur', 0) > 0)
    v['words'] = math.log1p(t.get('words', 0)) / 10
    v['split_txt'] = int(t.get('split', 0) > 0)
    v['disagree'] = int(t.get('disagree', 0) > 0)
    v['join'] = int(t.get('join', 0) > 0)
    v['first_imp'] = int(t.get('first_imp', 0) > 0)
    v['scnot'] = int(t.get('scnot', 0) > 0)
    v['unconst'] = int(t.get('unconst', 0) > 0)
    v['enbanc_txt'] = int(t.get('enbanc', 0) >= 2)
    v['qi'] = int(t.get('qi', 0) > 0)
    v['sg'] = int(t.get('sg', 0) > 0)
    v['cert'] = int(t.get('cert', 0) > 0)
    v['capital'] = int(t.get('capital', 0) >= 2)
    v['ncirc'] = math.log1p(t.get('ncirc', 0))
    v['notext'] = int(not t)
    return v


def scorable(e):
    """Published with a reporter cite (or not yet cited); never the Federal Appendix."""
    return not UNPUB.search(e.get('c') or '')


def outcome(e, sc_dates, asof):
    day = dt.date.fromisoformat(e['d'])
    if (asof - day).days < DAYS or not e.get('c'):
        return None                     # window still open, or no reporter cite to link the Supreme Court case by
    if not e.get('rv'):
        return 0
    decided = sc_dates.get(e['rv'][0])
    if not decided or decided <= e['d']:
        return None
    return int((dt.date.fromisoformat(decided) - day).days <= DAYS)


def load_inputs():
    ci = read_js(os.path.join(DATA, 'circuits.js'))
    sc_dates = {c['id']: c.get('dec') for c in read_js(os.path.join(DATA, 'scotus.js'))['cases']}
    entries = []
    for path in sorted(glob.glob(os.path.join(DATA, 'circuit-index', '*.js'))):
        court, y = os.path.basename(path)[:-3].rsplit('-', 1)
        if int(y) < START:
            continue
        for e in read_js(path):
            entries.append((court, e))
    return ci, sc_dates, entries


def load_cache():
    out = {}
    if os.path.exists(CACHE):
        for line in open(CACHE, encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get('v') == TEXT_V or 'miss' in r:
                out[r['k']] = r
    return out


# ---------------------------------------------------------------- text

def fetch_text(todo, shards, workers):
    """todo: [(court, id, date)]. Appends to the cache; returns the number written."""
    import threading
    from concurrent.futures import ThreadPoolExecutor
    import urllib.request
    os.makedirs(RAW, exist_ok=True)
    lock, out = threading.Lock(), open(CACHE, 'a', encoding='utf-8')
    bases = [MIRROR, MIRROR_ALT]

    def get(court, cid, year):
        local = os.path.join(shards, court, year, f'{cid}.js')
        if os.path.exists(local):
            return open(local, encoding='utf-8').read()
        last = None
        for base in list(bases):
            for attempt in range(3):
                try:
                    req = urllib.request.Request(f'{base}{court}/{year}/{cid}.js', headers={'User-Agent': 'LexConstitutio cert score'})
                    with urllib.request.urlopen(req, timeout=40) as r:
                        return r.read().decode('utf-8')
                except urllib.error.HTTPError as ex:
                    if ex.code == 404:
                        return None
                    last = ex
                except Exception as ex:     # connection refused on this host: try the other address
                    last = ex
                    if 'refused' in str(ex).lower() or '403' in str(ex) or 'tunnel' in str(ex).lower():
                        break
                    time.sleep(2 * (attempt + 1))
        raise RuntimeError(f'{court}/{cid}: {last}')

    def one(job):
        court, cid, d = job
        key = f'{court}/{cid}'
        try:
            s = get(court, cid, d[:4])
        except Exception as ex:
            print('skip (retried later):', ex, flush=True)
            return 0
        rec = {'k': key, 'miss': 1} if s is None else dict({'k': key}, **text_signals(json.loads(s.split('=', 2)[2].rstrip().rstrip(';'))))
        with lock:
            out.write(json.dumps(rec) + '\n')
            out.flush()
        return 1

    n = 0
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(one, todo)):
            n += r
            if i % 5000 == 0:
                print(f'text: {i}/{len(todo)}', flush=True)
    out.close()
    return n


# ---------------------------------------------------------------- model (numpy)

def fit_logit(X, y, lam=LAMBDA):
    import numpy as np
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]
    w = np.zeros(Z.shape[1])
    w[0] = math.log(y.mean() / (1 - y.mean()))
    R = np.eye(Z.shape[1]) * lam
    R[0, 0] = 0
    for _ in range(100):
        p = 1 / (1 + np.exp(-Z @ w))
        step = np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + R, Z.T @ (p - y) + R @ w)
        w -= step
        if np.abs(step).max() < 1e-9:
            break
    return w, mu, sd


def recalibrate(m, X, y):
    """Shift the intercept so the mean predicted chance over (X, y) equals their observed rate: the Court takes fewer cases than it did
    in 2010, so the level comes from the latest closed years while the weights come from all of them."""
    import numpy as np
    w, mu, sd = m
    target = max(float(y.mean()), 1e-4)
    lo, hi = -10.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if float(predict((np.r_[w[0] + mid, w[1:]], mu, sd), X).mean()) < target:
            lo = mid
        else:
            hi = mid
    return np.r_[w[0] + (lo + hi) / 2, w[1:]], mu, sd


def predict(m, X):
    import numpy as np
    w, mu, sd = m
    return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), (X - mu) / sd] @ w)))


def auc(y, p):
    order = sorted(range(len(p)), key=lambda i: p[i])
    ranks, i = [0.0] * len(p), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and p[order[j + 1]] == p[order[i]]:
            j += 1
        for t in range(i, j + 1):
            ranks[order[t]] = (i + j + 2) / 2
        i = j + 1
    n1 = sum(y)
    n0 = len(y) - n1
    return (sum(r for r, h in zip(ranks, y) if h) - n1 * (n1 + 1) / 2) / (n1 * n0)


def avg_precision(y, p):
    order = sorted(range(len(p)), key=lambda i: -p[i])
    hits, tot = 0, 0.0
    for rank, i in enumerate(order, 1):
        if y[i]:
            hits += 1
            tot += hits / rank
    return tot / max(hits, 1)


def measures(ys, ps):
    """ys, ps: lists per test year. Pooled AUC, average precision, log loss; share of hits in each year's top 1% and top 100."""
    y = [h for yy in ys for h in yy]
    p = [q for pp in ps for q in pp]
    n = len(y)
    top1 = top5 = top10 = top100 = 0
    for yy, pp in zip(ys, ps):
        order = sorted(range(len(pp)), key=lambda i: -pp[i])
        top1 += sum(yy[i] for i in order[:max(1, len(pp) // 100)])
        top5 += sum(yy[i] for i in order[:max(1, len(pp) // 20)])
        top10 += sum(yy[i] for i in order[:max(1, len(pp) // 10)])
        top100 += sum(yy[i] for i in order[:100])
    return dict(auc=round(auc(y, p), 4), ap=round(avg_precision(y, p), 4),
                logLoss=round(-sum(math.log(q if h else 1 - q) for h, q in zip(y, p)) / n, 5),
                brier=round(sum((q - h) ** 2 for h, q in zip(y, p)) / n, 6), expected=round(sum(p), 1),
                top1=top1, top5=top5, top10=top10, top100=top100)


def draft_group(v):
    """The Dec 12 draft (scripts/circuit_forecasts.py): constitutional or not x Supreme Court cases cited (0-4, 5-9, 10+)."""
    n = round(math.expm1(v['nsc']))
    return (3 if v['cn'] else 0) + (n >= 5) + (n >= 10)


def build_rows(entries, sc_dates, cache, asof):
    rows = []
    for court, e in entries:
        if not scorable(e) or e['d'] > asof.isoformat():
            continue
        t = cache.get(f'{court}/{e["i"]}')
        t = None if not t or 'miss' in t else t
        rows.append(dict(court=court, e=e, y=int(e['d'][:4]), v=features(e, court, sc_dates, t),
                         hit=outcome(e, sc_dates, asof), text=bool(t)))
    return rows


def do_fit(args):
    import numpy as np
    ci, sc_dates, entries = load_inputs()
    asof = dt.date.fromisoformat(ci['updated'])
    cache = load_cache()
    rows = build_rows(entries, sc_dates, cache, asof)
    names = list(rows[0]['v'])
    X = np.array([[r['v'][k] for k in names] for r in rows], float)
    Y = np.array([-1 if r['hit'] is None else r['hit'] for r in rows])
    YR = np.array([r['y'] for r in rows])
    lab = Y >= 0
    text_share = sum(r['text'] for r in rows) / len(rows)
    print(f'{len(rows)} scorable decisions, {int(lab.sum())} with a closed window, {int((Y == 1).sum())} with linked Supreme Court decisions within 730 days, text for {text_share:.1%}')
    last_closed = asof.year - 3         # decisions of this year had their whole window by January 1 of the year before last
    years = list(range(2016, last_closed + 1))
    res = {k: ([], []) for k in ('model', 'draft', 'dissent', 'base')}
    per_year = []
    for T in years:
        tr, te = lab & (YR <= T - 3), lab & (YR == T)
        m = fit_logit(X[tr], Y[tr].astype(float), args.lam)
        cal = lab & (YR > T - 6) & (YR <= T - 3)
        m = recalibrate(m, X[cal], Y[cal])
        pm = predict(m, X[te])
        base = Y[cal].mean()           # the baselines get the same recent level
        G = np.array([draft_group(r['v']) for r in rows])
        tb = Y[tr].mean()
        gp = np.array([(Y[tr][G[tr] == g].sum() + 100 * tb) / ((G[tr] == g).sum() + 100) for g in range(6)]) * base / tb
        di = names.index('dissent')
        dr = np.array([(Y[tr][X[tr][:, di] == b].sum() + 100 * tb) / ((X[tr][:, di] == b).sum() + 100) for b in (0, 1)]) * base / tb
        yt = Y[te].tolist()
        for k, p in (('model', pm), ('draft', gp[G[te]]), ('dissent', dr[X[te][:, di].astype(int)]), ('base', np.full(te.sum(), base))):
            res[k][0].append(yt)
            res[k][1].append([float(q) for q in p])
        o = np.argsort(-pm)
        per_year.append([T, int(te.sum()), int(Y[te].sum()), int(Y[te][o[:max(1, te.sum() // 100)]].sum()), round(float(auc(yt, pm.tolist())), 3)])
    test = {k: measures(*v) for k, v in res.items()}
    test.update(first=years[0], last=years[-1], n=sum(len(y) for y in res['model'][0]), hits=sum(sum(y) for y in res['model'][0]), years=per_year)
    for k in ('model', 'draft', 'dissent', 'base'):
        print(k, test[k])
    beats = all(test['model'][k] > test[b][k] for b in ('draft', 'dissent', 'base') for k in ('auc', 'ap')) and \
        all(test['model']['logLoss'] < test[b]['logLoss'] for b in ('draft', 'dissent', 'base'))
    if not beats and not args.force:
        sys.exit('The model does not beat the simple baselines on the held-out years: nothing written (use --force to write anyway).')
    m = fit_logit(X[lab], Y[lab].astype(float), args.lam)
    last = int(YR[lab].max())
    cal = lab & (YR > last - 3)
    m = recalibrate(m, X[cal], Y[cal])
    w, mu, sd = m
    model = dict(trained=[int(YR[lab].min()), int(YR[lab].max())], n=int(lab.sum()), hits=int((Y == 1).sum()), lam=args.lam,
                 b0=round(float(w[0]), 6), f=[[k, round(float(w[i + 1]), 6), round(float(mu[i]), 6), round(float(sd[i]), 6)] for i, k in enumerate(names)])
    # the usual rate: mean predicted chance over scorable decisions of the last full year
    recent = (YR == asof.year - 1)
    model['usual'] = round(float(predict(m, X[recent]).mean()), 6)
    write_md(test, model, asof, text_share)
    result = dict(outcome="linked Supreme Court decision within 730 days", updated=ci['updated'], days=DAYS, model=model, test=test)
    finish(result, ci, entries, sc_dates, cache, asof)


def write_md(test, model, asof, text_share):
    os.makedirs(RAW, exist_ok=True)
    L = [f'# Supreme Court review score: backtest ({asof})', '',
         f'Held-out years {test["first"]}-{test["last"]}: {test["n"]} published decisions, {test["hits"]} with a linked Supreme Court decision within {DAYS} days.',
         'Each year is predicted by a model fitted only on decisions whose window had closed before that year began (years up to T-3).',
         f'Opinion text read for {text_share:.1%} of decisions.', '',
         '| | AUC | Avg. precision | Log loss | Brier | Expected hits | Hits in top 1% | top 5% | top 10% | top 100 a year |', '|---|---|---|---|---|---|---|---|---|---|']
    for k, name in (('model', 'This model'), ('draft', 'Dec 12 draft (constitutional x SC cites)'), ('dissent', 'Dissent or not'), ('base', 'Base rate')):
        t = test[k]
        L.append(f'| {name} | {t["auc"]} | {t["ap"]} | {t["logLoss"]} | {t["brier"]} | {t["expected"]} | {t["top1"]} | {t["top5"]} | {t["top10"]} | {t["top100"]} |')
    L += ['', '| Year | Decisions | Hits | Hits in top 1% | AUC |', '|---|---|---|---|---|']
    L += [f'| {y} | {n} | {h} | {t} | {a} |' for y, n, h, t, a in test['years']]
    L += ['', f'Final model: fitted on {model["n"]} decisions {model["trained"][0]}-{model["trained"][1]} ({model["hits"]} hits), ridge {model["lam"]}.', '',
          '| Input | Weight (per SD) |', '|---|---|']
    L += [f'| {k} | {w:+.3f} |' for k, w, _, _ in sorted(model['f'], key=lambda r: -abs(r[1]))]
    open(os.path.join(RAW, 'backtest.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


# ---------------------------------------------------------------- scoring (pure Python)

def score_one(model, v):
    z = model['b0'] + sum(w * (v[k] - m) / s for k, w, m, s in model['f'])
    contrib = sorted(((w * (v[k] - m) / s, k) for k, w, m, s in model['f'] if v[k] and w > 0 and (v[k] - m) * w > 0), reverse=True)
    return 1 / (1 + math.exp(-z)), [k for c, k in contrib if c >= 0.1 and k in LABEL][:4]


def finish(result, ci, entries, sc_dates, cache, asof, shards=None, workers=8):
    """Score the decisions of the last WINDOW days and write docs/data/cert-score.js."""
    model = result['model']
    links = read_js(os.path.join(DATA, 'certwatch-links.js'))
    since = (asof - dt.timedelta(days=WINDOW)).isoformat()
    recent = [(c, e) for c, e in entries if e['d'] >= since and scorable(e) and not e.get('rv')]
    need = [(c, e['i'], e['d']) for c, e in recent if f'{c}/{e["i"]}' not in cache]
    if need and shards is not None:
        print(f'text for {len(need)} recent decisions')
        fetch_text(need, shards, workers)
        cache.update(load_cache())
    rows, allp, notext = [], [], 0
    for c, e in recent:
        t = cache.get(f'{c}/{e["i"]}')
        t = None if not t or 'miss' in t else t
        notext += not t
        p, why = score_one(model, features(e, c, sc_dates, t))
        allp.append(p)
        pet = links.get(str(e['i']))
        if pet and pet[1] in ('D', 'X', 'V', 'R'):
            continue                    # the petition is over
        rows.append((p, c, e, why, pet, bool(t)))
    probs = sorted(allp)                # percentiles among every recent decision scored
    pct = lambda p: round(100 * sum(1 for q in probs if q <= p) / len(probs))
    keep = [r for r in rows if r[0] / model['usual'] >= MIN_MULT or (r[4] and r[4][1] in ('P', 'G'))]
    keep.sort(key=lambda r: (bool(r[4] and r[4][1] == 'G'), r[0]), reverse=True)
    w = []
    for p, c, e, why, pet, has_t in keep[:MAX_LIST]:
        w.append([c, e['i'], e['d'], e['n'], e.get('c') or '', round(p / model['usual'], 1), pct(p), why,
                  pet or 0, int(bool(e.get('cn'))), int(has_t)])
    granted = sorted((pct(r[0]) for r in rows if r[4] and r[4][1] == 'G'), reverse=True)
    result.update(updated=ci['updated'], since=since, scored=len(allp), granted=granted, notext=notext, w=w, labels={k: LABEL[k] for k in sorted({x for r in w for x in r[7]})},
                  src='Computed from the published opinions of the federal courts of appeals (CourtListener bulk data, Free Law Project) and the Supreme Court\u2019s decisions and docket (supremecourt.gov)')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('window.CERT_SCORE=' + json.dumps(result, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'watchlist: {len(w)} of {len(rows)} recent decisions (text missing for {notext}) -> {os.path.relpath(OUT, ROOT)}')


def do_score(args):
    if not os.path.exists(OUT):
        sys.exit('No model yet: run --fit first.')
    result = read_js(OUT)
    ci, sc_dates, entries = load_inputs()
    finish(result, ci, entries, sc_dates, load_cache(), dt.date.fromisoformat(ci['updated']), args.shards, args.workers)


def do_text(args):
    ci, sc_dates, entries = load_inputs()
    cache = load_cache()
    todo = [(c, e['i'], e['d']) for c, e in entries if int(e['d'][:4]) >= args.since and scorable(e) and f'{c}/{e["i"]}' not in cache]
    print(f'text: {len(todo)} decisions to read')
    fetch_text(todo, args.shards, args.workers)


# ---------------------------------------------------------------- checks

def selftest():
    assert njudges('Bybee, Callahan, and Collins') == 3
    assert njudges('Murguia, Chief Judge, and W. Fletcher, Bennett, Nguyen, Owens, Bress, Bumatay, Forrest, VanDyke, Mendoza and Johnstone, Circuit Judges') >= 6
    shard = {'ops': [{'k': 'majority', 'p': [['We join the Fifth Circuit. The circuits are divided. As the dissent says, this is a question of first impression.', []]]},
                     {'k': 'majority', 'p': [['SMITH, Circuit Judge, dissenting: I respectfully dissent.', []]]}]}
    t = text_signals(shard)
    assert t['join'] == 1 and t['split'] == 1 and t['first_imp'] == 1 and t['dissent'] >= 2 and t['ncirc'] == 1, t
    e = {'i': 1, 'n': 'United States v. Doe', 'd': '2021-05-01', 'c': '1 F.4th 1', 'j': 'A, B, and C', 'k': ['am4'], 'sc': ['x', 'y'], 'op': ['majority']}
    v = features(e, 'ca9', {'x': '2020-01-01', 'y': '2022-01-01'}, t)
    assert 'split' not in v and v['split_txt'] == 1
    assert features(e, 'ca9', {}, {})['split_txt'] == 0
    assert v['us_crim'] == 1 and v['court_ca9'] == 1 and v['k_am4'] == 1 and v['dissent'] == 1 and v['enbanc'] == 0
    assert abs(v['nsc'] - math.log(2)) < 1e-9          # the 2022 case decided after the circuit decision is not counted
    assert not scorable({'c': "500 F. App'x 1"}) and scorable({'c': '1 F.4th 1'}) and scorable({'c': ''})
    asof = dt.date(2024, 1, 1)
    assert outcome(dict(e, rv=['s', 3]), {'s': '2022-06-01'}, asof) == 1
    assert outcome(dict(e, rv=['s', 3]), {'s': '2023-06-01'}, asof) == 0
    assert outcome(dict(e, c=''), {}, asof) is None
    assert outcome(dict(e, d='2023-01-01'), {}, asof) is None
    assert outcome(e, {}, asof) == 0
    for days, hit in [(730, 1), (731, 0)]:
        linked = dt.date.fromisoformat(e['d']) + dt.timedelta(days=days)
        assert outcome(dict(e, rv=['s', 3]), {'s': linked.isoformat()}, asof) == hit
    model = {'b0': -5.0, 'f': [['dissent', 0.5, 0.1, 0.3], ['corp', -0.2, 0.2, 0.4]]}
    p, why = score_one(model, {'dissent': 1, 'corp': 1})
    assert why == ['dissent'] and 0 < p < 1
    assert auc([0, 1, 0, 1], [0.1, 0.9, 0.2, 0.8]) == 1.0
    print('ok')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--text', action='store_true')
    ap.add_argument('--fit', action='store_true')
    ap.add_argument('--score', action='store_true')
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--force', action='store_true', help='write the model even if it does not beat the baselines')
    ap.add_argument('--shards', default=os.path.join(ROOT, 'data', 'raw', 'circuits', 'shards'))
    ap.add_argument('--since', type=int, default=START)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--lam', type=float, default=LAMBDA)
    a = ap.parse_args()
    if a.test:
        selftest()
    if a.text:
        do_text(a)
    if a.fit:
        do_fit(a)
    if a.score:
        do_score(a)
    if not (a.test or a.text or a.fit or a.score):
        ap.print_help()
