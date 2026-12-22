"""Circuit splits, phase 3 of PLANS/circuit-courts.md: find candidate circuit splits in the circuit opinions on file.

Everything here is computed from the opinions' own words (no API calls, no fetching). Stages, each resumable:

  python scripts/build_splits.py --scan       phrase scan of every circuit opinion shard -> data/raw/splits/hits.jsonl
                                              (one row per decision with split language: the sentences, their paragraph,
                                              the opinion type, circuits named, circuit decisions cited)
  python scripts/build_splits.py --key        Supreme Court answer key: SC opinions (data/raw/op_r2) that say they took
                                              the case to resolve a conflict/split among the courts of appeals, and the
                                              circuit decisions on file that they cite -> data/raw/splits/sc_key.json
  python scripts/build_splits.py --backtest   how many of the answer key's splits the scan already finds
                                              -> data/raw/splits/report.md
  python scripts/build_splits.py --all        the three in order
  python scripts/build_splits.py --group      after the local-model check (scripts/local_llm_splits.py -> data/raw/splits/llm.json):
                                              group confirmed decisions into splits, mark the ones the Supreme Court resolved,
                                              write docs/data/splits.js (the #/splits page) and data/raw/splits/groups.md (hand check),
                                              then docs/data/split-signals.js and circuit-flags.js (scripts/build_split_signals.py)

Options: --root DIR (circuit data, default data/raw/circuits), --out DIR (default data/raw/splits), --sc DIR (default
data/raw/op_r2), --docs-data DIR (default docs/data), --limit N (first N shards, for tests). Run from the repo root.

The local-model confirmation of each hit (sides, question, constitutional / statutory / procedural) is
scripts/local_llm_splits.py; --group reads its review store. Splits on statutory questions are kept as well
as constitutional ones (owner's choice, Dec 7 2026); each will be labelled.
"""
import argparse, collections, glob, json, os, re, sys, time

ROOT, OUT, SC, DOCS = 'data/raw/circuits', 'data/raw/splits', 'data/raw/op_r2', 'docs/data'
COURTS = ['ca1', 'ca2', 'ca3', 'ca4', 'ca5', 'ca6', 'ca7', 'ca8', 'ca9', 'ca10', 'ca11', 'cadc', 'cafc']
ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh']
NUM = ['1st', '2d|2nd', '3d|3rd', '4th', '5th', '6th', '7th', '8th', '9th', '10th', '11th']


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------- circuit names

# each court: a regex for how opinions name it (words, Bluebook parentheticals, the Supreme Court's "CA9" style)
NAMES = {}
for i, (w, n) in enumerate(zip(ORD, NUM)):
    k = f'ca{i + 1}'
    NAMES[k] = re.compile(rf"\b{w} Circuit\b|\((?:{n}) Cir\.|\b(?:{n}) Cir\.|\bCA{i + 1}\b(?!\d)")
NAMES['cadc'] = re.compile(r"\bD\.\s?C\. Circuit\b|\bD\.\s?C\. Cir\.|\bCADC\b")
NAMES['cafc'] = re.compile(r"\bFederal Circuit\b|\bFed\. Cir\.|\bCAFC\b")


def circuits_named(text):
    return [k for k in COURTS if NAMES[k].search(text)]


# ---------------------------------------------------------------- split language

