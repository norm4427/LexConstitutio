"""What the issue spotter (#/issues, docs/app-issues.js) looks for: data/issue_facts.txt -> docs/data/issue-facts.js.

window.ISSUE_FACTS = {"p": {<doctrine id>: [[pattern, weight], ...]}, "n": {<doctrine id>: cases tagged with it}}

A pattern is groups of words that must all appear within a couple of sentences of each other ("prosecut* withheld/hid
evidence/statement*"). Its weight is how often it is right: the share of the Supreme Court cases whose summary matches it
that carry the doctrine (docs/data/case-doctrines/), pulled toward one half while few cases match. A pattern that is
nearly always wrong is left out. Takes about two minutes:
    python scripts/build_issue_facts.py
Check with python scripts/issue_spotter_eval.py: in scripts/issue_spotter_cases.json the "seen" facts were at hand when the
patterns were written; the "fresh" ones were written afterwards, so theirs is the honest score.
"""
import collections, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_plain_topics as PT  # noqa: E402

SRC, OUT = 'data/issue_facts.txt', 'docs/data/issue-facts.js'
NEAR = 16          # words between the first group and any other
LEAST = 0.12       # weight below which a pattern is dropped


def parse(p):
    return [[(a[:-1], True) if a.endswith('*') else (a, False) for a in g.split('/')] for g in p.split()]


def patterns():
    for line in open(SRC, encoding='utf-8'):
        if line.strip() and not line.startswith('#'):
            d, rest = line.strip().split(': ', 1)
            for p in rest.split(' | '):
                yield d, p, parse(p)


def hit(groups, tk):
    """the places of the words that match every group near one another, or None; tk from PT.tokens (as LexIssues.hit)"""
    pos = [[p for w, p in tk if any(w.startswith(a) if stem else w == a for a, stem in g)] for g in groups]
    if not all(pos):
        return None
    best = None
    for p0 in pos[0]:
        used = [p0]
        for ps in pos[1:]:
            c = [p for p in ps if p not in used and abs(p - p0) <= NEAR]
            if not c:
                break
            used.append(min(c, key=lambda p: abs(p - p0)))
        else:
            if best is None or max(used) - min(used) < max(best) - min(best):
                best = used
    return best


def tagged():
    out = {}
    for f in glob.glob('docs/data/case-doctrines/*.js'):
        s = open(f, encoding='utf-8').read()
        out.update(json.JSONDecoder().raw_decode(s[s.index('=') + 1:])[0])
    return {k: {x[0] for x in v} for k, v in out.items()}


def summaries(tags):
    for f in sorted(glob.glob('docs/data/casesum/*.js')):
        s = open(f, encoding='utf-8').read()
        i = s.index('Object.assign(')
        for cid, blocks in json.JSONDecoder().raw_decode(s[s.index(',', i) + 1:])[0].items():
            if cid in tags:
                yield tags[cid], PT.tokens(' '.join(b[2] for b in blocks if len(b) > 2 and isinstance(b[2], str))[:1200])


def main():
    ids = {x[0] for x in PT.load('doctrines-index.js')['d']}
    tags = tagged()
    texts = list(summaries(tags))
    out, dropped = collections.defaultdict(list), []
    for d, raw, groups in patterns():
        if d not in ids:
            sys.exit('unknown doctrine ' + d)
        n = k = 0
        for t, tk in texts:
            if hit(groups, tk):
                n += 1
                k += d in t
        w = round((k + 2) / (n + 4) * (1 + 0.15 * (len(groups) - 2)), 3)
        out[d].append([raw, w]) if w >= LEAST else dropped.append((d, raw[:60], n, k))
    size = collections.Counter(d for t in tags.values() for d in t)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.ISSUE_FACTS=' + json.dumps({'p': out, 'n': {d: size[d] for d in sorted(ids)}}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'{sum(map(len, out.values()))} patterns for {len(out)} doctrines, weighed on {len(texts)} case summaries; dropped: {dropped}')


if __name__ == '__main__':
    main()
