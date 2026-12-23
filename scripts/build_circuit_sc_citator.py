#!/usr/bin/env python3
"""Courts of appeals citing references for Supreme Court cases: site-data/csc/<year>.js and docs/data/csc-index.js.

For each Supreme Court case on the site, every decision of the federal courts of appeals on the site (docs/data/circuit-index)
that cites it, how deeply it discusses the case (distinct sentences that mention it by U.S. Reports or S. Ct. citation, full or
"392 U.S. at 21" short form) and how it treats the case, read from the citing majority opinion's own words with the same rules as
the Supreme Court citator (build_citator.classify: one cited case in the sentence, no negation, hypothetical or party-argument cue):
    f  followed, applied, relied on      d  distinguished      c  cited without treatment language
    q / l  questioned, criticized or limited: only once the local model has confirmed the sentence (local_llm_csc.py), shown
           as an AI-checked "possible" signal.  A court of appeals cannot overrule the Supreme Court, so overruling words in its
           sentences report another decision's history and are never a treatment of this case ('c').
Nothing is editorial: each labelled row quotes the citing sentence verbatim.

Phases (resumable; only opinions not yet cached are read)
  python scripts/build_circuit_sc_citator.py --fetch [--limit N] [--workers 8]
      reads the circuit opinions from the public R2 mirror (public-domain federal opinions; r2.dev rate-limits, keep workers <= 8)
      and appends their Supreme Court mentions to data/raw/citator_csc/mentions.jsonl.gz.
  python scripts/build_circuit_sc_citator.py            builds site-data/csc/ from the cache (and candidates.jsonl for the model).
  python scripts/build_circuit_sc_citator.py --sample K prints K random labelled rows, for spot checks.
Output: window.CSC (Object.assign per year file) = {caseId: {n, g: {court: {decade: count}}, t: {label: count},
  l: [[court, year, entryId, depth, label, snippet|0, name, cite], ...]}}  (questioned or limited rows, distinguished ones,
  the deepest discussions, followed ones, then the newest; at most MAXROWS; passages kept for labelled rows and the top 6).
"""
import argparse, collections, gzip, json, os, random, re, sys, time, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_citator as bc            # noqa: E402  (sentence_at, classify, trim, clean)
import build_circuit_citator as bcc   # noqa: E402  (load_index, paras, get, R2, MAJ)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'citator_csc')
CACHE = os.path.join(RAW, 'mentions.jsonl.gz')
# The local model's yes is not enough for a questioned/limited label: read by hand on Dec 21, 2026, 42 of its 43 yeses were wrong, mostly
# sentences where the cited case casts doubt on something else. Only the keys listed here (read and agreed) are shown; the build prints
# how many yeses are not on the list.
REVIEWED = {'1967/63|810123|84fe99d8': 'q'}   # Sibron v. New York, D.C. Cir.
CANDS = os.path.join(RAW, 'candidates.jsonl')
VERDICTS = os.path.join(RAW, 'llm_verdicts.json')
OUT = os.path.join(ROOT, 'site-data', 'csc')
INDEX = os.path.join(ROOT, 'docs', 'data', 'csc-index.js')
MAXROWS = 40
# Bluebook case-name abbreviations (T6) that end in a period: not sentence ends ("Kamen v. Kemper Fin. Servs., Inc., 500 U.S. 90")
bc.ABBR.update({'servs', 'serv', 'ins', 'fin', 'educ', 'sch', 'bd', 'auth', 'cnty', 'cty', 'dev', 'envtl', 'indus', 'info', 'inv', 'invs',
                'mgmt', 'mfrs', 'mut', 'mun', 'pub', 'sav', 'sys', 'tel', 'transp', 'tr', 'univ', 'util', 'utils', 'hosp', 'prods', 'prof', 'res',
                'sch', 'soc', 'admin', 'admr', 'agric', 'am', 'amb', 'bhd', 'bldg', 'broad', 'bus', 'chem', 'cmty', 'coal', 'comm', 'commc', 'cent',
                'contl', 'def', 'distrib', 'econ', 'elec', 'emp', 'eng', 'enter', 'equal', 'exch', 'fid', 'gov', 'grp', 'guar', 'hous', 'imp', 'indem',
                'intell', 'lab', 'litig', 'mach', 'maint', 'med', 'merch', 'metro', 'mkt', 'mortg', 'mgmt', 'nw', 'ne', 'se', 'sw', 'org', 'pers',
                'pharm', 'plan', 'pol', 'prop', 'prot', 'psych', 'rehab', 'ret', 'sec', 'secs', 'shipbldg', 'sols', 'tech', 'tex', 'twp', 'vill',
                'bros', 'cas', 'cath', 'ctr', 'ctrs', 'dep', 'dir', 'enf', 'enforc', 'equip', 'est', 'fam', 'found', 'hum', 'inst', 'ind', 'legis',
                'liab', 'nat', 'ofc', 'off', 'opp', 'pac', 'prob', 'reprod', 'rts', 'serv', 'ss', 'stud', 'sup', 'tax', 'ent'})

