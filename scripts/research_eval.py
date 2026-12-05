"""Check the research assistant's ranking offline, against the built index (docs/data/rs/).

Mirrors the scoring in docs/app-assistant.js (keep the two in step) so ranking changes can be tried without a browser.
    python scripts/research_eval.py "What did Marbury hold?" ...   prints the top results for each question
    python scripts/research_eval.py --test                         runs scripts/research_questions.json, prints precision at 5
"""
import collections, glob, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_research_index as B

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
          'hate': ['offensive', 'viewpoint'], 'sex': ['gender'], 'women': ['gender', 'sex'], 'woman': ['gender', 'sex'], 'cruel': ['punishment']}
KIND_W = {'c': 1.0, 'n': 1.15, 'k': 1.1, 'f': 0.8, 'o': 0.75, 's': 0.95, 'a': 0.85}
_meta = None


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
        m['art'] = {a['id']: a for a in B.load(os.path.join(D, 'articles.js'))['articles']}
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
    return out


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


def search(q, k=10):
    m = meta()
    terms = qterms(q)
    recent = bool(re.search(r'\b(back|still|today|now|current(ly)?|recent(ly)?|modern|revived?|revival)\b', q, re.I))
    sc = collections.defaultdict(float)
    hits = collections.defaultdict(int)
    nt = 0
    for t, wt in terms:
        sh = shard(B.fnv(t) % m['shards'])
        arr = sh.get(t)
        if not arr:
            continue
        nt += wt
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
    res = []
    for di, lst in dsc.items():
        lst.sort(reverse=True)
        s = lst[0][0] + (0.25 * lst[1][0] if len(lst) > 1 else 0)
        kind, r, p0, np = m['docs'][di]
        s *= KIND_W[kind]
        if kind == 'c':
            c = m['ci'].get(r[0])
            pc = pctl((c[5] if c else 0) or 0)
            s *= 1 + 0.25 * pc
            name = set(B.tok(c[1])) - GENERIC if c else set()
            p1 = set(B.tok(c[1].split(' v. ')[0])) - GENERIC if c else set()
            if p1 and p1 <= tset:
                s *= 1 + 2.0 * pc ** 4
            if name & tset:
                s *= 1 + 1.2 * min(1, len(name & tset) / max(1, min(len(name), 2))) * pc * pc
            if recent and c:
                s *= 1 + 0.35 * max(0, (c[3] - 1990)) / 36
            if r[0] in m['O']:
                s *= 0.9
        res.append((s, di, lst[0][1]))
    res.sort(reverse=True)
    return terms, res[:k]


def show(q, k=10):
    m = meta()
    terms, res = search(q, k)
    print('\n### %s   terms=%s' % (q, terms))
    for s, di, pid in res:
        doc = m['docs'][di]
        print('  %5.2f [%s] %s | %s | %s' % (s, doc[0], title_of(doc)[:80], m['labels'][m['L'][pid]], text(pid)[:110].replace('\n', ' ')))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--test']:
        qs = json.load(open(os.path.join(os.path.dirname(__file__), 'research_questions.json'), encoding='utf-8'))
        tot = hit = 0
        for item in qs:
            terms, res = search(item['q'], 5)
            keys = [meta()['docs'][di][1][0] for s, di, pid in res]
            ok = sum(1 for kk in keys if kk in item['good'])
            tot += ok / 5
            hit += 1 if ok else 0
            print('%.1f  %s%s' % (ok / 5, item['q'], '' if ok else '   <- miss: got ' + ', '.join(keys[:3])))
        print('mean precision at 5: %.2f; at least one good result in the top 5: %d of %d' % (tot / len(qs), hit, len(qs)))
    else:
        for q in sys.argv[1:]:
            show(q)
