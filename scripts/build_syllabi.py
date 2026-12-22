"""Builds docs/data/syllabi.js from scripts/syllabi.txt: each week's cases matched to the site's cases by name (misses are
printed and dropped), articles chosen by topic tag and citation count (free copy preferred), videos and Guide links from the Guide
topics, textbooks looked up in the Books section by title, with
the chapters recommended for each week (R lines), and primary sources (P lines) linked to the library reader at the
assigned section: P|ref|label (blank: the source's own title)|note, where ref is
  fed:78                         The Federalist No. 78
  doc:<id>                       a founding document (library-documents.js), e.g. doc:articles
  book:<id>:<part title prefix>  a part of a library book (site-data/lib), matched by the start of its title (blank:
                                 the first part, or with @words the first part that holds them)
and may end in @<words>: the first heading or paragraph that starts with (or else contains) those words, so the link
opens the reader at that paragraph (?p=N). A ref that can't be found is reported as a miss.   python scripts/build_syllabi.py"""
import json, re, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosslinks as bc
nt = lambda s: re.sub(r'[^a-z0-9]+', '', (s or '').lower().replace('&', 'and'))
cases = bc.load_js('docs/data/scotus.js', 'cases'); imp = bc.load_js('docs/data/case_impact.js', 'c'); ess = set(bc.load_js('docs/data/essential.js'))
byname = {}
for c in cases:
    if c.get('s') == 1 and not c.get('cit'): continue
    byname.setdefault(nt(re.sub(r'\s*\(\d\)$', '', c['n'])), []).append(c)
GEN = set('the of and v vs united states state states city county company co inc corp corporation board dept department commission ex rel in re et al no for to'.split())
def toks(side):
    ws = re.findall(r"[a-z0-9]+", side.lower())
    return [w for w in ws if w not in GEN and len(w) > 1] or [w for w in ws if w != 'the']
cidx = []
for c in cases:
    parts = re.split(r'\s+v\.\s+', re.sub(r'\s*\(\d\)$', '', c['n']), maxsplit=1)
    if len(parts) == 2: cidx.append((toks(parts[0]), toks(parts[1]), c))
def find_case(name):
    parts = re.split(r'\s+v\.\s+', name, maxsplit=1)
    if len(parts) < 2:
        k = nt(name); cs = byname.get(k)
        return max(cs, key=lambda c: (c['id'] in ess, (imp.get(c['id']) or [0, 0, 0])[2]))['id'] if cs else None
    p1, p2 = toks(parts[0]), toks(parts[1])
    def ok(a, b):
        k = min(len(a), len(b), 3)
        return k > 0 and a[:k] == b[:k] and (len(a) <= 3 or len(a) == len(b) or True)
    cs = [c for t1, t2, c in cidx if ((ok(p1, t1) and ok(p2, t2)) or (not p1 and ok(p2, t2)))]
    if len(p1) > 1 and p1[0] in ('new', 'american', 'national'):
        cs = [c for c in cs if toks(c['n'].split(' v. ')[0])[:2] == p1[:2]] or cs
    if not cs: return None
    return max(cs, key=lambda c: (c['id'] in ess, (imp.get(c['id']) or [0, 0, 0])[2]))['id']
D = bc.load_js('site-data/articles/articles.js'); arts = D['articles']
G = {t['id']: t for t in bc.load_js('docs/data/guide.js', 'topics')}
B = json.loads((lambda s: s[s.index('{'):s.rindex('}') + 1])(open('docs/data/books.js', encoding='utf-8').read()))['books']
def find_book(t):
    k = nt(t)
    for b in B:
        if nt(b['title']) == k or nt(b['title']).startswith(k): return b['id']
ENR = bc.load_js('docs/data/enrich.js') if os.path.exists('docs/data/enrich.js') else {}
VPOOL = {}
for t in G.values():
    for k in ('videos', 'lectures'):
        for v in t.get(k) or []: VPOOL.setdefault(v['id'], dict(v, g=set()))['g'].add(t['id'])
for v in bc.load_js('docs/data/lectures.js')['videos']:
    VPOOL.setdefault(v['id'], dict(v, g=set()))['g'].update(v.get('gt') or [])
# Hand-reviewed videos for weeks the site's own videos don't cover (scripts/outline_videos.py finds candidates; scripts/syllabi_videos.txt
# lists the picks: course id|week title|video id|title|channel|length).
PINV = {}
if os.path.exists('scripts/syllabi_videos.txt'):
    for l in open('scripts/syllabi_videos.txt', encoding='utf-8'):
        q = l.rstrip(chr(10)).split('|')
        if len(q) >= 6 and not l.startswith('#'): PINV.setdefault((q[0], q[1]), []).append({'id': q[2], 't': q[3], 'ch': q[4], 'len': q[5]})
