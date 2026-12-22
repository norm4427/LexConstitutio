"""Check the research assistant's ranking offline, against the built index (docs/data/rs/).

Mirrors the scoring in docs/app-assistant.js (keep the two in step) so ranking changes can be tried without a browser.
    python scripts/research_eval.py "What did Marbury hold?" ...   prints the top results for each question
    python scripts/research_eval.py --test                         runs scripts/research_questions.json, prints precision at 5
"""
import collections, glob, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_research_index as B
import time
import build_plain_topics as PT

D = B.D
RS = os.path.join(D, 'rs')
QSTOP = set('''hold held holds holding say said says decide decided decides rule ruled rules ruling mean means meaning back still
today now currently current recently recent case cases court supreme scotus law tell explain doe happen happened think
whether question answer go goe far much way summary about'''.split())
GENERIC = set('''united states state america american people city county board commission department co inc company corp
corporation ex rel parte re matter of v'''.split())
# lay words → the terms the sources use; added to the query at a lower weight (same table as app-assistant.js)
EXPAND = {'fire': ['removal', 'remove'], 'fired': ['removal'], 'firing': ['removal'], 'gun': ['firearm', 'arms'],
          'firearm': ['arms'], 'president': ['executive'], 'agency': ['administrative'], 'speech': ['expression'],
          'religion': ['religious', 'establishment'], 'church': ['religious', 'establishment'], 'prayer': ['establishment'],
          'abortion': ['pregnancy'], 'police': ['search', 'seizure'], 'phone': ['cell'], 'warrant': ['search'],
          'race': ['racial'], 'black': ['racial'], 'affirmative': ['race', 'admission'], 'gay': ['sexual', 'orientation'],
          'marriage': ['marry'], 'vote': ['voting', 'electoral'], 'gerrymander': ['redistricting', 'apportionment'],
          'gerrymandering': ['redistricting', 'apportionment'], 'death': ['capital'], 'execution': ['capital'],
          'lawyer': ['counsel'], 'attorney': ['counsel'], 'jail': ['prison', 'incarceration'], 'prisoner': ['inmate'],
          'immigrant': ['alien', 'immigration'], 'immigration': ['alien'], 'tax': ['taxing'], 'spending': ['spending'],
          'congress': ['legislative'], 'war': ['military'], 'treaty': ['foreign'], 'judge': ['judicial'],
          'privacy': ['private'], 'property': ['taking'], 'seize': ['taking', 'seizure'], 'eminent': ['taking'],
          'union': ['labor'], 'corporate': ['corporation'], 'money': ['campaign', 'contribution'], 'censorship': ['speech'],
          'flag': ['speech', 'symbolic'], 'student': ['school'], 'school': ['education'], 'sue': ['standing', 'suit'],
          'state': [], 'interstate': ['commerce'], 'business': ['commerce'], 'regulate': ['regulation', 'commerce'],
          'nondelegation': ['delegation', 'intelligible'], 'delegate': ['delegation'], 'impeach': ['impeachment'],
          'pardon': ['clemency'], 'citizenship': ['citizen', 'naturalization'], 'slavery': ['slave'],
          'die': ['suicide', 'euthanasia', 'refuse'], 'dying': ['suicide', 'euthanasia'], 'force': ['commandeer', 'compel'],
          'hate': ['offensive', 'viewpoint'], 'poor': ['indigent'], 'indigent': ['counsel'], 'arrested': ['custodial', 'interrogation', 'miranda'],
          'arrest': ['custodial'], 'silent': ['self', 'incrimination'], 'executed': ['capital'], 'execute': ['capital'],
          'child': ['juvenile', 'minor'], 'children': ['juvenile', 'minor'], 'teen': ['juvenile'], 'teenager': ['juvenile'],
          'sixteen': ['juvenile'], 'seventeen': ['juvenile'], 'kid': ['juvenile', 'minor'], 'insurance': ['mandate'],
          'sex': ['gender'], 'women': ['gender', 'sex'], 'woman': ['gender', 'sex'], 'cruel': ['punishment']}
