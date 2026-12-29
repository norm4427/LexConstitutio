"""Build the free citator proxy: docs/data/citator/<year>.js and docs/data/citator-index.js.

What it computes (nothing is editorial; every flag shows the citing sentence, copied verbatim from the opinion):
  For each Supreme Court case on the site, the later Supreme Court opinions that cite it, how deeply they discuss it
  (the number of distinct sentences that mention it, by U.S. Reports citation or, once it has been cited in full, by the
  first party's name), and how the later majority opinion treated it, read from the citing sentence.

Sources
  Opinion text: Caselaw Access Project (Harvard Law School Library; public domain), data/raw/cap/text/*.json.gz, written by
  cap_text_fetch.py: U.S. Reports volumes 1-572 (1791-2014; early volumes also matched by their Dallas/Cranch/Wheaton/Peters/Howard/Black/Wallace cites) and S. Ct. 134-140 (to 2020), each opinion typed majority,
  concurrence or dissent. Opinions of 2014-2025 come from the Court PDFs (build_opinions_slip.py, data/raw/op_r2) where CAP has none; depth and treatment cover
  1791-2025 (the page says so). Case matching: build_case_impact.match (same as the Precedents panel).
  Overruled precedents: docs/data/overruled.js (build_overruled.py); only that verified list produces a red flag.

Treatment labels (per mention sentence of a MAJORITY opinion; concurrences and dissents count toward depth only):
  o  overruled or abrogated language   (orange)  l  limited, narrowed, confined to its facts, superseded, disapproved (orange)
  q  questioned, criticized, doubted   (yellow)  d  distinguished (shown, never flagged)
  f  followed, reaffirmed, applied     (green)   c  cited without treatment language
  A sentence is classified only when it names one case of the Court (several cases in one sentence are ambiguous and stay "c"),
  the signal is within a short window of the case's mention, and no negation ("decline to overrule"), hypothetical ("whether")
  or party-argument cue ("petitioner urges us to overrule") precedes it. The optional local-model pass (--llm-export /
  --llm-import, scripts/local_llm_citator.py) can confirm the negative labels.
Status (strongest wins): red overruled (verified list) > orange > yellow > green (followed or reaffirmed by at least one
majority) > none.  dp = later decisions that discuss the case in depth (4+ sentences).

Output: window.CITATOR (Object.assign per year file) = {caseId: {s, n, f, dp, p, l: [[citingId, year, depth, label, snippet|0], ...]}}
  s status letter (r/o/y/g or absent); n citing decisions with cached text; f flag entries [[label, citingId, year, snippet], ...]
  (the strongest reasons, at most 3); p citing decisions with a positive majority treatment; l the citing list (the 40 deepest
  discussions, then the most recent), snippets kept for treated mentions and the top 12.
Run from the repo root:  python scripts/build_citator.py [--no-cache]
  --add FOLDER   only add the cases that have no citing list yet, from a folder of the site's opinion files (such as
                 data/raw/op_cache, which build_citing_parts.py fills); needs no Caselaw Access Project cache
Run scripts/us_cites.py first when there are new decisions: most since 2017 have no U.S. cite of their own on the site.
"""
import collections, glob, gzip, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_case_impact as bci  # noqa: E402
import us_cites  # noqa: E402
from citator_evidence import read_parts, reconcile  # noqa: E402

TEXT = 'data/raw/cap/text'
CACHE = 'data/raw/citator/mentions2.json.gz'   # 2: also reads S. Ct. cites and the U.S. cites in data/us-cites.json (the first cache lacks 2017-2022)
OUT = 'docs/data/citator'
MAXLIST, KEEP_SNIP = 20, 2

SEPARATE = re.compile(r"\bI (?:respectfully |therefore |must |would )?(?:dissent|concur|join|write separately|agree with the Court)\b")
CITE = re.compile(r'\b(\d{1,3}) U\. ?S\. (\d{1,4})\b(?!\s*\(\d+ [A-Z])')
SCT = re.compile(r'\b(1[3-9]\d) S\. ?Ct\. (\d{1,4})\b')
STATE_WORDS = set('alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois indiana iowa '
                  'kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri montana nebraska nevada '
                  'hampshire jersey mexico york north south carolina dakota ohio oklahoma oregon pennsylvania rhode island tennessee texas '
                  'utah vermont virginia west washington wisconsin wyoming columbia puerto rico'.split())
