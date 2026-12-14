#!/usr/bin/env python3
"""Build docs/data/circuit-cites/<reporter>.js: a reporter citation index for the court of appeals decisions in
docs/data/circuit-index, so the brief checker (app-research.js) can verify a cite like "598 F.3d 1115" and link it.

Each file sets window.CIRCUIT_CITES[<key>] = {f: [court-year file names], v: {volume: [[first page, file index, entry index], ...]}}.
Keys: f2d, f3d, f4th, fappx, fsupp2d, fsupp3d. Run after the circuit index changes:  python scripts/build_circuit_cites.py
"""
import json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
SRC = os.path.join(ROOT, 'data', 'circuit-index')
OUT = os.path.join(ROOT, 'data', 'circuit-cites')
CITE = re.compile(r'^(\d{1,4})\s+(.+?)\s+(\d{1,5})$')


def key(rep):
    k = re.sub(r"[\s.'’]", '', rep).lower()
    return {'fedappx': 'fappx'}.get(k, k)


KEYS = {'f2d', 'f3d', 'f4th', 'fappx', 'fsupp2d', 'fsupp3d'}


def entries(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'window\.CIRCUIT_IX\["([^"]+)"\]=', s)
    if not m:
        return None, []
    arr, _ = json.JSONDecoder().raw_decode(s[m.end():])
    return m.group(1), arr


def main():
    files, out = [], {k: {} for k in KEYS}
    for name in sorted(os.listdir(SRC)):
        if not name.endswith('.js'):
            continue
        fy, arr = entries(os.path.join(SRC, name))
        if not fy:
            continue
        fi = len(files)
        files.append(fy)
        for ei, e in enumerate(arr):
            m = CITE.match((e.get('c') or '').strip())
            if not m:
                continue
            k = key(m.group(2))
            if k in KEYS:
                out[k].setdefault(m.group(1), []).append([int(m.group(3)), fi, ei])
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for k, vols in out.items():
        for v in vols.values():
            v.sort()
        n = sum(len(v) for v in vols.values())
        total += n
        body = json.dumps({'f': files, 'v': vols}, separators=(',', ':'))
        path = os.path.join(OUT, k + '.js')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('window.CIRCUIT_CITES=window.CIRCUIT_CITES||{};window.CIRCUIT_CITES["%s"]=%s;\n' % (k, body))
        print('%s: %d cites, %d KB' % (k, n, os.path.getsize(path) // 1024))
    print('total', total, 'cites from', len(files), 'files')


if __name__ == '__main__':
    sys.exit(main())
