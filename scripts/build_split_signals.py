"""Circuit courts phase 4 (PLANS/circuit-courts.md, PLANS/duet-circuit-phase4.md): each side's test shown on split pages and the
en banc labels on circuit case pages. Everything is computed from files already in docs/data; nothing is fetched.

  python scripts/build_split_signals.py                 writes docs/data/split-signals.js and docs/data/circuit-flags.js
  python scripts/build_split_signals.py --shards DIR    also reads the circuit opinion shards in DIR (on the PC:
                                                        data/raw/circuits/shards) for each side's test sentence and for en banc
                                                        captions; without it, only the sentences already in docs/data are used
  python scripts/build_split_signals.py --check         hand-check sample -> data/raw/splits/signals.md

Run it after scripts/build_splits.py --group (which calls it) and after the petitions refresh (cert_watch.py / build_pending.py),
then sh scripts/stamp.sh and python scripts/fix_text.py.

docs/data/circuit-flags.js   window.CIRCUIT_FLAGS = {updated, src, b: {decision id: [how, n]}}
    how  'c' later opinions on this site cite it with "(en banc)" (n = how many such sentences);
         'k' its own caption says the court heard it en banc (only with --shards);
         'd' an order denying rehearing en banc with a dissent from that denial, cited as such by later opinions.
    Unpublished (non-precedential) decisions need no flag: the case page reads them from the reporter cite (Federal Appendix).

docs/data/split-signals.js   window.SPLIT_SIGNALS = {updated, src, s: {split id: {t: tests}}}
    t     each side's test in a court's own words: [[side, decision id, sentence], ...]. The sentence is taken verbatim from
          the split's quoted passages (already checked against the opinion text by build_splits.py) or, with --shards,
          from the opinion itself, and kept only when it is found verbatim there.
There is no likelihood score: the Dec 2026 backtest of the old "signals for Supreme Court review" count gave AUC 0.51 (no better
than chance), so Jack had it removed on Dec 21 2026.
"""
import argparse, collections, glob, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_splits import NAMES, COURTS, sentences, qwords, jacc, read_shard, para_text, quote_shows_split  # noqa: E402

DOCS, OUT = 'docs/data', 'data/raw/splits'


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_index(docs):
    """{decision id: entry with 'court'}, {reporter cite key: decision id}, {(court, docket): [decision ids]}"""
    ents, by_cite, by_docket = {}, {}, collections.defaultdict(list)
    for f in glob.glob(os.path.join(docs, 'circuit-index', '*.js')):
        s = open(f, encoding='utf-8').read()
        key = re.search(r'CIRCUIT_IX\["([^"]+)"\]=', s).group(1)
        court = key.rsplit('-', 1)[0]
        for e in json.loads(s[s.index(']=', s.index('CIRCUIT_IX[')) + 2:].rstrip().rstrip(';')):
            e['court'] = court
            i = str(e['i'])
            ents[i] = e
            k = cite_key(e.get('c', ''))
            if k:
                by_cite[k] = i
            for no in re.split(r'[;,&]\s*', e.get('no') or ''):
                if no.strip():
                    by_docket[(court, no.strip())].append(i)
    return ents, by_cite, by_docket


# ---------------------------------------------------------------- en banc, from later opinions' citations

FC = re.compile(r"\b(\d{1,4}) (F\.\s?(?:2d|3d|4th)|F\.\s?App['’]x) (\d{1,5})\b")


def cite_key(c):
    m = FC.search(c or '')
    return f'{m.group(1)} {m.group(2).replace(" ", "").replace("’", chr(39))} {m.group(3)}' if m else ''


