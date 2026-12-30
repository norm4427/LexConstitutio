#!/usr/bin/env python3
"""Good-law status for state court decisions, read from what later state decisions say when they cite them.

Signals, each quoting its source:
  s  the U.S. Supreme Court's review of the decision itself: the line that closes the syllabus in the U.S. Reports ("170 Ohio St. 427,
     166 N. E. 2d 387, reversed."), kept when the names share a word or two parallel citations agree. Also written the other way
     round, from the Supreme Court case to the state decision it reviewed: docs/data/sc-state.js.
  h  the subsequent history a later opinion writes into its citation: "Smith v. Jones, 12 S.W.2d 34 (Tex. 1960), overruled on
     other grounds by ..."; "People v. Doe (1980) 26 Cal.3d 1 [160 Cal.Rptr. 1], disapproved on another point in ...";
     "123 Ga. App. 4, rev'd, 226 Ga. 5".
  w  a high court's own words about one named case: "we overrule Smith v. Jones, 12 S.W.2d 34" (majority opinions only, no
     question, request or refusal in the sentence).
A signal counts for a decision on the site only when the citation is that decision's alone (or its name is in the citing
sentence too), the names share a distinctive word, and the citing decision is the later one.

  python scripts/build_state_citator.py --read ST     every decision of the court (data/raw/statecourts/cl/ST, all of them, not only
                                                      the constitutional ones) -> data/raw/statecourts/ct/ST.jsonl.gz
  python scripts/build_state_citator.py --build       joins the ct/ files with site-data/state-court-index -> site-data/state-treat/
  python scripts/build_state_citator.py --sample N    N random flagged decisions with their sentences, to read by hand
Runs on GitHub: .github/workflows/state-citator.yml (from the extracts of state-courts.yml).
"""
import argparse, collections, glob, gzip, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402
import build_citator as bc  # noqa: E402  (sentence_at, clean)
from state_filings import is_filing  # noqa: E402
from find_circuit_doubles import PLAIN, words  # noqa: E402

OUT = 'site-data/state-treat'
CT = os.path.join(S.ROOT, 'ct')
REP = r"[A-Z][A-Za-z.’' ]{0,24}?(?:\d[a-z]{1,2}\.?(?: ?Supp\.?)?)?"
CITE = re.compile(r"\b(\d{1,4})[ -](" + REP + r")[ -](?:No\. )?(\d{1,6})\b(?!\d* ?(?:U\.S\.C|C\.F\.R))")
VERB = r"overruled|abrogated|disapproved|superseded|supplanted|vacated|withdrawn|rev['’]d|reversed|vac['’]d|modified|receded from|called into (?:doubt|question)|limited"
HIST = re.compile(r"[,;(\[]\s*((?:(?:partially|partly|implicitly|impliedly|expressly|subsequently|judgment|opinion|cert\. granted (?:and|,) (?:judgment )?) ?)?(?:" + VERB + r")\b)", re.I)
# what may follow the verb when it is history; "This Court, in Middleton, 476 S.W.2d 14, overruled Thurmond" has an object instead
GOES_ON = re.compile(r"\.?(?:$|\s*[,;.)\]]|\s*[-–—]*\s*(?:\d|[-–—]|by\b|in\b|on\b|sub nom|per curiam|and (?:remanded|rev|vac|rend|dism|superseded|modified|overruled|cause|judgment|affirm|aff)|as (?:to|stated|recogni|noted|amended|modified|moot)|to the extent|with(?:out)? |to some extent|insofar|for |per |at |after |upon |\(|sua sponte|n\.o\.g|o\.g\.|(?:[A-Z][\w.]+ )?\d))", re.I)
NOT_A_CASE = re.compile(r"\b(?:grounds?|points?|issues?|objections?|motions?|error|errors|assignments?|contentions?|claims?|complaints?|exceptions?|demurrers?|requests?|authority of|pursuant to|reli(?:es|ed|ance) on|under|based (?:up)?on|see)\b", re.I)
PIN = re.compile(r"\s*,?\s*(?:and |& |at )?(?:pp?\. ?|¶+ ?|§+ ?)?\d{1,6}(?:\s?[-–]\s?\d{1,5})?(?: ?(?:nn?|fns?)\.? ?\d+)*(?![\w.]* [A-Z])")
OURS = re.compile(r"\b(?:we|(?:this|the) court|today) (?:(?:now|hereby|today|therefore|thus|also|expressly|accordingly|specifically|must|do) ){0,2}(?:overrule|disapprove|recede from|abrogate)\b", re.I)
OURS2 = re.compile(r"\b(?:is|are|was|must be) (?:(?:hereby|now|therefore|thus|accordingly|expressly|specifically) ){1,2}(?:overruled|disapproved|abrogated)\b", re.I)
DOUBT = re.compile(r"\b(?:whether|if|unless|until|should|ask(?:s|ed|ing)?|urg(?:es?|ed|ing)|invit(?:es?|ed|ing)|request(?:s|ed|ing)?|declin(?:es?|ed|ing)|refus(?:es?|ed|al|ing)|need not|not|never|without|argues?|contends?|suggests?|would|dissent|motion|objection|error|point|issue|exception|demurrer)\b", re.I)


