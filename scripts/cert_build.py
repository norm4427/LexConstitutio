"""Build step of the cert watch (run through scripts/cert_watch.py --build).

Reads the cached docket pages (data/raw/certwatch/dockets/) and parsed order lists, and writes:
  docs/data/certwatch.js        window.CERTWATCH: summary by Term, order days, the backtest, and every petition of the current
                                and previous Term that is pending, was granted, GVR'd, has a cert-stage signal, or a linked
                                circuit decision (compact records; key in REC below)
  docs/data/certwatch-20<yy>.js window.CERTWATCH_20<yy>: every petition docketed in that Term (the "All petitions" view)
  docs/data/certwatch-links.js  window.CERTWATCH_LINKS: circuit decision id -> [docket, status, chance] (circuit case pages, splits)
  data/raw/certwatch/backtest.md

Compact record (REC): d docket, n name, i in forma pauperis, lc lower court, cc court-of-appeals code, cx circuit decision
"<court>-<year>/<id>", sp split id, kd docketed, st status (P pending, D denied, G granted, R summarily reversed/affirmed,
V granted-vacated-remanded, X dismissed or withdrawn), sd status date, ol order-list index, rq response requested, cv CVSG
date, sgb SG brief filed, rl relists, cf conferences, am cert-stage amicus briefs, us 1 federal government petitioner,
ur 1 federal government respondent, cap capital case, rs response filed, w response waived, js justices noted (dissent from
denial or would grant), p chance of full review (pending petitions that have been to conference), stage (pending: 'resp'
waiting for a response, 'dist' distributed, 'conf' considered at conference, 'hold' held).

The chance of review is a logistic regression on the signals above, fitted to petitions the Court has already disposed of
(each read as of the day before the Court acted) and checked on a later Term it was not fitted to.
"""
import collections, datetime, glob, json, math, os, re, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emergency_fetch import strip, iso, info, proceedings

RAW = 'data/raw/certwatch'
DK = os.path.join(RAW, 'dockets')
URL = 'https://www.supremecourt.gov/docket/docketfiles/html/public/{}.html'
CIRC = {**{f'{o} Circuit': f'ca{i + 1}' for i, o in enumerate(['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh'])},
        'District of Columbia Circuit': 'cadc', 'D.C. Circuit': 'cadc', 'Federal Circuit': 'cafc'}
JUSTICES = ['Roberts', 'Thomas', 'Alito', 'Sotomayor', 'Kagan', 'Gorsuch', 'Kavanaugh', 'Barrett', 'Jackson']


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- parse one docket page

def conf_date(t):
    m = re.search(r'Conference of (\d{1,2})/(\d{1,2})/(\d{4})', t)
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}' if m else ''


def section(h, label, stop):
    i = h.find(label)
    if i < 0:
        return ''
    j = min([k for k in (h.find(s, i + len(label)) for s in stop) if k > 0] or [len(h)])
    return h[i:j]


def short_name(title):
    t = re.sub(r',?\s*(?:Petitioners?|Applicants?)\s*(?=\bv\.)', ' ', title or '')
    t = re.sub(r'\s+', ' ', t).strip()
    if ' v. ' not in t:
        return re.sub(r',?\s*Petitioners?$', '', t)[:120]
    a, b = t.split(' v. ', 1)
    side = lambda s: re.split(r',\s*(?!Inc\b|LLC\b|Ltd\b|L\.L\.C\.|Jr\b|Sr\b|III\b|II\b)', s.strip())[0].strip()
    return f'{side(a)} v. {side(b)}'[:140]


