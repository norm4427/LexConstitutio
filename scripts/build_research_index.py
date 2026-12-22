"""Build the research assistant's index (docs/data/rs/), used by docs/app-assistant.js (#/ask).

Everything comes from data already on the site, each passage keeping the source the site credits for it:
  cases      docs/data/casesum/*.js (the case-page summary blocks: supremecourt.gov holding, Oyez, U.S. Reports
             syllabus/headnotes, AI briefs) + docs/data/aibriefs/*.js (holding and reasoning, labelled AI-generated)
  commentary docs/data/commentary.js (Constitution Annotated essays, CRS, public domain) and the clause overviews and
             clause texts in docs/data/constitution.js
  articles   site-data/articles/articles.js titles + abstracts (real abstracts; else the labelled AI abstract or AI "argues" line)
  founding   docs/data/library-federalist.js paragraphs, docs/data/corner.js passages (Originalist's Corner)
             docs/data/key-passages/*.js adds the sentences of majority opinions that later decisions quote most, whole
             (data/key_sentences.json, key_passage_sentences.py)
  statutes   docs/data/statutes.js summaries (Wikipedia); data/assistant_sections.json, the text of the most-cited U.S. Code
             sections (build_assistant_sections.py)
  reports    docs/data/crs-legal.js, the summaries of CRS legal reports (public domain)
  splits     docs/data/splits.js, each circuit split's question and sides (written by a model from the opinions: labelled)

Output (lazy-loaded by the page; a query downloads only what it needs):
  rs/meta.js        window.RS_META: documents, passage labels, overruled flags, tokenizer lists
  rs/x-<0..255>.js  keyword (BM25) postings, sharded by a hash of the term
  rs/t-<k>.js       passage texts, 64 per file, fetched only for the passages shown

The tokenizer below must match tok() in docs/app-assistant.js.
Run after rebuilding case summaries, articles, abstracts, commentary, corner, statutes or the library:
    python scripts/build_research_index.py
"""
import collections, glob, json, math, os, re, sys, time, unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(D, 'rs')
SHARDS = 256
PER_TEXT = 64
CAP_POST = 3000          # postings kept per term (highest weights)
K1, B = 1.2, 0.75
CHUNK = 900              # characters per passage for long texts

STOP = set('''a about above after again against all am an and any are as at be because been before being below between both
but by can could did do does doing down during each few for from further had has have having he her here hers herself him
himself his how i if in into is it its itself just me more most my myself no nor not now of off on once only or other our
ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they
this those through to too under until up very was we were what when where which while who whom why will with would you your
yours yourself yourselves v vs also may must shall upon us et al ii iii iv cf id ibid see'''.split())
CANON = {'originalist': 'originalism', 'originalists': 'originalism', 'textualist': 'textualism', 'textualists': 'textualism',
         'nondelegate': 'nondelegation', 'formalist': 'formalism', 'unenumerated': 'unenumerated', 'firearms': 'firearm',
         'guns': 'gun', 'abortions': 'abortion'}


def load(path):
    s = open(path, encoding='utf-8').read().strip().rstrip(';')
    if 'Object.assign(' in s:
        i = s.index('Object.assign(')
        return json.loads(s[s.index(',', i) + 1:].rstrip().rstrip(')'))
    return json.loads(s[s.index('=') + 1:])


MODEL_TERMS = {'ar15', 'ak47', 'm16', 'b52', 'k12'}
HYPH_SKIP = frozenset('a an at be by do go he if in is it me my no of on or so to up us we non pre post sub sec mid re jan feb mar apr may jun jul aug sep sept oct nov dec june july'.split())


def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '').lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'([a-z])\[([a-z]+)\]', r'\1\2', s)
    s = re.sub(r'\[([a-z]+)\]([a-z])', r'\1\2', s)
    s = re.sub(r"(?<=\d)[’'`]s\b", '', s)
    s = re.sub(r"[’'`]", '', s)
    s = re.sub(r'[\u2010\u2011\u2012\u2013\u2212]', '-', s)
    s = re.sub(r'\b(ar|ak|m|b|k)[ -](15|47|16|52|12)s?\b',
               lambda m: m[1] + m[2] if m[1] + m[2] in MODEL_TERMS else m[0], s)
    s = re.sub(r'\bnon-', 'non', s)
    s = re.sub(r'\b([a-z]{1,4})-(\d+[a-z]?)\b', lambda m: m.group(0) if m.group(1) in HYPH_SKIP else m.group(1) + m.group(2), s)
    return re.sub(r'[^a-z0-9]+', ' ', s)


