"""Writes docs/data/clause-xwalk.js: one small map between the site's two clause ID schemes and the subjects built on them.

The site names a constitutional provision two ways: by clause slug ("commerce", "due-process-14"), used by the Annotated
Constitution panels, the articles, drafting history and historical analogues; and by constitution key ("a1s8c3", "am14s1"),
used by the constitution text, the circuit decisions and the circuit splits. Several slugs can share one key (Amendment I
holds five clauses). This file lets any page go from one to the other without loading the 2 MB constitution.js, and adds
the doctrines each clause supports and its closest Originalist's Corner topics.

Sources (no network):
  docs/data/constitution.js   slugs, keys, names, locations (scripts/build_constitution.py, clauses.py)
  docs/data/doctrine-texts.js  doctrines -> the clauses they rest on ("The text" picks, scripts/doctrine_texts.py); a
                               narrower doctrine with no picks of its own inherits its parent's (docs/data/doctrines.js)
  data/clause_xwalk.json       hand-checked additions and removals, and the Corner topics

Output, single line:
  window.CLAUSE_XWALK = {v, src, c: {slug: [key, name, location, [doctrine ids], [corner topic ids]]},
                         u: {key: [slugs]}, a: {alias key: key}}
Order of the doctrine list: the clause's own picks first, then additions, then inherited (narrower) doctrines.

    python scripts/build_clause_xwalk.py          # write
    python scripts/build_clause_xwalk.py --check  # validate and print counts, write nothing
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')


def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read().strip().rstrip(';')
    return json.loads(s[s.index('=') + 1:])


def build():
    K = load('constitution')
    T = load('doctrine-texts')['d']
    D = load('doctrines')['d']
    C = load('corner')
    hand = json.load(open(os.path.join(ROOT, 'data', 'clause_xwalk.json'), encoding='utf-8'))
    slugs = [c['id'] for c in K['clauses']]
    units = {u['id']: u for u in K['units']}
    dids = {d['id'] for d in D}
    topics = {t['id'] for t in C['topics']}
    bad = []

    own, inh = {s: [] for s in slugs}, {s: [] for s in slugs}
    for d in D:                                    # doctrine order follows doctrines.js (main doctrines before narrower ones)
        picks = (T.get(d['id']) or {}).get('con') or []
        via = picks or ((T.get(d.get('parent')) or {}).get('con') or [] if d.get('parent') else [])
        for p in via:
            if p[0] not in own:
                bad.append(f'doctrine {d["id"]}: unknown clause {p[0]}')
                continue
            (own if picks else inh)[p[0]].append(d['id'])
    for kind in ('add', 'drop', 'corner'):
        for s, ids in hand[kind].items():
            if s not in own:
                bad.append(f'{kind}: unknown clause {s}')
            for i in ids:
                if (i not in topics) if kind == 'corner' else (i not in dids):
                    bad.append(f'{kind} {s}: unknown id {i}')
    for s, ids in hand['drop'].items():
        for i in ids:
            if i not in inh.get(s, []) and i not in own.get(s, []):
                bad.append(f'drop {s}: {i} is not linked, nothing to drop')
    if bad:
        sys.exit('clause crosswalk: ' + '; '.join(bad))

    c, u, a = {}, {}, {}
    for cl in K['clauses']:
        s = cl['id']
        drop = set(hand['drop'].get(s, []))
        ds = []
        for i in own[s] + hand['add'].get(s, []) + inh[s]:
            if i not in drop and i not in ds:
                ds.append(i)
        c[s] = [cl['unit'], cl['name'], cl['loc'], ds, hand['corner'].get(s, [])]
        u.setdefault(cl['unit'], []).append(s)
    for k, x in units.items():
        if x.get('alias'):
            a[x['alias']] = k
    for k in units:                                # a whole amendment by number (am14) -> its first section (am14s1)
        m = k.split('s')[0]
        if k.startswith('am') and k.endswith('s1') and m not in units:
            a[m] = k
    missing = [k for k in units if k not in u]
    return {'v': 1, 'built': time.strftime('%Y-%m-%d'),
            'src': 'Clause names and keys: the Annotated Constitution (National Archives text, Constitution Annotated). Doctrines: '
                   'the clauses each doctrine page names under "The text", with hand-checked additions. Corner topics chosen by hand.',
            'c': c, 'u': u, 'a': a}, missing


def main():
    out, missing = build()
    n_d = sum(1 for v in out['c'].values() if v[3])
    n_t = sum(1 for v in out['c'].values() if v[4])
    print(f'clause-xwalk: {len(out["c"])} clauses on {len(out["u"])} keys; {n_d} with doctrines, {n_t} with Corner topics; '
          f'{len(out["a"])} aliases; keys with no clause panel: {", ".join(missing) or "none"}')
    if '--check' in sys.argv:
        return
    s = 'window.CLAUSE_XWALK=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';'
    with open(os.path.join(DATA, 'clause-xwalk.js'), 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    print(f'wrote docs/data/clause-xwalk.js ({len(s.encode("utf-8")) / 1024:.1f} KB)')


if __name__ == '__main__':
    main()