def disposition(t):
    """Status letter for a docket entry that disposes of the petition (or of a direct appeal), else None."""
    u = re.sub(r'\s+', ' ', t.upper())
    if re.search(r'ONLY AS TO|AS TO PETITIONER|AS TO RESPONDENT|AS TO APPELL', u):
        return None          # a ruling about one party only
    if re.match(r'(?:APPLICATION|MOTION TO EXTEND|.*TIME TO FILE)', u) and not re.search(r'\bAND (?:THE )?PETITION', u):
        return None          # extensions of time and other applications
    if re.search(r'VACATED', u) and re.search(r'REMANDED', u) and re.search(r'GRANTED|IN LIGHT OF|FURTHER CONSIDERATION', u):
        return 'V'
    pet = r'PETITIONS? (?:FOR (?:A )?WRITS? OF (?:CERTIORARI|MANDAMUS|HABEAS CORPUS|PROHIBITION)(?: BEFORE JUDGMENT)? )?(?:IS |ARE )?'
    if re.match(r'JUDGMENT (?:IS )?(?:REVERSED|AFFIRMED)', u) or re.search(pet + r'GRANTED.*JUDGMENT (?:IS )?(?:REVERSED|AFFIRMED)', u) \
            or re.match(r'(?:FOR THE REASONS .*)?WE (?:REVERSE|AFFIRM)\b', u) or re.match(r'THE JUDGMENT (?:IS|OF THE .*? IS) (?:REVERSED|AFFIRMED)', u):
        return 'R'
    if re.search(pet + r'GRANTED', u) or re.match(r'PROBABLE JURISDICTION NOTED|FURTHER CONSIDERATION OF THE QUESTION OF JURISDICTION', u):
        return 'G'
    if re.search(r'(?:^|\bAND (?:THE )?)' + pet + r'DENIED', u):
        return 'D'
    if re.search(r'PETITION (?:FOR (?:A )?WRIT OF CERTIORARI )?(?:IS )?DISMISSED|DISMISSED - RULE 46|DISMISSED PURSUANT TO RULE|CASE REMOVED FROM DOCKET|'
                 r'^CASE CONSIDERED CLOSED|APPEAL (?:IS )?DISMISSED|LACKS A QUORUM', u):
        return 'X'
    if re.match(r'MOTION .*FORMA PAUPERIS DENIED,? AND (?:THE )?PETITION .*DISMISSED', u):
        return 'X'
    return None


def justices_noted(t):
    out = []
    for j in JUSTICES:
        if re.search(rf'Justice {j}\b[^.]*(?:would grant|dissent)', t) or (j == 'Roberts' and re.search(r'Chief Justice[^.]*(?:would grant|dissent)', t)):
            out.append(j)
    return out


def parse_page(h, dk):
    rows = proceedings(h)
    title = info(h, 'Title')
    if not title and not rows:
        return None
    r = {'d': dk, 'n': short_name(title), 'title': title}
    if int(dk.split('-')[1]) >= 5001:
        r['i'] = 1
    r['kd'] = iso(info(h, 'Docketed')) or (rows[0][0] if rows else '')
    lc = info(h, 'Lower Ct')
    r['lc'] = re.sub(r'^United States Court of Appeals for the ', '', lc)[:90]
    cc = next((v for k, v in CIRC.items() if lc.endswith(k)), None)
    if cc:
        r['cc'] = cc
    r['lnos'] = info(h, 'Case Numbers').strip('() ')
    r['ldate'] = iso(info(h, 'Decision Date')) or ''
    if re.search(r'CAPITAL CASE', h):
        r['cap'] = 1
    pet = section(h, 'Attorneys for Petitioner', ['Attorneys for Respondent', 'Other Attorneys'])
    resp = section(h, 'Attorneys for Respondent', ['Other Attorneys', 'Attorneys for Petitioner'])
    # the Solicitor General's office (Department of Justice, 950 Pennsylvania Ave.) represents the federal government here
    if re.search(r'usdoj\.gov|950 Pennsylvania Ave', pet, re.I):
        r['us'] = 1
    if re.search(r'usdoj\.gov|950 Pennsylvania Ave', resp, re.I):
        r['ur'] = 1
    r['_rows'] = [(d or '', t) for d, t, _ in rows]
    st = None
    for d, t in r['_rows']:
        s = disposition(t)
        if s:
            st, r['sd'] = s, d
            js = justices_noted(t)
            if js:
                r['js'] = js
            break
    r['st'] = st or 'P'
    return r