ABBR = {'v', 'co', 'inc', 'corp', 'no', 'nos', 'cir', 'ct', 'ed', 'l', 'stat', 'mr', 'mrs', 'ms', 'dr', 'jr', 'sr', 'st', 'cf', 'id',
        'ibid', 'cong', 'sess', 'rev', 'ann', 'dist', 'mass', 'pa', 'cal', 'ill', 'app', 'supp', 'f', 'reg', 'sec', 'art', 'amend',
        'cl', 'op', 'atty', 'gen', 'ch', 'div', 'rep', 'eds', 'vol', 'pp', 'p', 'para', 'et', 'al', 'seq', 'bros', 'ltd', 'ry', 'mfg',
        'ass', 'assn', 'comm', 'dep', 'dept', 'govt', 'assoc', 'ex', 'rel', 'fed', 'wall', 'how', 'pet', 'cranch', 'wheat', 'stat',
        'cong', 'rept', 'sen', 'h', 'r', 'n', 'w', 'e', 's', 'u', 'ala', 'ariz', 'ark', 'colo', 'conn', 'del', 'fla', 'ga', 'ind', 'kan',
        'ky', 'la', 'md', 'mich', 'minn', 'miss', 'mo', 'mont', 'neb', 'nev', 'okla', 'ore', 'tenn', 'tex', 'va', 'vt', 'wash', 'wis', 'wyo'}
HEAD = re.compile(r"^[ \t]*(?:MR\.? |Mr\. |Mrs\. |Ms\. |MRS\. )?(?:CHIEF )?JUSTICES?\b(?:[^\n]{0,260}?(?:concurring|dissenting|concurs|dissents)[^\n]{0,120}$|[^\n]{0,60},?\n(?:with whom|joined by|concurring|dissenting)[^\n]{0,240}(?:concurring|dissenting))", re.M | re.I)
BREAK = re.compile(r'[.?!]["”’)\]]*\s+(?=["“(\[]?[A-Z])')
GENERIC = {'united', 'states', 'state', 'people', 'commonwealth', 'commissioner', 'internal', 'revenue', 'company', 'county', 'city',
           'board', 'matter', 'ex', 'parte', 'estate', 'trustees', 'the', 'american', 'national', 'federal', 'first', 'new', 'university',
           'department', 'secretary', 'attorney', 'general', 'district', 'town', 'village', 'union', 'bank', 'railroad', 'railway',
           'insurance', 'trust', 'corporation', 'association', 'committee', 'administrator', 'director', 'collector', 'mayor', 'judge'}

# (kind, regex, direction): 'passive' = the case is the grammatical object, so it precedes the verb after a form of "be", or
# follows an active verb ("we overrule X"); 'before' = the case precedes the match ("X is no longer good law").
NEG = [
    ('o', re.compile(r"\boverrul(?:e|es|ed|ing)\b", re.I), 'passive'),
    ('o', re.compile(r"\b(?:abrogated|repudiated|overturned)\b(?! by (?:statute|Congress|the Act))", re.I), 'passive'),
    ('l', re.compile(r"\b(?:superseded|disapproved|disavowed|narrowed|confined|restricted)\b(?! (?:to|by|the|in) (?:statute|the Act))", re.I), 'passive'),
    ('l', re.compile(r"\blimited (?:\w+ ){0,3}to (?:its|their) (?:own |particular |specific )?facts", re.I), 'before'),
    ('l', re.compile(r"\bno longer (?:good law|binding|controlling|followed|authoritative|viable)\b", re.I), 'before'),
    ('l', re.compile(r"\b(?:been|was|were) (?:later |since |subsequently |significantly |sharply |severely )?limited (?:by|in) (?:later|subsequent|our|this Court|the Court|recent)", re.I), 'before'),
    ('l', re.compile(r"\b(?:to the extent|insofar as)\b[^.]{0,140}?\b(?:inconsistent|conflict\w*|contrary)\b", re.I), 'before'),
    ('l', re.compile(r"\bdiscredited\b", re.I), 'before'),
    ('q', re.compile(r"\b(?:been|was|were|is|are) (?:often |much |widely |sharply |severely |frequently |seriously )?(?:criticized|questioned|doubted|disparaged)\b", re.I), 'before'),
    ('q', re.compile(r"\b(?:continuing|continued) vitality\b|\bcast(?:s|ing)? (?:serious |considerable |substantial )?doubt\b|\bcall(?:s|ed|ing)? into question\b", re.I), 'either'),
]
PASSIVE = re.compile(r"\b(?:was|were|been|is|are|being|be)\b(?: [\w,’']+){0,3} ?$", re.I)
PROCEDURAL = re.compile(r"\b(?:motions?|objections?|demurrer|exceptions?|petition for rehearing|Court of Appeals|District Court|trial court|state court|Circuit)\b", re.I)
DIST = re.compile(r'\b(distinguish\w*|inapposite|not controlling|does not control|do not control|unlike (?:the|in)|different from|differs from)\b', re.I)
POS = re.compile(r"\b(reaffirm\w*|reiterat\w*|adher\w+|(?:we|Court|Court has) (?:have |has )?(?:consistently |repeatedly |again |recently |long )?(?:followed|applied|relied|reaffirmed|affirmed|endorsed)"
                 r"|(?:as|which) (?:we|the Court|this Court) (?:have |has |had )?(?:held|explained|recognized|stated|observed|noted|said|decided)|(?:we|Court) (?:held|reasoned|explained|recognized) in"
                 r"|(?:is|remains|remain|are) (?:still )?(?:good law|binding|controlling)|reaffirmed|followed in|following [A-Z]|(?:consistent|in accord|accord) with|continue[sd]? to (?:apply|follow|adhere))", re.I)