# "Davis, 785 F.3d 498, 511 (11th Cir. 2015) (en banc)" / "(CA9 2019) (en banc)" / "(9th Cir. 2010) (Kozinski, J., dissenting from
# denial of rehearing en banc)". The cite's own parenthetical (court, year) must come right before the en banc one.
EB = re.compile(r"\b(\d{1,4}) (F\.\s?(?:2d|3d|4th)|F\.\s?App['’]x) (\d{1,5})(?:,\s?(?:at\s)?[\d–\-]+(?:\s?(?:&|and)\s?[\d–\-]+)?(?:\s?n\.\s?\d+)?)*"
                r"\s?\(([^()]{2,40}?)(\d{4})\)\s?\((en banc|[^()]{0,90}?\bdissent\w*[^()]{0,30}?\bden\w* of (?:the )?(?:petition for )?"
                r"(?:rehearing|reh['’]g)(?: en banc| and rehearing en banc)?|[^()]{0,60}?\bdissent\w*[^()]{0,30}?\bfrom (?:the )?order denying[^()]{0,40}?en banc)\)")


EXAMPLES = {}   # decision id -> (file, the citing sentence), for the hand check


def en_banc_from_citations(docs, ents, by_cite):
    """{decision id: {'c': n sentences calling it en banc, 'd': n calling it a denial of rehearing en banc with a dissent}}"""
    files = []
    for sub in ('csc', 'ccit', 'op', 'citator'):
        files += glob.glob(os.path.join(docs, sub, '*.js')) + glob.glob(os.path.join(docs, '..', '..', 'site-data', sub, '*.js'))   # csc and ccit are served from R2
    files += [os.path.join(docs, 'splits.js')]
    found = collections.defaultdict(collections.Counter)
    found_ex = {}
    for f in files:
        try:
            s = open(f, encoding='utf-8').read()
        except OSError:
            continue
        if 'en banc' not in s:
            continue
        s = s.replace('\\"', '"')
        for m in EB.finditer(s):
            k = f'{m.group(1)} {m.group(2).replace(" ", "").replace("’", chr(39))} {m.group(3)}'
            i = by_cite.get(k)
            if not i:
                continue
            e = ents[i]
            court_txt, year = m.group(4), m.group(5)
            # the parenthetical must name this decision's court (or be the Supreme Court's bare "CA9") and its year
            if e['court'] in NAMES and not NAMES[e['court']].search('(' + court_txt + year + ')') and not NAMES[e['court']].search(court_txt):
                continue
            if year != (e.get('d') or '')[:4]:
                continue
            found[i]['c' if m.group(6) == 'en banc' else 'd'] += 1
            found_ex.setdefault(i, (os.path.basename(f), s[max(0, m.start() - 120):m.end()]))
    EXAMPLES.update(found_ex)
    return found


# en banc in a decision's own caption (PC only: the shards hold the opinion text)
CAPTION_EB = re.compile(r"\bEN BANC\b|\b(?:sitting|argued and submitted|reargued|on rehearing|upon rehearing|heard|considered) en banc\b|"
                        r"\bbefore the court en banc\b|\(en banc\)", re.I)
DENIAL = re.compile(r"\brehearing en banc (?:is|was|be) (?:hereby )?denied\b|\bpetition for rehearing en banc is denied\b|\bdenial of rehearing en banc\b", re.I)


def shard_path(shards, e):
    p = os.path.join(shards, e['court'], (e.get('d') or '')[:4], f"{e['i']}.js")
    return p if os.path.exists(p) else ''


def en_banc_from_caption(shards, ents):
    out = {}
    for i, e in ents.items():
        if len(e.get('pi') or []) < 4 and not re.search(r'en banc', e.get('j') or '', re.I):   # a three-judge panel is never en banc
            continue
        p = shard_path(shards, e)
        if not p:
            continue
        try:
            d = read_shard(p)
        except (OSError, ValueError):
            continue
        ops = d.get('ops', [])
        head = ' '.join(para_text(x) for x in (ops[0].get('p', [])[:6] if ops else []))[:2500]
        if CAPTION_EB.search(head) and not DENIAL.search(head):
            out[i] = 1
    return out


# ---------------------------------------------------------------- each side's test

# sentences that state the court's own rule: "we hold", "we join the Fifth Circuit in holding", "the proper test is"
HOLD = re.compile(r"\bwe (?:now |therefore |thus |also |accordingly )?(?:hold|conclude|agree|join|adopt|decline|reject|are persuaded|side|align|read|"
                  r"interpret|construe|apply|follow)\b|\b(?:this|our) court (?:has )?(?:held|holds|concluded|adopted)\b|\bwe have (?:long |previously |consistently )?"
                  r"(?:held|concluded|adopted|applied|recognized)\b|\bthe (?:proper|correct|appropriate|better|governing|applicable) (?:test|standard|rule|reading|"
                  r"interpretation|view|approach|inquiry)\b|\b(?:test|standard|inquiry) (?:is whether|asks whether|requires)\b|\bour (?:precedent|cases|test|rule) "
                  r"(?:holds?|requires?|asks?)\b", re.I)