def signals(r, asof, pending=False):
    """Cert-stage signals from docket entries dated before `asof` (exclusive).
    Conferences: a distribution is cancelled when the conference is rescheduled, or when the Court calls for a response or for
    the Solicitor General's views before it meets. A conference that passes without any action, followed by a new distribution,
    is a relist; for a pending petition, a past conference with no action yet counts too. cf counts conferences held."""
    s = {'rq': 0, 'rs': 0, 'w': 0, 'rp': 0, 'cv': '', 'sgb': 0, 'am': 0, 'cf': 0, 'rl': 0, 'dist': 0, 'next': ''}
    sched = ''
    for d, t in r['_rows']:
        if d and d >= asof:
            break
        tl = t.lower()
        reset = False
        if re.match(r'response requested', tl):
            s['rq'] = 1
            reset = True
        elif re.match(r'brief of respondents?\b.*\bin opposition filed', tl):
            s['rs'] = 1
        elif re.match(r'waiver of (?:the )?right of respondents?', tl) or re.match(r'waiver of right', tl):
            s['w'] = 1
        elif re.match(r'reply of petitioners?', tl):
            s['rp'] = 1
        elif 'solicitor general is invited to file a brief' in tl:
            s['cv'] = d
            reset = True
        elif re.match(r'brief amicus curiae of united states filed', tl) and s['cv']:
            s['sgb'] = 1
        elif re.match(r'brief amic(?:us|i) curiae of ', tl) and 'not accepted' not in tl and not re.match(r'brief amicus curiae of united states', tl):
            s['am'] += 1
        elif tl.startswith('distributed for conference'):
            c = conf_date(t)
            if c:
                if sched and sched < (d or c):
                    s['cf'] += 1
                    s['rl'] += 1          # the last conference passed with no action, and the petition is set for another
                sched = c
                s['dist'] = 1
        elif tl.startswith('rescheduled'):
            sched = ''
        if reset and sched:
            if sched <= (d or ''):
                s['cf'] += 1              # the call for a response or for the SG's views came out of that conference
            sched = ''
    if sched:
        if sched < asof:
            s['cf'] += 1                  # the conference the Court acted at, or (pending) one that passed with no action yet
            if pending:
                s['rl'] += 1
        else:
            s['next'] = sched
    return s


# ---------------------------------------------------------------- circuit index links

def dk_norm(x):
    out = {f'{a}-{int(b)}' for a, b in re.findall(r'(?<!\d)(\d{2})-(\d{1,6})(?!\d)', x or '')}
    for m in re.finditer(r'(?<!\d)(\d{2})-(\d{1,6})((?:/\d{1,6})+)', x or ''):
        out |= {f'{m.group(1)}-{int(b)}' for b in m.group(3).split('/') if b}
    return out


def circuit_index(min_year):
    idx = collections.defaultdict(list)
    for f in glob.glob('docs/data/circuit-index/*.js'):
        key = os.path.basename(f)[:-3]
        if not key.rsplit('-', 1)[1].isdigit() or int(key.rsplit('-', 1)[1]) < min_year:
            continue
        s = open(f, encoding='utf-8').read()
        court = key.rsplit('-', 1)[0]
        for e in json.loads(s[s.index('=[', s.index('CIRCUIT_IX[')) + 1:].rstrip().rstrip(';')):
            for n in dk_norm(e.get('no')):
                idx[court, n].append((e.get('d') or '', key, str(e['i']), 1 if e.get('cn') else 0))
    return idx


def link_circuit(r, idx):
    if not r.get('cc'):
        return None
    cands = {}
    for n in dk_norm(r.get('lnos')):
        for c in idx.get((r['cc'], n), []):
            cands[c[2]] = c
    if not cands:
        return None
    exact = [c for c in cands.values() if r['ldate'] and c[0] == r['ldate']]
    before = sorted(c for c in cands.values() if c[0] <= (r['ldate'] or r['kd'] or '9999'))
    pick = exact or before[-1:]
    if not pick:
        return None
    if not exact and r['ldate'] and pick[0][0] < r['ldate']:
        # the decision on the docket's date is not in the index (often an unpublished order): link only when it is within
        # a year (an en banc or panel rehearing of the indexed decision), else leave it unlinked
        if (datetime.date.fromisoformat(r['ldate']) - datetime.date.fromisoformat(pick[0][0])).days > 400:
            return None
    return max(pick)


# ---------------------------------------------------------------- model

FEATS = ['ifp', 'us', 'ur', 'cap', 'rq', 'rs', 'w_only', 'rp', 'cvsg', 'sgb', 'am1', 'am3', 'relist1', 'relist2', 'ca', 'state', 'split', 'cn']