NEGATE = re.compile(r"(\bnot\b|\bnever\b|n't\b|\bno\b|\bnor\b|\bwithout\b|\bdecline\w*|\brefus\w+|\breject\w*|\bunwilling|\bhesitat\w+|\bneed not|\bcannot|\bcan't|\bnothing)", re.I)
HYPO = re.compile(r"(\bwhether\b|\bif\b|\bshould\b|\bwould\b|\bcould\b|\bmight\b|\bmay\b|\bunless\b|\burg\w+|\binvit\w+|\bask\w*|\bargu\w+|\bcontend\w*|\bsuggest\w*|\brequest\w*|\bplead\w*|\bpetitioners?\b|\brespondents?\b|\bappellants?\b|\bappellees?\b|\bdefendants?\b|\bplaintiffs?\b|\bdissent\w*|\bdoctrine of stare|\bstare decisis)", re.I)


def sentence_at(t, a, b):
    """The sentence of text t containing t[a:b], as (start, end)."""
    lo = max(0, a - 900)
    s = lo if lo == 0 else None
    st = 0
    for m in BREAK.finditer(t, lo, a):
        w = re.search(r'(\w+)\.[\"”’)\]]*\s*$', t[max(0, m.start() - 14):m.start() + 1])
        word = w.group(1).lower() if w else ''
        if word in ABBR or (len(word) == 1 and word.isalpha()) or word.isdigit():
            continue
        st = m.end()
    start = st if st else (lo if lo == 0 else a - 400)
    hi = min(len(t), b + 900)
    end = hi
    for m in BREAK.finditer(t, b, hi):
        w = re.search(r'(\w+)\.[\"”’)\]]*\s*$', t[max(0, m.start() - 14):m.start() + 1])
        word = w.group(1).lower() if w else ''
        if word in ABBR or (len(word) == 1 and word.isalpha()) or word.isdigit():
            continue
        end = m.start() + 1
        break
    return start, end


def party_key(name):
    first = re.split(r'\s+v\.?\s+', name, 1)[0]
    first = re.sub(r'^(?:Ex parte|In re|The)\s+', '', first)
    for w in re.findall(r"[A-Z][A-Za-z'’\-]{2,}", first):
        if w.lower() not in GENERIC:
            return w
    return None


# Nominative reporters (before 1875 the Court cited itself as "1 Cranch 137"): U.S. volume = reporter volume + offset
NOM = re.compile(r'\b(\d{1,2}) (Dall\.|Cranch|Wheat\.|Pet\.|How\.|Black|Wall\.) (\d{1,4})\b')
NOM_OFF = {'Dall.': 0, 'Cranch': 4, 'Wheat.': 13, 'Pet.': 25, 'How.': 41, 'Black': 65, 'Wall.': 67}