US = re.compile(r"\b(\d{1,3}) U\. ?S\. (\d{1,4})\b(?! ?\(\d)")
SCT = re.compile(r"\b(\d{2,3}) S\. ?Ct\. (\d{1,5})\b")
US_AT = re.compile(r"\b(\d{1,3}) U\. ?S\.,? at (\d{1,4})\b")
SCT_AT = re.compile(r"\b(\d{2,3}) S\. ?Ct\.,? at (\d{1,5})\b")
# a sentence that is mostly a citation: an optional signal, a short name, then a Supreme Court cite. The pattern the first full read used was
# never committed (every later read failed on the missing name); this one was fitted to that read's saved output, Dec 21, 2026.
CITE_SENT = re.compile(r"\s*(?:(?:See|Cf\.|But|Accord|Compare|E\.g\.|see|cf\.)(?:,? (?:also|generally|see|cf\.))?,? ?(?:e\.g\.,? )?)?"
                       r"[^.;]{0,150}(?: v\. [^;]{0,200}?)?\d{1,3} (?:U\. ?S\.|S\. ?Ct\.)", re.S)
# sentences worth keeping for treatment (and for a later model pass): the classifier's words plus a court of appeals'
# usual ways of applying a Supreme Court holding
KEEP = re.compile(bcc.BROAD.pattern + r"|inapposite|unlike|differ|control|govern|bound|binding|foreclos|compel|dictat|instruct|"
                  r"teach|appl(?:y|ied|ies|ying)|rel(?:y|ied|ies|ying) on|guid|criticiz|tension|erod|abandon|repudiat|narrow|confin|"
                  r"held|holding|reiterat|explain", re.I)
# a court of appeals' own words for following or distinguishing a Supreme Court decision (classify()'s lists are written for
# the Supreme Court's "we reaffirm"): the trigger must name the case (a party word or its cite nearby), and stands outside
# quotation marks and parentheticals, which report what another court said
F_AFTER = re.compile(r"\b(?:we are (?:therefore |thus )?bound by|we follow|following|applying|we apply|we must apply|(?:^|(?<=[.;:]\s)|(?<=[.;:]\s\s))Under|we (?:therefore )?rely (?:up)?on|"
                     r"in accordance with|as required by|as dictated by|is controlled by|is governed by|is foreclosed by)\s+(?:the (?:test|framework|standard|rule|"
                     r"analysis|holding|reasoning) (?:of|in|set (?:out|forth) in|announced in|established in|from)\s+)?", re.I)
F_BEFORE = re.compile(r"\b(?:controls|governs|forecloses|compels|dictates|squarely applies|is (?:binding|controlling|dispositive)|(?:is|are) bound by)\b", re.I)
D_AFTER = re.compile(r"\b(?:unlike(?: (?:in|the \w+ (?:in|at issue in)))?|distinguishable from|differs? (?:materially |significantly )?from (?:the \w+ (?:in|at issue in) )?)\s+", re.I)
D_BEFORE = re.compile(r"\b(?:is|are|was|were) (?:readily |easily |also |thus |therefore |plainly )?(?:distinguishable|inapposite|not controlling|distinguished)\b|"
                      r"\bdoes not (?:control|govern|apply here)\b|\bwe (?:therefore )?distinguish\b(?! between)", re.I)