KIND_W = {'c': 1.0, 'n': 1.15, 'k': 1.1, 'f': 0.8, 'o': 0.75, 's': 0.95, 'u': 0.9, 'a': 0.85, 'r': 0.85, 'p': 0.75}
SECTION = re.compile(r'(?:\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?\s*(?:§+|sec(?:tion|\.)?)?|§+|\bsec(?:tion|\.))\s*(\d+[a-z]*(?:-\d+[a-z]*)?)\b', re.I)
_meta = None


def named_sections(q, m):
    if 'sections' not in m:
        m['sections'] = {}
        for i, d in enumerate(m['docs']):
            if d[0] == 'u':
                k = d[1][0].lower()
                m['sections'].setdefault(k, i)
                m['sections'].setdefault(k.split('/')[1], i)
    return [i for i in (m['sections'].get((a[0] + '/' if a[0] else '') + a[1].lower()) for a in SECTION.findall(q)) if i is not None][:3]


def meta():
    global _meta
    if _meta is None:
        m = B.load(os.path.join(RS, 'meta.js'))
        docs, p2d = [], []
        for kind, rows in m['G'].items():
            for r in rows:
                np = r[-1]
                docs.append((kind, r, len(p2d), np))
                p2d += [len(docs) - 1] * np
        m['docs'], m['p2d'] = docs, p2d
        m['ci'] = {r[0]: r for r in B.load(os.path.join(D, 'caseindex.js'))['n']}
        m['art'] = {a['id']: a for a in B.load(os.path.join(D, '../../site-data/articles/articles.js'))['articles']}
        _meta = m
    return _meta


_sh, _tx = {}, {}
def shard(i):
    if i not in _sh:
        _sh[i] = B.load(os.path.join(RS, 'x-%d.js' % i).replace('\\', '/')) if False else json.loads(
            open(os.path.join(RS, 'x-%d.js' % i), encoding='utf-8').read().split('=', 2)[-1].rstrip(';'))
    return _sh[i]


def text(pid):
    m = meta()
    k = pid // m['per']
    if k not in _tx:
        _tx[k] = json.loads(open(os.path.join(RS, 't-%d.js' % k), encoding='utf-8').read().split('=', 2)[-1].rstrip(';'))
    t = _tx[k][pid % m['per']]
    if t == '':
        kind, r, p0, np = m['docs'][m['p2d'][pid]]
        a = m['art'].get(r[0], {})
        t = (a.get('ab') or a.get('t') or '')[:1400]
    return t


def qterms(q):
    """[(term, weight)]: the query's own words at 1, their expansions at 0.45"""
    toks = [t for t in B.tok(re.sub(r'(?i)\bgood law\b', ' ', q)) if t not in QSTOP]
    seen, out = {}, []
    for t in toks:
        if t not in seen:
            seen[t] = 1
            out.append([t, 1.0])
    for t in list(toks):
        for x in EXPAND.get(t, []):
            x = B.stem(x)
            if x not in seen:
                seen[x] = 1
                out.append([x, 0.45])
    t = topic(q)
    for x in B.tok(t['w']) if t else []:   # the legal words for an everyday question (data/plain_topics.txt)
        if x not in seen:
            seen[x] = 1
            out.append([x, TOPIC_W])
    return out


TOPIC_W, TOPIC_FLOOR, TOPIC_LIFT = 0.3, 0.6, 1.6
_tp = None
def topic(q):
    global _tp
    if '--no-topics' in sys.argv or B.tok(q) in (['ar15'], ['ak47'], ['m16'], ['b52'], ['k12']):   # a model name on its own
        return None
    if _tp is None:
        _tp = PT.load('plain-topics.js')
    return PT.match(_tp, q)


