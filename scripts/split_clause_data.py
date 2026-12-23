#!/usr/bin/env python3
"""One small file per clause of the Constitution, so a clause page doesn't download every clause's data.

Reads docs/data/clause-history.js (Convention drafting history) and docs/data/state-federal-clauses.js (matching state
provisions) and writes docs/data/clause-parts/<clause id>.js: (window.CLAUSE_PARTS=window.CLAUSE_PARTS||{})["<id>"]={h,s};
h and s keep the shape of the full files, cut down to the one clause, and are null when there is nothing.
build_clause_history.py and build_state_federal_clauses.py run it after they write. Run alone: python scripts/split_clause_data.py
Test: tests/clause-data.cjs
"""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs', 'data')


def load(name):
    s = open(os.path.join(DATA, name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def cut(cid, H, S):
    rows, near = H['c'].get(cid), S['clauses'].get(cid)
    h = {'src': H['src'], 'c': {cid: rows}} if rows else None
    s = None
    if near:
        states = {r['st'] for r in near}
        keys = {f"{r['st']}/{r['k']}" for r in near}
        s = {'built': S['built'], 'states': {k: v for k, v in S['states'].items() if k in states},
             'provisions': {k: v for k, v in S['provisions'].items() if k in keys}, 'clauses': {cid: near}}
    return {'h': h, 's': s}


def split():
    H, S = load('clause-history.js'), load('state-federal-clauses.js')
    ids = [c['id'] for c in load('constitution.js')['clauses']]
    lost = (set(H['c']) | set(S['clauses'])) - set(ids)
    if lost:
        raise SystemExit(f'not clauses of the Constitution: {sorted(lost)}')
    out = os.path.join(DATA, 'clause-parts')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f[:-3] not in ids:
            os.remove(os.path.join(out, f))
    size = 0
    for cid in ids:
        js = f'(window.CLAUSE_PARTS=window.CLAUSE_PARTS||{{}})[{json.dumps(cid)}]=' + json.dumps(cut(cid, H, S), ensure_ascii=False, separators=(',', ':')) + ';\n'
        size += len(js.encode('utf-8'))
        with open(os.path.join(out, cid + '.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(js)
    print(f'wrote {len(ids)} clause files ({size // 1024} KB)')


if __name__ == '__main__':
    split()