ARGUES = re.compile(r"\b(?:argues?|argued|contends?|asserts?|maintains?|urges?|moved|claims?|insists?)\b")


def name_words(name):
    first = re.split(r"\s+v\.?\s+", name)
    return {w for part in first for w in re.findall(r"[A-Z][A-Za-z’'\-]{2,}", part) if w.lower() not in bc.GENERIC and w not in ('Inc', 'Co', 'Corp', 'Ltd', 'Bros')}


def guarded(sent, i):
    """True when offset i sits inside a quotation or a parenthetical (another court's words, or a description of a cited case)."""
    pre = sent[:i]
    if pre.count('“') > pre.count('”') or pre.count('"') % 2:
        return True
    return bcc.depth_at(sent, i, 0) > 0


def treat(sent, pos, names):
    """'f', 'd' or '' for the mention at offset pos of a majority sentence."""
    def named(t):
        return any(re.match(r"[“\"]?" + re.escape(w) + r"\b", t.lstrip()) for w in names) or re.match(r"\s*\d{1,3} (?:U\. ?S\.(?! ?C)|S\. ?Ct\.)", t)
    for rx, lab, after in ((D_AFTER, 'd', True), (D_BEFORE, 'd', False), (F_AFTER, 'f', True), (F_BEFORE, 'f', False)):
        for m in rx.finditer(sent):
            if abs(m.start() - pos) > 260 or guarded(sent, m.start()):
                continue
            if bc.NEGATE.search(sent[max(0, m.start() - 60):m.start()]) or bc.HYPO.search(sent[max(0, m.start() - 50):m.start()]) \
                    or ARGUES.search(sent[m.end():m.end() + 140]) or ARGUES.search(sent[max(0, m.start() - 160):m.start()]):
                continue
            if after:
                ok = named(sent[m.end():m.end() + 60])
            else:   # "Tracy controls", "Waterman is distinguishable": the case name ends just before the words
                ok = any(re.search(r"\b" + re.escape(w) + r"(?:[’']s)?(?:,? \d{1,3} (?:U\. ?S\.|S\. ?Ct\.)[^.;]{0,30}?)?\s*$", sent[max(0, m.start() - 70):m.start()]) for w in names)
            if ok:
                return lab
    return ''



def norm(v, rep, p):
    return f"{int(v)} {rep} {int(p)}"


def sc_index():
    """{'392 U.S. 1' / '145 S. Ct. 931': case id}, {(vol, 'U.S.'|'S. Ct.'): [(first page, id), ...]}, {id: case}."""
    s = open(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), encoding='utf-8').read()
    S, _ = json.JSONDecoder().raw_decode(s[s.index('=') + 1:])
    cites, by_vol, cases, dup = {}, collections.defaultdict(list), {}, set()
    for c in S['cases']:
        cases[c['id']] = c
        m = re.fullmatch(r'(\d{1,3}) (U\.S\.|S\. Ct\.) (\d{1,5})', re.sub(r'\s+', ' ', c.get('cit') or '').strip())
        if not m or c.get('sp'):      # sp: later opinions mean the other case on that page
            continue
        k = norm(*m.groups())
        if k in cites and cites[k] != c['id']:
            dup.add(k)
        cites[k] = c['id']
    for k in dup:          # two site cases on one first page (companion cases printed together): ambiguous, leave out
        del cites[k]
    for k, i in cites.items():
        v, rep, p = re.fullmatch(r'(\d+) (.+) (\d+)', k).groups()
        by_vol[(int(v), rep)].append((int(p), i))
    for v in by_vol.values():
        v.sort()
    return cites, by_vol, cases


def mentions(text, cites, by_vol):
    """[(case id, start, end)] for one text: full cites, then short "at" cites of a case already cited in full above."""
    out, full_seen = [], set()
    for rx, rep in ((US, 'U.S.'), (SCT, 'S. Ct.')):
        for m in rx.finditer(text):
            i = cites.get(norm(m.group(1), rep, m.group(2)))
            if i:
                out.append((i, m.start(), m.end()))
                full_seen.add(i)
    if full_seen:
        first = {}
        for i, a, _ in out:
            first[i] = min(first.get(i, a), a)
        for rx, rep in ((US_AT, 'U.S.'), (SCT_AT, 'S. Ct.')):
            for m in rx.finditer(text):
                cand = [x for x in by_vol.get((int(m.group(1)), rep), []) if x[0] <= int(m.group(2))]
                if not cand:
                    continue
                p, i = cand[-1]
                if i in first and first[i] < m.start() and int(m.group(2)) - p < 400:
                    out.append((i, m.start(), m.end()))
    return sorted(out, key=lambda x: x[1])