C = r"(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|D\.\s?C\.|Federal)"
STRONG = [
    ('split', r"\bcircuit split\b|\bsplit (?:among|between|in|of) (?:the )?(?:circuits|courts of appeals|federal courts of appeals|authority|sister circuits)\b"),
    ('split', r"\b(?:circuits|courts of appeals|sister circuits) (?:are|remain|have been|appear to be|seem) (?:deeply |sharply |evenly )?(?:divided|split)\b"),
    ('split', r"\b(?:division|disagreement|conflict|divergence) (?:among|between|in) (?:the |our )?(?:sister )?(?:circuits|courts of appeals)\b"),
    ('join', rf"\bwe (?:now )?(?:join|agree with|side with|align ourselves with) (?:the )?(?:{C}(?:,? (?:and )?)?)+ Circuits?\b"),
    ('join', r"\bwe (?:now )?join (?:the )?(?:majority of|several|many|most|our sister|those|every other) (?:of )?(?:our sister )?(?:circuits|courts of appeals)\b"),
    ('depart', rf"\b(?:part ways|parting ways|respectfully disagree|we disagree|we decline to follow|we are not persuaded by)\b[^.]{{0,40}}\b(?:{C} Circuit|sister circuits?|other circuits)\b"),
    ('depart', rf"\bcontrary to (?:the )?(?:holdings?|decisions?|views?|rule) (?:of|in) (?:the )?(?:{C} Circuit|other circuits|several circuits)\b"),
    # "create a conflict" alone is too loose (conflicts of interest, trial transcripts): it must be a split, or a conflict with circuits
    ('depart', rf"\b(?:deepen|deepening|deepens|widen|widening|cement|cementing) (?:a |the |an existing )?(?:circuit split|split\b(?! (?:sentence|verdict|decision of the jury))|conflict (?:among|between|with) (?:the |our )?(?:{C} Circuit|other circuits|sister circuits|circuits|courts of appeals))"),
]
STRONG = [(t, re.compile(r, re.I)) for t, r in STRONG]
# weaker cues: help name the sides, never make a hit on their own
WEAK = re.compile(r"\b(?:other circuits have|several circuits have|most circuits|majority of (?:the )?circuits|minority of (?:the )?circuits|every other circuit|all other circuits|"
                  r"no other circuit|only (?:one|two) circuits?|some circuits|other courts of appeals have)\b", re.I)
# a "split" that is not about courts: money, votes, custody, stock
NOT_COURTS = re.compile(r"\bsplit (?:between|among) (?!(?:the )?(?:circuits|courts))", re.I)

# A confirmed split's quote must itself show the disagreement (hand check, Dec 10: of 25 sampled splits, the 8 whose quote had none
# of these words were mostly not splits) and must not deny one ("would create a split where none exists").
SPLIT_QUOTE = re.compile(r"split|divided|divide|disagree|conflict|different (?:conclusions|answers|results|approaches|views|rules|tests)|differ\b|declin\w* to follow|reject\w* the \w+(?: \w+)? Circuit|part(?:ed|ing)? ways|contrary to|"
                         r"other circuits|sister circuits|majority of|minority of|compare\b|outlier", re.I)
NO_SPLIT = re.compile(r"\bno (?:circuit )?split\b|none (?:currently )?exists|\bavoid(?:ing)? (?:creating )?(?:a |an )?(?:circuit )?(?:split|conflict)|"
                      r"\bwould create (?:a |an )?(?:circuit )?(?:split|conflict)|declin\w* to create|(?:reluctant|chary|hesitant|loath|wary) (?:to|about|of) creat\w*|\bresolved (?:a |the )?(?:pre-\d{4} )?circuit split", re.I)


def quote_shows_split(q):
    return bool(SPLIT_QUOTE.search(q or '')) and not NO_SPLIT.search(q or '')


ABBR = r"(?:Cir|U\.S|v|No|Nos|Inc|Co|Corp|Ltd|Ct|App|Supp|Stat|Dist|F|Fed|Mr|Ms|Dr|Jr|Sr|St|Ry|Ass'n|Dep't|Gov't|e\.g|i\.e|cf|id|Id|al|art|cl|amend|ch|pt|ed|n|U\.S\.C|S|L|Rev|R|Cal|Tex|Ill|Pa|N\.Y|Mass|Fla)"


def sentences(text):
    """Split a paragraph into sentences without breaking at common legal abbreviations (Cir., U.S., v., F.3d ...)."""
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"”’)\]]*\s+(?=[A-Z“\"(\[])", text):
        before = text[max(0, m.start() - 12):m.start() + 1]
        if re.search(rf"(?:^|[\s(]){ABBR}\.$", before) or re.search(r"\b[A-Z]\.$", before) or re.search(r"\d\.$", before):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    out.append(text[start:].strip())
    return [s for s in out if s]


# ---------------------------------------------------------------- circuit index (decision ids, reporter cites)

def load_index(docs):
    """{decision id: entry}, {normalised reporter cite: decision id}."""
    ents, by_cite = {}, {}
    for f in glob.glob(os.path.join(docs, 'circuit-index', '*.js')):
        s = open(f, encoding='utf-8').read()
        key = re.search(r'CIRCUIT_IX\["([^"]+)"\]=', s).group(1)
        court = key.rsplit('-', 1)[0]
        for e in json.loads(s[s.index(']=', s.index('CIRCUIT_IX[')) + 2:].rstrip().rstrip(';')):
            e['court'] = court
            ents[str(e['i'])] = e       # ids are numbers for bulk decisions, text (e.g. "dca1121...") for daily-feed ones
            if e.get('c'):
                by_cite[norm_cite(e['c'])] = str(e['i'])
    return ents, by_cite


