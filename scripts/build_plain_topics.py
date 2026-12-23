#!/usr/bin/env python3
"""Everyday questions and where the answer starts: data/plain_topics.txt -> docs/data/plain-topics.js (PLAIN_TOPICS).

  python scripts/build_plain_topics.py           write the data file
  python scripts/build_plain_topics.py --check   check only

Each topic: {x: 1 for a narrow one, t: label, d: [[doctrine id, name, blurb]], w: legal words, p: [[group, ...], ...] ("!" first: distinctive words), c: [[case id, name, cite, year,
[overruled by: name, year, id]]], g: [guide id, title], r: [[question, slug]]}. The guide topic comes from the doctrine's own record (doctrines.js) and the
rights questions are the ones this table's own patterns match, so nothing here is typed twice. docs/app-plain.js reads the
file and matches searches; match() below is the same rule, kept in step by tests/plain-topics.cjs. Stops on a case or a
doctrine it cannot find. Run it after editing the table, and after build_case_index.py (names and citations)."""
import json, os, re, sys, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')


def load(name):
    s = open(os.path.join(DATA, name), encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s, re.search(r'=\s*(?=[\[{])', s).end())[0]


def fold(s):
    return unicodedata.normalize('NFKD', s.lower().replace('’', "'").replace("'s", 's').replace("'", '')).encode('ascii', 'ignore').decode()