def cite_hits(full):
    for mm in CITE.finditer(full):
        yield mm.start(), mm.end(), norm_cite(mm.group(1), mm.group(2))
    for mm in SCT.finditer(full):
        yield mm.start(), mm.end(), f'{int(mm.group(1))} S. Ct. {int(mm.group(2))}'
    for mm in NOM.finditer(full):
        yield mm.start(), mm.end(), norm_cite(int(mm.group(1)) + NOM_OFF[mm.group(2)], mm.group(3))


def norm_cite(v, p):
    return f'{int(v)} U.S. {int(p)}'


def site_cites(cases):
    """{case id: [the cites later opinions use for it]}: its own, and the U.S. cite learned for one filed under "S. Ct."."""
    learned, out = us_cites.load(), {}
    for c in cases:
        own = c.get('cit') or ''
        if c.get('sp'):      # later opinions mean the other case on that page
            out[c['id']] = []
            continue
        m = re.match(r'(\d+) U\.S\. (\d+)', own)
        # A complete parallel U.S. citation from the Court's term list can
        # identify cases that the older opinion-derived cache never saw.
        printed = re.fullmatch(r'(\d+) U\.S\. (\d+)', c.get('citUS') or '')
        report = m or printed
        fallback = learned.get(c['id'])
        out[c['id']] = [norm_cite(*report.groups())] if report else ([fallback] if fallback else [])
        m = SCT.match(own)
        if m:
            out[c['id']].append(f'{int(m.group(1))} S. Ct. {int(m.group(2))}')
    return out


def clean(s):
    return re.sub(r'\s+', ' ', s).strip()


def classify(sent, pos, n_targets, force=False):
    """Label for a mention at offset pos of sentence sent. n_targets: distinct site cases named in the sentence.
    force: the citing opinion is the overruling opinion named in docs/data/overruled.js, so an overruling word near the
    mention is enough even when the sentence names several cases (the verified pair says what the opinion did)."""
    if force:
        for kind, rx, direction in NEG[:2]:
            for m in rx.finditer(sent):
                a = m.start()
                if abs(a - pos) < 240 and not NEGATE.search(sent[max(0, a - 45):a]) and not HYPO.search(sent[max(0, a - 130):a])                         and not PROCEDURAL.search(sent[max(0, a - 90):m.end() + 90]):
                    return 'o'
    if n_targets == 1:
        for kind, rx, direction in NEG:
            for m in rx.finditer(sent):
                a, b = m.start(), m.end()
                if NEGATE.search(sent[max(0, a - 45):a]) or NEGATE.search(sent[b:b + 12]):
                    continue
                if HYPO.search(sent[max(0, a - 130):a]):
                    continue
                if kind == 'o' and PROCEDURAL.search(sent[max(0, a - 90):b + 90]):
                    continue
                if re.search(r"\b(?:by|in|under|from)\s+[\"“]?$", sent[max(0, pos - 8):pos]) and kind in 'oq' and direction != 'before':
                    continue   # the case is the agent ("overruled by X") or the setting ("in X, we overruled Y"), not the object
                if direction == 'passive':
                    if PASSIVE.search(sent[max(0, a - 30):a]):
                        ok = pos < a and a - pos < 150
                    else:
                        ok = pos >= b - 3 and pos - b < 110
                elif direction == 'before':
                    ok = pos < a and a - pos < 170
                else:
                    ok = abs(a - pos) < 170
                if ok:
                    return kind
        if DIST.search(sent) and abs(DIST.search(sent).start() - pos) < 200:
            return 'd'
        for m in POS.finditer(sent):
            if abs(m.start() - pos) < 220 and not NEGATE.search(sent[max(0, m.start() - 30):m.start()]):
                return 'f'
    return 'c'


def snippet(t, a, b, mid):
    s, e = sentence_at(t, a, b)
    sent = clean(t[s:e])
    return sent