def key(m):
    return f"{int(m[1])}|{re.sub(r'[^a-z0-9]', '', m[2].lower())}|{int(m[3])}"


def keys(cites):
    out = set()
    for c in cites or []:
        m = CITE.fullmatch(c.strip())
        if m:
            out.add(key(m))
    return out


def closing(t, i):
    """Just past the bracket opened at t[i], or 0"""
    a, b = t[i], ')' if t[i] == '(' else ']'
    d = 0
    for j in range(i, min(len(t), i + 400)):
        d += (t[j] == a) - (t[j] == b)
        if not d:
            return j + 1
    return 0


def chain(t, b, end):
    """The citation that ends at b runs to `end` through pins, parentheticals and parallel citations only: the parallel cites, or None"""
    also, j = [], b
    while j < end:
        k = j
        while k < end and t[k] in ' ,\n':
            k += 1
        if k >= end:
            return also
        if t[k] in '([':
            e = closing(t, k)
            if not e or e > end:
                return None
            also += [key(m) for m in CITE.finditer(t[k:e])] if t[k] == '[' else []
            j = e
            continue
        m = CITE.match(t, k, end)
        if m:
            also.append(key(m))
            j = m.end()
            continue
        m = PIN.match(t, j, end) or re.compile(r"\s*,?\s*(?:supra|n\.w\.h\.|writ (?:ref['’]d|dism['’]d|denied)[^,;(]{0,20}|cert\. den(?:ied|\.)?,?)").match(t, j, end)
        if not m or m.end() <= j:
            return None
        j = m.end()
    return also


def name_before(t, a):
    s = re.sub(r'\s+', ' ', t[max(0, a - 160):a]).rstrip(' ,(')
    s = re.sub(r'\((?:[A-Z][\w.]* ){0,5}\d{4}\)$|\(\d{4}$', '', s).rstrip(' ,(')           # California: "People v. Doe (1980) 26 Cal.3d 1"
    v = [m.start() for m in re.finditer(r'\bv(?:s)?\. |\b(?:In re|Ex parte|Matter of|Estate of|Interest of)\b', s, re.I)]
    if not v:
        return ''
    left = s[:v[-1]]
    if s[v[-1]].lower() == 'v':              # the first party: the run of capitalized words before the "v."
        m = re.search(r"(?:(?:[A-Z0-9][\w.,'’&*/-]*|of|the|and|&|for|ex|rel\.|in|de|la|d/b/a|et|al\.?) )*$", left)
        left = re.split(r'(?:\b(?:See|In|Cf\.|E\.g\.|Accord|But|Compare|Under|Contra|also),? |[.)] (?=(?:In|The|This|See|As|But) ))', m[0])[-1] if m else ''
        left = re.sub(r'^(?:(?:of|the|and|for|in|\d+|See|also|e\.g\.,?|\W+) ?)+(?=[A-Z])', '', left)
        left = re.sub(r'^[A-Z][a-z]+, (?!Inc|Ltd|L\.|LL|Co|Jr|Sr|P\.|N\.|Doe|et)', '', left)[-90:]
    else:
        left = ''
    return left + s[v[-1]:]


