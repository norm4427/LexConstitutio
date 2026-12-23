"""Notes of decisions by issue, for sections whose subsections do not separate the case law (42 U.S.C. § 1983 first).

data/notes_topics.json lists, for each section, its issues in reading order: [heading, pattern, words the quoted sentence
must have]; "short" or "cite" is how opinions name the section, "min" how often one must, "hits" how many sentences an issue
needs in one opinion, "misread" words that rule a sentence out (another statute, or a scan error in the section number), "skip" cases found on
reading to be under the wrong issue ({start of the heading: [start of the case name]}), "need" words the opinion must have
somewhere (another act can have a section with the same number), "dense" how many times per sentence, on average, an opinion must name the
section (0.05 is once in twenty sentences). Each Supreme Court opinion that discusses the section is read sentence by sentence, in the Court's own opinion only
(not a concurrence or dissent). A case goes under an issue when its opinion returns to that issue again and again, not when it
mentions it once, and it gets one sentence copied from the opinion, with its page.

    python scripts/build_issue_notes.py            # writes docs/data/usc-issues/<title>_<section>.js
    python scripts/build_issue_notes.py --check    # also compares with data/notes_topics_gold.json

window.USC_ISS["42/1983"] = {n: opinions read, t: [[heading, [[case id, name, year, cite, sentence, page, volume the page is in when it is not the cite's]...]]...]}
Most-focused opinions come first: the share of the opinion spent on the issue, and how often the case is cited since. Reads the
opinion files in docs/data/op and data/raw/op_cache. Opinion text is public domain.
"""
import collections, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_case_passages as P

OUT = 'docs/data/usc-issues'
OWN = {'majority', 'plurality', 'per curiam', 'percuriam', 'lead', 'opinion', 'unanimous'}
RULE = re.compile(r'\bwe (?:hold|conclude|held|therefore|decide|reaffirm|agree)\b|\b(?:must|may not|cannot|does not|is not|are not|only (?:if|when|where)|requires?|unless)\b', re.I)
ASIDE = re.compile(r'^(?:On (?:that|the same|[A-Z][a-z]+ \d)|The same day|The next)|\b(?:the|The) (?:[Uu]nion|[Cc]ompany|[Ee]mployer|Board order|Trial Examiner|indictment) (?:filed|threatened|demanded|called|notified|informed|announced|posted|told|sent|dropped|charged|also charged|began|offered)\b|\b(?:petitioners?|respondents?|appell\w+|plaintiffs?|defendants?) (?:alleg|contend|argue|assert|claim|su(?:e|ed)|brought|filed|sought|mov|challeng)|\b(?:he|she|they) \w+ed\b|\bIbid\b|\bCourt of Appeals\b|\bDistrict Court\b|\bin (?:this|the present|the instant) case\b|\bcertiorari\b|\bremanded\b|\bpanel\b|\breasoned\b|\bJudge [A-Z]|\bhere\b|\bthe parties\b|\bthe question (?:is|whether)\b|\blegislative history\b', re.I)
# a party's or a lower court's view, or only a citation
PARTY = re.compile(r'^(?:See|Cf|But see|E\.g|Compare|Accord)\b|^.{0,90}?\b(?:argues?|argued|contends?|contended|interprets?|maintains?|insists?|asserts?|urges?|submits?|complains?)\b')
# words of a dissent the source did not split off
MAJORITY = re.compile(r'\b[Tt]oday,? the Court|\bthe Court(?:’s)? (?:today|now (?:holds|adopts|concludes))|\b[Tt]he majority(?:’s)?\b(?! of)|\bI (?:dissent|disagree|would)\b')
ANAPHOR = re.compile(r'^(?:This|That|These|Those|It|He|She|They|But|And|Thus|Such|Nor|Indeed|Accordingly|Moreover|However|Rather|Yet|So|Here|In that|In this|Similarly|Again|Second|Third|Finally|Otherwise|The latter|The former)\b')
# the heading of a separate opinion ("Justice Kagan, with whom Justice Breyer joins, dissenting."), not a sentence about one
DISSENT = re.compile(r'^\W*(?:Mr\. |Chief )?(?:Justice|JUSTICE) [A-Z][\w’]+,? (?:with whom .{0,150}?)?(?:concurring|dissenting|dissents)\b(?:[^.,]|, (?:and|concurring|dissenting)\b){0,80}(?:\.|$)', re.S)
# an opinion that names the section once must return to the issue twice as often
MIN, SHARE, PER_CASE = 4, 0.45, 3


