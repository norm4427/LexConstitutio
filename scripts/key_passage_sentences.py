"""The whole sentences around the passages later decisions quote: data/key_sentences.json, {case id: [[text, page], ...]}.

docs/data/key-passages/ (build_key_passages.py) holds the words as the later decision quoted them, often a clause, and a
clause can say the opposite of what the Court held ("the State may ..." cut from "It does not follow that the State may ...").
The research assistant quotes only whole sentences, so this finds each passage of a majority opinion in the opinion's own
text and copies the sentence, or the two or three, it came from, unchanged. Brackets and ellipses in the quotation split
it into pieces that must all be found, in order, in one paragraph and nowhere else in that opinion. Left out: passages whose
opinion text the checkout doesn't have, sentences longer than LONG characters, and scanning slips.

build_research_index.py reads the result. Opinion texts come from docs/data/op and from a folder of the R2 copies
(build_citing_parts.py makes one):
    python scripts/key_passage_sentences.py [folder of <id with _>.js files]
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_check import known  # noqa: E402
import build_case_passages as cp  # noqa: E402  (its sentence splitter and page lookup; it also moves to the repo root)

LONG, SHORT = 750, 60
SLIP = re.compile(r"[a-z]-(on|a|the|of|in)\b|\s-\w|\ban' |[a-z]{3}[.,][A-Za-z]{3}|[^s\W]['’] |[a-z]- |[a-z][A-Z]\b|[a-z]{2}\.[a-z]|\b(?:an|the|it|to|of|is)-[a-z]|\s[.,]\s|,[’\']|\s\.$|[“‘] ")
PIECES = re.compile(r'\[[^\]]*\]|…|(?:\.\s*){3,4}|\*\s*\*\s*\*')


def load_kp():
    out = {}
    for f in glob.glob('docs/data/key-passages/*.js'):
        s = open(f, encoding='utf-8').read().strip().rstrip(';')
        i = s.index('Object.assign(')
        out.update(json.loads(s[s.index(',', i) + 1:].rstrip().rstrip(')')))
    return out


def letters(t):
    """t's letters and digits in lower case, with the place of each in t"""
    s, at = [], []
    for i, c in enumerate(t):
        if c.isalnum():
            for x in {'ﬁ': 'fi', 'ﬂ': 'fl'}.get(c, c.lower()):
                s.append(x)
                at.append(i)
    return ''.join(s), at


def place(pieces, s):
    """(start, end) of the pieces in s, in order and no further apart than a quotation would leave out; None when absent or doubled"""
    a = s.find(pieces[0])
    if a < 0 or s.find(pieces[0], a + 1) >= 0:
        return None
    end = a + len(pieces[0])
    for p in pieces[1:]:
        b = s.find(p, end)
        if b < 0 or b - end > 400:
            return None
        end = b + len(p)
    return a, end


def whole(q, paras):
    pieces = [x for x in (letters(p)[0] for p in PIECES.split(q)) if len(x) > 3]
    if not pieces or len(''.join(pieces)) < 30:
        return None
    hits = []
    for p in paras:
        s, at = p[2], p[3]
        r = place(pieces, s)
        if r:
            hits.append((p, at[r[0]], at[r[1] - 1]))
    if len(hits) != 1:
        return None
    (t, marks, _, _), a, b = hits[0]
    sents = [x for x in cp.sentences(t) if x[1] > a and x[0] <= b]
    if not sents:
        return None
    lo, hi = sents[0][0], sents[-1][1]
    text = t[lo:hi].strip()
    if not SHORT <= len(text) <= LONG or not re.match(r'[“"‘\'(]?[A-Z]', text) or not re.search(r'[.?!][”"’\')\]]*$', text):
        return None
    if SLIP.search(text) or cp.SCAN.search(text) or text.count('“') != text.count('”') or text.count('"') % 2 or text.count('(') != text.count(')'):
        return None
    if any(not known(w) for w in re.findall(r"(?<![\w'’-])[a-z]{3,}(?![\w'’-])", text)):
        return None
    return text, cp.page_at((t, marks), a, None)


def main():
    folders = ['docs/data/op'] + sys.argv[1:2]
    kp, out, n = load_kp(), {}, dict(passages=0, no_text=0, whole=0)
    for cid, r in sorted(kp.items()):
        qs = [q for q in r.get('q', []) if q[4][0] == 'majority']
        if not qs:
            continue
        n['passages'] += len(qs)
        path = next((p for p in (f'{d}/{cid.replace("/", "_")}.js' for d in folders) if os.path.exists(p)), None)
        if not path:
            n['no_text'] += len(qs)
            continue
        ops = cp.load_op(path)[1]['ops']
        lead = [o for o in ops if o['k'] == 'majority'] or ops[:1]
        paras = [(p[0], p[1], *letters(p[0])) for o in lead for p in o['p']]
        got = []
        for q in qs:
            x = whole(q[0], paras)
            if x and x[0] not in [g[0] for g in got]:
                got.append([x[0], q[2] or x[1]])
        if got:
            out[cid] = got
            n['whole'] += len(got)
    json.dump(out, open('data/key_sentences.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print(f"{n['whole']} whole sentences for {len(out)} cases, from {n['passages']} passages; no opinion text for {n['no_text']}")


if __name__ == '__main__':
    main()