# "628 F.3d 30", and the Supreme Court's slip-opinion spacing "96 F. 4th 1023"
FCITE = re.compile(r"\b(\d{1,4}) (F\.\s?(?:2d|3d|4th)|F\.\s?App'x) (\d{1,5})\b")


def _key(vol, rep, page):
    return f'{vol} {rep.replace(" ", "")} {page}'


def norm_cite(c):
    m = FCITE.search(c or '')
    return _key(*m.groups()) if m else ''


def cites_in(text, by_cite):
    return sorted({by_cite[k] for k in (_key(*g) for g in FCITE.findall(text)) if k in by_cite})


# ---------------------------------------------------------------- shards

def read_shard(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=', s.index('"]')) + 1:].rstrip().rstrip(';'))


def para_text(p):
    return p[0] if isinstance(p, list) else p if isinstance(p, str) else ''


def scan_shard(path, by_cite):
    """Split-language sentences in one decision, or None."""
    d = read_shard(path)
    found = []
    for oi, op in enumerate(d.get('ops', [])):
        paras = [para_text(p) for p in op.get('p', [])]
        for pi, t in enumerate(paras):
            if not t or len(t) < 40:
                continue
            for s in sentences(t):
                kinds = [k for k, r in STRONG if r.search(s)]
                if not kinds or (kinds == ['split'] and NOT_COURTS.search(s) and not re.search(r'circuit split', s, re.I)):
                    continue
                # the shards often break paragraphs at citations, so the context is the paragraph and two on each side
                ctx = ' '.join(x for x in paras[max(0, pi - 2):pi + 3] if x)
                found.append({'k': sorted(set(kinds)), 'op': op.get('k', ''), 'oi': oi, 'pi': pi, 's': s[:600],
                              'ctx': ctx[:4000], 'cn': circuits_named(ctx), 'cc': cites_in(ctx, by_cite),
                              'weak': bool(WEAK.search(ctx))})
    return found or None


def do_scan(a):
    ents, by_cite = load_index(a.docs_data)
    paths = sorted(glob.glob(os.path.join(a.root, 'shards', '*', '*', '*.js')))
    if a.limit:
        paths = paths[:a.limit]
    log('scan:', len(paths), 'shards;', len(ents), 'decisions in the site index')
    os.makedirs(a.out, exist_ok=True)
    n_hit = n_sent = 0
    kinds = collections.Counter()
    with open(os.path.join(a.out, 'hits.jsonl.tmp'), 'w', encoding='utf-8') as f:
        for i, p in enumerate(paths):
            cid = os.path.splitext(os.path.basename(p))[0]
            if cid not in ents:          # a shard for a decision no longer in the index (excluded, or a daily duplicate)
                continue
            try:
                found = scan_shard(p, by_cite)
            except (ValueError, OSError) as e:
                log('skip', p, e)
                continue
            if found:
                e = ents[cid]
                n_hit += 1
                n_sent += len(found)
                for h in found:
                    kinds.update(h['k'])
                f.write(json.dumps({'i': e['i'], 'court': e['court'], 'd': e.get('d', ''), 'n': e.get('n', ''), 'c': e.get('c', ''),
                                    'k': e.get('k', []), 'sc': e.get('sc', []), 'cn': e.get('cn'), 'rv': e.get('rv'), 'hits': found}, ensure_ascii=False) + '\n')
            if (i + 1) % 2000 == 0:
                log(f'scan: {i + 1}/{len(paths)}, {n_hit} decisions with split language')
    os.replace(os.path.join(a.out, 'hits.jsonl.tmp'), os.path.join(a.out, 'hits.jsonl'))
    log(f'scan done: {n_hit} decisions, {n_sent} sentences; kinds {dict(kinds)}')


# ---------------------------------------------------------------- Supreme Court answer key

RESOLVE = re.compile(
    r"(?:granted|grant) (?:certiorari|cert\.|review)[^.]{0,120}?\b(?:to resolve|to address|because of|in light of|in order to resolve)\b[^.]{0,80}?"
    r"\b(?:conflict|split|disagreement|division|divergence|tension)\b"
    r"|\b(?:conflict|split|disagreement|division)\b[^.]{0,60}\b(?:among|between|in) the (?:Courts of Appeals|Circuits|federal courts of appeals)\b",
    re.I)


def sc_records(sc_dirs, year_from):
    """Supreme Court opinion shards: data/raw/op_r2 (R2 mirror) and docs/data/op (the integrated reader's own files)."""
    seen = set()
    for fn in sorted(f for d in sc_dirs for f in glob.glob(os.path.join(d, '*.js'))):
        if os.path.basename(fn) in seen:
            continue
        seen.add(os.path.basename(fn))
        base = os.path.basename(fn)
        m = re.match(r'(\d{4})', base)
        if not m or int(m.group(1)) < year_from:
            continue
        try:
            t = open(fn, encoding='utf-8').read()
            sid = t[t.index('OPINIONS[') + 9:t.index(']=')].strip('"')
            yield sid, json.loads(t[t.index(']=') + 2:].rstrip().rstrip(';'))
        except (ValueError, OSError):
            continue


def do_key(a):
    ents, by_cite = load_index(a.docs_data)
    key = []
    n = 0
    for sid, d in sc_records([a.sc, os.path.join(a.docs_data, 'op')], 2011):
        n += 1
        ops = d.get('ops', [])
        maj = [o for o in ops if o.get('k') in ('majority', 'syllabus', 'per curiam', 'percuriam')] or ops[:1]
        text_maj = '\n'.join(para_text(p) for o in maj for p in o.get('p', []))
        sents = [s for s in sentences(text_maj.replace('\n', ' ')) if RESOLVE.search(s)][:4]
        if not sents:
            continue
        # circuit decisions on file cited anywhere in the Court's opinions (the split's members are usually cited near the
        # resolve sentence, but the opinion as a whole is a fair, wider net)
        all_text = '\n'.join(para_text(p) for o in ops for p in o.get('p', []))
        near = cites_in(' '.join(sents), by_cite)
        cited = cites_in(all_text, by_cite)
        key.append({'sc': sid, 'sents': [s[:500] for s in sents], 'cn': circuits_named(' '.join(sents)), 'near': near, 'cited': cited})
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'sc_key.json'), 'w', encoding='utf-8') as f:
        json.dump(key, f, ensure_ascii=False, indent=0)
    log(f'key: {n} Supreme Court opinion files read (2011 on); {len(key)} say they resolved a split; '
        f'{sum(1 for k in key if k["cited"])} cite a circuit decision on file')


