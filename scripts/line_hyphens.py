"""Join words that a line end cut in the opinions read from the Court's own PDFs ("Hum-phrey's", "Con-gress").

    python scripts/line_hyphens.py DIR [--write] [--show]

Those PDFs mark most line-end hyphens as such, but a few look like any other hyphen. A word is joined only when the same opinions spell it whole at
least three times, and over four times as often as with the hyphen, and when the site's other opinions do not use the hyphenated form as a word of its
own ("machine-gun", "non-citizen", "class-wide", "on-line" stay). Notes, page marks and links move with the text. Safe to run twice.
build_opinions_slip.py runs it on every new opinion.
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opinion_cleanup import read_shard  # noqa: E402
import ocr_repair as R  # noqa: E402

CUT = re.compile(r"(?<![A-Za-z-])([A-Za-z]{2,})-([a-z]{2,})(?![A-Za-z-])")
PRINT = ('preliminary print', 'bound volume')


def fix(d):
    """join the cut words of one opinion file; returns [(cut, joined)]"""
    from build_opinions_slip import hyphens, vocab
    H, V = hyphens(), vocab()
    text = ' '.join(p[0] for _, _, p in R.parts(d))
    whole, cut = collections.Counter(re.findall(r'[A-Za-z]+', text)), collections.Counter(m.group() for m in CUT.finditer(text))
    done = []
    for _, _, p in R.parts(d):
        ed = []
        for m in CUT.finditer(p[0]):
            j = m[1] + m[2]
            if whole[j] < 3 or whole[j] <= 4 * cut[m.group()]:
                continue
            if m[1].lower() in ('non', 'anti', 'sub', 'co', 'on') or H.get(m.group().lower(), 0) * 200 > V.get(j, 0) + V.get(j.lower(), 0):
                continue
            ed.append((m.end(1), m.start(2), '', 'hyphen'))
            done.append((m.group(), j))
        if ed:
            p[:] = R.apply_para(p, ed, [])
    return done


def main():
    n, files = collections.Counter(), 0
    for f in sorted(glob.glob(sys.argv[1] + '/*.js')):
        with open(f, encoding='utf-8') as r:
            if not any(x in r.read(400) for x in PRINT):
                continue
        head, d, whole = read_shard(f)
        done = fix(d)
        if done:
            files += 1
            n.update(done)
            if '--write' in sys.argv:
                with open(f, 'w', encoding='utf-8', newline='') as w:
                    w.write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + whole[len(whole.rstrip().rstrip(';')):])
    print(sum(n.values()), 'cut words joined in', files, 'opinions', '' if '--write' in sys.argv else '(nothing written)')
    if '--show' in sys.argv:
        print(', '.join(f'{a} {c}' for (a, _), c in sorted(n.items())))


if __name__ == '__main__':
    main()