def history_end(t, a):
    """Where the history that starts at t[a] stops: a semicolon, the bracket it stands in, or the end of the sentence"""
    d = 0
    for j in range(a, min(len(t), a + 330)):
        c = t[j]
        if d <= 0 and c in ';)]':
            return j
        d += (c in '([') - (c in ')]')
        if c == '.' and d <= 0 and t[j + 1:j + 2] in ('', ' ') and re.search(r'(?:[)\]”"]|\b[a-z]{4,}|\d)$', t[a:j]):
            return j
    return j


def read_text(t):
    """[[kind, keys, name, history or words, sentence]] of one opinion's text"""
    out = []
    for h in HIST.finditer(t):
        if not GOES_ON.match(t, h.end(1), h.end(1) + 40):
            continue
        at = h.start()
        if t[at] in '([' and at and t[at - 1] == ' ':
            at -= 1
        lo = max(0, at - 330)
        for m in CITE.finditer(t, lo, at):
            also = chain(t, m.end(), at)
            if also is None:
                continue
            nm = name_before(t, m.start())
            j = history_end(t, h.start(1))
            out.append(['h', [key(m)] + also, nm, bc.clean(t[h.start(1):j]).rstrip(' .,'), bc.clean((nm + ', ' if nm else '') + t[m.start():j]) + ('' if j < min(len(t), h.start(1) + 330) - 1 else '…')])
            break
    return out


STOP = re.compile(r"(?:[)\]”\"]|\b[a-z]{4,}|\b\d+)[.?](?:\[?\d{1,3}\]?)? (?=[A-Z“\"(\[])")


def sentence(t, a, b):
    """The sentence around t[a:b]. bc.sentence_at stops at "Tex. Crim. App."; here a sentence ends after a word, a number or a bracket"""
    lo, hi = max(0, a - 600), min(len(t), b + 600)
    s0 = max([lo] + [m.end() for m in STOP.finditer(t, lo, a)])
    m = STOP.search(t, b, hi)
    return s0, m.end() - 1 if m else hi


def read_own(t):
    out = []
    for rx in (OURS, OURS2):
        for m in rx.finditer(t):
            s0, s1 = sentence(t, m.start(), m.end())
            s = t[s0:s1]
            if len(s) > 900 or DOUBT.search(t[max(s0, m.start() - 90):m.end()]) or '?' in s[-3:]:
                continue
            q = t[max(0, m.start() - 1500):m.start()]
            if q.count('“') > q.count('”') or q[-300:].count('"') % 2 or '[' in t[m.end():m.end() + 40]:
                continue                     # the words of an earlier opinion, quoted
            c = list(CITE.finditer(t, s0, s1))
            if not c:
                continue
            if rx is OURS:                   # "we overrule Smith v. Jones, 1 A.2d 2": the first case named after the verb, close to it
                c = [x for x in c if x.start() > m.end()][:1]
                if not c or c[0].start() - m.end() > 140:
                    continue
                also = []
                nm = name_before(t, c[0].start())
                if ';' in t[m.end():c[0].start()] or NOT_A_CASE.search(t[m.end():c[0].start()]):
                    continue
            else:                            # "Smith v. Jones, 1 A.2d 2, is hereby overruled": the citation runs right up to the verb
                c = [x for x in c if x.end() <= m.start()]
                hit = next(((x, a) for x in c for a in [chain(t, x.end(), m.start())] if a is not None), None)
                if not hit:
                    continue
                c, also = [hit[0]], hit[1]
                nm = name_before(t, c[0].start())
            if nm:
                out.append(['w', [key(c[0])] + also, nm, bc.clean(t[m.start():m.end()]), re.sub(r'[\s.]+$', '.', bc.clean(s))[:700]])
    return out


def do_read(st):
    os.makedirs(CT, exist_ok=True)
    high = S.STATES[st].get('level') != 'app'
    n = k = 0
    with gzip.open(os.path.join(CT, st + '.jsonl.gz'), 'wt', encoding='utf-8') as f:
        for p in S.case_files(st):
            for r in S.read_cases(p):
                n += 1
                rows, seen = [], set()
                for o in r['ops']:
                    t = S.bc().clean_text(o.get('text') or '')
                    rows += read_text(t)
                    if high and 'dissent' not in (o.get('type') or '') and 'concur' not in (o.get('type') or ''):
                        rows += read_own(t)
                rows = [x for x in rows if not (x[4] in seen or seen.add(x[4]))]
                if rows or r.get('cites'):
                    f.write(json.dumps([str(r['id']), r.get('name') or '', r.get('cite') or '', r.get('date') or '', sorted(keys(r.get('cites'))), rows], ensure_ascii=False, separators=(',', ':')) + '\n')
                k += len(rows)
    S.log(f'{st}: {n} decisions read, {k} signals')