# ---------------------------------------------------------------- backtest

def do_backtest(a):
    ents, _ = load_index(a.docs_data)
    hits = {}
    with open(os.path.join(a.out, 'hits.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            hits[str(r['i'])] = r
    key = json.load(open(os.path.join(a.out, 'sc_key.json'), encoding='utf-8'))
    # a decision on a split also counts as found when another flagged decision cites it in its split paragraph
    cited_by_hit = collections.defaultdict(set)
    for r in hits.values():
        for h in r['hits']:
            for c in h['cc']:
                cited_by_hit[c].add(str(r['i']))
    usable = [k for k in key if k['cited']]
    rows, found_any, dec_tot, dec_hit = [], 0, 0, 0
    for k in usable:
        mem = k['cited']
        direct = [i for i in mem if i in hits]
        via = [i for i in mem if i not in hits and cited_by_hit.get(i)]
        dec_tot += len(mem)
        dec_hit += len(direct)
        ok = bool(direct or via)
        found_any += ok
        rows.append((k['sc'], len(mem), len(direct), len(via), ok, k['sents'][0][:220]))
    kinds = collections.Counter(t for r in hits.values() for h in r['hits'] for t in h['k'])
    by_court = collections.Counter(r['court'] for r in hits.values())
    n_ix = len(ents)
    lines = [
        '# Circuit splits: phrase-scan report', '',
        f'Generated {time.strftime("%Y-%m-%d %H:%M")} by `scripts/build_splits.py --backtest`.', '',
        '## Scan', '',
        f'- Decisions in the site index: {n_ix:,}',
        f'- Decisions with split language: {len(hits):,} ({100 * len(hits) / max(n_ix, 1):.1f}%)',
        f'- Sentences: {sum(len(r["hits"]) for r in hits.values()):,}; by cue: {dict(kinds)}',
        f'- By court: ' + ', '.join(f'{c} {by_court[c]}' for c in COURTS), '',
        '## Supreme Court answer key (2011 on)', '',
        f'- Opinions that say they resolved a split: {len(key)}; citing at least one circuit decision on file: {len(usable)}',
        f'- Splits found by the scan (a cited decision has split language, or is cited in a flagged split paragraph): '
        f'{found_any} of {len(usable)} ({100 * found_any / max(len(usable), 1):.0f}%)',
        f'- Cited circuit decisions with split language themselves: {dec_hit} of {dec_tot}', '',
        '| SC case | circuit decisions cited | with split language | found via a citing hit | found | resolve sentence |',
        '| --- | --- | --- | --- | --- | --- |']
    for sc, m, dh, vh, ok, s in sorted(rows, key=lambda r: r[0], reverse=True):
        lines.append(f'| {sc} | {m} | {dh} | {vh} | {"yes" if ok else "no"} | {s.replace("|", "/")} |')
    lines += ['', '## Sample hits (30, for hand checking)', '']
    import random
    rnd = random.Random(7)
    for r in rnd.sample(list(hits.values()), min(30, len(hits))):
        h = r['hits'][0]
        lines.append(f'- **{r["court"]} {r["d"][:4]} {r["n"]}** ({h["op"]}; {", ".join(h["k"])}; circuits named: {", ".join(h["cn"]) or "none"}): {h["s"][:400]}')
    with open(os.path.join(a.out, 'report.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    log(f'backtest: {found_any}/{len(usable)} answer-key splits found; report at {os.path.join(a.out, "report.md")}')


# ---------------------------------------------------------------- grouping (after the local-model check)

STOP = set('whether the a an of to in on for and or is are be by with as that this under its it from at any not may must does do can '
           'when where which who an their there than such other was were has have had been into upon also only'.split())


def qwords(q):
    return {w for w in re.findall(r"[a-z0-9§]+", (q or '').lower()) if w not in STOP and len(w) > 2}


def jacc(a, b):
    return len(a & b) / max(len(a | b), 1)


NAME_STOP = set('v vs the of and in inc llc ltd co corp corporation company et al an for on to re matter state states united america usa '
                'dept department board city county commissioner secretary attorney general director doe john jane sealed grand jury unknown '
                'case appeal petitioner respondent people'.split())


def name_words(n):
    return {w for w in re.findall(r'[a-z]+', (n or '').lower()) if w not in NAME_STOP and len(w) > 2}


def same_case(a, b, qsim):
    """Two case names that are the same lawsuit: most party words shared, and a question with some words in common.
    A one-word name ("Welch v. United States") is weak evidence, so it needs a closer question."""
    if jacc(a, b) < 0.75:
        return False
    return qsim >= (0.05 if min(len(a), len(b)) >= 2 else 0.25)


def do_group(a):
    rows = {}
    with open(os.path.join(a.out, 'hits.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            rows[str(r['i'])] = r
    llm = json.load(open(os.path.join(a.out, 'llm.json'), encoding='utf-8'))
    key = json.load(open(os.path.join(a.out, 'sc_key.json'), encoding='utf-8')) if os.path.exists(os.path.join(a.out, 'sc_key.json')) else []
    st = []                                   # confirmed statements: one decision's account of a split
    for k, v in llm.items():
        if v.get('split') and k in rows and quote_shows_split(v.get('quote')):
            r = rows[k]
            st.append({'id': k, 'r': r, 'v': v, 'w': qwords(v['q']), 'cs': {c for s in v['sides'] for c in s['c']},
                       'cc': {c for h in r['hits'] for c in h['cc']}})
    log(f'group: {len(st)} confirmed decisions of {len(llm)} read by the model ({len(rows)} flagged)')
    parent = list(range(len(st)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    by_id = {s['id']: i for i, s in enumerate(st)}
    inv = collections.defaultdict(set)
    for i, s in enumerate(st):
        for w in s['w']:
            inv[w].add(i)
    links = 0
    for i, s in enumerate(st):
        cand = set()
        for w in s['w']:
            if len(inv[w]) < 400:             # a word in hundreds of questions ("amendment") says nothing
                cand |= inv[w]
        for c in s['cc']:                     # a decision the split paragraph cites
            if c in by_id:
                cand.add(by_id[c])
        for j in cand:
            if j <= i:
                continue
            t = st[j]
            sim = jacc(s['w'], t['w'])
            cited = t['id'] in s['cc'] or s['id'] in t['cc']
            shared = len(s['cs'] & t['cs'])
            if (cited and sim >= 0.2) or (sim >= 0.35 and shared >= 2) or (sim >= 0.5 and shared >= 1) or sim >= 0.65:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
                    links += 1
    groups = collections.defaultdict(list)
    for i in range(len(st)):
        groups[find(i)].append(st[i])
    resolved_by = collections.defaultdict(set)   # decision id -> SC cases that say they resolved a split and cite it
    near = collections.defaultdict(set)          # ... cited in the very sentence that says so
    for kq in key:
        for c in kq.get('cited', []):
            resolved_by[str(c)].add(kq['sc'])
        for c in kq.get('near', []):
            near[str(c)].add(kq['sc'])
    scq, scn, scd = {}, {}, {}                   # SC case -> words of its question/holding, name words, decision date (scotus.js)
    try:
        t = open(os.path.join(a.docs_data, 'scotus.js'), encoding='utf-8').read()
        for c in json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))['cases']:
            scq[c['id']] = qwords(' '.join(str(c.get(f) or '') for f in ('q', 'h', 'ds')))
            if (c.get('t') or '0') >= '2010' and c.get('dec'):
                scn[c['id']], scd[c['id']] = name_words(c.get('n')), c['dec']
    except (OSError, ValueError, KeyError):
        pass
    pend = []                                    # granted, not yet decided (docket.js): [id, name, granted, name words, question words]
    try:
        t = open(os.path.join(a.docs_data, 'docket.js'), encoding='utf-8').read()
        for c in json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))['cases']:
            if c['id'] not in scd and c.get('granted'):
                pend.append([c['id'], c['n'], c['granted'], name_words(c['n']), qwords(' '.join(str(c.get(f) or '') for f in ('q', 'ds')))])
    except (OSError, ValueError, KeyError):
        pass
    key_sc = {kq['sc'] for kq in key}
    out = []
    for g in groups.values():
        g.sort(key=lambda s: s['r'].get('d', ''), reverse=True)
        rep = max(g, key=lambda s: (len(s['cs']), s['r'].get('d', '')))
        sides = [{'p': x['p'], 'c': list(x['c'])} for x in rep['v']['sides']]
        placed = {c for x in sides for c in x['c']}
        for s in g:                           # other decisions' circuits, on the closest side by wording
            if s is rep:
                continue
            for x in s['v']['sides']:
                best = max(range(len(sides)), key=lambda i: jacc(qwords(x['p']), qwords(sides[i]['p'])))
                if jacc(qwords(x['p']), qwords(sides[best]['p'])) >= 0.3:
                    for c in x['c']:
                        if c not in placed:
                            sides[best]['c'].append(c)
                            placed.add(c)
        sides = [x for x in sides if x['c']] + [x for x in sides if not x['c']]
        if sum(1 for x in sides if x['c']) < 2:
            continue
        ys = [s['r'].get('d', '')[:4] for s in g if s['r'].get('d')]
        sc, how = set(), {}
        gq = qwords(rep['v']['q'])
        for s in g:
            # an opinion that resolved a split cites many circuit decisions; count it only when it cites this one in the resolve
            # sentence, or when its question presented shares words with this split's question
            for x in resolved_by.get(s['id'], ()):
                if x[:4].isdigit() and ys and x[:4] >= min(ys) and (x in near.get(s['id'], ()) or jacc(gq, scq.get(x, set())) >= 0.12):
                    sc.add(x)
                    how.setdefault(x, 'k')
            rv = s['r'].get('rv')             # the Court reviewed this very decision, on this question
            if rv and (rv[0] in key_sc or jacc(gq, scq.get(rv[0], set())) >= 0.08):
                sc.add(rv[0])
                how[rv[0]] = 'r'
        pd = []
        for s in g:                           # same case name as a decision here, decided or granted after it, on a like question
            nw, d = name_words(s['r'].get('n')), s['r'].get('d', '')
            if not nw:
                continue
            for x, xw in scn.items():
                if x not in sc and d <= scd[x] and int(scd[x][:4]) - int(d[:4] or 0) <= 5 and same_case(nw, xw, jacc(gq, scq.get(x, set()))):
                    sc.add(x)
                    how[x] = 'n'
            for p in pend:
                if d <= p[2] and same_case(nw, p[3], jacc(gq, p[4])) and p[0] not in {y[0] for y in pd}:
                    pd.append([p[0], p[1], p[2]])
        kinds = collections.Counter(s['v']['kind'] for s in g)
        ds = []
        for s in g:
            r = s['r']
            side = next((i for i, x in enumerate(sides) if r['court'] in x['c']), -1)
            ds.append([r['i'], r['court'], r.get('d', ''), r.get('n', ''), r.get('c', ''), side, s['v']['quote'][:400]])
        out.append({'id': 'sp' + str(rep['id']), 'q': rep['v']['q'], 'kind': kinds.most_common(1)[0][0], 'sides': sides,
                    'sc': sorted(sc), 'how': {x: how[x] for x in sorted(sc) if x in how}, 'pd': pd, 'd': max(ys) if ys else '', 'k': sorted({k for s in g for k in s['r'].get('k', [])}),
                    'cn': int(any(s['r'].get('cn') for s in g)), 'ds': ds})
    with open(os.path.join(ROOT, 'data', 'split_exclude.json'), encoding='utf-8') as f:   # entries read by hand
        hand = json.load(f)
    out = [{**x, **hand['fix'].get(x['id'], {})} for x in out if x['id'] not in hand['ids']]
    out.sort(key=lambda x: (bool(x['sc']), not x['pd'], -int(x['d'] or 0), -len(x['ds'])))
    doc = {'updated': time.strftime('%Y-%m-%d'), 'n': len(out), 'read': len(llm), 'flagged': len(rows),
           'src': 'Computed from the published opinions of the federal courts of appeals (CourtListener bulk data, Free Law Project); '
                  'split language found by phrase scan, sides read by a local language model and checked against the opinion text', 's': out}
    path = os.path.join(a.docs_data, 'splits.js')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write('window.SPLITS=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
    import random
    rnd = random.Random(11)
    lines = ['# Circuit splits: groups for hand checking', '', f'{len(out)} splits from {len(st)} confirmed decisions ({links} links). '
             f'Resolved by the Supreme Court: {sum(1 for x in out if x["sc"])}. Kinds: {dict(collections.Counter(x["kind"] for x in out))}', '']
    for x in rnd.sample(out, min(50, len(out))):
        lines.append(f'## {x["q"]}  ({x["kind"]}; {len(x["ds"])} decisions; {"resolved by " + ", ".join(x["sc"]) if x["sc"] else "open"})')
        for i, sd in enumerate(x['sides']):
            lines.append(f'- Side {i + 1}: {sd["p"]} — {", ".join(sd["c"]) or "no circuit named"}')
        for d in x['ds'][:4]:
            lines.append(f'  - {d[1]} {d[2][:4]} {d[3][:70]}: "{d[6][:220]}"')
        lines.append('')
    with open(os.path.join(a.out, 'groups.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    log(f'group: {len(out)} splits ({sum(1 for x in out if x["sc"])} resolved) -> {path}, {os.path.getsize(path) // 1024} KB; sample in groups.md')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for s in ('scan', 'key', 'backtest', 'all', 'group'):
        ap.add_argument('--' + s, action='store_true')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--sc', default=SC)
    ap.add_argument('--docs-data', default=DOCS)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    if not (a.scan or a.key or a.backtest or a.all or a.group):
        ap.print_help()
        return
    if a.scan or a.all:
        do_scan(a)
    if a.key or a.all:
        do_key(a)
    if a.backtest or a.all:
        do_backtest(a)
    if a.group:
        do_group(a)
        # phase 4: signals for Supreme Court review, each side's test, en banc flags (scripts/build_split_signals.py)
        import build_split_signals
        build_split_signals.build(argparse.Namespace(docs_data=a.docs_data, out=a.out, check=False,
                                                     shards=os.path.join(a.root, 'shards') if os.path.isdir(os.path.join(a.root, 'shards')) else ''))


if __name__ == '__main__':
    main()