# Week keywords (scripts/syllabi_kw.txt: course id|week title|phrase;phrase;...). Weeks without a line fall back to phrases taken from the
# week title and the first party of each assigned case.
KW = {}; PIN = {}; CLASSIC = {}   # PIN: hand-picked articles listed first (course id|week title|pin|ids); CLASSIC: the week's
# "Classic readings" section (course id|week title|classic|ids), kept out of the week's other articles
if os.path.exists('scripts/syllabi_kw.txt'):
    for l in open('scripts/syllabi_kw.txt', encoding='utf-8'):
        q = l.rstrip('\n').split('|')
        if len(q) == 4 and q[2] == 'pin' and not l.startswith('#'): PIN[(q[0], q[1])] = [x.strip() for x in q[3].split(';') if x.strip()]
        elif len(q) == 4 and q[2] == 'classic' and not l.startswith('#'): CLASSIC[(q[0], q[1])] = [x.strip() for x in q[3].split(';') if x.strip()]
        elif len(q) == 3 and not l.startswith('#'): KW[(q[0], q[1])] = [x.strip().lower() for x in q[2].split(';') if x.strip()]
AMBIG = {'brown', 'roe', 'smith', 'jones', 'wade', 'lee', 'reed', 'scott', 'baker', 'moore', 'allen', 'turner', 'carson', 'murphy', 'harris', 'ex', 'young', 'arizona', 'texas', 'california', 'ohio', 'new', 'virginia', 'florida', 'georgia', 'maryland', 'oregon', 'colorado', 'wisconsin', 'kansas', 'illinois', 'michigan'}
GENX = {'west', 'virginia', 'national', 'american', 'federal', 'general', 'public', 'social', 'first', 'second', 'international', 'university', 'department', 'service', 'board', 'regents', 'city', 'town', 'people', 'house', 'senate', 'free', 'trump', 'biden', 'obama'}
STOPW = set('the and for with from that this law legal power powers clause rule rules'.split())
def case_names(cnames):
    out = []
    for n in cnames:
        for side in re.split(r'\s+v\.\s+', n, maxsplit=1)[:2]:
            t = toks(side)
            if t and len(t[0]) >= 4 and t[0] not in GENX and t[0] not in ('united', 'states'): out.append(t[0]); break
    return out
def week_terms(cid, title, cnames):
    ph = KW.get((cid, title))
    if ph is None: ph = [x.strip().lower() for x in re.split(r'[:,]| and ', title) if len(x.strip()) > 4]
    return ph, case_names(cnames)
def has(txt, term):
    return term in txt and re.search(r'(?<![a-z0-9])' + re.escape(term), txt) is not None
APOOL = None
def artxt(a):
    e = ENR.get(a['id']); return ' '.join([a.get('ab') or '', ' '.join(a.get('kw') or []), (e[1] if e else ''), ' '.join(e[0]) if e else '']).lower()
def pick_articles(ph, cn, n=4):
    global APOOL
    if APOOL is None:
        APOOL = [(a, a['t'].lower(), artxt(a)) for a in arts if not a.get('rv') and (a.get('oa') or a.get('pdf')) and a.get('c')]
    scored = []
    for a, ti, tx in APOOL:
        sc = 0; hits = 0
        for t in ph:
            if t[0] == '-':
                if has(ti, t[1:]) or has(tx, t[1:]): sc -= 8
                continue
            if has(ti, t): sc += 4; hits += 1
            elif has(tx, t): sc += 2 + min(1, tx.count(t) // 3); hits += 1
        ch = 0
        for t in cn:
            k = t + ' v' if t in AMBIG else t
            if has(ti, k): sc += 3; ch += 1
            elif has(tx, k): sc += 2; ch += 1
        sc += min(ch, 3) * 0
        if sc >= 6 and hits >= 1 and hits + ch >= 2: scored.append((sc * (1 + math.log(1 + a['c']) / 4), a))
    scored.sort(key=lambda x: -x[0]); out = []; seen = set()
    for sc, a in scored:
        if a['j'] in seen and len(out) < n - 1 and len(seen) < 3: continue
        out.append(a['id']); seen.add(a['j'])
        if len(out) == n: break
    return out
def pick_videos(ph, cn, gids, used, n=2):
    sc = []
    for v in VPOOL.values():
        if v['id'] in used: continue
        ti = v['t'].lower(); s_ = sum(3 for t in ph if t[0] != '-' and has(ti, t)) + sum(3 for t in cn if has(ti, t + ' v' if t in AMBIG else t))
        if s_ and set(gids) & v['g']: s_ += 1
        if s_ >= 3: sc.append((s_, -len(v['t']), v))
    sc.sort(key=lambda x: (-x[0], x[1])); return [x[2] for x in sc[:n]]
LIBDIR = 'site-data/lib'
def libjs(path):
    s = open(path, encoding='utf-8').read(); return json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
FED = bc.load_js('docs/data/library-federalist.js'); DOCS = bc.load_js('docs/data/library-documents.js')
LIBIX = {b['id']: b for b in bc.load_js('docs/data/lib-index.js')}
def norm(t): return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9§ ]+', ' ', (t or '').lower().replace('’', "'"))).strip()
def locate(blocks, loc):
    k = norm(loc)
    for test in (lambda t: t.startswith(k), lambda t: k in t):
        for i, t in enumerate(blocks):
            if test(norm(t)): return i