NOT_OWN = re.compile(r"[{}]|\bnot yet (?:weighed in|decided|addressed|ruled|identified)\b|\bthere (?:is|exists) (?:a |an )?(?:\w+ )?(?:circuit )?split\b|^(?:compare|see|cf\.|but see|e\.g\.)\b|\bwe need not\b|\bwe do not (?:reach|decide|address)\b|\bwe express no\b|"
                     r"\bwe have not (?:yet )?(?:decided|addressed)\b|\bwhether\b[^.]{0,80}\?$|"
                     # citation debris, a rejection with no rule of its own, and sentences about the split rather than a side's test
                     r"\bId\.|\bPage \d+\b|\bNo\. \d+-\d+|^We (?:therefore |thus |also )?(?:reject|decline to follow|disagree with)\b|"
                     r"\bdisagreement (?:in|among) the\b|\bdifferently (?:than|from)\b|"
                     # a hypothetical or a party's argument, not the court's rule ("one could alternatively argue that ...")
                     r"\b(?:one|you|someone) (?:could|might|may) (?:\w+ )?(?:argue|say|contend)\b|\bit (?:could|might|may) be argued\b|\barguably\b|"
                     r"\b(?:appellants?|appellees?|petitioners?|respondents?|defendants?|plaintiffs?|the government) (?:argues?|contends?|urges?|asks?)\b", re.I)


def pick_test(position, cands):
    """cands: [(decision id, sentence, source text it must be found in)]. Best sentence stating the side's own rule, or None."""
    pw = qwords(position)
    best = None
    for i, s, src in cands:
        s = s.strip()
        if not (40 <= len(s) <= 420) or not HOLD.search(s) or NOT_OWN.search(s):
            continue
        if s not in src:                     # verbatim check against the text it came from
            continue
        own = {w for w in qwords(s) if not re.match(r'(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|circuits?|sister|agree|join|disagree|hold|holding|conclude|courts?|our|other|majority)$', w)}
        if len(own) < 6:                     # "We agree with the Seventh Circuit." names a side but states no test
            continue
        # a hyphenated term of art in the side label (first-to-file, Twombly-Iqbal) must be in the sentence: a sentence about
        # the public disclosure bar is not the test for the first-to-file bar
        if any(t not in s.lower() for t in re.findall(r"[a-z]+(?:-[a-z]+)+", position.lower())):
            continue
        sim = jacc(qwords(s), pw)
        if sim < 0.1:
            continue
        score = sim + (0.05 if re.search(r'\bwe hold\b|\bwe conclude\b', s, re.I) else 0)
        if not best or score > best[0]:
            best = (score, i, s)
    return best


def quote_sentences(q, truncated):
    ss = sentences(q or '')
    if truncated and ss and not re.search(r'[.!?][”"’)\]]*$', ss[-1]):
        ss = ss[:-1]                         # build_splits.py keeps the first 400 characters: drop a cut-off last sentence
    return ss


def shard_sentences(shards, e, limit=4000):
    p = shard_path(shards, e) if shards else ''
    if not p:
        return []
    try:
        d = read_shard(p)
    except (OSError, ValueError):
        return []
    out = []
    for op in d.get('ops', [])[:1]:          # the court's own opinion, not a concurrence or dissent
        for para in op.get('p', []):
            t = para_text(para)
            for s in sentences(t):
                out.append((s, t))
                if len(out) >= limit:
                    return out
    return out


# ---------------------------------------------------------------- build