def read_opinion(d, cites, by_vol):
    """{case id: [depth, first sentence, [[sentence, majority, pos, n cites], ...]]} for one citing decision."""
    res = {}
    for k, text in bcc.paras(d):
        maj = int(k in bcc.MAJ or 'majority' in k or 'curiam' in k)
        seen = set()
        for i, a, b in mentions(text, cites, by_vol):
            s0, s1 = bc.sentence_at(text, a, b)
            if (i, s0) in seen:
                continue                      # parallel cites and repeats in one sentence count once
            seen.add((i, s0))
            r = res.setdefault(i, [0, '', []])
            r[0] += 1
            sent = text[s0:s1]
            if CITE_SENT.match(sent) and s0 > 2:
                # a citation sentence ("See Terry v. Ohio, 392 U.S. 1, 21 (1968).") supports the sentence before it: read both
                p0, _ = bc.sentence_at(text, s0 - 2, s0 - 1)
                if s0 - p0 < 1000:
                    s0, sent = p0, text[p0:s1]
            if not r[1] and maj:
                r[1] = bc.trim(bc.clean(sent), a - s0, 300)
            if KEEP.search(sent) and len(r[2]) < 8:
                n_t = len({x.group(0) for x in bcc.ANYCITE.finditer(sent)}) + len({x.group(0).split(' at ')[0] for x in bcc.SHORTANY.finditer(sent)})
                r[2].append([bc.clean(sent)[:1200], maj, len(bc.clean(text[s0:a])), n_t])
    return res


W = {}


def init_worker():
    W['cites'], W['by_vol'], _ = sc_index()


def fetch_one(job):
    i, url = job
    for attempt in range(6):
        try:
            s = bcc.get(url)
            if s is None:
                return i, None
            d = json.loads(s[s.index('={') + 1:].rstrip().rstrip(';'))
            return i, read_opinion(d, W['cites'], W['by_vol'])
        except (NameError, AttributeError, TypeError):   # a bug in this script, not the network: stop at once
            raise
        except Exception as ex:   # retry network errors; a timeout is never recorded as "no text"
            if attempt == 5:
                print('fail', i, ex, flush=True)
                return i, 'fail'
            time.sleep(5 * (attempt + 1) ** 2)


def read_cache():
    if not os.path.exists(CACHE):
        return
    with open(CACHE, 'rb') as f:
        raw = f.read()
    # a series of complete gzip members, one per batch; a member cut off by a stopped run is dropped
    while raw:
        dec = zlib.decompressobj(31)
        try:
            body = dec.decompress(raw)
        except zlib.error:
            return
        if not dec.eof:
            return
        for line in body.decode('utf-8').splitlines():
            try:
                yield json.loads(line)
            except ValueError:
                pass
        raw = dec.unused_data