def mentions(spec):
    """Opinions that name the section: [(case id, opinion)], from the opinion files themselves, so new text counts at once."""
    n = spec.get('short')
    pat = re.compile(spec.get('cite') or r'(?:§ ?|(?:§§|[Ss]ections?) ?(?:\d+[a-z]*(?:, and |, | and ))*|U\. ?S\. ?C\. )(?:' + n + r')\b(?![-–]\d)')
    out, seen = [], set()
    for d in ('docs/data/op', 'data/raw/op_cache'):
        for f in sorted(os.listdir(d)):
            if f in seen or not f.endswith('.js'):
                continue
            seen.add(f)
            s = open(os.path.join(d, f), encoding='utf-8').read()
            if not re.search(n or spec['cite'], s) or spec.get('need') and not re.search(spec['need'], s):
                continue
            cid, op = P.load_op(os.path.join(d, f))
            k = sum(len(pat.findall(p[0])) for o in op['ops'] if o['k'] in OWN for p in o['p'])
            if k >= spec.get('min', 1):
                out.append((cid, op, k))
    return out


def sentence_rows(op):
    """[(sentence, page)] of the Court's own opinion, footnotes left out."""
    out = []
    pg = op.get('first')
    for o in op['ops']:
        if o['k'] not in OWN:
            continue
        for p in o['p']:
            t = p[0]
            if DISSENT.search(t[:300]):   # a separate opinion the source did not split off
                return out
            for a, b in P.sentences(t):
                out.append((t[a:b].strip(), P.page_at(p, a, pg)))
            if p[1]:
                pg = p[1][-1][1]
    return out


def split_word(s):
    """True when a scan broke a word in two ("dis trict"): the halves are rare, the whole is common."""
    ws = re.findall(r"[A-Za-z’'-]+|[^A-Za-z\s]+", s)
    return any(a.isalpha() and b.islower() and P._V.get((a + b).lower(), 0) > 300 and min(P._V.get(a.lower(), 0), P._V.get(b, 0)) < 300 for a, b in zip(ws, ws[1:]))


def note(hits, must, bad):
    """The sentence that says most about the issue on its own: a rule, short enough to read, cleanly scanned."""
    best = None
    for s, pg in hits:
        if not 60 <= len(s) <= 420 or not s[0].isupper() or not re.search(r'[.?!][”’"\')\]]*(?: ?\d{1,2})?$', s.strip()) or not must.search(s) or re.search(r'\bI\b(?! ?[,.]? ?[,§])', s) or MAJORITY.search(s) or P.garbled(s) or split_word(s) or bad and bad.search(s):
            continue
        v = 3 * bool(RULE.search(s)) + 2 * bool(re.search(r'§ ?\d', s)) + 3 * bool(re.search(r'\bwe hold\b|\bwe conclude\b', s, re.I)) \
            - 4 * bool(ASIDE.search(s)) - 4 * s.rstrip('”’"\')').endswith('?') - 4 * bool(PARTY.search(s)) - 3 * bool(ANAPHOR.search(s)) - 5 * bool(P.NOTOWN.search(s)) - s.count('U.S.') - s.count('U. S. ') - len(s) / 250
        if best is None or v > best[0]:
            best = (v, s, pg)
    return best if best and best[0] > -2 else None