def trim(sent, key_pos, limit=320):
    """Verbatim excerpt of at most `limit` characters around key_pos; adds an ellipsis outside the quotation when cut."""
    if len(sent) <= limit:
        return sent
    a = max(0, key_pos - limit // 2)
    b = min(len(sent), a + limit)
    a = max(0, b - limit)
    if a:
        k = sent.find(' ', a)
        a = k + 1 if 0 <= k < a + 40 else a
    if b < len(sent):
        k = sent.rfind(' ', a, b)
        b = k if k > a + 100 else b
    return ('… ' if a else '') + sent[a:b].strip() + (' …' if b < len(sent) else '')


def extract(cases, cap, records=None):
    """One pass over the cached opinion text. Returns {target: {citing: [depth, bestLabel, snippet, labelcounts]}}.
    records: read these (file, site case id, record) instead of the text cache."""
    m = bci.match(cases, cap) if records is None else {}
    cap_site = {}
    for sid, rec in m.items():
        cap_site.setdefault(rec['id'], sid)
    byid = {c['id']: c for c in cases}
    by_cite = collections.defaultdict(set)
    for cid, cites in site_cites(cases).items():
        for x in cites:
            by_cite[x].add(cid)
    keyof = {c['id']: party_key(c['n']) for c in cases}
    res = collections.defaultdict(dict)
    O = json.loads(open('docs/data/overruled.js', encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    PAIRS = {(p['o'][0], p['g'][0]) for p in O['pairs'] if p['o'][0] and p['g'][0]}
    files = sorted(glob.glob(f'{TEXT}/*.json.gz'))
    t0 = time.time()
    def slip_records():
        # opinions of 2014-2025 read from the Court's own PDFs (build_opinions_slip.py), for cases the CAP text cache lacks
        have = set(cap_site.values())
        for fn in sorted(glob.glob('data/raw/op_r2/20*_*.js')):
            sid, d = opinion_file(fn)
            if not d.get('src', '').startswith('Supreme Court') or sid in have or sid not in byid:
                continue
            yield sid, {'id': sid, 'ops': slip_ops(d)}

    def all_records():
        if records is not None:
            yield from records
            return
        for fn in files:
            for rec in json.load(gzip.open(fn, 'rt', encoding='utf-8')):
                yield fn, cap_site.get(rec['id']), rec
        for sid, rec in slip_records():
            yield 'slip', sid, rec

    for fi, (fn, cid, rec) in enumerate(all_records()):
        if True:
            if not cid:
                continue
            cdate = byid[cid].get('dec') or ''
            full = '\n\n'.join(o['text'] for o in rec['ops'])
            spans = []  # (op type, start, end) in `full`
            pos = 0
            for o in rec['ops']:
                end = pos + len(o['text'])
                if o['type'] == 'majority':
                    h = HEAD.search(o['text'])
                    if h:   # CAP often keeps concurrences and dissents inside the "majority" text
                        spans.append(('majority', pos, pos + h.start()))
                        spans.append(('other', pos + h.start(), end))
                    else:
                        spans.append(('majority', pos, end))
                else:
                    spans.append((o['type'], pos, end))
                pos = end + 2
            # 1. full citations to site cases
            hits = collections.defaultdict(list)   # target -> [(start, end)]
            for ms_, me_, ck in cite_hits(full):
                ts = by_cite.get(ck)
                if not ts:
                    continue
                if len(ts) > 1:
                    near = full[max(0, ms_ - 120):ms_]
                    ts = {x for x in ts if keyof.get(x) and keyof[x] in near}
                    if len(ts) != 1:
                        continue
                tid = next(iter(ts))
                if tid == cid or (byid[tid].get('dec') or '') >= cdate:
                    continue
                hits[tid].append((ms_, me_))
            if not hits:
                continue
            # 2. short-form name mentions, for keys that name exactly one cited case in this opinion
            kcount = collections.Counter(keyof[t] for t in hits if keyof.get(t))
            for tid in list(hits):
                k = keyof.get(tid)
                # not a State's name, nor a party of the citing case itself: the word is then mostly not about the cited case
                if k and kcount[k] == 1 and len(k) >= 4 and k.lower() not in STATE_WORDS and not re.search(r'\b' + re.escape(k) + r'\b', byid[cid]['n']):
                    for mm in re.finditer(r"\b" + re.escape(k) + r"\b(?!\s+v\.)(?=,? (?:supra|at \d|\d+ U\.S)|'s|’s|,? (?:the Court|we|and|held|was|decided|in which)|\b)", full):
                        if not any(a <= mm.start() < b for a, b in hits[tid]):
                            if mm.group(0)[:1].isupper():
                                hits[tid].append((mm.start(), mm.end()))
            # 3. group by sentence, classify
            for tid, locs in hits.items():
                sents = {}
                for a, b in locs:
                    s, e = sentence_at(full, a, b)
                    sents.setdefault((s, e), []).append((a, b))
                n_t = None
                depth, labels, best = len(sents), collections.Counter(), None
                for (s, e), ms in sents.items():
                    sent = clean(full[s:e])
                    op = next((ty for ty, x, y in spans if x <= s < y), 'other')
                    # how many distinct site cases does this sentence name
                    named = {tt for tt, ll in hits.items() if any(s <= a < e for a, b in ll)}
                    lab = classify(full[s:e], ms[0][0] - s, len(named), (tid, cid) in PAIRS) if op == 'majority' else 'c'
                    kp = ms[0][0] - s
                    labels[lab] += 1
                    # keep the strongest sentence as the snippet
                    rank = {'o': 6, 'l': 5, 'q': 4, 'f': 2, 'd': 1, 'c': 0, 'ao': 0, 'al': 0, 'aq': 0}[lab]
                    if best is None or rank > best[0]:
                        best = (rank, lab, trim(clean(full[s:e]), len(clean(full[s:ms[0][0]]))))
                res[tid][cid] = [depth, best[1], best[2], dict(labels)]
        if fi % 3000 == 0:
            print(f'  {fn.split(os.sep)[-1]}  {len(res)} targets  {time.time()-t0:.0f}s', flush=True)
    return res


def opinion_file(fn):
    """(site case id, opinion record) of one of the site's opinion files."""
    t = open(fn, encoding='utf-8').read()
    return t[t.index('OPINIONS[') + 9:t.index(']=')].strip('"'), json.loads(re.search(r'\]=(\{.*\});?\s*$', t, re.S).group(1))


def slip_ops(d):
    ops = []
    for o in d['ops']:
        paras = [q[0] for q in o['p']]
        typ = o['k'] if o['k'] in ('majority', 'concurrence', 'dissent') else 'other'
        if typ == 'majority':
            # the PDF parser leaves separate opinions inside the "majority" text without a heading: cut at the paragraph
            # holding the first "I dissent / I concur / I join / I write separately" (a majority opinion never says "I")
            cut = next((i for i, q in enumerate(paras) if SEPARATE.search(q)), None)
            if cut is not None:
                ops.append({'type': 'majority', 'text': '\n'.join(paras[:cut])})
                ops.append({'type': 'other', 'text': '\n'.join(paras[cut:])})
                continue
        ops.append({'type': typ, 'text': '\n'.join(paras)})
    return ops


def main():
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    cases = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['cases']
    if '--add' in sys.argv:
        ids = {c['id'] for c in cases}
        files = sorted(glob.glob(sys.argv[sys.argv.index('--add') + 1] + '/*.js'))
        recs = ((fn, sid, {'id': sid, 'ops': slip_ops(d)}) for fn in files for sid, d in [opinion_file(fn)] if sid in ids)
        return export(cases, extract(cases, None, recs), add=True)
    cap = bci.load_cap()
    if os.path.exists(CACHE) and '--no-cache' not in sys.argv:
        res = json.load(gzip.open(CACHE, 'rt', encoding='utf-8'))
    else:
        res = extract(cases, cap)
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with gzip.open(CACHE, 'wt', encoding='utf-8') as f:
            json.dump(res, f)
    export(cases, res)


def published(y):
    p = f'{OUT}/{y}.js'
    if not os.path.exists(p):
        return {}
    s = open(p, encoding='utf-8').read()
    return json.loads(s[s.index('CITATOR,') + 8:].rstrip().rstrip(';').rstrip(')'))


def export(cases, res, add=False):
    byid = {c['id']: c for c in cases}
    O = json.loads(open('docs/data/overruled.js', encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    ovr = collections.defaultdict(list)
    for p in O['pairs']:
        if p['o'][0] and p['o'][0] in byid:
            ovr[p['o'][0]].append(p)
    llm = {}
    if os.path.exists('data/raw/citator/llm_verdicts.json'):
        llm = json.load(open('data/raw/citator/llm_verdicts.json', encoding='utf-8'))
    strict = {}   # second, stricter local-model pass (local_llm_citator.py --strict): a flag needs both
    if os.path.exists('data/raw/citator/llm_strict.json'):
        strict = json.load(open('data/raw/citator/llm_strict.json', encoding='utf-8'))
    out = collections.defaultdict(dict)
    stat = collections.Counter()
    for tid, cites in res.items():
        c = byid.get(tid)
        if not c:
            continue
        rows = []
        for cid, (depth, lab, snip, labels) in cites.items():
            if lab.startswith('a'):   # ambiguous: several cases in one sentence
                lab = 'c'
            key = f'{tid}|{cid}'
            if lab in ('o', 'l', 'q'):   # a negative flag needs the local model's confirmation (unchecked ones stay plain citations)
                lab = llm[key]['label'] if key in llm and llm[key]['label'] in ('o', 'l', 'q') and strict.get(key, {}).get('ok') else 'c'
            rows.append([cid, int((byid[cid].get('dec') or '0000')[:4]), depth, lab, snip])
        flags = sorted((r for r in rows if r[3] in 'olq'), key=lambda r: ('olq'.index(r[3]), -r[1]))
        pos = [r for r in rows if r[3] == 'f']
        rec = {'n': len(rows)}
        if pos:
            rec['p'] = len(pos)
        dp = sum(1 for r in rows if r[2] >= 4)
        if dp:
            rec['dp'] = dp
        st = ''
        if tid in ovr:
            st = 'r'
        elif any(r[3] in 'ol' for r in flags):
            st = 'o'
        elif flags:
            st = 'y'
        elif pos:
            st = 'g'
        if st:
            rec['s'] = st
        if flags:
            rec['f'] = [[r[3], r[0], r[1], r[4]] for r in flags[:3]]
        top = sorted(rows, key=lambda r: (-r[2], -r[1]))[:MAXLIST]
        keep = {r[0] for r in top}
        for r in sorted(rows, key=lambda r: -r[1]):
            if len(keep) >= MAXLIST + 10:
                break
            keep.add(r[0])
        chosen = [r for r in rows if r[0] in keep or r[3] in 'olq']
        chosen.sort(key=lambda r: (-r[2], -r[1]))
        snips = {r[0] for r in chosen[:KEEP_SNIP]}
        rec['l'] = [[r[0], r[1], r[2], r[3], r[4] if (r[0] in snips or r[3] in 'olqdf') and r[4] else 0] for r in chosen]
        out[str(c.get('y') or c['id'][:4])][tid] = rec
        stat[st or '-'] += 1
    # a verified-overruled case with no cached citing text still gets its red status
    for tid in ovr:
        y = str(byid[tid].get('y') or tid[:4])
        if tid not in out[y]:
            out[y][tid] = {'n': 0, 's': 'r'}
            stat['r'] += 1
    os.makedirs(OUT, exist_ok=True)
    if add:   # published lists stay as they are; only cases without one are added
        stat = collections.Counter()
        for y in {str(c.get('y') or c['id'][:4]) for c in cases}:
            old, new = published(y), out.pop(y, {})
            new = {tid: r for tid, r in new.items() if not old.get(tid, {}).get('n') and r['n']}
            stat['cases added'] += len(new)
            if old or new:
                out[y] = {**old, **new}
    # The opinion locator runs independently. Retain depth but withhold
    # computed treatment when only separate opinions contain the citation.
    skipped = sum(len(reconcile(d, read_parts(y))) for y, d in out.items())
    print(f'{skipped} separate-opinion conflicts withheld')
    for f in glob.glob(f'{OUT}/*.js'):
        os.remove(f)
    total = 0
    for y, d in sorted(out.items()):
        js = 'window.CITATOR=window.CITATOR||{};Object.assign(window.CITATOR,' + json.dumps(d, separators=(',', ':'), ensure_ascii=False) + ');'
        open(f'{OUT}/{y}.js', 'w', encoding='utf-8').write(js)
        total += len(js)
    open('docs/data/citator-index.js', 'w', encoding='utf-8').write('window.CITATOR_INDEX=' + json.dumps(sorted(out)) + ';')
    print(f'{sum(len(d) for d in out.values())} cases, {total/1e6:.1f} MB; statuses {dict(stat)}')


if __name__ == '__main__':
    main()