def build(a):
    docs = a.docs_data
    ents, by_cite, by_docket = load_index(docs)
    log(f'index: {len(ents)} decisions, {len(by_cite)} with a reporter cite')
    D = load_js(os.path.join(docs, 'splits.js'))


    eb_cit = en_banc_from_citations(docs, ents, by_cite)
    eb_cap = en_banc_from_caption(a.shards, ents) if a.shards else {}
    flags = {}
    for i, c in eb_cit.items():
        if c['c']:
            flags[i] = ['c', c['c']]
        elif c['d'] and (ents[i].get('op') and any(o in ('dissent', 'part') for o in ents[i]['op'])):
            flags[i] = ['d', c['d']]
    for i in eb_cap:
        if i not in flags or flags[i][0] == 'd':
            flags[i] = ['k', 1]
    log(f'en banc: {sum(1 for v in flags.values() if v[0] in "ck")} decisions ({sum(1 for v in flags.values() if v[0] == "c")} from later citations, '
        f'{sum(1 for v in flags.values() if v[0] == "k")} from captions), {sum(1 for v in flags.values() if v[0] == "d")} denials of rehearing en banc with a dissent')

    out, ntest, nsides = {}, 0, 0
    for x in D['s']:
        ds = x['ds']
        ids = [str(d[0]) for d in ds]
        # each side's test
        tests = []
        for si, sd in enumerate(x['sides']):
            if not sd['c']:
                continue
            nsides += 1
            cands = []
            for d in ds:
                if d[5] != si:
                    continue
                q = d[6] or ''
                for s in quote_sentences(q, len(q) >= 400):
                    cands.append((str(d[0]), s, q))
                if a.shards and str(d[0]) in ents:
                    for s, t in shard_sentences(a.shards, ents[str(d[0])]):
                        cands.append((str(d[0]), s, t))
            best = pick_test(sd['p'], cands)
            if best:
                tests.append([si, best[1], best[2]])
                ntest += 1
        if tests:
            out[x['id']] = {'t': tests}
    log(f'tests: {len(out)} splits; tests for {ntest} of {nsides} sides')

    src = 'Sentences picked from the opinions of the decisions in each split'
    sig = {'updated': time.strftime('%Y-%m-%d'), 'src': src, 's': out}
    with open(os.path.join(docs, 'split-signals.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.SPLIT_SIGNALS=' + json.dumps(sig, ensure_ascii=False, separators=(',', ':')) + ';')
    fl = {'updated': time.strftime('%Y-%m-%d'), 'src': 'Later opinions on this site that cite the decision with "(en banc)", or its caption',
          'b': dict(sorted(flags.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0))}
    with open(os.path.join(docs, 'circuit-flags.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.CIRCUIT_FLAGS=' + json.dumps(fl, ensure_ascii=False, separators=(',', ':')) + ';')
    return D, out, flags, ents


def check(a, D, out, flags, ents):
    """A hand-check sample -> data/raw/splits/signals.md"""
    import random
    rnd = random.Random(7)
    L = ['# Split tests and en banc flags: hand-check sample', '',
         '## Tests picked (sample of 25)', '']
    withT = [x for x in D['s'] if x['id'] in out]
    for x in rnd.sample(withT, min(25, len(withT))):
        L.append(f'### {x["q"]}')
        for si, i, s in out[x['id']]['t']:
            L.append(f'- Side {si + 1} ({x["sides"][si]["p"]}): {ents.get(i, {}).get("court", "?")} {i}: "{s}"')
        L.append('')
    L += ['## En banc flags (sample of 25)', '']
    for i in rnd.sample(sorted(flags), min(25, len(flags))):
        e = ents[i]
        L.append(f'- {flags[i]} {e["court"]} {e.get("d")} {e.get("n", "")[:70]}, {e.get("c")} (panel size {len(e.get("pi") or [])}, ops {e.get("op")})')
        if i in EXAMPLES:
            L.append(f'  - {EXAMPLES[i][0]}: …{EXAMPLES[i][1]}')
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'signals.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    log(f'check -> {os.path.join(a.out, "signals.md")}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--docs-data', default=DOCS)
    ap.add_argument('--shards', default='', help='circuit opinion shards (PC: data/raw/circuits/shards)')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    D, out, flags, ents = build(a)
    if a.check:
        check(a, D, out, flags, ents)


if __name__ == '__main__':
    main()