def fetch(args):
    import multiprocessing as mp
    ents, _ = bcc.load_index()
    os.makedirs(RAW, exist_ok=True)
    rows = list(read_cache())
    good = b''.join(gzip.compress(''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows[k:k + 2000]).encode())
                    for k in range(0, len(rows), 2000))
    if os.path.exists(CACHE) and len(good) and os.path.getsize(CACHE) != len(good):
        open(CACHE + '.tmp', 'wb').write(good)
        os.replace(CACHE + '.tmp', CACHE)
    done = {r['i'] for r in rows}
    del rows, good
    todo = [i for i in ents if i not in done and re.fullmatch(r'\d+', i)]
    todo.sort(key=lambda i: ents[i][2].get('d') or '', reverse=True)
    if args.limit:
        todo = todo[:args.limit]
    print(f'{len(ents)} decisions, {len(done)} cached, {len(todo)} to read', flush=True)
    t0, n, miss, fails, buf = time.time(), 0, 0, 0, []
    jobs = [(i, f'{bcc.R2}{ents[i][0]}/{ents[i][1]}/{i}.js') for i in todo]
    with mp.Pool(args.workers, initializer=init_worker) as pool:
        for i, res in pool.imap_unordered(fetch_one, jobs, chunksize=4):
            if res == 'fail':
                fails += 1
                continue
            buf.append(json.dumps({'i': i, 'm': res}, ensure_ascii=False, separators=(',', ':')) + '\n')
            n += 1
            miss += res is None
            if len(buf) >= 500:
                with open(CACHE, 'ab') as f:
                    f.write(gzip.compress(''.join(buf).encode('utf-8')))
                buf = []
            if n % 2000 == 0:
                print(f'{n}/{len(todo)} read ({miss} without text), {n / (time.time() - t0):.1f}/s', flush=True)
    if buf:
        with open(CACHE, 'ab') as f:
            f.write(gzip.compress(''.join(buf).encode('utf-8')))
    if not fails and not args.limit:
        open(os.path.join(RAW, 'FULL'), 'w').write(time.strftime('%Y-%m-%d %H:%M'))
    print(f'done: {n} read, {miss} without text, {fails} failed (read again next run)', flush=True)


def vkey(cid, gid, sent):
    return f"{cid}|{gid}|{zlib.crc32(sent.encode('utf-8')):08x}"


def label_pair(cid, gid, items, verdicts, cands, case, ccase):
    """(label, sentence, pos) for one citing decision: confirmed q/l > d > f > c. q/l sentences go to the model queue."""
    best = ('c', None, 0)
    names = name_words(case.get('n', ''))
    rank = {'c': 0, 'f': 1, 'd': 2, 'q': 3, 'l': 3}
    for sent, maj, pos, n_t in items:
        if not maj:
            continue
        lab = bc.classify(sent, pos, max(1, n_t))
        lab = lab if lab in 'lq' else 'c'   # its followed/distinguished rules read the Court's own "we"; treat() reads a circuit's
        if lab == 'o' or (lab in 'lq' and bcc.OTHER_HIST.search(sent)):
            lab = 'c'                      # a court of appeals cannot overrule the Court: such words report other history
        if lab in 'lq':
            k = vkey(cid, gid, sent)
            v = verdicts.get(k)
            if v is None and k in REVIEWED:      # read by hand; the model's own file is only on the PC
                lab = REVIEWED[k]
            elif v is None:
                cands.append({'vk': k, 'case': case.get('n', ''), 'cite': case.get('cit', ''), 'court': ccase, 'rule': lab, 'sent': sent})
                lab = 'c'
            elif v.get('ok') and v.get('t') in ('q', 'l') and k in REVIEWED:
                lab = v['t']
            else:
                lab = 'c'
        if lab not in 'lq':
            lab = treat(sent, pos, names) or 'c'
        if rank[lab] > rank[best[0]]:
            best = (lab, sent, pos)
    return best


