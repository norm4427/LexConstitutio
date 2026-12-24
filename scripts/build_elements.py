#!/usr/bin/env python3
"""docs/data/elements.js: the elements and standards directory (#/elements, docs/app-elements.js), from the picks in data/elements.txt.

    python scripts/build_elements.py [--probe]      --probe: lists what fails, with the nearest words of the opinion, and writes nothing

Each element is tied to the passage of the Court's opinion that states it, checked word for word by the code that checks the doctrine
pages' quotations (build_doctrine_evolution.check: the right opinion, and a link to the passage where its words occur once). A
quotation that can't be read in the Court's own opinion stops the build. A test is also refused when a case it rests on is in
overruled.js. Then run build_subject_links.py, which links doctrine pages to it.
  window.ELEMENTS = {src, groups: [[name, [test id]]], t: {id: {n, d, x, w, e: [[element, [quotation row]]]}}, cases: {id: [name, cite, year]},
                     d: {doctrine: [name, has an argument map]}}
  quotation row: [case, "court", author, words, opinion index, opinion id, page, how checked]
"""
import difflib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_doctrine_evolution as BE  # noqa: E402

SRC, OUT = os.path.join(BE.ROOT, 'data', 'elements.txt'), os.path.join(BE.DATA, 'elements.js')


def nearest(cid, text):
    d = BE.opinion(cid)
    if not d:
        return 'no opinion text: ' + BE.OP_ERR.get(cid, '')
    w = set(re.findall(r'[a-z]{4,}', text.lower()))
    sents = [s for o in d['ops'] for p in o['p'] if isinstance(p, list) and p and isinstance(p[0], str) for s in re.split(r'(?<=[.;:?]) ', p[0])]
    best = sorted(sents, key=lambda s: -len(w & set(re.findall(r'[a-z]{4,}', s.lower()))) / (len(w) + .02 * len(s)))[:2]
    return '\n        '.join(b[:420] for b in best)


def main():
    probe = '--probe' in sys.argv
    by_cite = {}
    for c in BE.S.values():
        by_cite.setdefault(c.get('cit') or '', []).append(c['id'])
    doctrines = {d['id'] for d in BE.load('doctrines')['d']}
    over = {p['o'][0]: p for p in BE.load('overruled')['pairs']}
    groups, T, cases, bad, cur = [], {}, {}, [], None
    for n, line in enumerate(open(SRC, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line[0] == '#':
            continue
        if line.startswith('== '):
            groups.append([line[3:], []])
        elif line.startswith('= '):
            i, name, ds, words = [x.strip() for x in line[2:].split('|')]
            assert i not in T, i
            cur = T[i] = {'n': name, 'd': ds.split(), 'x': '', 'w': words, 'e': []}
            groups[-1][1].append(i)
            bad += [f'{i}: no doctrine {d}' for d in cur['d'] if d not in doctrines]
        elif line.startswith('> '):
            cur['x'] = line[2:]
        else:
            el, cite, text = [x.strip() for x in line.lstrip('- ').split('|', 2)]
            cite, _, known = cite.partition('=')            # a recent case, known by its docket until the site has its U.S. cite
            ids = [known] if known in BE.S else by_cite.get(cite) or []
            if len(ids) != 1:
                bad.append(f'line {n}: {len(ids)} cases at {cite}')
                continue
            cid, was = ids[0], (len(BE.problems), len(BE.pending))
            r = BE.check(f'line {n}', (cid, text, ''))
            if not r:
                bad.append(f'line {n}: {el}: {BE.S[cid]["n"]}: {(BE.problems[was[0]:] or BE.pending[was[1]:])[-1]}\n        {nearest(cid, text)}')
                continue
            if cid in over and not over[cid].get('p'):
                bad.append(f'line {n}: {BE.S[cid]["n"]} was overruled')
            if el:
                cur['e'].append([el, []])
            cur['e'][-1][1].append(r)
            cases[cid] = [BE.S[cid]['n'], cite, BE.S[cid].get('y') or int(cid[:4])]
    maps = {f[:-3] for f in os.listdir(os.path.join(BE.DATA, 'argument-maps'))}
    names = {d['id']: d['name'] for d in BE.load('doctrines')['d']}
    print(f'{len(T)} tests, {sum(len(t["e"]) for t in T.values())} elements, checked', dict(BE.checked), f'{len(bad)} problems')
    print('\n'.join(bad))
    if bad or probe:
        sys.exit(bool(bad))
    J = {'src': 'Element names and descriptions by AI; quotations from the Court’s opinions', 'groups': groups, 't': T, 'cases': cases,
         'd': {d: [names[d], int(d in maps)] for t in T.values() for d in t['d']}}
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        f.write('window.ELEMENTS=' + json.dumps(J, ensure_ascii=False, separators=(',', ':')) + ';')


if __name__ == '__main__':
    main()