_imps = None
def pctl(v):
    global _imps
    import bisect
    if _imps is None:
        _imps = sorted((r[5] or 0) for r in meta()['ci'].values())
    return bisect.bisect_left(_imps, v) / len(_imps)


def title_of(doc):
    m = meta()
    kind, r, p0, np = doc
    if kind == 'c':
        c = m['ci'].get(r[0])
        return '%s, %s (%s)' % (c[1], c[2], c[3]) if c else r[0]
    if kind == 'a':
        a = m['art'].get(r[0], {})
        return '%s (%s)' % (a.get('t', r[0]), a.get('y', ''))
    return r[1]


def search(q, k=10, sem=None, beta=0.6):
    m = meta()
    terms = qterms(q)
    recent = bool(re.search(r'\b(back|still|today|now|current(ly)?|recent(ly)?|modern|revived?|revival|good law)\b', q, re.I))
    sc = collections.defaultdict(float)
    hits = collections.defaultdict(int)
    nt = 0
    rare = set()
    for t, wt in terms:
        sh = shard(B.fnv(t) % m['shards'])
        arr = sh.get(t)
        if not arr:
            continue
        nt += wt
        if wt == 1 and arr[0] / 100 >= 4.5:   # NAME_IDF: a case-name boost needs a distinctive word
            rare.add(t)
        idf = arr[0] / 100 * wt
        pid = 0
        for i in range(1, len(arr), 2):
            pid += arr[i]
            sc[pid] += idf * arr[i + 1] / 14
            hits[pid] += wt
    nt = max(1, nt)
    # passage → document
    dsc = collections.defaultdict(list)
    for pid, s in sc.items():
        s *= (0.4 + 0.6 * hits[pid] / nt)
        dsc[m['p2d'][pid]].append((s, pid))
    tset = set(t for t, w in terms if w == 1)
    base = {}
    for di, lst in dsc.items():
        lst.sort(reverse=True)
        base[di] = [lst[0][0] + (0.25 * lst[1][0] if len(lst) > 1 else 0), lst[0][1]]
    if sem:
        # blend: keyword score scaled to the best keyword document, plus BETA x meaning score scaled the same way
        kmax = max([v[0] for v in base.values()] or [1]) or 1
        for di in base:
            base[di][0] /= kmax
        for di, (ss, pid) in sem.items():
            if di in base:
                base[di][0] += beta * ss
            else:
                base[di] = [beta * ss, pid]
    # the leading decisions on the topic the question means are always in the running, in the table's order
    t, lead = topic(q), {}
    if t and base:
        floor = TOPIC_FLOOR * max(v[0] for v in base.values())
        where = {d[1][0]: i for i, d in enumerate(m['docs']) if d[0] == 'c'}
        for i, c in enumerate(t['c']):
            di = where.get(c[0])
            if di is not None:
                lead[di] = TOPIC_LIFT - 0.08 * i
                base.setdefault(di, [0, m['docs'][di][2]])
                base[di][0] = max(base[di][0], floor)
    # a section named in the question leads (namedSections in app-assistant.js)
    if base:
        most = max(v[0] for v in base.values())
        for i, di in enumerate(named_sections(q, m)):
            base[di] = [most, base.get(di, [0, m['docs'][di][2]])[1]]
            lead[di] = 3.4 - 0.2 * i
    res = []
    for di, (s, pid) in base.items():
        kind, r, p0, np = m['docs'][di]
        s *= KIND_W[kind] * lead.get(di, 1)
        if kind == 'r' and r[3] < int(time.strftime('%Y')) - 7:
            s *= 0.8
        if kind == 'c':
            c = m['ci'].get(r[0])
            pc = 0.7 if c and not c[5] and c[3] >= 2018 else pctl((c[5] if c else 0) or 0)   # impact data stops about 2020
            s *= 1 + 0.25 * pc
            name = set(B.tok(c[1])) - GENERIC if c else set()
            p1 = set(B.tok(c[1].split(' v. ')[0])) - GENERIC if c else set()
            if p1 and p1 <= rare:
                s *= 1 + 2.0 * pc ** 4
            if name & rare:
                s *= 1 + 1.2 * min(1, len(name & rare) / max(1, min(len(name), 2))) * pc * pc
            if recent and c:
                s *= 1 + 0.35 * max(0, (c[3] - 1990)) / 36
            if r[0] in m['O']:
                s *= 0.9
        res.append((s, di, pid))
    res.sort(reverse=True)
    return terms, res[:k]


