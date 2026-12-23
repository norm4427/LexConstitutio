"""Build docs/data/doctrines.js: the doctrine landing pages (#/doctrines) and the home-page doctrine map.

Reads the taxonomy in doctrine_taxonomy.py and joins material already on the site:
  cases     the guide topic and advanced-section case lists (curated), the local model's case topic tags
            (case-tags.js) and Supreme Court Database issue codes (issues.js); ranked curated first, then
            by citation PageRank (case_impact.js). Reviewed citations use bit 128 (data/doctrine_citations.json).
  articles  the guide/advanced reading lists, then articles whose title (or abstract, when the article
            carries one of the doctrine's topics) matches the doctrine's pattern; ranked by citations
  stances   camp descriptions and leading opinions from the taxonomy; AI-assigned camp labels for cases
            and articles from data/raw/doctrine_stances/labels.json when that file exists (local model,
            scripts/doctrine_stances.py), shown on the site as AI-assigned
  question presented  doctrines assigned to a case at grant (data/pending_doctrines.json "cases", by docket number,
            assigned by Claude from the question presented; source bit 32) carry over once the case is decided; a decided
            case of the 2025 Term on not listed there gets the strict phrase rules build_pending.py uses for granted
            cases (bit 64)

Outputs:
  docs/data/doctrines.js          each doctrine's first view: the top MAX_CASES cases and MAX_ARTICLES articles (as before)
  docs/data/doctrines-index.js    names and full counts, for the home-page map and the #/doctrines index
  docs/data/doctrine-lists/<id>.js  every doctrine's full membership, no caps, read by the doctrine page's Newest, source
            filter and "All N" views and by build_case_doctrines.py / build_article_doctrines.py:
            window.DOCL_<id with - as _> = {"c": [[case id, source bits], ...] (same order as doctrines.js),
              "r": {case id: [name, cite, year, PageRank, has votes]} for cases not in doctrines.js "cases",
              "a": [[article id, bits], ...]}   article bits: 1 reading list (Guide/Advanced or assigned), 2 title names
            the doctrine, 4 abstract names it (article carries one of the doctrine's topics)
Run:  python scripts/build_doctrines.py   (then sh scripts/stamp.sh and python scripts/fix_text.py)
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import doctrine_taxonomy as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
MAX_CASES = 400      # per doctrine, after ranking
MAX_ARTICLES = 300
LISTS = os.path.join(DATA, 'doctrine-lists')

def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

S = load('scotus')['cases']
byId = {c['id']: c for c in S}
byCit = {}
for c in S:
    if c.get('cit') and not c.get('sp'): byCit.setdefault(c['cit'], c['id'])
TAGS = load('case-tags')
ISS = load('issues')['c']
IMP = load('case_impact')['c']
G = {t['id']: t for t in load('guide')['topics']}
ADV = {}
for p in load('advanced')['parts']:
    for s in p['sections']: ADV[p['id'] + '/' + s['id']] = (p, s)
ART = load('../../site-data/articles/articles')
arts = ART['articles']
artById = {a['id']: a for a in arts}
votes = load('votes')['c']

# Camp labels: data/doctrine_labels.json (Claude-assigned for the top cases and articles, spot-checked; committed). The local
# model's labels (data/raw/doctrine_stances/labels.json) failed their spot-check on Dec 10 and are not used.
labels = {}
lp = os.path.join(ROOT, 'data', 'doctrine_labels.json')
if os.path.exists(lp): labels = json.load(open(lp, encoding='utf-8'))['labels']

# Draft camps for narrower doctrines: data/doctrine_camps_draft.json (Claude, Dec 21 2026). A doctrine's camps and labels go
# live only once its "status" is "approved" (the owner reviews the definitions first). DOCTRINE_CAMPS_PREVIEW=1 builds all
# drafts, for a local look only; never commit a preview build.
DRAFT = {}
dp = os.path.join(ROOT, 'data', 'doctrine_camps_draft.json')
if os.path.exists(dp):
    _dj = json.load(open(dp, encoding='utf-8'))
    _preview = os.environ.get('DOCTRINE_CAMPS_PREVIEW') == '1'
    for _id, _d in _dj['doctrines'].items():
        if _d.get('status') == 'approved' or _preview:
            DRAFT[_id] = {'camps': _d['camps'], 'lab': _dj['labels'].get(_id, {})}
    if _preview: print('PREVIEW: building every draft camp set; do not commit this build')

def imp(cid): return (IMP.get(cid) or [0, 0])[1]

# ---------------- doctrines from the question presented, for decided cases (bits 32 and 64)
import doctrine_minor as MN
from build_pending import rule_doctrines
PEND = json.load(open(os.path.join(ROOT, 'data', 'pending_doctrines.json'), encoding='utf-8'))['cases']
_parent = {m['id']: m['parent'] for m in MN.M}
_known = {d['id'] for d in T.D} | set(_parent)
def question_doctrines(cases, pend, parent, known, rules, rules_from):
    """case id -> {doctrine id: 32 (assigned at grant in pending_doctrines.json) or 64 (phrase rule on the question)}.

    cases: scotus.js records; pend: pending_doctrines.json "cases" (docket -> {"d": [...]}); parent: minor -> parent
    doctrine; rules: question text -> doctrine ids (build_pending.rule_doctrines); rules_from: first Term for the rules."""
    byDocket = collections.defaultdict(list)
    for c in cases:
        if c.get('d'): byDocket[c['d'].strip()].append(c)
    def expand(ids):
        out = []
        for i in ids:
            for x in (i, parent.get(i)):
                if x and x in known and x not in out: out.append(x)
        return out
    qp = collections.defaultdict(dict)
    for dk, e in pend.items():
        m = re.match(r'(\d\d)-', dk)
        for c in byDocket.get(dk, []):
            # the decided case under that docket number from the grant's Term on (docket numbers recur across the centuries)
            if m and str(c['id']).split('/')[0] < '20' + m.group(1): continue
            for did in expand(e.get('d') or []): qp[c['id']][did] = 32
    for c in cases:
        if (c.get('d') or '').strip() in pend or c['id'] in qp: continue   # a curated entry (even []) overrides the rules
        if str(c['id']).split('/')[0] < rules_from: continue
        for did in expand(rules(c.get('q'))): qp[c['id']][did] = 64
    return qp


# The phrase rules carry over only for Terms whose granted cases build_pending.py has covered (the pending pages began
# Dec 16 2026, with the 2025 and 2026 Terms on the daily docket). Lowering this would apply the rules to older decisions
# too (about 196 more case rows, e.g. Plyler v. Doe on Equal protection): new matching, so left for the owner to decide.
QP_RULES_FROM = '2025'
qp = question_doctrines(S, PEND, _parent, _known, rule_doctrines, QP_RULES_FROM)
qpBy = collections.defaultdict(dict)   # doctrine id -> {case id: bit}
for cid, m in qp.items():
    for did, b in m.items(): qpBy[did][cid] = b

# Only reviewed pairs enter the lists. Do not expand a narrow match to its parent.
cited = collections.defaultdict(dict)
with open(os.path.join(ROOT, 'data', 'doctrine_citations.json'), encoding='utf-8') as f:
    for cid, matches in json.load(f).items():
        for did, leads in matches.items():
            if cid not in byId or did not in _known or len(set(leads)) < 2 or cid in leads:
                raise ValueError(f'Invalid citation match: {cid} / {did}')
            cited[did][cid] = leads

out_cases = {}   # case id -> compact record, shared across doctrines
def keep_case(cid):
    c = byId[cid]
    if cid not in out_cases:
        out_cases[cid] = [c['n'], c.get('cit') or '', c.get('y') or 0, round(imp(cid), 4), 1 if cid in votes else 0]
    return cid

def lab_with_ops(did, camps, base=None):
    # a leading opinion that is the Court's own (no note naming a dissent or concurrence) is a sourced camp label for its case
    L = json.loads(json.dumps(labels.get(did, {}) if base is None else base))
    for cp in camps:
        for cid, note in cp['ops']:
            if not note: L.setdefault('c', {}).setdefault(cid, cp['id'])
    return L

problems = []
docs = []
full = {}      # doctrine id -> (every case [id, bits], every article [id, bits]), before the caps
def src_counts(rows):
    n = collections.Counter(b for _, s in rows for b in (1, 2, 4, 8, 32, 64, 128) if s & b)
    return {str(b): n[b] for b in sorted(n)}
fullSrc = {}   # every case a major doctrine collected, before the cap (minor doctrines draw their extra cases from it)
for d in T.D:
    for g in d['guide']:
        if g not in G: problems.append(f"{d['id']}: unknown guide topic {g}")
    for a in d['adv']:
        if a not in ADV: problems.append(f"{d['id']}: unknown advanced section {a}")
    # ---------------- cases
    src = collections.defaultdict(int)   # 1 curated (guide/advanced/leading opinion), 2 case tag, 4 SCDB issue
    for g in d['guide']:
        for c in G.get(g, {}).get('cases', []):
            if c.get('id') in byId: src[c['id']] |= 1
    for a in d['adv']:
        if a in ADV:
            for c in ADV[a][1].get('cases', []):
                if c.get('id') in byId: src[c['id']] |= 1
    camps = []
    for cp in d['camps']:
        ops = []
        for o in cp['ops']:
            cit, _, note = o.partition('|')
            cid = byCit.get(cit)
            if not cid: problems.append(f"{d['id']}/{cp['id']}: no case for {cit}"); continue
            src[cid] |= 1; keep_case(cid); ops.append([cid, note])
        camps.append({'id': cp['id'], 'name': cp['name'], 'desc': cp['desc'], 'ops': ops, 'who': cp['who']})
    tagset = set(d['tags'])
    for cid, tl in TAGS.items():
        if cid in byId and any(t[0] in tagset for t in tl):
            iss = str((ISS.get(cid) or [0, 0])[1])
            if 'tag_scdb_in' in d and iss not in d['tag_scdb_in']: continue
            if 'tag_scdb_out' in d and iss in d['tag_scdb_out']: continue
            src[cid] |= 2
    scdb = set(int(x) for x in d['scdb'])
    for cid, (_, issue) in ISS.items():
        if issue in scdb and cid in byId: src[cid] |= 4
    for cid, b in qpBy.get(d['id'], {}).items(): src[cid] |= b
    for cid in cited.get(d['id'], {}): src[cid] |= 128
    ranked = sorted(src, key=lambda c: (-(src[c] & 1), -imp(c)))
    fullSrc[d['id']] = set(src)
    total_cases = len(ranked)
    fullCases = [[c, src[c]] for c in ranked]
    ranked = ranked[:MAX_CASES]
    for c in ranked: keep_case(c)
    # ---------------- articles
    rx = re.compile(d['re'], re.I)
    atp = set(d['atp'])
    curated = []
    for g in d['guide']: curated += G.get(g, {}).get('articles', [])
    for a in d['adv']:
        if a in ADV: curated += ADV[a][1].get('articles', [])
    curated += [a['id'] for a in arts if d['id'] in a.get('dj', [])]
    curated = [a for a in dict.fromkeys(curated) if a in artById]
    hits = []
    curset = set(curated)
    for a in arts:
        if a['id'] in curset: continue
        if rx.search(a['t']): hits.append((0, a))
        elif atp & set(a.get('tp', [])) and rx.search(a.get('ab') or ''): hits.append((1, a))
    hits.sort(key=lambda h: (h[0], -(h[1].get('c') or 0)))   # title matches first, then abstract matches; most cited first
    alist = curated + [h[1]['id'] for h in hits]
    fullArts = [[a, 1] for a in curated] + [[h[1]['id'], 2 if h[0] == 0 else 4] for h in hits]
    total_articles = len(alist)
    alist = alist[:MAX_ARTICLES]
    # ---------------- interpretive-method lens from the site's existing article topics (keyword-assigned)
    meth = {a: [t for t in artById[a].get('tp', []) if t in ('originalism', 'living')] for a in alist}
    rec = {
        'id': d['id'], 'name': d['name'], 'group': d['group'], 'blurb': d['blurb'],
        'guide': [[g, G[g]['title']] for g in d['guide'] if g in G],
        'adv': [[a, ADV[a][1]['title'], ADV[a][0]['title']] for a in d['adv'] if a in ADV],
        'corner': d['corner'], 'camps': camps,
        'cases': [[c, src[c]] for c in ranked], 'nCases': total_cases,
        'articles': alist, 'nArticles': total_articles, 'nCurArt': len(curated),
        'method': {a: m for a, m in meth.items() if m},
        'lab': lab_with_ops(d['id'], camps),   # {"c": {case id: camp id}, "a": {article id: camp id}, "m": {article id: method}}
        'nSrc': src_counts(fullCases),
    }
    docs.append(rec)
    full[d['id']] = (fullCases, fullArts)
    print(f"{d['id']:26} cases {total_cases:5} (curated {sum(1 for c in src if src[c] & 1):3}, tags {sum(1 for c in src if src[c] & 2):4}, scdb {sum(1 for c in src if src[c] & 4):4})  articles {total_articles:5} (curated {len(curated)})")

# ---------------- minor doctrines (doctrine_minor.py): listed on the parent's page and the index, not on the home map
byName = {}
for c in S: byName.setdefault(c['n'].lower(), c['id'])
parents = {d['id']: d for d in T.D}
caseText = {c['id']: ' '.join(x for x in (c['n'], c.get('h') or '', c.get('ds') or '', c.get('q') or '') if x) for c in S}
for mn in MN.M:
    par = parents.get(mn['parent'])
    if not par: problems.append(f"{mn['id']}: unknown parent {mn['parent']}"); continue
    src = collections.defaultdict(int)
    for o in mn['cases']:
        cit = o.split('|')[0]
        cid = byCit.get(cit)
        if not cid: problems.append(f"{mn['id']}: no case for {cit}"); continue
        src[cid] |= 1
    mcamps = []   # approved draft camps (data/doctrine_camps_draft.json); their leading opinions count as leading cases
    for cp in DRAFT.get(mn['id'], {}).get('camps', []):
        ops = []
        for o in cp['ops']:
            cit, _, note = o.partition('|')
            cid = byCit.get(cit)
            if not cid: problems.append(f"{mn['id']}/{cp['id']}: no case for {cit}"); continue
            src[cid] |= 1; ops.append([cid, note])
        mcamps.append({'id': cp['id'], 'name': cp['name'], 'desc': cp['desc'], 'ops': ops, 'who': cp['who']})
    if mn.get('case_re'):
        crx = re.compile(mn['case_re'], re.I)
        for cid, t in caseText.items():
            # 8: the summary names the doctrine; kept only for cases already in the parent's area, or flagged constitutional
            if crx.search(t) and (cid in fullSrc[mn['parent']] or byId[cid].get('con')): src[cid] |= 8
    for cid, b in qpBy.get(mn['id'], {}).items(): src[cid] |= b
    for cid in cited.get(mn['id'], {}): src[cid] |= 128
    ranked = sorted(src, key=lambda c: (-(src[c] & 1), -imp(c)))
    fullCases = [[c, src[c]] for c in ranked]
    total_cases = len(ranked); ranked = ranked[:MAX_CASES]
    for c in ranked: keep_case(c)
    rx = re.compile(mn['re'], re.I); atp = set(par['atp'])
    hits = []
    for a in arts:
        if rx.search(a['t']): hits.append((0, a))
        elif atp & set(a.get('tp', [])) and rx.search(a.get('ab') or ''): hits.append((1, a))
    hits.sort(key=lambda h: (h[0], -(h[1].get('c') or 0)))
    alist = [h[1]['id'] for h in hits]
    full[mn['id']] = (fullCases, [[h[1]['id'], 2 if h[0] == 0 else 4] for h in hits])
    docs.append({'id': mn['id'], 'name': mn['name'], 'group': par['group'], 'parent': mn['parent'], 'minor': 1, 'blurb': mn['blurb'],
                 'guide': [], 'adv': [], 'corner': [], 'camps': mcamps, 'cases': [[c, src[c]] for c in ranked], 'nCases': total_cases,
                 'articles': alist[:MAX_ARTICLES], 'nArticles': len(alist), 'nCurArt': 0,
                 'method': {a: [t for t in artById[a].get('tp', []) if t in ('originalism', 'living')] for a in alist[:MAX_ARTICLES] if any(t in ('originalism', 'living') for t in artById[a].get('tp', []))},
                 'lab': lab_with_ops(mn['id'], mcamps, DRAFT.get(mn['id'], {}).get('lab', {})) if mcamps else {}, 'nSrc': src_counts(fullCases)})
    print(f"  minor {mn['id']:28} cases {total_cases:4} (leading {sum(1 for c in src if src[c] & 1)})  articles {len(alist):4}")

for doc in docs:
    did = doc['id']
    if did in cited:
        leaders = {cid for cid, bits in full[did][0] if bits & 1}
        for cid, leads in cited[did].items():
            if not set(leads) <= leaders:
                problems.append(f'{did}: recheck citations for {cid}, leading cases changed')
        doc['cited'] = cited[did]

if problems:
    print('\n'.join(problems)); sys.exit(1)

out = {
    'generated': __import__('datetime').date.today().isoformat(),
    'groups': T.GROUPS, 'd': docs, 'cases': out_cases,
    'src': 'Cases: the Guide and Advanced doctrine lists, case topic tags (local AI model), reviewed citations and Supreme Court Database issue codes (Spaeth et al.); ranked by citation PageRank (Caselaw Access Project, CourtListener). Articles: the Guide reading lists, reviewed journal additions and title/abstract matching.',
}
with open(os.path.join(DATA, 'doctrines.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('window.DOCTRINES=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
# small index for the home-page map and the #/doctrines index, so the home page does not load the full file
idx = {'groups': T.GROUPS, 'd': [[d['id'], d['name'], d['group'], d['blurb'], d['nCases'], d['nArticles']] + ([d['parent']] if d.get('minor') else []) for d in docs]}
with open(os.path.join(DATA, 'doctrines-index.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('window.DOCTRINES_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
print('wrote doctrines.js', os.path.getsize(os.path.join(DATA, 'doctrines.js')) // 1024, 'KB;', len(out_cases), 'cases')

# ---------------- full lists, one small file per doctrine (written only when changed; stale files removed)
os.makedirs(LISTS, exist_ok=True)
nbytes = nchanged = 0
for did, (cs, As) in full.items():
    extra = {}
    for cid, _ in cs:
        if cid not in out_cases:
            c = byId[cid]
            extra[cid] = [c['n'], c.get('cit') or '', c.get('y') or 0, round(imp(cid), 4), 1 if cid in votes else 0]
    body = json.dumps({'c': cs, 'r': extra, 'a': As}, ensure_ascii=False, separators=(',', ':'))
    text = 'window.DOCL_' + re.sub(r'[^A-Za-z0-9]', '_', did) + '=' + body + ';\n'
    path = os.path.join(LISTS, did + '.js')
    nbytes += len(text.encode('utf-8'))
    if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
        with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(text)
        nchanged += 1
for fn in os.listdir(LISTS):
    if fn.endswith('.js') and fn[:-3] not in full: os.remove(os.path.join(LISTS, fn))
ncq = sum(1 for cs, _ in full.values() for _, b in cs if b & 32); ncr = sum(1 for cs, _ in full.values() for _, b in cs if b & 64)
print(f'wrote doctrine-lists/: {len(full)} files, {nbytes // 1024} KB ({nchanged} changed); '
      f'{sum(len(cs) for cs, _ in full.values())} case rows, {sum(len(a) for _, a in full.values())} article rows; '
      f'question presented: {ncq} rows assigned at grant, {ncr} by phrase rule')
