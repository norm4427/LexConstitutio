"""Score the issue spotter (docs/app-issues.js) on the fact patterns in scripts/issue_spotter_cases.json.

Mirrors LexIssues.rank: keep the two in step. "x" lists the doctrines a teacher would accept as the first issue; a set of
facts counts when one of them is among the first 1, 3 or 5 doctrines.
    python scripts/issue_spotter_eval.py [--sem] [--misses]      --sem: with the assistant's meaning search
"""
import collections, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SEM, MISSES = '--sem' in sys.argv, '--misses' in sys.argv
import build_issue_facts as F  # noqa: E402
import build_plain_topics as PT  # noqa: E402
import research_eval as R  # noqa: E402

TAGS, DATA = F.tagged(), PT.load('issue-facts.js')
PATTERNS = {d: [(F.parse(p), w) for p, w in rows] for d, rows in DATA['p'].items()}
CASES, W_CASES, POW = 20, 0.4, 0.45


def facts(text):
    """doctrine -> how sure its patterns are, over every pair of neighbouring sentences"""
    ss, found = re.split(r'(?<=[.?!])\s+', text), collections.defaultdict(dict)
    for i in range(len(ss)):
        tk = PT.tokens(' '.join(ss[i:i + 2]))
        for d, rows in PATTERNS.items():
            for j, (g, w) in enumerate(rows):
                if j not in found.get(d, {}) and F.hit(g, tk):
                    found[d][j] = w
    out = {}
    for d, h in found.items():
        miss = 1
        for w in h.values():
            miss *= 1 - min(0.95, w)
        out[d] = 1 - miss
    return out


def rank(text):
    m = R.meta()
    _, res = R.search(text, 120, R.semantic(text) if SEM else None)
    score, raw, n, top = collections.Counter(facts(text)), collections.Counter(), 0, None
    for s, di, _ in res:
        kind, row = m['docs'][di][:2]
        if kind != 'c' or row[0] not in TAGS:
            continue
        top = top or s
        for d in TAGS[row[0]]:
            raw[d] += s / top / (1 + n * 0.05) / DATA['n'][d] ** POW
        n += 1
        if n == CASES:
            break
    for d, v in raw.items():
        score[d] += W_CASES * v / max(raw.values())
    return [d for d, _ in score.most_common(5)]


def main():
    for name, rows in json.load(open('scripts/issue_spotter_cases.json', encoding='utf-8')).items():
        got = [0, 0, 0]
        for c in rows:
            r = rank(c['q'])
            at = min([r.index(d) for d in c['x'] if d in r] or [9])
            got = [g + (at < t) for g, t in zip(got, (1, 3, 5))]
            if MISSES and at > 2:
                print(at, c['x'], r, c['q'][:80])
        print(f'{name}: right doctrine first {got[0]}, in the first three {got[1]}, in the first five {got[2]}, of {len(rows)}')


if __name__ == '__main__':
    main()
