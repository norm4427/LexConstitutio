#!/usr/bin/env python3
"""The courts of appeals decisions citing each Supreme Court case, in small files a page can load alone.

Reads docs/data/circuit-sc-cites.js (build_circuits.py) and writes
  docs/data/circuit-sc/<00-ff>.js  window.CSC_xx = {case id: "ca6-2026:10983171,10865549;ca5-2023:9402896;..."}, newest first;
                                   the file is picked by the hash of the case id, as in caseShard() in docs/app.js
  docs/data/circuit-sc/shared.js   window.CSC_SHARED = "id id ...", the cases cited in two circuits or more (#/circuits/compare)
Run after the circuit index changes; scripts/circuit_refresh_build.sh and stamp.sh do.

    python scripts/build_circuit_sc.py
"""
import collections
import itertools
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'data')


def shard(i):   # as caseShard() in app.js
    h = 0x811c9dc5
    for ch in i:
        h = (h ^ ord(ch)) * 0x01000193 & 0xffffffff
    return '%02x' % (h % 256)


def pack(refs):
    return ';'.join(k + ':' + ','.join(str(r[1]) for r in g) for k, g in itertools.groupby(refs, key=lambda r: r[0]))


def write(name, text):
    path = os.path.join(ROOT, 'circuit-sc', name + '.js')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return 0
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return 1


def main():
    with open(os.path.join(ROOT, 'circuit-sc-cites.js'), encoding='utf-8') as f:
        cites = json.loads(f.read().split('=', 1)[1].rstrip().rstrip(';'))
    os.makedirs(os.path.join(ROOT, 'circuit-sc'), exist_ok=True)
    files = collections.defaultdict(dict)
    for i, refs in sorted(cites.items()):
        files[shard(i)][i] = pack(refs)
    n = sum(write(k, 'window.CSC_%s=%s;' % (k, json.dumps(files.get(k, {}), separators=(',', ':')))) for k in ('%02x' % x for x in range(256)))
    shared = [i for i, refs in sorted(cites.items()) if len({k.split('-')[0] for k, _ in refs}) > 1]
    n += write('shared', 'window.CSC_SHARED=%s;' % json.dumps(' '.join(shared)))
    print('circuit-sc: %d cases, %d in two circuits or more; %d files changed' % (len(cites), len(shared), n))


if __name__ == '__main__':
    main()