def short_author(a): return re.split(r',| and |;', a or '')[0].strip()
def primary(ref):
    ref, _, loc = ref.partition('@'); kind, _, rest = ref.partition(':')
    if kind == 'fed':
        f = next((f for f in FED if str(f['n']) == rest), None)
        if not f: return None
        i = locate(f['paras'], loc) if loc else None
        if loc and i is None: return None
        return {'h': f'library/federalist/{f["n"]}' + (f'?p={i}' if i is not None else ''), 't': f'The Federalist No. {f["n"]}',
                's': ' · '.join(x for x in (f.get('author') or '', '1787–88') if x)}
    if kind == 'doc':
        d = next((d for d in DOCS if d['id'] == rest), None)
        if not d: return None
        i = locate(d['paras'], loc) if loc else None
        if loc and i is None: return None
        return {'h': f'library/doc/{d["id"]}' + (f'?p={i}' if i is not None else ''), 't': d['title'], 's': str(d['year'])}
    if kind == 'book':
        bid, _, part = rest.partition(':')
        if bid not in LIBIX or not os.path.exists(f'{LIBDIR}/{bid}.js'): return None
        B = libjs(f'{LIBDIR}/{bid}.js'); k = norm(part)
        ns = [n for n, (t, w) in enumerate(B['toc'], 1) if norm(t).startswith(k)] if part else list(range(1, len(B['toc']) + 1)) if loc else [1]
        for n in ns:
            C = libjs(f'{LIBDIR}/{bid}-{n}.js')
            i = locate([x[1] for x in C['b']], loc) if loc else None
            if loc and i is None: continue
            t = re.sub(r'\s*\(\d+ of \d+\)$', '', B['toc'][n - 1][0]) if part or loc else B['title']
            return {'h': f'library/book/{bid}/{n}' + (f'?p={i}' if i is not None else ''), 't': t,
                    's': ' · '.join(x for x in (B['title'] if part or loc else short_author(B['author']), str(B['year'])) if x)}
CLAUSES = {c['id']: c['name'] for c in bc.load_js('docs/data/constitution.js', 'clauses')}
# The Founders' Constitution (Kurland and Lerner, eds., University of Chicago Press and Liberty Fund; all rights reserved, so only linked, never
# copied): the page that lists the founding-era documents for each clause, keyed by the site's clause id. The listing is the basis of the
# clause tags in scripts/syllabi.txt (P lines, fields 5 and 6).
FC_BASE = 'https://press-pubs.uchicago.edu/founders/tocs/'
FC_PAGE = {k: FC_BASE + v + '.html' for k, v in {
    'preamble': 'preamble', 'legislative-vesting': 'a1_1', 'house-composition': 'a1_2_1', 'apportionment': 'a1_2_3',
    'senate-composition': 'a1_3_1-2', 'elections-clause': 'a1_4_1', 'speech-debate': 'a1_6_1', 'origination': 'a1_7_1',
    'presentment': 'a1_7_2-3', 'taxing-spending': 'a1_8_1', 'commerce': 'a1_8_3_commerce', 'war-powers': 'a1_8_11',
    'militia': 'a1_8_15', 'necessary-proper': 'a1_8_18', 'habeas': 'a1_9_2', 'attainder-ex-post-facto': 'a1_9_3',
    'contract-clause': 'a1_10_1', 'executive-vesting': 'a2_1_1', 'commander-in-chief': 'a2_2_1', 'pardon': 'a2_2_1',
    'treaty': 'a2_2_2-3', 'appointments': 'a2_2_2-3', 'take-care': 'a2_3', 'judicial-vesting': 'a3_1',
    'cases-controversies': 'a3_2_1', 'treason': 'a3_3_1-2', 'guarantee': 'a4_4', 'article-v': 'a5', 'supremacy': 'a6_2',
    'religious-test': 'a6_3', 'ratification-clause': 'a7', 'establishment': 'amendI_religion', 'free-exercise': 'amendI_religion',
    'free-speech': 'amendI_speech', 'free-press': 'amendI_speech', 'assembly-petition': 'amendI_assembly',
    'second-amendment': 'amendII', 'third-amendment': 'amendIII', 'fourth-amendment': 'amendIV',
    'grand-jury': 'amendV-VI_criminal_process', 'double-jeopardy': 'amendV-VI_criminal_process',
    'self-incrimination': 'amendV-VI_criminal_process', 'sixth-trial': 'amendV-VI_criminal_process',
    'confrontation': 'amendV-VI_criminal_process', 'counsel': 'amendV-VI_criminal_process', 'due-process-5': 'amendV_due_process',
    'seventh-amendment': 'amendVII', 'eighth-amendment': 'amendVIII', 'ninth-amendment': 'amendIX', 'tenth-amendment': 'amendX',
    'eleventh-amendment': 'amendXI', 'twelfth-amendment': 'amendXII'}.items()}
