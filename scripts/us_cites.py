"""U.S. Reports citations for decisions the site knows only by their Supreme Court Reporter cite ("142 S. Ct. 2228").

Oyez and the Supreme Court Database give most decisions since 2017 without a U.S. cite, but later opinions cite them that way
("Dobbs v. Jackson Women's Health Organization, 597 U. S. 215 (2022)"). This reads the opinions since 2017 for a full
cite whose two parties and year match exactly one such case, and keeps it when every later opinion that gives a page agrees, or all
but a few of them do. The cite printed in the decision's own opinion file (the Court's preliminary or bound print) comes first;
the two sources agree on all 139 decisions that have both (Dec 22, 2026). build_citator.py and build_citing_parts.py use the result to recognize the case.

Writes data/us-cites.json {case id: "597 U.S. 215"} and puts each cite in docs/data/scotus.js ("citUS", or "cit" where the case has none).
Then rebuild: build_case_shards.py, build_case_index.py --us, build_search_v2.py. Run from the repo root:
    python scripts/us_cites.py [folder of opinion files, default data/raw/op_r2]
"""
import collections, glob, json, os, re, sys

OUT = 'data/us-cites.json'
FULL = re.compile(r"([A-Z][^;()]{2,140}? v\. [^;()]{2,120}?), (\d{3}) U\. ?S\. (\d{1,4})\b[^;()]{0,60}\((\d{4})\)")
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]{2,}")
SKIP = {'the', 'and', 'for', 'inc', 'corp', 'company', 'llc', 'ltd', 'united', 'states', 'state', 'department', 'dept', 'board', 'city',
        'county', 'association', 'assn', 'commission', 'comm', 'national', 'american', 'see', 'also', 'secretary', 'attorney', 'general',
        'director', 'commissioner', 'warden', 'university', 'univ'}


def words(s):
    ws = {w.lower().replace('’', "'") for w in WORD.findall(s)} - SKIP
    # "West Virginia v. EPA": an agency by its initials
    big = ''.join(w[0] for w in re.findall(r"\b[A-Z][a-z]+", s) if w not in ('The', 'Of', 'And', 'For'))
    for n in range(3, 6):
        ws |= {big[i:i + n].lower() for i in range(len(big) - n + 1)}
    return ws


def load():
    """{case id: U.S. cite}, empty when the file has not been made."""
    try:
        return json.load(open(OUT, encoding='utf-8'))
    except FileNotFoundError:
        return {}


def site_cases():
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['cases']


def apply(cites):
    path = 'docs/data/scotus.js'
    with open(path, encoding='utf-8') as f:
        s = f.read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    for c in d['cases']:
        u = cites.get(c['id'])
        if u and re.match(r'\d+ U\.S\. \d+', c.get('cit') or '') is None:
            if re.match(r'\d+ S\. Ct\. \d+', c.get('cit') or ''):
                c['citUS'] = u
            else:
                c['cit'] = u
                c.pop('citUS', None)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('window.SCOTUS=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'data/raw/op_r2'
    cases = [c for c in site_cases() if ' v. ' in c['n']]
    known = {m.group(0) for c in cases for m in [re.match(r'\d+ U\.S\. \d+', c.get('cit') or '')] if m}
    want = collections.defaultdict(list)
    for c in cases:
        if (c.get('dec') or '') >= '2016-06' and not re.match(r'\d+ U\.S\. \d+', c.get('cit') or ''):
            a, b = c['n'].split(' v. ', 1)
            want[c['dec'][:4]].append((c['id'], words(a), words(b), 'united states' in a.lower(), 'united states' in b.lower()))
    votes = collections.defaultdict(collections.Counter)
    for f in sorted(glob.glob(folder + '/20*.js')):
        t = re.sub(r'\s+', ' ', open(f, encoding='utf-8').read())
        for m in FULL.finditer(t):
            a, b = m.group(1).rsplit(' v. ', 1)
            a = a[-70:]
            hit = []
            for cid, wa, wb, ua, ub in want.get(m.group(4), []):
                left = bool(wa & words(a)) if wa else ua and 'United States' in a
                right = bool(wb & words(b)) if wb else ub and 'United States' in b
                if left and right:
                    hit.append(cid)
            if len(hit) == 1:
                votes[hit[0]][f'{int(m.group(2))} U.S. {int(m.group(3))}'] += 1
    out, unsure = {}, []
    for cid, n in votes.items():
        (cite, k), total = n.most_common(1)[0], sum(n.values())
        if k >= 0.8 * total and cite not in known:
            out[cid] = cite
        else:
            unsure.append((cid, n.most_common(3)))
    # the volumes run in time: a cite whose volume doesn't fit the cases decided around it is a misprint in the later opinion
    when = {c['id']: c['dec'] for c in cases if c.get('dec')}
    line = sorted((when[i], int(c.split()[0]), i) for i, c in out.items())
    line += [(c['dec'], int(c['cit'].split()[0]), None) for c in cases if (c.get('dec') or '') >= '2016-01' and re.match(r'\d+ U\.S\. \d+', c.get('cit') or '')]
    line.sort(key=lambda x: x[:2])
    for k, (d, v, i) in enumerate(line):
        near = sorted(x[1] for x in line[max(0, k - 6):k + 7])
        if i and abs(v - near[len(near) // 2]) > 2:
            unsure.append((i, out.pop(i)))
    printed = {}
    for c in site_cases():
        if (c.get('dec') or '') >= '2016-06' and not re.match(r'\d+ U\.S\. \d+', c.get('cit') or ''):
            for d in ('docs/data/op', folder):
                f = f"{d}/{c['id'].replace('/', '_')}.js"
                if os.path.exists(f):
                    with open(f, encoding='utf-8') as h:
                        m = re.search(r'"cite":"(\d+ U\.S\. \d+)"', h.read(3000))
                    if m:
                        if out.get(c['id'], m.group(1)) != m.group(1):
                            unsure.append((c['id'], out[c['id']], 'printed as ' + m.group(1)))
                        printed[c['id']] = m.group(1)
                    break
    out = {i: c for i, c in out.items() if i not in printed}
    twice = [c for c, n in collections.Counter(list(out.values()) + sorted(set(printed.values()))).items() if n > 1]   # one page, two cases: neither is certain
    out = {i: c for i, c in sorted(out.items()) if c not in twice}
    out = dict(sorted({**out, **printed}.items()))
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=0)
        f.write('\n')
    apply(out)
    print(len(out), 'cites,', len(printed), 'printed in the opinion itself, for', sum(map(len, want.values())), 'cases; left out as unsure:', unsure, twice)


if __name__ == '__main__':
    main()
