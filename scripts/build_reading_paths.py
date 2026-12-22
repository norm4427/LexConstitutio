"""The "Reading order" tab of a doctrine page: the shortest set of its key cases that covers the doctrine, oldest first.

From each doctrine's key cases (docs/data/doctrines.js, the ones picked by hand) it keeps the decisions the other cases on the
page cite most, the earliest and the latest, one recent decision with the most citations for its age, and any decision that
overruled one of these. Every reason shown is counted or looked up: citations among the page's cases (docs/data/cited/,
build_cited_together.py) and overrulings (docs/data/overruled.js). The holding comes from docs/data/casesum/ with its source.

Writes docs/data/doctrine-paths/<doctrine>.js: DOCTRINE_PATHS[id] = {n: cases on the page with opinion text,
  s: [{i, n, c, y, h: [label, source, text] or 0, by: how many of them cite it, on: [earlier steps it cites], ov, ob}]}

    python scripts/build_reading_paths.py [--show ID,ID]      (after build_cited_together.py or a doctrine change)
"""
import glob, json, os, re, sys

D, OUT = 'docs/data', 'docs/data/doctrine-paths'
MOST, LEAST = 9, 4
RANK = [('Holding', 'supremecourt.gov'), ('Summary', 'Oyez'), ('Ruling', 'Oyez'), ('Holding', 'Opinion of the Court (its own words)'), ('Syllabus', None),
        ('Headnotes', None), ('Holding', 'AI-generated brief')]


def load(path, mark='='):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    return json.JSONDecoder().raw_decode(s, re.search(re.escape(mark) + r'\s*(?=[\[{](?!\};))', s).end())[0]


def holding(rows):
    for lab, src in RANK:
        for r in rows or ():
            if r[0] == lab and (src is None or r[1] == src):
                t = re.sub(r'^A case in which the Court (held|decided|ruled|found|concluded)\s+', r'The Court \1 ', re.sub(r'^(Yes|No)[.,;:]\s+', '', r[2]), flags=re.I)
                return [lab, r[1], t if len(t) <= 320 else t[:320].rsplit(' ', 1)[0].rstrip(',;: ') + '…']
    return 0


def main():
    cited, sums = {}, {}
    for f in glob.glob(f'{D}/cited/*.js'):
        cited.update(load(f))
    for f in glob.glob(f'{D}/casesum/*.js'):
        sums.update(load(f, 'CASESUM,') if 'assign(' in open(f, encoding='utf-8').read(120) else load(f))
    case = {c['id']: c for c in load(f'{D}/scotus.js')['cases']}
    over, under = {}, {}
    for p in load(f'{D}/overruled.js')['pairs']:
        o, g = p['o'][0], p['g'][0]
        if o and g:
            over.setdefault(g, []).append((o, p.get('p') or 0))
            under.setdefault(o, []).append((g, p.get('p') or 0))
    os.makedirs(OUT, exist_ok=True)
    done, when = {}, lambda i: case[i].get('dec') or str(case[i].get('y'))
    year = lambda i: int(when(i)[:4])
    now = max(year(i) for i in case)
    docs = load(f'{D}/doctrines.js')['d']
    share = {}                       # how much of each page cites a case, to see which page it belongs to most
    for d in docs:
        page = {i for i, _ in d['cases'] if i in case}
        size = sum(1 for i in page if cited.get(i, {}).get('c')) + 5
        for i, bits in d['cases']:
            if bits & 1 and i in page:
                share[i, d['id']] = sum(1 for j in cited.get(i, {}).get('b', ()) if j in page) / size
    kin = {d['id']: {d['id'], d.get('parent')} | {x['id'] for x in docs if x.get('parent') in (d['id'], d.get('parent') or 0)} for d in docs}
    home = {}
    for (i, k), v in share.items():
        home.setdefault(i, []).append((v, k))
    for d in docs:
        page = {i for i, _ in d['cases'] if i in case}
        key = [i for i, bits in d['cases'] if bits & 1 and i in case and case[i].get('dec')]
        # a case that belongs far more to an unrelated doctrine is only mentioned here (Gideon on the page about Miranda)
        key = [i for i in key if not any(v > 2.5 * share[i, d['id']] + 0.03 and k not in kin[d['id']] for v, k in home[i])]
        if len(key) < LEAST:
            continue
        n = {i: sum(1 for j in cited.get(i, {}).get('b', ()) if j in page) for i in page}
        text = sum(1 for i in page if cited.get(i, {}).get('c'))
        pick = set(sorted(key, key=lambda i: (-n[i], when(i)))[:MOST - 3])
        pick |= {min(key, key=when), max(key, key=when)}
        young = [i for i in key if now - year(i) <= 25 and i not in pick]
        if young:
            pick.add(max(young, key=lambda i: (n[i] / (now - year(i) + 4), when(i))))
        for i in list(pick):
            pick |= {g for g, _ in under.get(i, ()) if g in key}
        pick = {i for i in pick if n[i] >= 2 or now - year(i) <= 12} | {i for i in pick if over.get(i)}
        if len(pick) < LEAST:
            continue
        steps = []
        for i in sorted(pick, key=when):
            before = [s['i'] for s in steps]
            on = [j for j in cited.get(i, {}).get('c', ()) if j in before][:3]
            steps.append({k: v for k, v in {
                'i': i, 'n': case[i]['n'], 'c': case[i].get('cit') or '', 'y': year(i), 'h': holding(sums.get(i)), 'by': n[i], 'on': on,
                'ov': [[o, case[o]['n'], part] for o, part in over.get(i, ()) if o in case and o in page],
                'ob': [[g, case[g]['n'], year(g), part] for g, part in sorted(under.get(i, ()), key=lambda x: (x[0] not in page, when(x[0]) if x[0] in case else '')) if g in case][:1]}.items() if v})
        done[d['id']] = {'n': text, 's': steps}
    with open(OUT + '/index.js', 'w', encoding='utf-8', newline='') as f:
        f.write('window.DOCTRINE_PATHS_INDEX=' + json.dumps(sorted(done), separators=(',', ':')) + ';\n')
    for f in glob.glob(OUT + '/*.js'):
        if os.path.basename(f)[:-3] not in done and not f.endswith('index.js'):
            os.remove(f)
    for k, v in done.items():
        with open(f'{OUT}/{k}.js', 'w', encoding='utf-8', newline='') as f:
            f.write('window.DOCTRINE_PATHS=window.DOCTRINE_PATHS||{};window.DOCTRINE_PATHS[' + json.dumps(k) + ']=' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) + ';\n')
    sizes = [len(v['s']) for v in done.values()]
    print(len(done), 'doctrines,', sum(sizes), 'steps,', min(sizes), 'to', max(sizes), 'each;', sum('h' not in s for v in done.values() for s in v['s']), 'steps without a holding')
    if '--show' in sys.argv:
        for k in sys.argv[-1].split(','):
            print('\n' + k)
            for s in done[k]['s']:
                print('  ', s['y'], s['n'][:60], '| cited by', s.get('by', 0), '| on', [case[j]['n'][:25] for j in s.get('on', ())], '| ov', s.get('ov'), '| ob', s.get('ob'), '|', (s.get('h') or ['', '', ''])[1])


if __name__ == '__main__':
    main()