def rows_of(st):
    with gzip.open(os.path.join(CT, st + '.jsonl.gz'), 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if not is_filing(st, r[0]):
                yield r


WORD = re.compile(r"overruled|abrogated|disapproved|superseded|supplanted|vac(?:ated|'d)|withdrawn|rev(?:ersed|'d)|modified|receded|doubt|question|limited")


def level(h, kind):
    """(flag, label): r the decision was overruled or reversed, p in part or on other grounds, o limited, superseded or disapproved"""
    x = re.sub(r"(?<=[a-z]) \d{1,2} (?=[a-z])", ' ', h.lower().replace('’', "'"))       # a footnote or line number in the middle
    if kind == 'w':
        w = 'Disapproved' if 'disapprov' in x and 'overrul' not in x else 'Abrogated' if 'abrogat' in x and 'overrul' not in x else 'Overruled'
        part = re.search(r'to the extent|insofar|in part|any (?:language|implication)|language (?:to|in)|inconsisten|conflict', x)
        return ('o' if w[0] == 'D' else 'p' if part else 'r'), w + (' in part' if part else '')
    first = re.split(r"\bby\b|\bin\b (?!part)|;|\bcert\b", x)[0][:90]
    m = WORD.search(x)
    w = {'rev': 'Reversed', 'vac': 'Vacated', 'ove': 'Overruled', 'abr': 'Abrogated', 'dis': 'Disapproved', 'sup': 'Superseded', 'wit': 'Withdrawn', 'mod': 'Modified',
         'rec': 'Receded from', 'dou': 'Questioned', 'que': 'Questioned', 'lim': 'Limited'}[m[0][:3]]
    grounds = re.search(r"\b(?:on|upon|for) (?:(?:an)?other|separate|different|unrelated|additional)|n\.o\.g|o\.g\.", x[:120])
    part = re.search(r"\bin part\b|partially|partly|to (?:the|some) extent|as to\b|insofar", first + x[:60])
    if grounds:
        w += ' on other grounds'
    elif part:
        w += ' in part'
    if w[:3] in ('Mod', 'Rec', 'Que', 'Lim', 'Sup', 'Dis'):
        return 'o', w
    return ('p' if grounds or part else 'r'), w


BELOW = re.compile(r"((?:\d{1,3} [A-Z][A-Za-z. ’'0-9]{0,24}? \d{1,4}[,;]? (?:and )?)+)(?:judgments? )?((?:reversed|affirmed|vacated)[a-z ,]{0,50})\.", re.I)


# the U.S. Reports' own abbreviations, and two misreadings of the scan
PRINTED = {'past': 'pa', 'socar': 'sc', 'nocar': 'nc', 'sodak': 'sd', 'nodak': 'nd', 'nmex': 'nm', 'ati': 'a', 'ati2d': 'a2d', 'okla': 'okla', 'wvirginia': 'wva'}


def reviews():
    """[(Supreme Court case, [cite keys], cites as printed, disposition)] from the closing line of each syllabus"""
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    cases = {c['id']: c for c in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['cases']}
    out = []
    for f in sorted(glob.glob('docs/data/headnotes/*.js')):
        s = open(f, encoding='utf-8').read()
        if 'HEADNOTES,' not in s:
            continue
        for i, v in json.loads(s[s.index('HEADNOTES,') + 10:s.rindex('}') + 1]).items():
            for m in BELOW.finditer((v.get('h') or '')[-700:]) if i in cases else ():
                ks = [re.sub(r'\|(\w+)\|', lambda k: f'|{PRINTED.get(k[1], k[1])}|', key(x)) for x in CITE.finditer(m[1])]
                if ks and not re.search(r'\bF(?:ed)?\.|\bCt\. Cl|\bU\. ?S\.', m[1]):
                    out.append((cases[i], ks, m[1].strip(' ,;'), m[2].strip().lower().replace('femanded', 'remanded')))
    return out


def review_of(ks, case, held, dist):
    """The state decision printed at these cites that the Supreme Court case reviewed, or None"""
    y = int(str(case.get('dec') or case.get('y'))[:4] or 0)
    hit = collections.defaultdict(set)
    for k in ks:
        for i, (n, d, st, c) in held.get(k, {}).items():
            if d and 0 <= y - int(d[:4]) <= 8:
                hit[i].add(k)
    good = [i for i, x in hit.items() if len(x) > 1 or dist(case['n']) & dist(next(iter(held[k][i][0] for k in x)))]
    return good[0] if len(good) == 1 else None


def do_build():
    """Every signal about a decision on the site -> site-data/state-treat/<st>-<decade>.js: {id: [flag, label, [rows]]}, the strongest first;
    row [kind, flag, label, later decision's id, name, cite, date, court key or '', history, sentence, [overruling decision: id, name, court] or 0]"""
    sts = [os.path.basename(p)[:-9] for p in sorted(glob.glob(os.path.join(CT, '*.jsonl.gz')))]
    site, moved = {}, {}
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        raw = open(p, encoding='utf-8').read()
        st = os.path.basename(p).split('-')[0]
        for e in json.loads(raw[raw.index(']=') + 2:].rstrip().rstrip(';')):
            site[str(e['i'])] = (st, e)
    for p in glob.glob(os.path.join(S.MOVED, '*.js')):
        raw = open(p, encoding='utf-8').read()
        moved.update({i: v.split('/')[1] for i, v in json.loads(raw[raw.index(']=') + 2:].rstrip().rstrip(';')).items()})
    sig, want = [], set()
    for st in sts:
        for i, n, c, d, ks, rows in rows_of(st):
            for x in rows:
                sig.append((st, i, n, c, d, x))
                want.update(x[1])
                want.update(key(m) for m in CITE.finditer(x[3]))
    rev = reviews()
    want.update(k for x in rev for k in x[1])
    held = collections.defaultdict(dict)            # cite -> the decisions printed there, on the site or not
    for st in sts:
        for i, n, c, d, ks, rows in rows_of(st):
            for k in ks:
                if k in want:
                    held[k][moved.get(i, i)] = (n, d, st, c)
    dist = lambda s: {w for w in words(s) if len(w) > 2 and w not in PLAIN}  # noqa: E731

    def find(ks, name, before):
        """The one decision that is printed at one of these cites, has the name and is older; None when there is doubt"""
        N, hit = dist(name), {}
        for k in ks:
            for i, (n, d, st, c) in held.get(k, {}).items():
                if d and d <= before and (N & dist(n)):
                    hit[i] = (n, d, st, c)
        if len(hit) > 1:
            one = {(re.sub(r'[^a-z]', '', v[0].lower()), v[1]) for v in hit.values()}
            on = [i for i in hit if i in site]
            return on[0] if len(one) == 1 and on else None
        return next(iter(hit), None)
    out, n = collections.defaultdict(dict), collections.Counter()
    for st, i, name, c, d, (kind, ks, nm, h, sent) in sig:
        t = find(ks, nm, d)
        n['signals'] += 1
        me = moved.get(i, i)
        if not t or t not in site or t == me:
            n['elsewhere'] += 1
            continue
        if kind == 'w' and S.STATES[st].get('base', st) != S.STATES[site[t][0]].get('base', site[t][0]):
            continue
        if kind == 'h' and re.match(r"\W*(?:\w+ )?(?:rev|vac|modif|withdr)", h, re.I) and not (CITE.search(h) or re.search(r'\bgrounds?\b|\bby\b|\bcert', h)):
            n['disposition'] += 1             # "(reversed and remanded for new trial)" can be what the cited court itself did
            continue
        if kind == 'h' and not WORD.search(h.lower().replace('’', "'")):     # misread print
            continue
        flag, label = level(h if kind == 'h' else sent, kind)
        by = 0
        for m in CITE.finditer(h) if kind == 'h' else ():
            b = [(x, v) for x, v in held.get(key(m), {}).items() if x != t and v[1] >= site[t][1]['d']]
            if len(b) == 1 and re.search(r'\bby\b|\bin\b|grounds|,', h[:m.start()]):
                x, v = b[0]
                by = [x, site[x][1]['n'] if x in site else v[0], site[x][0] if x in site else '', v[1][:4], S.STATES[v[2]].get('bb', '')]
            break                          # the first citation names the later decision; further ones are its own history
        e = site.get(me)
        out[site[t][0], t][st, me, kind, label] = [kind, flag, label, me if e else i, e[1]['n'] if e else name, (e[1].get('c') if e else c) or '', d, st if e else '', h[:200], sent, by]
    below = {}
    for c, ks, cites, disp in rev:
        t = review_of(ks, c, held, dist)
        n['state decisions the Supreme Court reviewed'] += bool(t)
        if not t or t not in site:
            continue
        st, e = site[t]
        w = 'Reversed' if disp.startswith('rev') else 'Vacated' if disp.startswith('vac') else 'Affirmed'
        part = 'in part' in disp
        flag = 'g' if w == 'Affirmed' and 'revers' not in disp and 'vacat' not in disp else 'p' if part or w == 'Affirmed' else 'r'
        out[st, t]['s', c['id']] = ['s', flag, w + (' in part' if part else ''), c['id'], c['n'], c.get('citUS') or c.get('cit') or '', str(c.get('dec') or c.get('y')), '', '', f'{cites}, {disp}.', 0]
        below.setdefault(c['id'], []).append([st, e['d'][:4], t, e['n'], e.get('c') or cites, disp])
    with open('docs/data/sc-state.js', 'w', encoding='utf-8') as f:
        f.write('window.SC_STATE=' + json.dumps(below, ensure_ascii=False, separators=(',', ':')) + ';')
    files = collections.defaultdict(dict)
    for (st, t), rs in out.items():
        rs = list(rs.values())
        c = collections.Counter(x[1] for x in rs)
        order = 'prog' if c['p'] > c['r'] and not any(x[0] == 's' and x[1] == 'r' for x in rs) else 'rpog'       # most later courts say "on other grounds": one that leaves it out doesn't make it red
        rs = sorted(rs, key=lambda x: (order.index(x[1]), 'swh'.index(x[0]), not x[10], x[6]))
        few, seen = [], collections.Counter()           # three later decisions are enough for one and the same event
        for x in rs:
            e = (x[2], x[10][0] if x[10] else '')
            if seen[e] < 3 and len(few) < 8:
                few.append(x)
            seen[e] += 1
        files[f"{st}-{site[t][1]['d'][:3]}0"][t] = [rs[0][1], rs[0][2], few, len(rs)]
        n['decisions'] += 1
        n[rs[0][1]] += 1
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):              # a decade without warnings has an empty file, so the page knows it was read
        files.setdefault(os.path.basename(p)[:-3], {})
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, '*.js')):
        os.remove(f)
    for k, v in files.items():
        with open(os.path.join(OUT, k + '.js'), 'w', encoding='utf-8') as f:
            f.write('window.STATE_TREAT=window.STATE_TREAT||{};window.STATE_TREAT[' + json.dumps(k) + ']=' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) + ';')
    S.log(dict(n))


def do_sample(n):
    L = []
    for p in glob.glob(os.path.join(OUT, '*.js')):
        raw = open(p, encoding='utf-8').read()
        L += [(os.path.basename(p)[:-3], t, v) for t, v in json.loads(raw[raw.index(']=') + 2:].rstrip().rstrip(';')).items()]
    ix = {}
    for p in glob.glob(os.path.join(S.INDEX, '*.js')):
        raw = open(p, encoding='utf-8').read()
        ix.update({str(e['i']): e for e in json.loads(raw[raw.index(']=') + 2:].rstrip().rstrip(';'))})
    for k, t, v in random.Random(7).sample(L, min(n, len(L))):
        x = v[2][0]
        print(f"{k} {ix[t]['n']} {ix[t].get('c')} {ix[t]['d']} | {v[0]} {v[1]} ({v[3]}) | {x[4]} {x[6][:4]} | by {x[10]}\n      {x[9][-300:]}")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--read', metavar='ST')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--sample', type=int)
    a = ap.parse_args()
    if a.read:
        for st in a.read.split(','):
            do_read(st)
    if a.build:
        do_build()
    if a.sample:
        do_sample(a.sample)
