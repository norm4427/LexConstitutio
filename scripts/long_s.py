"""The 1790s opinions (2 and 3 U.S., Dallas's Reports) were printed with the long s and joined ct and st, which the scans read as other
letters: "fubjedt" for "subject", "ihall" for "shall", "Conjlitution" for "Constitution". This reads those letters back.

A word is changed only when it is no word as it stands and the substitutions below, fewest first, lead to one ordinary word. A real word
("fame", "found") changes only when the words on both sides call for the other reading in the Court's own usage. Latin and French passages
are left alone.

    python scripts/long_s.py [DIR ...] [--write] [--context]     default docs/data/op data/raw/op_r2; without --write counts and samples only
--context saves the usage counts that decide real words (they come from ocr_repair.py's large local table) to data/ocr/long_s_context.json,
so that the Actions run decides the same way.
"""
import collections
import glob
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocr_repair as R  # noqa: E402
from opinion_cleanup import apply_para, read_shard  # noqa: E402
from text_check import FOREIGN, words  # noqa: E402
from word_spacing import rank  # noqa: E402

VOLUMES = ('2', '3')
SWAPS = (('f', 's'), ('dt', 'ct'), ('ft', 'ct'), ('dl', 'ct'), ('jl', 'st'), ('jh', 'sh'), ('ih', 'sh'), ('ff', 'ss'), ('fl', 'ss'), ('fl', 'sl'),
         ('fe', 'sc'), ('lt', 'st'), ('il', 'st'), ('j', 's'))
WORD = re.compile(r"(?<![\w’'-])[A-Za-z]{2,}(?![\w’'])")
SKIP = {'ihe', 'ft', 'fa', 'fe', 'fu', 'fc', 'jl', 'jh', 'ih', 'il', 'ef', 'if', 'of', 'mr', 'ch', 'fait', 'fur', 'jur', 'ift'}
CONTEXT = 'data/ocr/long_s_context.json'
_C, _F = {}, {}


def fits(a, w, b):
    """how often the Court's opinions have w after a, and before b"""
    if not _F and not os.path.exists(R.NGRAMS):
        _F.update(json.load(open(CONTEXT, encoding='utf-8')))
    k = f'{a} {w} {b}'
    if k not in _F:
        _F[k] = R.fits(a, w, b)
    return _F[k]


def readings(w):
    out, front = {w: 0}, [w]
    for _ in range(4):
        nx = []
        for x in front:
            for a, b in SWAPS:
                i = x.find(a)
                while i >= 0:
                    y = x[:i] + b + x[i + len(a):]
                    if y not in out:
                        out[y] = out[x] + 1
                        nx.append(y)
                    i = x.find(a, i + 1)
        front = nx[:4000]
    return out


def read(w):
    """the ordinary word that the letters stand for, or None"""
    if w not in _C:
        _C[w] = None
        l = w.lower()
        if l in SKIP or w.isupper() or l in words() and l not in R.MISREAD or not re.search('f|dt|dl|ih|j|lt|il', l):
            return None
        c = []
        for x, n in readings(l).items():
            r = rank(x) if n and x in words() else None
            if r is not None and (r < 1e6 or len(x) > 6):
                c.append((n, r, x))
        c.sort()
        best = [x for x in c if x[0] == c[0][0]]
        if best and (len(best) == 1 or best[0][1] * 8 + 40 <= best[1][1]):
            _C[w] = best[0][2].capitalize() if w[0].isupper() else best[0][2]
    return _C[w]


def edits(t):
    if len(FOREIGN.findall(t.lower())) >= max(3, len(t.split()) / 12):
        return []
    ms = list(WORD.finditer(t))
    now = [read(m.group(0)) or m.group(0) for m in ms]
    ed = []
    for i, m in enumerate(ms):
        w, new = m.group(0), now[i]
        if new == w and w.islower() and 'f' in w and len(w) > 2 and 0 < i < len(ms) - 1 and w in words():
            for x in {w[:k] + 's' + w[k + 1:] for k, c in enumerate(w) if c == 'f'}:
                if x in words():
                    a, b = now[i - 1].lower(), now[i + 1].lower()
                    n1, n2 = fits(a, x, b)
                    o1, o2 = fits(a, w, b)
                    if min(n1, n2) >= 10 and max(o1, o2) * 10 <= max(n1, n2) and min(o1, o2) * 20 <= min(n1, n2):
                        new = x
        if new != w:
            ed.append((m.start(), m.end(), new, 'long s'))
    return ed


def main():
    dirs = [a for a in sys.argv[1:] if not a.startswith('-')] or ['docs/data/op', 'data/raw/op_r2']
    n, ex, files = collections.Counter(), collections.Counter(), 0
    for d in dirs:
        for path in glob.glob(d + '/*.js'):
            with open(path, encoding='utf-8') as f:
                m = re.search(r'"cite":"(\d+) U\.S\. ', f.read(400))
            if not m or m[1] not in VOLUMES:
                continue
            head, doc, _ = read_shard(path)
            k = 0
            for _, _, p in R.parts(doc):
                ed = edits(p[0])
                for s, e, r, _ in ed:
                    ex[(p[0][s:e], r)] += 1
                k += len(ed)
                if ed:
                    p[:] = apply_para(p, ed, [])
            n['words'] += k
            files += bool(k)
            if k and '--write' in sys.argv:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(head + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
    if '--context' in sys.argv and os.path.exists(R.NGRAMS):
        with open(CONTEXT, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({k: v for k, v in sorted(_F.items()) if any(v)}, f, ensure_ascii=False, separators=(',', ':'))
    print(files, 'opinions,', n['words'], 'words read again')
    random.seed(3)
    print(' '.join(f'{a}>{b}' for a, b in random.sample(sorted(ex), min(60, len(ex)))))
    real = [(a, b, c) for (a, b), c in ex.items() if a in words()]
    print('real words:', ' '.join(f'{a}>{b}:{c}' for a, b, c in real))


if __name__ == '__main__':
    main()
