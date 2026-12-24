#!/usr/bin/env python3
"""The reporter cites that court of appeals decisions are cited by, where the index shows another or none: data/circuit_right_cites.json.

    python scripts/circuit_right_cites.py [--show]       needs data/raw/paren (the artifact of parentheticals.yml); then
                                                         fix_circuit_courts.py, which reads the list, and the scripts it names

  1. A decision shown with a secondary reporter ("402 U.S. App. D.C. 178", "60 V.I. 855") that CourtListener also gives a Federal
     Reporter cite: 689 F.3d 776.
  2. An amended opinion with no cite, when CourtListener has its cite under the date of the first opinion: Winsted v. Berryhill, April 3,
     2019, is 923 F.3d 472. The case must be the only one of that name without a cite, and the volume's decisions must be from its own
     weeks and not from the first opinion's.
  3. "F. 4th" and "Fed. Appx." as the other cites are written.
"""
import collections, datetime, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_older_appeals as O  # noqa: E402
import build_parentheticals as B  # noqa: E402

OUT = 'data/circuit_right_cites.json'
NOT = {'4643050'}        # East Bay v. Trump, July 25, 2019: 932 F.3d 742 is the order of December 7, 2018
GENERAL = {B.stem(w) for w in 'united states city county state department inc corp corporation company commissioner secretary attorney general america association national insurance llc '
           'board education university security'.split()}


def day(d):
    return datetime.date.fromisoformat(d).toordinal()


def names(s):
    return set(B.content(s)) - GENERAL


def same(a, b):
    return bool(a and b) and len(a & b) >= max(1, .6 * min(len(a), len(b)))


def printed(k):
    return k.replace('-', ' ')


def main():
    cl = {r[0]: r[1:] for r in B.table('clusters') if r[1] in O.COURTS and re.match(r'(1[89]|20)\d\d-\d\d-\d\d$', r[2])}
    site = collections.defaultdict(list)
    for f in glob.glob('docs/data/circuit-index/*.js'):
        t = open(f, encoding='utf-8').read()
        for r in json.loads(t[t.index(']=[') + 2:].rstrip().rstrip(';')):
            site[os.path.basename(f)[:-3].split('-')[0]].append(r)
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    ids = {str(r['i']) for L in site.values() for r in L}
    held = {O.key(r.get('c') or '') for L in site.values() for r in L if str(r['i']) not in old}
    own, vols, free = collections.defaultdict(set), collections.defaultdict(list), {}
    for c, v, rep, pg in B.table('cites'):
        k = O.key(f'{v} {rep} {pg}')
        if k and c in cl:
            vols[k.rsplit('-', 1)[0]].append(day(cl[c][1]))
            if c in ids:
                own[c].add(k)
            elif k not in held and cl[c][2] == 'Published' and cl[c][1] >= '2010':
                free[k] = c
    mid = {v: sorted(d)[len(d) // 2] for v, d in vols.items()}
    off = lambda k, d: abs(day(d) - mid[k.rsplit('-', 1)[0]])  # noqa: E731
    out, why, used = {}, {}, set()

    def give(r, c, k, kind):
        if k in used:
            return
        used.add(k)
        out[str(r['i'])], why[str(r['i'])] = c, (kind, r['n'], r['d'], r.get('c'))

    for court, L in site.items():
        for r in L:
            c, i = r.get('c') or '', str(r['i'])
            tidy = re.sub(r"Fed\. Appx\.", "F. App'x", re.sub(r'\bF\. (3d|4th)\b', r'F.\1', c))
            if tidy != c:
                out[i], why[i] = tidy, ('written', r['n'], r['d'], c)
            elif c and not re.match(r"\d+ F\.", c):
                ks = [k for k in own.get(i, ()) if k not in held and off(k, r['d']) < 400]
                if not ks:           # the reporter's copy is entered apart
                    ks = [k for k, x in free.items() if cl[x][0] == court and abs(day(cl[x][1]) - day(r['d'])) < 4 and same(names(cl[x][3]), names(r['n'])) and off(k, r['d']) < 200]
                    ks = ks if len(ks) == 1 else []
                if ks:
                    k = min(ks, key=lambda k: off(k, r['d']))
                    give(r, printed(k), k, 'secondary')
    for k, x in free.items():
        court, date, _, name = cl[x]
        a = names(name)
        L = [r for r in site[court] if not r.get('c') and str(r['i']) not in out and str(r['i']) not in NOT and 0 < day(r['d']) - day(date) < 800 and same(a, names(r['n']))
             and off(k, r['d']) < 130 and off(k, r['d']) + 20 < off(k, date)]
        if len(L) == 1:
            give(L[0], printed(k), k, 'amended')
    if '--show' in sys.argv:
        for i, w in why.items():
            print(i, *w, '->', out[i], sep=' | ')
    out = {**{i: c for i, c in old.items() if i in ids}, **out}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(out.items(), key=lambda x: int(x[0]))), f, ensure_ascii=False, indent=0)
    print(f'{len(out):,} cites', dict(collections.Counter(w[0] for w in why.values())))


if __name__ == '__main__':
    main()