def tokens(q):
    """Words, with hyphenated words both apart and joined ("same-sex": same, sex, samesex). Each is [word, place]."""
    out = []
    for i, m in enumerate(re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', fold(q))):
        parts = m.split('-')
        out += [(p, i + k / 10) for k, p in enumerate(parts)]
        if len(parts) > 1:
            out.append((''.join(parts), i))
    return out


STOP = set('''a an and any are am as at be been being but by can could cant did do does dont for from had has have he her his how i if in into is
it its may me might my not of on or our she should so than that the their them there they this to up us was we were what when where which
who why will with would you your about after again allowed allow law legal legally illegal constitutional constitutionality
unconstitutional constitution supreme court case cases rule rules ruling amendment right rights'''.split())


def match(topics, q):
    """The topic a search means, or None: every group of a pattern present, on different words, covering enough of the search."""
    tk = tokens(q)
    if not tk or len({int(p) for _, p in tk}) > 22 or re.search(r'\sv\.?\s|\d\s+u\.?\s?s\.?\s', q, re.I):
        return None
    content = {int(p) for w, p in tk if w not in STOP}
    best = None
    for ti, t in enumerate(topics):
        for pat in t['p']:
            sure = pat[0] == '!'      # "~!": distinctive words
            pat = pat[1:] if sure else pat
            used = set()
            for g in pat:
                hit = next((p for w, p in tk if p not in used and any(w.startswith(a[:-1]) if a.endswith('*') else w == a for a in g.split('/'))), None)
                if hit is None:
                    break
                used.add(hit)
            else:
                places = {int(p) for p in used}
                cov = len(places) / max(1, len(content | places))
                if not sure and cov < (0.34 if len(pat) > 1 else 0.5):
                    continue
                s = cov + 0.12 * len(pat) + 0.1 * t.get('x', 0) + 0.3 * sure
                if best is None or s > best[0] + 1e-9:
                    best = (s, ti)
    return best and topics[best[1]]


def clause_words():
    """{clause id: [id, place, its words]}: the whole provision when short, otherwise the sentence that holds the clause."""
    C, out = load('constitution.js'), {}
    text = {u['id']: u['text'] for u in C['units']}
    for c in C['clauses']:
        t = text.get(c['unit'], '')
        if len(t) > 450:
            hl = c.get('hl') or ''
            i = t.find(hl[:40]) if hl else -1
            if i < 0:
                continue
            a = max(t.rfind('. ', 0, i) + 2, t.rfind('; ', 0, i) + 2, 0) if i else 0
            m = re.search(r'[.;](?= |$)', t[i + len(hl) - 1:])
            b = i + len(hl) - 1 + m.end() if m else len(t)
            t = ('… ' if a and t[a - 2] == ';' else '') + t[a:b].rstrip(';') + (' …' if t[b - 1] == ';' else '')
        out[c['id']] = [c['id'], c['loc'], t]
    return out


def main():
    cases = load('caseindex.js')['n']
    ids = {r[0]: r for r in cases}
    docs = {x['id']: x for x in load('doctrines.js')['d']}
    over = {}
    for r in load('overruled.js')['pairs']:
        if not r['p'] and r['o'][0]:
            over[r['o'][0]] = [re.split(r' v\. ', r['g'][1])[0] if len(r['g'][1]) > 60 else r['g'][1], r['g'][3], r['g'][0]]
    names = [(fold(re.sub(r'[^\w\s]', ' ', r[1])).split(), r) for r in cases]
    topics, bad, narrow = [], [], False
    clauses = clause_words()
    for ln, line in enumerate(open(os.path.join(ROOT, 'data', 'plain_topics.txt'), encoding='utf-8'), 1):
        line = line.strip()
        narrow = narrow or line == '#narrow'
        if not line or line[0] == '#':
            continue
        if line[0] == '=':
            lab, ds, w, *cl = [x.strip() for x in line[1:].split('|')]
            t = {'t': lab, 'd': [], 'w': w, 'p': [], 'c': []}
            if narrow:
                t['x'] = 1
            if cl:
                c = clauses.get(cl[0])
                if c:
                    t['k'] = c
                else:
                    bad.append(f'line {ln}: no clause {cl[0]}')
            for d in [x.strip() for x in ds.split(',')]:
                if d not in docs:
                    bad.append(f'line {ln}: no doctrine {d}')
                    continue
                t['d'].append([d, docs[d]['name'], docs[d]['blurb']])
                g = docs[d].get('guide')
                if g and 'g' not in t:
                    t['g'] = g[0]
            topics.append(t)
        elif line[0] == '~':
            line = line.replace('~!', '~ !', 1)
            topics[-1]['p'].append([fold(g).replace('-', '') if g != '-' else g for g in line[1:].split()])
        elif line[0] == '>':
            for c in line[1:].split(';'):
                nm, y = [x.strip() for x in c.split('@')]
                if nm in ids:
                    m = [ids[nm]]
                else:
                    want = fold(re.sub(r'[^\w\s]', ' ', nm)).split()
                    m = [r for toks, r in names if r[3] == int(y) and all(x in toks for x in want)]
                if len(m) != 1:
                    bad.append(f'line {ln}: {nm} ({y}) matches {len(m)} cases')
                    continue
                r = m[0]
                topics[-1]['c'].append([r[0], r[1], r[2], r[3]] + ([over[r[0]]] if r[0] in over else []))
    for t in topics:
        if not t['p'] or not t['c']:
            bad.append('empty: ' + t['t'])
    if bad:
        sys.exit('\n'.join(bad))
    rights = [(q['q'], q['slug']) for g in load('rights.js')['groups'] for q in g['qs']]
    lost = []
    for q, slug in rights:
        t = match(topics, q)
        if t:
            t.setdefault('r', []).append([q, slug])
        else:
            lost.append(q)
    print(f"{len(topics)} topics, {sum(len(t['p']) for t in topics)} patterns, {sum(len(t['c']) for t in topics)} case links; "
          f"{len(rights) - len(lost)} of {len(rights)} rights questions attached" + (': not ' + '; '.join(lost) if lost else ''))
    for t in topics:
        for q, _ in t.get('r', []):
            print('   ', q, '->', t['t'])
    if '--check' in sys.argv:
        return
    out = os.path.join(DATA, 'plain-topics.js')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PLAIN_TOPICS=' + json.dumps(topics, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(out, os.path.getsize(out))


if __name__ == '__main__':
    main()
