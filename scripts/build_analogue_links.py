"""Links from doctrine and case pages to the historical analogue finder (#/analogues, scripts/build_analogues.py).

Doctrine pages: each analogue subject is tied by hand to the research doctrine pages whose history-and-tradition questions
it bears on (DOCTRINES below; reviewed Dec 20 2026 from the subjects' Annotated Constitution clauses and Originalist's
Corner topics, dropping pairs that only share a broad topic, e.g. keeping the peace and self-incrimination). Subjects with
no doctrine page of their own (slavery, Indian affairs, money and banks, post office, patents, territories, public
health) are left out rather than forced onto a loose one.

Case pages: each subject's leading cases, as the analogue finder already lists them (docs/data/analogues.js, looked up
in caseindex.js by citation when that page was built). No new matching.

Output: docs/data/analogue-links.js, window.ANALOGUE_LINKS = {"s": {"<subject>": [name, acts]},
"d": {"<doctrine id>": [subject, ...]}, "c": {"<case id>": [subject, ...]}} (about 2 KB).

Run from the repo root after build_analogues.py:  python scripts/build_analogue_links.py
"""
import json

SRC, DOCS, OUT = 'docs/data/analogues.js', 'docs/data/doctrines-index.js', 'docs/data/analogue-links.js'

# analogue subject -> research doctrine pages (major and narrower) where the early laws are evidence of the tradition
DOCTRINES = {
    'militia': ['second-amendment', 'war-foreign-affairs'],
    'arms': ['second-amendment', 'sensitive-places'],
    'dangerous': ['second-amendment', 'war-foreign-affairs'],
    'peace': ['second-amendment'],                       # surety laws (United States v. Rahimi)
    'crimes': ['punishment', 'trial-rights'],
    'speech': ['free-speech', 'press-freedom'],          # the Sedition Act of 1798
    'religion': ['free-exercise', 'establishment'],
    'search': ['fourth-amendment'],
    'juries': ['trial-rights', 'excessive-fines'],       # juries, trials and bail
    'officers': ['appointments-removal', 'officers'],    # the Decision of 1789
    'courts': ['federal-jurisdiction', 'judicial-review', 'article-iii-courts'],
    'elections': ['voting'],
    'war': ['war-foreign-affairs'],
    'taxes': ['spending-taxing'],
    'commerce': ['commerce-clause'],
}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def build():
    A = load_js(SRC)
    known = {d[0] for d in load_js(DOCS)['d']}
    subj = {S['id']: S for S in A['subjects']}
    bad = [k for k in DOCTRINES if k not in subj] + [d for v in DOCTRINES.values() for d in v if d not in known]
    if bad:
        raise SystemExit('unknown subject or doctrine: ' + ', '.join(bad))
    s = {k: [S['name'], S['n']] for k, S in subj.items()}
    d, c = {}, {}
    for k, docs in DOCTRINES.items():
        for x in docs:
            d.setdefault(x, []).append(k)
    for S in A['subjects']:
        for case in S.get('cases') or []:
            if len(case) > 3 and case[3]:
                c.setdefault(case[3], []).append(S['id'])
    data = {'s': s, 'd': dict(sorted(d.items())), 'c': dict(sorted(c.items()))}
    text = 'window.ANALOGUE_LINKS=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print(f'{len(d)} doctrine pages and {len(c)} case pages linked to {len(s)} subjects; {len(text)} bytes')
    return data


if __name__ == '__main__':
    build()