def fvec(r, s):
    am = s['am']
    rl = s['rl']
    lc = r.get('lc', '')
    return [1 if r.get('i') else 0, r.get('us', 0), r.get('ur', 0), r.get('cap', 0), s['rq'], s['rs'], 1 if s['w'] and not s['rs'] else 0,
            s['rp'], 1 if s['cv'] else 0, s['sgb'], 1 if am >= 1 else 0, 1 if am >= 3 else 0, 1 if rl >= 1 else 0, 1 if rl >= 2 else 0,
            1 if r.get('cc') else 0, 1 if re.search(r'Supreme Court of|Court of Appeals? of|Court of Criminal Appeals', lc) and not r.get('cc') else 0,
            1 if r.get('sp') else 0, r.get('_cn', 0)]


def fit(X, y, lam=1.0, iters=100):
    """L2-penalized logistic regression by Newton's method with a backtracking line search. Some signals never occur with a
    grant (no in forma pauperis petition granted after a waiver, for instance), which sends plain Newton steps off to
    infinity; the penalty keeps those weights finite and the line search keeps every step downhill."""
    X = np.hstack([np.ones((len(X), 1)), np.asarray(X, float)])
    y = np.asarray(y, float)
    w = np.zeros(X.shape[1])
    w[0] = math.log((y.mean() + 1e-6) / (1 - y.mean() + 1e-6))
    reg = np.full(X.shape[1], lam)
    reg[0] = 0

    def loss(w):
        z = X @ w
        return float(np.sum(np.logaddexp(0, z) - y * z) + 0.5 * np.sum(reg * w * w))

    cur = loss(w)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -35, 35)))
        g = X.T @ (p - y) + reg * w
        H = (X * (p * (1 - p))[:, None]).T @ X + np.diag(reg + 1e-6)
        step = np.linalg.solve(H, g)
        t = 1.0
        while t > 1e-6:
            nw = w - t * step
            nl = loss(nw)
            if nl <= cur - 1e-4 * t * float(g @ step):
                break
            t /= 2
        else:
            break
        w, done = nw, cur - nl < 1e-9
        cur = nl
        if done:
            break
    return w


def predict(w, X):
    X = np.hstack([np.ones((len(X), 1)), np.asarray(X, float)])
    return 1 / (1 + np.exp(-np.clip(X @ w, -35, 35)))


def auc(y, p):
    y, p = np.asarray(y), np.asarray(p)
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return float('nan')
    order = np.argsort(np.concatenate([pos, neg]))
    ranks = np.empty(len(order))
    ranks[order] = np.arange(1, len(order) + 1)
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


# ---------------------------------------------------------------- build

