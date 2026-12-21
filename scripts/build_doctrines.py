"""Build docs/data/doctrines.js: the doctrine landing pages (#/doctrines) and the home-page doctrine map.

Reads the taxonomy in doctrine_taxonomy.py and joins material already on the site:
  cases     the guide topic and advanced-section case lists (curated), the local model's case topic tags
            (case-tags.js) and Supreme Court Database issue codes (issues.js); ranked curated first, then
            by citation PageRank (case_impact.js)
  articles  the guide/advanced reading lists, then articles whose title (or abstract, when the article
            carries one of the doctrine's topics) matches the doctrine's pattern; ranked by citations
  stances   camp descriptions and leading opinions from the taxonomy; AI-assigned camp labels for cases
            and articles from data/raw/doctrine_stances/labels.json when that file exists (local model,
            scripts/doctrine_stances.py), shown on the site as AI-assigned
Run:  python scripts/build_doctrines.py   (then sh scripts/stamp.sh and python scripts/fix_text.py)
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import doctrine_taxonomy as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
MAX_CASES = 400      # per doctrine, after ranking
MAX_ARTICLES = 300

def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

S = load('scotus')['cases']
byId = {c['id']: c for c in S}
byCit = {}
for c in S:
    if c.get('cit'): byCit.setdefault(c['cit'], c['id'])
TAGS = load('case-tags')
ISS = load('issues')['c']
IMP = load('case_impact')['c']
G = {t['id']: t for t in load('guide')['topics']}
ADV = {}
for p in load('advanced')['parts']:
    for s in p['sections']: ADV[p['id'] + '/' + s['id']] = (p, s)
ART = load('articles')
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
    ranked = sorted(src, key=lambda c: (-(src[c] & 1), -imp(c)))
    fullSrc[d['id']] = set(src)
    total_cases = len(ranked)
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
    for a in arts:
        if a['id'] in curated: continue
        if rx.search(a['t']): hits.append((0, a))
        elif atp & set(a.get('tp', [])) and rx.search(a.get('ab') or ''): hits.append((1, a))
    hits.sort(key=lambda h: (h[0], -(h[1].get('c') or 0)))   # title matches first, then abstract matches; most cited first
    hits = [h[1] for h in hits]
    alist = curated + [a['id'] for a in hits]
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
    }
    docs.append(rec)
    print(f"{d['id']:26} cases {total_cases:5} (curated {sum(1 for c in src if src[c] & 1):3}, tags {sum(1 for c in src if src[c] & 2):4}, scdb {sum(1 for c in src if src[c] & 4):4})  articles {total_articles:5} (curated {len(curated)})")

# ---------------- minor doctrines (doctrine_minor.py): listed on the parent's page and the index, not on the home map
import doctrine_minor as MN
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
    ranked = sorted(src, key=lambda c: (-(src[c] & 1), -imp(c)))
    total_cases = len(ranked); ranked = ranked[:MAX_CASES]
    for c in ranked: keep_case(c)
    rx = re.compile(mn['re'], re.I); atp = set(par['atp'])
    hits = []
    for a in arts:
        if rx.search(a['t']): hits.append((0, a))
        elif atp & set(a.get('tp', [])) and rx.search(a.get('ab') or ''): hits.append((1, a))
    hits.sort(key=lambda h: (h[0], -(h[1].get('c') or 0)))
    alist = [h[1]['id'] for h in hits]
    docs.append({'id': mn['id'], 'name': mn['name'], 'group': par['group'], 'parent': mn['parent'], 'minor': 1, 'blurb': mn['blurb'],
                 'guide': [], 'adv': [], 'corner': [], 'camps': mcamps, 'cases': [[c, src[c]] for c in ranked], 'nCases': total_cases,
                 'articles': alist[:MAX_ARTICLES], 'nArticles': len(alist), 'nCurArt': 0,
                 'method': {a: [t for t in artById[a].get('tp', []) if t in ('originalism', 'living')] for a in alist[:MAX_ARTICLES] if any(t in ('originalism', 'living') for t in artById[a].get('tp', []))},
                 'lab': lab_with_ops(mn['id'], mcamps, DRAFT.get(mn['id'], {}).get('lab', {})) if mcamps else {}})
    print(f"  minor {mn['id']:28} cases {total_cases:4} (leading {sum(1 for c in src if src[c] & 1)})  articles {len(alist):4}")

if problems:
    print('\n'.join(problems)); sys.exit(1)

out = {
    'generated': __import__('datetime').date.today().isoformat(),
    'groups': T.GROUPS, 'd': docs, 'cases': out_cases,
    'src': 'Cases: the Guide and Advanced doctrine lists, case topic tags (local AI model) and Supreme Court Database issue codes (Spaeth et al.); ranked by citation PageRank (Caselaw Access Project, CourtListener). Articles: the Guide reading lists, reviewed journal additions and title/abstract matching.',
}
with open(os.path.join(DATA, 'doctrines.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('window.DOCTRINES=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
# small index for the home-page map and the #/doctrines index, so the home page does not load the full file
idx = {'groups': T.GROUPS, 'd': [[d['id'], d['name'], d['group'], d['blurb'], d['nCases'], d['nArticles']] + ([d['parent']] if d.get('minor') else []) for d in docs]}
with open(os.path.join(DATA, 'doctrines-index.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('window.DOCTRINES_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
print('wrote doctrines.js', os.path.getsize(os.path.join(DATA, 'doctrines.js')) // 1024, 'KB;', len(out_cases), 'cases')
