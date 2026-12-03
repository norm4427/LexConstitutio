"""Build docs/data/statute-notes.js: Supreme Court opinions that name a statute in their text, for the statute pages' "Notes of decisions".

The statute pages already list cases linked by the Supreme Court Database and by case summaries (statutes.js). This adds cases
found by reading the opinion text itself (Caselaw Access Project text cache, the same files the citator reads): a case is listed when
the statute's name (or its U.S.C. section, for the 42 U.S.C. sections) appears in its MAJORITY opinion at least twice, and it is not
already linked. Mechanical string matching only; each row shows how many sentences name the statute.
Output: window.STATUTE_NOTES = {src, s: {statute id: [[case id, mentions], ...]}}   (top 40 per statute by mentions)
Run from the repo root:  python scripts/build_statute_notes.py
"""
import collections, glob, gzip, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_case_impact as bci  # noqa: E402
import build_citator as B  # noqa: E402

MAX, MIN = 40, 2


def patterns(s):
    n = re.sub(r'\s*\([^)]*\)', '', s['n']).replace('�', '§').strip()
    m = re.match(r'(\d+) U\.S\.C\. § ?(\d+\w*)', n)
    if m:
        v, sec = m.groups()
        pats = [rf'\b{v} U\.S\.C\. §+ ?{sec}\b']
        if v == '42' and sec in ('1981', '1982', '1983', '1985'):
            pats.append(rf'§+ ?{sec}\b(?! of title)')
        return pats
    if len(n) < 12:
        return []
    return [re.escape(n)]


def main():
    s = open('docs/data/statutes.js', encoding='utf-8').read()
    ST = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    c = open('docs/data/scotus.js', encoding='utf-8').read()
    cases = json.loads(c[c.index('=') + 1:].rstrip().rstrip(';'))['cases']
    cap_site = {}
    for sid, rec in bci.match(cases, bci.load_cap()).items():
        cap_site.setdefault(rec['id'], sid)
    pats = {x['id']: re.compile('|'.join(patterns(x))) for x in ST['statutes'] if patterns(x)}
    have = {x['id']: set(x['cases']) for x in ST['statutes']}
    counts = collections.defaultdict(collections.Counter)
    for fn in sorted(glob.glob(f'{B.TEXT}/*.json.gz')):
        for rec in json.load(gzip.open(fn, 'rt', encoding='utf-8')):
            cid = cap_site.get(rec['id'])
            if not cid:
                continue
            text = '\n'.join(o['text'] for o in rec['ops'] if o['type'] == 'majority')
            h = B.HEAD.search(text)
            if h:
                text = text[:h.start()]   # separate opinions CAP left inside the "majority" text
            for sid, rx in pats.items():
                k = len(rx.findall(text))
                if k >= MIN and cid not in have[sid]:
                    counts[sid][cid] = k
    out = {sid: [[cid, k] for cid, k in cnt.most_common(MAX)] for sid, cnt in counts.items() if cnt}
    data = {'src': 'Opinion text: Caselaw Access Project (Harvard Law School Library), U.S. Reports vols. 1-572 and S. Ct. 134-140. '
                   'Cases whose majority opinion names the statute at least twice, found by string matching.', 's': out}
    with open('docs/data/statute-notes.js', 'w', encoding='utf-8') as f:
        f.write('window.STATUTE_NOTES=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(out), 'statutes with extra cases;', sum(len(v) for v in out.values()), 'rows')


if __name__ == '__main__':
    main()