def build():
    today = datetime.date.today().isoformat()
    pages = sorted(glob.glob(os.path.join(DK, '*.html')))
    recs = []
    for p in pages:
        dk = os.path.basename(p)[:-5]
        r = parse_page(open(p, encoding='utf-8', errors='replace').read(), dk)
        if r:
            recs.append(r)
    log('parsed', len(recs), 'docket pages')
    # order lists: date -> url; which list disposed of each docket
    parsed = json.load(open(os.path.join(RAW, 'orders', 'parsed.json'), encoding='utf-8')) if os.path.exists(os.path.join(RAW, 'orders', 'parsed.json')) else {}
    olist = sorted(parsed.values(), key=lambda o: (o['date'], o['kind'] != 'list', o['url']))
    oi = {o['url']: i for i, o in enumerate(olist)}
    by_date = collections.defaultdict(list)
    for o in olist:
        by_date[o['date']].append(o)
    # circuit links and splits
    idx = circuit_index(2008)
    split_of = {}
    try:
        s = open('docs/data/splits.js', encoding='utf-8').read()
        for x in json.loads(s[s.index('{'):].rstrip().rstrip(';'))['s']:
            for dd in x.get('ds', []):
                split_of[str(dd[0])] = x['id']
    except Exception as e:
        log('splits not read:', e)
    nlink = 0
    for r in recs:
        c = link_circuit(r, idx)
        if c:
            r['cx'] = f'{c[1]}/{c[2]}'
            r['_cn'] = c[3]
            if c[2] in split_of:
                r['sp'] = split_of[c[2]]
            nlink += 1
        if r['st'] == 'P':
            # the docket page can lag the order list by a day: a petition an order list lists under CERTIORARI GRANTED (or
            # summary dispositions) counts as granted (GVR'd) from that order day
            for o in olist:
                if r['d'] in o.get('gr', []) or r['d'] in o.get('gvr', []):
                    r['st'], r['sd'] = ('G' if r['d'] in o.get('gr', []) else 'V'), o['date']
                    r['_rows'] = [x for x in r['_rows'] if x[0] < o['date']]
                    break
        if r['st'] != 'P' and r.get('sd'):
            hit = [o for o in by_date.get(r['sd'], []) if r['d'] in o.get('all', [])] or [o for o in by_date.get(r['sd'], []) if o['kind'] == 'list']
            if hit:
                r['ol'] = oi[hit[0]['url']]
    log('linked to a circuit decision:', nlink)
    # signals as of the day the Court acted (decided) or today (pending)
    for r in recs:
        asof = r['sd'] if r['st'] != 'P' and r.get('sd') else '9999-12-31'
        s = signals(r, asof if r['st'] != 'P' else today, r['st'] == 'P')
        r['_s'] = s
        if s['cv']:
            # a CVSG'd petition waits for the brief: hold the training snapshot to the state before the invitation as well
            pass
    # ---- model: fit on disposed petitions (granted/summary vs denied), Term by Term backtest
    train = [r for r in recs if r['st'] in ('G', 'R', 'D') and r['_s']['cf'] >= 1]
    terms = sorted({r['d'][:2] for r in train})
    bt = []
    for t in terms[1:]:
        tr = [r for r in train if r['d'][:2] < t]
        te = [r for r in train if r['d'][:2] == t]
        if len(tr) < 500 or len([r for r in tr if r['st'] != 'D']) < 20:
            continue
        w = fit([fvec(r, r['_s']) for r in tr], [r['st'] != 'D' for r in tr])
        p = predict(w, [fvec(r, r['_s']) for r in te])
        y = np.array([r['st'] != 'D' for r in te], float)
        bins = []
        for lo, hi in ((0, .01), (.01, .05), (.05, .2), (.2, .5), (.5, 1.01)):
            m = (p >= lo) & (p < hi)
            if m.sum():
                bins.append([lo, hi, int(m.sum()), round(float(p[m].mean()), 4), round(float(y[m].mean()), 4)])
        top = np.argsort(-p)
        k = int(y.sum())
        bt.append({'term': '20' + t, 'n': len(te), 'granted': k, 'auc': round(float(auc(y, p)), 3),
                   'brier': round(float(((p - y) ** 2).mean()), 4), 'topk': int(y[top[:k]].sum()) if k else 0, 'bins': bins})
    w = fit([fvec(r, r['_s']) for r in train], [r['st'] != 'D' for r in train]) if train else None
    coef = {f: round(float(v), 3) for f, v in zip(['bias'] + FEATS, w)} if w is not None else {}
    log('model:', len(train), 'disposed petitions;', 'backtest', bt)
    # ---- score pending petitions
    for r in recs:
        s = r['_s']
        if r['st'] == 'P':
            r['stage'] = 'conf' if s['cf'] else 'dist' if s['next'] else 'resp'
            if s['cf'] and w is not None:
                r['p'] = round(float(predict(w, [fvec(r, s)])[0]), 4)
    # ---- write
    yy_now = datetime.date.today().year % 100 - (0 if datetime.date.today().month >= 7 else 1)
    terms_all = sorted({r['d'][:2] for r in recs})
    keep_terms = {str(yy_now), str(yy_now - 1)}

    def compact(r):
        s = r['_s']
        o = {k: r[k] for k in ('d', 'n', 'i', 'lc', 'cc', 'cx', 'sp', 'kd', 'st', 'sd', 'ol', 'us', 'ur', 'cap', 'js', 'p', 'stage') if r.get(k) not in (None, '', 0, [])}
        for k in ('rq', 'rs', 'w', 'sgb', 'am', 'cf'):
            if s[k]:
                o[k] = s[k]
        if s['cv']:
            o['cv'] = s['cv']
        if s['next'] and r['st'] == 'P':
            o['nx'] = s['next']
        if s['rl']:
            o['rl'] = s['rl']
        return o

    summ = {}
    for t in terms_all:
        rs = [r for r in recs if r['d'][:2] == t]
        c = collections.Counter(r['st'] for r in rs)
        summ['20' + t] = {'n': len(rs), 'paid': sum(1 for r in rs if not r.get('i')), 'P': c['P'], 'D': c['D'], 'G': c['G'], 'R': c['R'], 'V': c['V'], 'X': c['X'],
                          'cvsg': sum(1 for r in rs if r['_s']['cv']), 'relisted': sum(1 for r in rs if r['_s']['rl'])}
    notable = [compact(r) for r in recs if r['d'][:2] in keep_terms and (r['st'] in ('P', 'G', 'R', 'V') or r.get('cx') or r['_s']['cv'] or r['_s']['am'] or r.get('js') or r['_s']['rl'])]
    notable = [x for x in notable if x['st'] != 'P' or x.get('p') is not None or x.get('cx') or x.get('stage')]
    # trim pending in forma pauperis petitions with no response and no link (thousands, nearly all denied) to the full-Term files
    notable = [x for x in notable if not (x['st'] == 'P' and x.get('i') and not x.get('cx') and x.get('stage') == 'resp' and not x.get('rq'))]
    days = []
    for o in olist:
        if o['date'][:2] != '20':
            continue
        d = sum(1 for r in recs if r.get('ol') == oi[o['url']] and r['st'] == 'D')
        g = sum(1 for r in recs if r.get('ol') == oi[o['url']] and r['st'] in ('G', 'R'))
        v = sum(1 for r in recs if r.get('ol') == oi[o['url']] and r['st'] == 'V')
        days.append([o['date'], o['url'], 1 if o['kind'] == 'list' else 0, d, g, v])
    W = {'updated': today, 'src': 'Supreme Court of the United States, docket pages and order lists (supremecourt.gov)',
         'terms': summ, 'orders': days, 'model': {'coef': coef, 'n': len(train), 'backtest': bt}, 'p': notable}
    write_js('docs/data/certwatch.js', 'CERTWATCH', W)
    for t in terms_all:
        rows = [compact(r) for r in recs if r['d'][:2] == t]
        for x in rows:
            x.pop('lc', None) if x.get('cc') else None
        s = 'window.CERTWATCH_20' + t + '=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';'
        write_text(f'docs/data/certwatch-20{t}.js', s)
    links = {}
    for r in recs:
        if r.get('cx'):
            cid = r['cx'].split('/')[1]
            prev = links.get(cid)
            if not prev or r['d'] > prev[0]:
                links[cid] = [r['d'], r['st'], r.get('p', None), r.get('sd') or r.get('kd') or '']
    write_js('docs/data/certwatch-links.js', 'CERTWATCH_LINKS', links)
    with open(os.path.join(RAW, 'backtest.md'), 'w', encoding='utf-8') as f:
        f.write(f'# Cert watch backtest ({today})\n\nFitted on {len(train)} petitions disposed of after at least one conference.\n\n')
        f.write('Coefficients (log-odds): ' + ', '.join(f'{k} {v:+.2f}' for k, v in coef.items()) + '\n\n')
        for b in bt:
            f.write(f"OT{b['term']}: {b['n']} petitions, {b['granted']} granted; AUC {b['auc']}, Brier {b['brier']}; of the top {b['granted']} by score, {b['topk']} were granted\n")
            for lo, hi, n, pm, ym in b['bins']:
                f.write(f'  predicted {lo:.0%}-{min(hi, 1):.0%}: {n} petitions, mean predicted {pm:.1%}, granted {ym:.1%}\n')
    log('wrote certwatch.js:', len(notable), 'petitions;', len(links), 'circuit links; Terms', summ)


def write_text(p, s):
    old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
    if old != s:
        open(p, 'w', encoding='utf-8', newline='').write(s)


def write_js(p, var, obj):
    body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    old = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    # keep the file unchanged when only the date moved
    if old:
        try:
            o = json.loads(old[old.index('=') + 1:].rstrip().rstrip(';'))
            if isinstance(o, dict) and 'updated' in o and isinstance(obj, dict):
                if json.dumps(dict(o, updated=None), sort_keys=True) == json.dumps(dict(obj, updated=None), sort_keys=True):
                    return
        except Exception:
            pass
    write_text(p, f'window.{var}=' + body + ';')


if __name__ == '__main__':
    build()