def build(args):
    ents, _ = bcc.load_index()
    _, _, cases = sc_index()
    verdicts = json.load(open(VERDICTS, encoding='utf-8')) if os.path.exists(VERDICTS) else {}
    cited = collections.defaultdict(dict)            # case id -> citing id -> [depth, first, items]
    nrows = 0
    for r in read_cache():
        nrows += 1
        for cid, v in (r['m'] or {}).items():
            cited[cid][r['i']] = v
    # a missing or cut-off cache must never replace the published lists with fewer (circuit_daily.ps1 commits what is written here)
    old = re.search(r'"opinions":(\d+)', open(INDEX, encoding='utf-8').read()) if os.path.exists(INDEX) else None
    if old and nrows < 0.95 * min(int(old.group(1)), len(ents)):      # the index itself can shrink when doubles are joined
        sys.exit(f'only {nrows} opinions in {CACHE}, the published lists used {old.group(1)}: nothing written; run --fetch to the end first')
    out, cands, tot = collections.defaultdict(dict), [], collections.Counter()
    samples = []
    for cid, citers in cited.items():
        c = cases.get(cid)
        if not c:
            continue
        cy = int(str(c.get('y') or 0)[:4] or 0)
        rows, seen = [], {}
        for gid, (dep, first, items) in citers.items():
            if gid not in ents:
                continue
            court, gyear, e = ents[gid]
            y = int(gyear)          # the index file's year (the route's year)
            if cy and y < cy:
                continue                               # a decision older than the case: a stray matching cite
            dk = (court, gyear, re.sub(r'\W+', '', (e.get('n') or '').lower())[:40])   # one decision filed twice (slip and reporter copies)
            lab, sent, pos = label_pair(cid, gid, items, verdicts, cands, c, court)
            snip = bc.trim(sent, pos, 280) if sent else first
            row = [court, y, gid, dep, lab, snip or 0, (e.get('n') or '')[:80], e.get('c') or '', str(e.get('d') or '')[:10]]
            if dk in seen:                             # the same decision from two sources: keep the deeper reading
                j = seen[dk]
                if (row[3], row[4] != 'c') > (rows[j][3], rows[j][4] != 'c'):
                    rows[j] = row
                continue
            seen[dk] = len(rows)
            rows.append(row)
        if not rows:
            continue
        g, t = collections.defaultdict(collections.Counter), collections.Counter()
        for r in rows:
            g[r[0]][r[1] // 10 * 10] += 1
            t[r[4]] += 1
            tot[r[4]] += 1
        # list: every negative or distinguishing treatment, the deepest discussions, then followed ones, then the newest
        pick, have = [], set()
        def add(rs, cap):
            for r in rs:
                if len(pick) >= cap:
                    return
                if r[2] not in have:
                    have.add(r[2]); pick.append(r)
        bydepth = sorted(rows, key=lambda r: (-r[3], -r[1]))
        add([r for r in bydepth if r[4] in 'lq'], 15)
        add([r for r in bydepth if r[4] == 'd'], 20)
        add(bydepth, 30)
        add([r for r in bydepth if r[4] == 'f'], 36)
        add(sorted(rows, key=lambda r: r[8], reverse=True), MAXROWS)
        pick.sort(key=lambda r: (-r[3], -r[1]))
        top = {r[2] for r in pick[:6]}
        lst = [[r[0], r[1], int(r[2]), r[3], r[4], (r[5] if (r[4] != 'c' or r[2] in top) else 0), r[6], r[7]] for r in pick]
        out[str(cy or 0)][cid] = {'n': len(rows), 'g': {k: dict(v) for k, v in g.items()}, 't': dict(t), 'l': lst}
        samples += [(c['n'], r) for r in rows if r[4] != 'c']
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.js'):
            os.remove(os.path.join(OUT, f))
    size = 0
    for y, recs in sorted(out.items()):
        s = 'window.CSC=window.CSC||{};Object.assign(window.CSC,' + json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + ');\n'
        open(os.path.join(OUT, f'{y}.js'), 'w', encoding='utf-8').write(s)
        size += len(s.encode('utf-8'))
    full = os.path.exists(os.path.join(RAW, 'FULL'))
    open(INDEX, 'w', encoding='utf-8').write('window.CSC_INDEX=' + json.dumps({'years': sorted(out), 'opinions': nrows, 'full': full,
                                                                              'built': time.strftime('%Y-%m-%d')}, separators=(',', ':')) + ';\n')
    os.makedirs(RAW, exist_ok=True)
    with open(CANDS, 'w', encoding='utf-8') as f:
        for x in cands:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    print(f'{nrows} citing opinions read; {sum(len(v) for v in out.values())} Supreme Court cases cited; labels {dict(tot)}; '
          f'{len(cands)} q/l sentences for the model ({sum(1 for v in verdicts.values() if v.get("ok"))} confirmed by the model, '
          f'{sum(1 for k, v in verdicts.items() if v.get("ok") and k not in REVIEWED)} of them not shown: read by hand and rejected, or unread); {size / 1e6:.1f} MB in {len(out)} files')
    if args.sample:
        random.seed(args.sample)
        for name, r in random.sample(samples, min(args.sample, len(samples))):
            print(f'\n[{r[4]}] {name}  <-  {r[6]} ({r[0]} {r[1]}) depth {r[3]}\n    {r[5]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--sample', type=int, default=0)
    args = ap.parse_args()
    if args.fetch:
        fetch(args)
    else:
        build(args)


if __name__ == '__main__':
    main()