courses = []; miss = []
for line in open('scripts/syllabi.txt', encoding='utf-8'):
    line = line.rstrip('\n')
    if not line or line.startswith('#'): continue
    p = line.split('|')
    if p[0] == 'COURSE':
        bks = []
        for t in p[5].split(';'):
            b = find_book(t)
            if b: bks.append(b)
            else: miss.append('book: ' + t)
        courses.append({'id': p[1], 'title': p[2], 'level': p[3], 'blurb': p[4], 'books': bks, 'weeks': []})
    elif p[0] == 'R':
        b = find_book(p[1])
        if b: courses[-1]['weeks'][-1].setdefault('r', []).append({'b': b, 'ch': p[2]})
        else: miss.append('reading: ' + p[1])
    elif p[0] == 'P':
        x = primary(p[1])
        if x:
            if len(p) > 2 and p[2]: x['t'] = p[2]
            if len(p) > 3 and p[3]: x['n'] = p[3]
            if len(p) > 4 and p[4]:      # clauses the text informed: [site clause id, name, Founders' Constitution page or ''], with the basis
                cl = []
                for cid in p[4].split(','):
                    if cid not in CLAUSES: miss.append('clause: ' + cid)
                    else: cl.append([cid, CLAUSES[cid], FC_PAGE.get(cid, '')])
                if cl: x['cl'] = cl
                if len(p) > 5 and p[5]: x['bs'] = p[5]
            courses[-1]['weeks'][-1].setdefault('p', []).append(x)
        else: miss.append('primary source: ' + p[1])
    elif p[0] == 'W':
        gids = [g for g in p[2].split(',') if g in G]
        cids = []
        for n in p[4].split(';'):
            c = find_case(n)
            if c and c not in cids: cids.append(c)
            elif not c: miss.append('case: ' + n)
        # articles and up to two videos a week are chosen by keyword relevance (titles, abstracts, "what it argues" notes), never a video
        # the course already used; a week with nothing relevant goes without rather than with a loosely tagged piece
        used = courses[-1].setdefault('_used', set())
        cnames = [x for x in p[4].split(';')]
        ph, cn = week_terms(courses[-1]['id'], p[1], cnames)
        vids = [v for v in PINV.get((courses[-1]['id'], p[1]), []) if v['id'] not in used][:2]
        for v in vids: used.add(v['id'])
        for v in pick_videos(ph, cn, gids, used, 2 - len(vids)):
            used.add(v['id']); vids.append({'id': v['id'], 't': v['t'], 'ch': v.get('ch'), 'len': v.get('len')})
        known = {x['id'] for x in arts}
        kl = [x for x in CLASSIC.get((courses[-1]['id'], p[1]), []) if x in known]
        for x in CLASSIC.get((courses[-1]['id'], p[1]), []):
            if x not in known: print('classic reading not in the article index:', courses[-1]['id'], p[1], x)
        pin = [x for x in PIN.get((courses[-1]['id'], p[1]), []) if x not in kl]
        wk = {'t': p[1], 'g': gids, 'c': cids, 'a': pin + [x for x in pick_articles(ph, cn, 4 - min(len(pin), 2) + len(kl)) if x not in pin and x not in kl][:min(4 - min(len(pin), 2), 5 - len(pin))], 'v': vids}
        if kl: wk['k'] = kl
        courses[-1]['weeks'].append(wk)
for c in courses: c.pop('_used', None)
open('docs/data/syllabi.js', 'w', encoding='utf-8', newline='').write('window.SYLLABI=' + json.dumps({'courses': courses}, ensure_ascii=False, separators=(',', ':')) + ';')
print(len(courses), 'courses', sum(len(c['weeks']) for c in courses), 'weeks', sum(len(w['c']) for c in courses for w in c['weeks']), 'case slots;', sum(len(w.get('p', [])) for c in courses for w in c['weeks']), 'primary sources;', len(miss), 'misses')
print('\n'.join(miss))