def stem(w):
    if w.isdigit():
        return w
    if len(w) > 4 and w.endswith('ies'):
        w = w[:-3] + 'y'
    elif len(w) > 4 and w.endswith('sses'):
        w = w[:-2]
    elif len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is', 'ous')):
        w = w[:-1]
    return CANON.get(w, w)


def tok(s):
    out = []
    for w in norm(s).split():
        if w in STOP or (len(w) < 2 and not w.isdigit()) or len(w) > 30:
            continue
        out.append(stem(w))
    return out


def fnv(s):
    h = 0x811c9dc5
    for ch in s.encode('ascii', 'ignore'):
        h ^= ch
        h = (h * 0x01000193) & 0xffffffff
    return h


WHOLE = re.compile(r'^[“"]?[A-Z].*[.?!][”"]?$', re.S)   # a quotation that is a sentence, not a clause cut from one
SCAN = re.compile(r"[a-z]-(on|a|the|of|in)\b|\s-\w|\w'(?!s\b|t\b|re\b|ve\b|ll\b|d\b)[a-z]{2}|\ban' ")   # scanning slips


def strip_tags(s):
    s = re.sub(r'<[^>]+>', '', s or '')
    return re.sub(r'\s+', ' ', s.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
                  .replace('&#39;', "'").replace('&nbsp;', ' ')).strip()


def chunks(text, cap=CHUNK, most=3):
    """Split on sentence ends into pieces of about cap characters."""
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= cap * 1.25:
        return [text] if text else []
    parts = re.split(r'(?<=[.;:?!])\s+(?=[A-Z(“"])', text)
    out, cur = [], ''
    for p in parts:
        if cur and len(cur) + len(p) > cap:
            out.append(cur)
            cur = p
            if len(out) >= most:
                break
        else:
            cur = (cur + ' ' + p).strip()
    if cur and len(out) < most:
        out.append(cur)
    return [o[:int(cap * 1.6)] for o in out]


