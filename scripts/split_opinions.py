"""Give each Justice's opinion its own place where a file runs a dissent or concurrence on inside the opinion before it.

    python scripts/split_opinions.py DIR [--write] [--list FILE] [--ids FILE]

The scans mark most separate opinions, but about 1,300 of them begin in the middle of another opinion's paragraphs, under a heading line
such as "Justice Scalia, with whom Justice Thomas joins, dissenting." or only "Mr. Justice McReynolds." An opinion is cut there when
  * the paragraph (or up to four short ones, "Justice Scalia," / "with whom Justice Thomas joins," / "dissenting.") is a heading and nothing else,
  * the Justice sat on the day of decision, and
  * for a heading that is only a name: the Supreme Court Database says that Justice wrote separately, or the text that follows is in the
    first person or the heading says "opinion of".
Lines that only report a vote ("Mr. Justice Field dissented.") stay where they are, and so does a second opinion of the Court.
Nothing is rewritten: every paragraph, page number and note keeps its text, and the notes go with the opinion that refers to them.
Safe to run twice. Rules and checks: PLANS/opinion-text-cleanup.md; tests: tests/test_opinion_text.py.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from opinion_cleanup import read_shard  # noqa: E402

TITLE = r"(?:(?:(?:M[A-Za-z]|Hr|Air|1VIr|Mrs)[.,:;]*|Miss)\s*[.,]?\s*)?(?:Chief\s+)?J(?!udg)[uoaint][a-z]{2,4}[ceg]e?s?(?![a-z])|(?:The\s+)?Chief\s+Justice"
KIND = r"(?:diss?[eé]n?[tl]i?[tu]?ing|concur+ing|concurr?i[nu]g|dis-?\s?senting)"
TAIL = (r"(?:in|part|parts|and|the|judgments?|results?|opinions?|of|court|from|denial|certiorari|as|to|except|for|specially|only|nos?\.?|with|respect|"
        r"also|both|cases?|[ivxlc]+(?:[-–—][a-z0-9]+)*|[a-z]|\d[\d\-–]*|dismissal|dissenting|concurring|or|this|decision|stay|separately|sections?|"
        r"disposition|footnotes?|but)")
OPINION_OF = r"(?:(?:Separate|Dissenting|Concurring|Partial)\s+)?(?:opinion|dissent|concurrence|statement|memorandum)\s+(?:of|by)"
SAYS = re.compile(rf"^\W*(?:{OPINION_OF}\s+)?(?P<t>{TITLE})(?P<n>[^,;:()]{{0,28}}?|[^;:()]{{0,28}}?)(?P<mid>\W*(?:with\s+w|with\s+him|joined|in\s+which|and\s).{{0,260}}?)?\W*"
                  rf"(?P<kind>{KIND})(?P<tail>(?:[\s,()*]*\b{TAIL}(?![a-z]))*)[\s)\]]*(?:[*†‡.:;—–\-\d]*\s*$|(?P<body>[.:—–]\W*[A-Z0-9].*))", re.I | re.S)
NAME = re.compile(rf"^\W*(?P<of>{OPINION_OF}\s+)?(?P<t>{TITLE})\s*(?P<n>[A-Za-z][\w‘’'´\-. ]{{1,20}}?)?\W*$", re.I)
STARTS = re.compile(rf"^\W*(?:{OPINION_OF}\s+)?(?:{TITLE})", re.I)
OWN = re.compile(rf"^\W*{OPINION_OF}\W*$|^\W*SEPARATE OPINION\W*$", re.I)
VERB = re.compile(r'\b(?:dissents?|dissented|dissenting|concurs?|concurred|says?|said|writes|wrote|argues|took|takes|did|does|was|is|also|agrees?|joins?|joined|delivered|holds|and I)\b', re.I)
# what follows a name that is only the start of a sentence, or a further opinion for the Court
NOT_OPINION = re.compile(r"^\W*(?:[a-z](?!issent|oncur|ith\W*whom|n which|oining|ubitante)|(?:delivered|announced|took|also|and I|who|having|did not|would|being|says?|said|writes?)\b)")
SELF = re.compile(r"\b(?:I|my|me|myself|we)\b")
DISSENT = re.compile(r"\bI (?:(?:must|therefore|respectfully|also|cannot but|am (?:obliged|compelled|constrained) to|feel \w+ to|would|accordingly|\w+ly) ){0,3}dissent\b|\bdissent(?:ing)? from (?:the|this|that|so much)|"
                     r"\b(?:cannot|can not|unable to|do not|not able to) (?:\w+ )?(?:concur|agree|assent|join)|constrained to (?:dissent|differ)|differ (?:with|from) (?:the|my|a majority)|judgment (?:\w+ )?(?:ought|should) (?:to )?be reversed|I would (?:reverse|affirm)", re.I)
CONCUR = re.compile(r"\bI (?:\w+ ){0,2}(?:concur|agree|join|assent)\b", re.I)


class Bench:
    """who sat when, and what the Supreme Court Database records for each Justice in a case (0 joined, 1 the Court's opinion, 2 concurrence, 3 dissent)"""

    def __init__(self):
        os.chdir(ROOT)
        import build_opinion_authors as A
        self.A, self.bench = A, A.seats()
        load = lambda p: (lambda s: json.loads(s[s.index('=') + 1:].strip().rstrip(';')))(open(p, encoding='utf-8').read())  # noqa: E731
        V = load('docs/data/votes.js')
        slug = [x[1] for x in V['j']]
        self.code = {c: {slug[j]: k for side in v[2:4] for j, k in side} for c, v in V['c'].items()}
        S = load('docs/data/scotus.js')
        self.date = {c['id']: c.get('dec') or '' for c in S['cases']}

    def who(self, line, cid):
        name, slug = self.A.who(line, self.date.get(cid) or cid.split('/')[-1][:4], self.bench)
        return name, slug


def says(t):
    m = SAYS.match(t[:900])
    if m and m['body'] and (m['mid'] or not re.search(r'[,(]\W*$', t[:m.start('kind')]) or m['kind'].lower()[-3:] != 'ing'):
        return None
    return m


def headings(P):
    """[(start, paragraphs in the heading, heading, 'says' | 'name' | 'of')]"""
    out, i = [], 0
    while i < len(P):
        t = P[i][0]
        if STARTS.match(t[:80]):
            hit = None
            for k in (1, 2, 3, 4):
                if i + k > len(P):
                    break
                if k > 1:
                    before, last = P[i + k - 2][0], P[i + k - 1][0]
                    if len(before) > 200 or len(last) > 260 or re.search(r'(?:dissent(?:ed|s)?|concurr?(?:ed|s)?|decision|judgment|opinion|appeal|case|causes?)\W*$', before, re.I):
                        break
                    if STARTS.match(last[:80]) and not re.search(r'(?:,|and|whom|by)\W*$', before):
                        break
                line = ' '.join(p[0].strip() for p in P[i:i + k])
                m = says(line)
                if m and (k == 1 or not m['body']):
                    hit = (i, k, line[:m.start('body')].strip() if m['body'] else line, 'says')
                    break
            m = NAME.match(t) if not hit and len(t) < 70 else None
            if m and i + 1 < len(P) and not VERB.search(m['n'] or ''):
                k = 1
                while k < 4 and i + k < len(P) and len(P[i + k][0]) < 260 and re.match(r'\W*(?:with\W*whom|whom|in which|joined by|joining|concurring|dissenting|dubitante)\b', P[i + k][0], re.I):
                    k += 1
                line = ' '.join(p[0].strip() for p in P[i:i + k])
                hit = (i, k, line, 'of' if m['of'] else 'name')
            if hit:
                out.append(hit)
                i += hit[1]
                continue
        i += 1
    return out


def kind_of(line, body, code):
    low = line.lower()
    d, c = bool(re.search(r'diss?[eé]n|dis-?\s?sent', low)), 'concurring' in low or bool(re.search(r'\bconcurr?i[nu]g', low))
    if d or c:
        return 'part' if d and c else 'dissent' if d else 'concurrence'
    if code in (2, 3):
        return 'dissent' if code == 3 else 'concurrence'
    text = ' '.join(p[0] for p in body[:4]) + ' ' + ' '.join(p[0] for p in body[-2:])
    return 'dissent' if DISSENT.search(text) else 'concurrence' if CONCUR.search(text) else 'other'


def cuts(cid, o, B):
    """[(paragraph, heading, kind, first paragraph after the heading)] where another opinion begins inside o"""
    P, out = o['p'], []
    code = B.code.get(cid, {})
    H = headings(P)
    own = H[0][1] if H and H[0][0] == 0 else 0                    # the opinion's own heading ends here
    for i, k, line, how in H:
        s = i
        # "Mr. Justice Frankfurter," / "whom" / "Mr. Justice Douglas joins, dissenting."
        while s and len(P[s - 1][0]) < 200 and re.search(r"(?:\bwhom|\bwhom,? concur(?:red)?|\bjoined by|,)\W*$", P[s - 1][0], re.I) and (
                STARTS.match(P[s - 1][0][:80]) or re.match(r'\W*(?:dissenting|concurring)?\W*(?:with[,.]? )?whom', P[s - 1][0], re.I)):
            s -= 1
        while s and OWN.match(P[s - 1][0]):
            s -= 1
        if s != i:
            line = ' '.join(p[0].strip() for p in P[s:i + k])
        if s <= own and s < 5 or (s <= 3 and sum(len(p[0]) for p in P[:s]) < 120 and not re.search(r'[.!?]["”’]?\W*$', P[s - 1][0])):
            continue                                              # the opinion's own heading, set in several lines
        body = P[i + k:]
        if not body and how != 'says' or not body and not P[i][0][len(line) + 5:]:
            continue                                              # nothing follows: a note of the vote
        name, slug = B.who(re.sub(r'^\W*' + OPINION_OF, '', line, flags=re.I), cid)
        if not name or name == 'Per curiam':
            continue
        if body and re.match(r'\W*(?:Order\b|This cause came on|On consideration (?:whereof|of the (?:motion|premises)))', body[0][0]):
            continue                                              # a note of the vote before the decree
        c = code.get(slug)
        if how != 'says':
            first = body[0][0]
            if NOT_OPINION.match(first) and not re.match(r'\W*delivered the following (?:dissenting |separate )?opinion', first):
                continue
            if c == 1:
                continue
            if how == 'name' and c not in (2, 3) and k == 1 and not SELF.search(' '.join(p[0] for p in body[:3])):
                continue
        prev = out[-1][0] if out else 0
        if out and s == out[-1][3]:                               # "Mr. Justice Catron concurred with Mr. Justice Nelson in the following dissenting opinion:"
            out[-1] = (prev, line, kind_of(out[-1][1] + ' ' + line, body, c), i + k)
            continue
        if sum(len(p[0]) for p in P[prev:s]) < 25:
            continue
        out.append((s, line, kind_of(line, body, c), i + k))
    return out


def split(cid, d, B):
    """cut d's opinions where another begins; the headings found"""
    ops, found = [], []
    for o in d['ops']:
        C = cuts(cid, o, B)
        if not C:
            ops.append(o)
            continue
        found += [(k, h) for _, h, k, _ in C]
        edges = [0] + [c[0] for c in C] + [len(o['p'])]
        parts = [o['p'][a:b] for a, b in zip(edges, edges[1:])]
        # each note goes with the last opinion that refers to it (where two opinions both had a note 1, the files kept only the later text, so
        # the earlier opinion was showing someone else's note); one that nothing refers to stays beside its neighbour in the numbering
        owner = {}
        for n, ps in enumerate(parts):
            for p in ps:
                for x in p[2]:
                    owner[x[1]] = n
        num = lambda j: int(o['fn'][j][0]) if o['fn'][j][0].isdigit() else None  # noqa: E731
        for j in range(len(o['fn'])):
            if j not in owner:
                nxt = next((owner[x] for x in range(j + 1, len(o['fn'])) if x in owner), None)
                a = owner.get(j - 1)
                owner[j] = a if a is not None and (nxt is None or num(j - 1) is not None and num(j) == num(j - 1) + 1) else nxt if nxt is not None else 0
        for n, ps in enumerate(parts):
            mine = [j for j in range(len(o['fn'])) if owner[j] == n]
            new = {j: x for x, j in enumerate(mine)}
            for p in ps:
                p[2] = [[x[0], new[x[1]]] + list(x[2:]) for x in p[2] if x[1] in new]
            if n == 0:
                part = dict(o, p=ps, fn=[o['fn'][j] for j in mine])
            else:
                part = {'k': C[n - 1][2], 'a': re.sub(r'[\s.,:;]+$', '', C[n - 1][1])[:300], 'p': ps, 'fn': [o['fn'][j] for j in mine]}
                if len(ps[0][0]) > len(C[n - 1][1]) + 40:             # heading and text share a paragraph
                    part['a'] = part['a'][:200]
            ops.append(part)
    d['ops'] = ops
    return found


def main():
    folder = sys.argv[1]
    ids = None
    if '--ids' in sys.argv:
        ids = set(open(sys.argv[sys.argv.index('--ids') + 1]).read().split())
    B, out, n = Bench(), [], 0
    for f in sorted(glob.glob(folder + '/*.js')):
        if ids is not None and os.path.basename(f)[:-3] not in ids:
            continue
        head, d, whole = read_shard(f)
        tail = whole[len(whole.rstrip().rstrip(';')):]
        cid = re.search(r'OPINIONS\["([^"]+)"\]', head).group(1)
        found = split(cid, d, B)
        if found:
            n += 1
            out += [[cid, k, h] for k, h in found]
            if '--write' in sys.argv:
                with open(f, 'w', encoding='utf-8', newline='') as w:
                    w.write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + tail)
    print(len(out), 'opinions given their own place in', n, 'files of', folder, '' if '--write' in sys.argv else '(nothing written)')
    if '--list' in sys.argv:
        with open(sys.argv[sys.argv.index('--list') + 1], 'w', encoding='utf-8') as w:
            w.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in out)


if __name__ == '__main__':
    main()
