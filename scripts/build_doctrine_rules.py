"""How courts state the rule: for each doctrine, the descriptions later courts give most often of its leading cases when they cite them.

    python scripts/build_doctrine_rules.py [--show ID ...]    # data/raw/paren/points.json (build_parentheticals.py --build) and
                                                              # docs/data/doctrines.js -> docs/data/doctrine-rules.js

A description is taken only from a case the doctrine lists as leading, not one since overruled even in part, and only when at least MIN decisions say
the same and it speaks to the doctrine: it holds words of the doctrine's own name, or enough of those that mark its leading cases off from
the other doctrines' cases. One a case, two when the doctrine has few.

window.DOCTRINE_RULES = {doctrine: [[case, description, decisions saying so, [the first: court, year, name, cite, link]], ...]}
"""
import collections, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from build_case_passages import load_js  # noqa: E402
from build_parentheticals import content  # noqa: E402

MIN, MOST, OUT = 3, 7, 'docs/data/doctrine-rules.js'
PLAIN = set(content('doctrine clause power powers right rights rule rules federal state states law laws government claim claims public general amendment'))

# not a statement of the rule by itself: it leans on the sentence around it, applies the rule to one place, or only reports what was done
LEANS = re.compile(r'^(?:Applying|Deciding|Reversing|Affirming|Declining|Describing|Interpreting|Construing|Limiting)\b|^(?:Clarifying|Explaining) (?!that\b)|^\w+[\'’,]|, ?an? \d+ “|appellate jurisdiction|'
                   r'\b(?:that|this|these|those|same|such|the above|the following) (?:test|standard|rule|factor|principle|analysis|framework|case|exception|theor|statute)|\bpetitioner|\brespondent|\bappell|'
                   r'\bthe plaintiff(?:s|’s)? |theories are|\b(?:Tennessee|Michigan|Texas|Ohio|Illinois|Indiana|Kentucky) (?:law|courts)|in Tennessee|here\b')
SKIP = {'interpretation', 'federal-jurisdiction', 'administrative-state', 'war-foreign-affairs', 'judicial-review',      # too wide to have one rule
        'chevron'}                                                                                             # overruled


def alike(a, b):
    a, b = set(content(a)), set(content(b))
    return len(a & b) / min(len(a), len(b))


def main():
    D = load_js('docs/data/doctrines.js')
    with open('data/raw/paren/points.json', encoding='utf-8') as f:
        P = json.load(f)
    gone = {p['o'][0] for p in load_js('docs/data/overruled.js')['pairs'] }
    lead = {d['id']: [c for c, s in d['cases'] if s & 1 and c in P and c not in gone] for d in D['d']}
    # words by doctrine, each case's descriptions once
    bag, df = {}, collections.Counter()
    for d in D['d']:
        n = collections.Counter()
        for c in lead[d['id']]:
            n.update({w for r in P[c][1][:12] for w in content(r[0])})
        bag[d['id']] = n
        df.update(w for w, k in n.items() if k > 1 or len(lead[d['id']]) < 4)
    out = {}
    for d in D['d']:
        i, cs = d['id'], lead[d['id']]
        named = set(content(d['name'].replace('-', ' '))) - PLAIN
        mark = {w: k / len(cs) * math.log(1 + len(D['d']) / df[w]) for w, k in bag[i].items() if df[w] and (k > 1 or len(cs) < 4)}
        near = set(sorted(mark, key=mark.get, reverse=True)[:14])
        rows = []
        for rk, c in enumerate(cs):
            for text, n, src in P[c][1]:
                ws = set(content(text))
                on = 2 * len(ws & named) + len((ws & near) - named)
                if n >= MIN and i not in SKIP and not LEANS.search(text) and (ws & named and on >= 3 or on >= 5):
                    rows.append((math.log(1 + n) * (1 + .22 * min(on, 6)) / (1 + .01 * rk), c, text, n, src[0]))
        rows.sort(key=lambda r: -r[0])
        pick, per = [], collections.Counter()
        for cap in (1, 2):
            for r in rows:
                if len(pick) < (MOST if cap == 1 else 4) and per[r[1]] < cap and r not in pick \
                        and all(alike(r[2], p[2]) < .55 for p in pick):
                    pick.append(r)
                    per[r[1]] += 1
        if len(pick) >= 2:
            out[i] = [[c, t, n, s] for _, c, t, n, s in sorted(pick, key=lambda r: -r[0])]
    if '--show' in sys.argv:
        for i in sys.argv[sys.argv.index('--show') + 1:] or out:
            print('##', i, len(lead[i]))
            for c, t, n, _ in out.get(i, []):
                print('  ', D['cases'].get(c, [c])[0][:40], '|', t, '|', n)
        return
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.DOCTRINE_RULES=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(out)} of {len(D["d"])} doctrines, {sum(map(len, out.values()))} statements; {os.path.getsize(OUT) // 1000} KB')


if __name__ == '__main__':
    main()