def build(key, spec, names, counts):
    tops = [(h, re.compile(p), re.compile(m, re.I)) for h, p, m in spec['topics']]
    bad = re.compile(spec['misread']) if spec.get('misread') else None   # scan errors that change the section number
    few = spec.get('hits', MIN)
    got, read = collections.defaultdict(list), 0
    ops = [(c, op, k) for c, op, k in mentions(spec) if c in names and int(names[c].get('y') or 0) >= spec['since']]
    # the scan check knows words from the whole opinion set; here they come from these opinions, so counts are scaled up
    P._V = collections.Counter(w for _, op, _ in ops for o in op['ops'] for p in o['p'] for w in re.findall(r'[a-z]{2,}', p[0]))
    P._V = {w: (n - 1) * 15 + 5 for w, n in P._V.items()}
    for cid, op, k in ops:
        rows = sentence_rows(op)
        if not rows:
            continue
        if k < spec.get('dense', 0) * len(rows):   # names the section in passing, in an opinion about something else
            continue
        read += 1
        hits = [[x for x in rows if p.search(x[0])] for _, p, _ in tops]
        top = max(map(len, hits))
        ranked = sorted((i for i in range(len(tops)) if len(hits[i]) >= (few if k > 1 else 2 * few) and len(hits[i]) >= spec.get('share', SHARE) * top), key=lambda i: -len(hits[i]))[:PER_CASE]
        for i in ranked:
            b, n = note(hits[i], tops[i][2], bad), names[cid]
            if any(tops[i][0].startswith(h) and n['n'].startswith(tuple(v)) for h, v in spec.get('skip', {}).items()):
                continue
            cite = n.get('citUS') or n.get('cit') or ''
            m = re.match(r'\d+ (?:U\. ?S\.|S\. ?Ct\.)', op.get('cite') or '')
            other = m.group(0) if m and not cite.startswith(m.group(0)) else ''   # pages of the text belong to another reporter
            if '_' in cite and m:
                cite, other = op['cite'], ''
            weight = len(hits[i]) / len(rows) * math.log10(10 + counts.get(cid, 0))
            got[i].append((weight, [cid, n['n'], n['y'], cite, b[1] if b else '', b[2] if b else None] + ([other] if b and other else [])))
    return {'n': read, 't': [[tops[i][0], [x[1] for x in sorted(got[i], key=lambda x: -x[0])]] for i in range(len(tops)) if got[i]]}


def main():
    names = {c['id']: c for c in P.load_js('docs/data/scotus.js')['cases']}
    I = P.load_js('docs/data/case_impact.js')
    I = I.get('c') or I.get('cases') or I
    counts = {k: v[0] for k, v in I.items() if isinstance(v, list)}
    spec = json.load(open('data/notes_topics.json', encoding='utf-8'))
    only = [a for a in sys.argv[1:] if '/' in a]   # e.g. 42/1983: that section alone
    spec = {k: v for k, v in spec.items() if not only or k in only}
    gold = json.load(open('data/notes_topics_gold.json', encoding='utf-8')) if '--check' in sys.argv else {}
    os.makedirs(OUT, exist_ok=True)
    for key, s in spec.items():
        d = build(key, s, names, counts)
        with open(f"{OUT}/{key.replace('/', '_')}.js", 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'(window.USC_ISS=window.USC_ISS||{{}})["{key}"]=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';\n')
        print(f"{key}: {d['n']} opinions read, {len({r[0] for _, v in d['t'] for r in v})} placed;", '; '.join(f'{h[:28]} {len(v)}' for h, v in d['t']))
        where = collections.defaultdict(list)
        for h, v in d['t']:
            for r in v:
                where[re.sub(r'\W+', ' ', r[1]).lower()].append(h)
        ok = miss = 0
        for name, want in gold.get(key, {}).items():
            start = re.sub(r'\W+', ' ', name).lower()
            # by how the name starts, or else by its words ("Ahrens v. Clark" is "Ahrens et al. v. Clark, Attorney General")
            words = [w for w in start.split() if len(w) > 2]
            have = next((v for k, v in where.items() if k.startswith(start)), None) or next((v for k, v in where.items() if words and all(' ' + w in ' ' + k for w in words)), [])
            good = any(h.startswith(tuple(want.split('|'))) for h in have)
            ok, miss = ok + good, miss + (not good)
            if not good:
                print('  missed', name, '|', want, '| filed under', have)
        if gold.get(key):
            print(f'  {ok} of {ok + miss} known cases under the expected issue')


if __name__ == '__main__':
    main()
