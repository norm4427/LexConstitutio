#!/usr/bin/env python3
"""Puts the cites of data/circuit_right_cites.json on the labels of decisions in the collections that fix_circuit_courts.py leaves alone.

    python scripts/relabel_cites.py <commit>             <commit>: one from before fix_circuit_courts.py was run; safe to run again

Only a whole label changes ("402 U.S. App. D.C. 178", " · 402 U.S. App. D.C. 178 · ", ", 402 U.S. App. D.C. 178 (D.C. Cir. 2012)"), never the
words of an opinion. A cite that another decision still carries is left.
"""
import glob, json, os, re, subprocess, sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
WHERE = ['docs/data/sx', 'docs/data/circuit-judge', 'docs/data/doc-appeals', 'docs/data/state-issues.js', 'docs/data/splits.js', 'docs/data/state-treat', 'site-data/state-treat',
         'site-data/points-cir', 'site-data/points', 'site-data/defined-cir', 'site-data/described-cir', 'site-data/described', 'site-data/ccit', 'site-data/csc']


def rows(s):
    return json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';'))


def main():
    right = json.load(open('data/circuit_right_cites.json', encoding='utf-8'))
    now = {r['c'] for f in glob.glob('docs/data/circuit-index/*.js') for r in rows(open(f, encoding='utf-8').read()) if r.get('c')}
    new, twice = {}, set()
    for f in subprocess.run(['git', 'diff', '--name-only', sys.argv[1], '--', 'docs/data/circuit-index'], capture_output=True, text=True, check=True).stdout.split():
        for r in rows(subprocess.run(['git', 'show', f'{sys.argv[1]}:{f}'], capture_output=True, text=True, check=True, encoding='utf-8').stdout):
            c, k = r.get('c'), right.get(str(r['i']))
            if c and k and c != k:
                if new.setdefault(c, k) != k:
                    twice.add(c)
    new = {c: k for c, k in new.items() if c not in now and c not in twice}
    rx = re.compile(r'(?<=")(' + (n := r'\d+ (?:U\.S\. App\. D\.C\.|App\. D\.C\.|V\.I\.|B\.R\.|Vet\. App\.|Fed\. Cl\.|F\. 4th|F\. 3d|Fed\. Appx\.) \d+') + r')(?=")|(?<= · )(' + n + r')(?= · )|(?<=, )(' + n
                    + r')(?= \([^()"]{2,14}(?:Cir\.|Cir) \d{4}\)")')
    print(f'{len(new):,} old cites')
    for w in WHERE:
        nf = nc = 0
        for f in [w] if w.endswith('.js') else [os.path.join(p, x) for p, _, fs in os.walk(w) for x in fs if x.endswith('.js')]:
            if not os.path.exists(f):
                continue
            s = open(f, encoding='utf-8', newline='').read()
            hits = []
            t = rx.sub(lambda m: hits.append(1) or new[m.group()] if m.group() in new else m.group(), s)
            if hits:
                open(f, 'w', encoding='utf-8', newline='').write(t)
                nf, nc = nf + 1, nc + len(hits)
        print(f'  {w}: {nc:,} labels in {nf:,} files')


if __name__ == '__main__':
    main()
