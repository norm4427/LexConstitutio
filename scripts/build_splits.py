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

Options: --root DIR (circuit data, default data/raw/circuits), --out DIR (default data/raw/splits), --sc DIR (default
data/raw/op_r2), --docs-data DIR (default docs/data), --limit N (first N shards, for tests). Run from the repo root.

Later stages (not here yet): local-model confirmation of each hit (sides, question, constitutional or statutory),
grouping hits into issues, docs/data/splits.js and the #/splits page. Splits on statutory questions are kept as well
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
    ('depart', rf"\b(?:create|creating|deepen|deepening|widen|widening|cement|cementing) (?:a |the |an existing )?(?:circuit split|split\b(?! (?:sentence|verdict|decision of the jury))|conflict (?:among|between|with) (?:the |our )?(?:{C} Circuit|other circuits|sister circuits|circuits|courts of appeals))"),
]
STRONG = [(t, re.compile(r, re.I)) for t, r in STRONG]
# weaker cues: help name the sides, never make a hit on their own
WEAK = re.compile(r"\b(?:other circuits have|several circuits have|most circuits|majority of (?:the )?circuits|minority of (?:the )?circuits|every other circuit|all other circuits|"
                  r"no other circuit|only (?:one|two) circuits?|some circuits|other courts of appeals have)\b", re.I)
# a "split" that is not about courts: money, votes, custody, stock
NOT_COURTS = re.compile(r"\bsplit (?:between|among) (?!(?:the )?(?:circuits|courts))", re.I)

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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for s in ('scan', 'key', 'backtest', 'all'):
        ap.add_argument('--' + s, action='store_true')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--sc', default=SC)
    ap.add_argument('--docs-data', default=DOCS)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    if not (a.scan or a.key or a.backtest or a.all):
        ap.print_help()
        return
    if a.scan or a.all:
        do_scan(a)
    if a.key or a.all:
        do_key(a)
    if a.backtest or a.all:
        do_backtest(a)


if __name__ == '__main__':
    main()