_V = None
def vec_index():
    """the packed vectors as the browser sees them (rs/vec.js + rs/v-*.bin)"""
    global _V
    if _V is None:
        import numpy
        info = B.load(os.path.join(RS, 'vec.js'))
        Q = numpy.concatenate([numpy.fromfile(os.path.join(RS, 'v-%d.bin' % i), dtype=numpy.int8) for i in range(info['files'])])
        Q = Q.reshape(-1, info['dim']).astype(numpy.float32)
        P = numpy.array(info['P'], dtype=numpy.float32).reshape(384, info['dim'])
        _V = (info, Q, numpy.array(info['mean'], dtype=numpy.float32), P, numpy.array(info['scale'], dtype=numpy.float32))
    return _V


_embed = None
def semantic(q, top=300):
    """{doc: (score 0..1, best passage)} from the meaning vectors; mirrors semantic() in app-assistant.js"""
    global _embed
    import numpy
    import build_research_vectors as BV
    if _embed is None:
        _embed = BV.session()
    info, Q, mean, P, scale = vec_index()
    v = _embed([info['qprefix'] + q])[0]
    qq = (v - mean) @ P
    qq /= numpy.linalg.norm(qq)
    sims = Q @ (qq * scale)
    idx = numpy.argpartition(-sims, top)[:top]
    idx = idx[numpy.argsort(-sims[idx])]
    hi, lo = float(sims[idx[0]]), float(sims[idx[-1]])
    m = meta()
    out = {}
    for p in idx:
        di = m['p2d'][int(p)]
        if di not in out:
            out[di] = (max(0.0, (float(sims[p]) - lo) / max(1e-6, hi - lo)), int(p))
    return out


def run_test(use_sem=False, beta=0.6, quiet=False):
    qs = json.load(open(os.path.join(os.path.dirname(__file__), 'research_questions.json'), encoding='utf-8'))
    tot = hit = 0
    for item in qs:
        sem = semantic(item['q']) if use_sem else None
        terms, res = search(item['q'], 5, sem, beta)
        keys = [meta()['docs'][di][1][0] for s, di, pid in res]
        ok = sum(1 for kk in keys if kk in item['good'])
        tot += ok / 5
        hit += 1 if ok else 0
        if not quiet:
            print('%.1f  %s%s' % (ok / 5, item['q'], '' if ok else '   <- miss: got ' + ', '.join(keys[:3])))
    print('%s mean precision at 5: %.2f; at least one good result in the top 5: %d of %d' % (
        ('hybrid beta=%.2f' % beta) if use_sem else 'keyword only', tot / len(qs), hit, len(qs)))


def main_hybrid():
    run_test(False, quiet=True)
    for beta in (0.3, 0.5, 0.7, 1.0, 1.5):
        run_test(True, beta, quiet=True)


def show(q, k=10, sem=False):
    m = meta()
    terms, res = search(q, k, semantic(q) if sem else None)
    print('\n### %s   terms=%s' % (q, terms))
    for s, di, pid in res:
        doc = m['docs'][di]
        print('  %5.2f [%s] %s | %s | %s' % (s, doc[0], title_of(doc)[:80], m['labels'][m['L'][pid]], text(pid)[:110].replace('\n', ' ')))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--test']:
        run_test('--sem' in sys.argv)
    elif sys.argv[1:2] == ['--sem']:
        for q in sys.argv[2:]:
            show(q, sem=True)
    else:
        for q in sys.argv[1:]:
            show(q)