def main():
    t0 = time.time()
    docs, labels, lab_ix, texts, idx_text, pl = [], [], {}, [], [], []

    def lab(name):
        if name not in lab_ix:
            lab_ix[name] = len(labels)
            labels.append(name)
        return lab_ix[name]

    def add_doc(kind, key, title, year, extra, passages):
        """passages: list of (label, text shown, text indexed or None for the same, stored text or None)"""
        passages = [p for p in passages if (p[1] or '').strip()]
        if not passages:
            return
        p0 = len(texts)
        for lb, txt, itxt, store in passages:
            texts.append(txt if store is None else store)
            idx_text.append((title or '') + ' ' + (itxt if itxt is not None else txt))
            pl.append(lab(lb))
        docs.append([kind, key, title, year, p0, len(passages)] + ([extra] if extra is not None else []))

    # ---------------------------------------------------------------- cases
    ci = load(os.path.join(D, 'caseindex.js'))['n']
    cinfo = {r[0]: r for r in ci}
    impacts = sorted(r[5] or 0 for r in ci)
    def pct(v):   # impact decile 0-9
        import bisect
        return min(9, int(10 * bisect.bisect_left(impacts, v or 0) / max(1, len(impacts))))
    cs = {}
    for f in glob.glob(os.path.join(D, 'casesum', '*.js')):
        cs.update(load(f))
    ab = {}
    for f in glob.glob(os.path.join(D, 'aibriefs', '*.js')):
        ab.update(load(f))
    ov = load(os.path.join(D, 'overruled.js'))
    overruled = {}
    for p in ov.get('pairs', []):
        o, g = p.get('o'), p.get('g')
        if o and g and o[0] not in overruled:
            overruled[o[0]] = [g[0], g[1], g[2], g[3], 'Overruled in part' if p.get('p') else 'Overruled']
    for r in ov.get('rep', []):
        c = r.get('c')
        if c and c[0] not in overruled:
            by = (r.get('by') or [[None, '', '', 0]])[0]
            overruled[c[0]] = [by[0], by[1], by[2], by[3], r.get('k') or 'Repudiated']
    kp = {}
    for f in glob.glob(os.path.join(D, 'key-passages', '*.js')):
        t = open(f, encoding='utf-8').read()
        kp.update(json.JSONDecoder().raw_decode(t[t.index(',{') + 1:])[0])
    ks = json.load(open(os.path.join(ROOT, 'data', 'key_sentences.json'), encoding='utf-8'))
    ncase = 0
    for cid in sorted(set(cs) | set(ab), key=lambda k: (-(cinfo.get(k, [0] * 6)[5] or 0), k)):
        r = cinfo.get(cid)
        if not r:
            continue
        ps = []
        for lb, src, txt in cs.get(cid, []):
            name = lb + ' · ' + src
            if lb in ('Syllabus', 'Headnotes'):
                for c in chunks(txt):
                    ps.append((name, c, None, None))
            else:
                ps.append((name, re.sub(r'\s+', ' ', txt).strip(), None, None))
        b = ab.get(cid)
        if b:
            have = {p[0] for p in ps}
            if 'Holding · AI-generated brief' not in have and (b.get('holding') or '').strip():
                ps.append(('Holding · AI-generated brief', b['holding'].strip(), None, None))
            for c in chunks(b.get('reasoning') or '', most=2):
                ps.append(('Reasoning · AI-generated brief', c, None, None))
        # only the Court's own opinion, and only whole sentences: a clause cut from one can say the opposite of what the Court held
        own = ks.get(cid, [])
        for q, _ in own[:4]:
            ps.append(('Key passage · Opinion of the Court (its own words)', q, None, None))
        for q in [q for q in (kp.get(cid) or {}).get('q', []) if q[4][0] == 'majority' and len(q[0]) >= 60 and WHOLE.match(q[0].strip()) and not SCAN.search(q[0])
                  and not any(re.sub(r'\W', '', q[0]) in re.sub(r'\W', '', x[0]) for x in own)][:max(0, 4 - len(own))]:
            ps.append(('Key passage · Opinion of the Court (its own words)', q[0].strip(), None, None))
        add_doc('c', cid, r[1], r[3], [r[2], pct(r[5]), overruled.get(cid)], ps)
        ncase += 1

    # ---------------------------------------------------------------- Constitution Annotated
    adv = load(os.path.join(D, 'advanced.js'))
    sec_part = {s['id']: p['id'] for p in adv['parts'] for s in p['sections']}
    sec_title = {s['id']: s.get('title') or s.get('t') or s['id'] for p in adv['parts'] for s in p['sections']}
    com = load(os.path.join(D, 'commentary.js'))['sections']
    nconan = 0
    seen_essay = set()
    for sec, essays in com.items():
        part = sec_part.get(sec)
        if not part:
            continue
        for e in essays:
            if e['id'] in seen_essay:   # an essay filed under two doctrine sections is indexed once
                continue
            seen_essay.add(e['id'])
            ps = []
            for para in e['p']:
                for c in chunks(strip_tags(para), cap=1000, most=4):
                    ps.append(('Constitution Annotated · CRS', c, None, None))
            add_doc('n', part + '/' + sec + '#' + e['id'], e['title'], 2022, sec_title.get(sec, ''), ps)
            nconan += 1
    con = load(os.path.join(D, 'constitution.js'))
    for c in con['clauses']:
        ps = [('Text · Constitution', c.get('hl') or '', None, None)]
        cn = (c.get('conan') or {}).get('overview') or {}
        for para in cn.get('paras', []):
            for ch in chunks(strip_tags(para), cap=1000, most=3):
                ps.append(('Constitution Annotated · CRS', ch, None, None))
        add_doc('k', c['id'], c['loc'] + (' · ' + c['name'] if c.get('name') and c['name'] != c['loc'] else ''), 1787, None, ps)

    # ---------------------------------------------------------------- founding sources
    for f in load(os.path.join(D, 'library-federalist.js')):
        ps = []
        for para in f['paras']:
            for c in chunks(strip_tags(para), cap=1000, most=3):
                ps.append(('The Federalist', c, None, None))
        add_doc('f', str(f['n']), 'The Federalist No. %d: %s' % (f['n'], f.get('title', '')), 1788, f.get('author', ''), ps)
    corner = load(os.path.join(D, 'corner.js'))
    src_name = {s['id']: s['name'] for s in corner['sources']}
    src_year = {s['id']: s.get('year', '') for s in corner['sources']}
    topic_name = {t['id']: t['name'] for t in corner['topics']}
    p_topic = {}
    for tid, bysrc in corner['index'].items():
        for sid, pids in bysrc.items():
            for pid in pids:
                p_topic.setdefault(pid, tid)
    by_src_topic = collections.defaultdict(list)
    for pid, p in corner['passages'].items():
        tid = p_topic.get(pid)
        if not tid or not (p.get('t') or '').strip():
            continue
        by_src_topic[(tid, p.get('s', ''))].append(p)
    for (tid, sid), plist in sorted(by_src_topic.items()):
        ps = []
        for p in plist:
            txt = re.sub(r'\s+', ' ', p['t']).strip()
            ps.append(('Originalist’s Corner · ' + src_name.get(sid, sid) + (' · ' + p['loc'] if p.get('loc') else ''), txt[:1400], None, None))
        y = re.search(r'\d{4}', str(src_year.get(sid, '')))
        add_doc('o', tid + '|' + sid, src_name.get(sid, sid) + ' on ' + topic_name.get(tid, tid), int(y.group(0)) if y else 0, topic_name.get(tid, tid), ps)

    # ---------------------------------------------------------------- statutes
    for s in load(os.path.join(D, 'statutes.js'))['statutes']:
        if (s.get('blurb') or '').strip():
            add_doc('s', s['id'], s['n'] + ((' (' + s['wiki']['title'] + ')') if (s.get('wiki') or {}).get('title') else ''),
                    0, None, [('Summary · Wikipedia', s['blurb'].strip(), None, None)])

    # the most-cited sections of the U.S. Code, in their own words
    for k, (h, act, ps) in json.load(open(os.path.join(ROOT, 'data', 'assistant_sections.json'), encoding='utf-8')).items():
        t, s = k.split('/', 1)
        cite = f'{t} U.S.C. § {s}'
        add_doc('u', k, f'{cite} · {h}', 0, act, [('Text · United States Code', p, f'section {s} {act} {p}', None) for p in ps])

    # ---------------------------------------------------------------- CRS reports and circuit splits
    for r in load(os.path.join(D, 'crs-legal.js'))['reports']:
        ps = []
        for para in r.get('summary') or []:
            for c in chunks(strip_tags(para), cap=1000, most=3):
                ps.append(('CRS report · Congressional Research Service', c, None, None))
        add_doc('r', r['id'], r['title'], int(r['date'][:4]), r['date'], ps)
    AND = lambda a: a[0] if len(a) == 1 else ', '.join(a[:-1]) + ' and ' + a[-1]
    court = lambda c: {'cadc': 'D.C.', 'cafc': 'Federal'}.get(c) or {'1': '1st', '2': '2d', '3': '3d'}.get(c[2:], c[2:] + 'th')
    for x in load(os.path.join(D, 'splits.js'))['s']:
        sides = ['%s Circuit%s: %s' % (AND([court(c) for c in v['c']]), '' if len(v['c']) == 1 else 's', v['p'].strip()) for v in x['sides'] if v.get('c')]
        add_doc('p', x['id'], x['q'], int(x['d'][:4]) if x.get('d') else 0, None, [('Circuit split · AI-generated from the opinions', ' '.join(sides), None, None)])

    # ---------------------------------------------------------------- articles (title and journal come from articles.js in memory)
    arts = load(os.path.join(ROOT, 'site-data', 'articles', 'articles.js'))['articles']
    abai = load(os.path.join(D, 'ab-ai.js'))
    enr = load(os.path.join(D, 'enrich.js'))
    nart = 0
    for a in arts:
        if a.get('rv'):
            continue   # book reviews: their title belongs to the book
        real = (a.get('ab') or '').strip()
        kw = ' '.join(a.get('kw') or [])
        if real:
            ps = [('Abstract', real[:1400], real[:4000] + ' ' + kw, '')]   # text shown comes from articles.js
        elif a['id'] in abai:
            ps = [('Abstract · AI-generated (local model)', abai[a['id']], abai[a['id']] + ' ' + kw, None)]
        elif a['id'] in enr and len(enr[a['id']]) > 1 and enr[a['id']][1]:
            e = enr[a['id']]
            ps = [('What it argues · AI-generated (local model)', e[1], e[1] + ' ' + ' '.join(e[0]) + ' ' + kw, None)]
        else:
            ps = [('Title', a['t'], kw, '')]
        add_doc('a', a['id'], a['t'], a.get('y') or 0, None, ps)
        docs[-1][2] = ''   # title is in articles.js
        nart += 1

    # ---------------------------------------------------------------- BM25 index
    N = len(texts)
    tfs, lens = [], []
    df = collections.Counter()
    for t in idx_text:
        c = collections.Counter(tok(t))
        tfs.append(c)
        lens.append(sum(c.values()))
        df.update(c.keys())
    avg = sum(lens) / max(1, N)
    post = collections.defaultdict(list)
    for pid, c in enumerate(tfs):
        L = lens[pid]
        for term, tf in c.items():
            if df[term] < 2:
                continue
            w = tf * (K1 + 1) / (tf + K1 * (1 - B + B * L / avg))
            post[term].append((pid, max(1, min(31, round(w * 14)))))
    shards = [dict() for _ in range(SHARDS)]
    nterms = npost = 0
    for term, lst in post.items():
        idf = math.log(1 + (N - df[term] + 0.5) / (df[term] + 0.5))
        if idf < 0.3:
            continue
        if len(lst) > CAP_POST:
            lst = sorted(sorted(lst, key=lambda x: -x[1])[:CAP_POST])
        arr, last = [round(idf * 100)], 0
        for pid, w in lst:
            arr += [pid - last, w]
            last = pid
        shards[fnv(term) % SHARDS][term] = arr
        nterms += 1
        npost += len(lst)

    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, '*.js')):
        os.remove(f)
    sizes = collections.Counter()
    def write(name, s):
        with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(s)
        sizes[name.split('-')[0]] += len(s.encode('utf-8'))
    for i, sh in enumerate(shards):
        write('x-%d.js' % i, 'window.RSX=window.RSX||{};RSX[%d]=%s;' % (i, json.dumps(sh, separators=(',', ':'))))
    for k in range(0, N, PER_TEXT):
        write('t-%d.js' % (k // PER_TEXT), 'window.RST=window.RST||{};RST[%d]=%s;' % (k // PER_TEXT, json.dumps(texts[k:k + PER_TEXT], ensure_ascii=False, separators=(',', ':'))))
    # documents by kind, in passage order; case names, citations and years come from caseindex.js, article titles from
    # articles.js (both already loaded by the site's search), so only keys and passage counts are stored for them
    G = collections.OrderedDict((k, []) for k in 'cnkfosurpa')
    O = {}
    for d in docs:
        kind, key, title, year, p0, np = d[:6]
        extra = d[6] if len(d) > 6 else None
        if kind == 'c':
            G['c'].append([key, np])
            if extra and extra[2]:
                O[key] = extra[2]
        elif kind in 'nforu':
            G[kind].append([key, title, extra or '', year, np])
        elif kind == 'a':
            G['a'].append([key, np])
        else:
            G[kind].append([key, title, np])
    meta = {'v': 1, 'built': time.strftime('%Y-%m-%d'), 'n': N, 'shards': SHARDS, 'per': PER_TEXT, 'labels': labels,
            'L': pl, 'G': G, 'O': O, 'stop': sorted(STOP), 'canon': CANON}
    write('meta.js', 'window.RS_META=' + json.dumps(meta, ensure_ascii=False, separators=(',', ':')) + ';')
    print('passages %d docs %d (cases %d, commentary essays %d, articles %d); terms %d postings %d; %.0fs' % (
        N, len(docs), ncase, nconan, nart, nterms, npost, time.time() - t0))
    for k, v in sizes.items():
        print('  %s: %.1f MB' % (k, v / 1e6))


if __name__ == '__main__':
    main()
