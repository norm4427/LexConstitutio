"""Repair two kinds of damage in the courts of appeals opinions: a bracketed letter misread by the scan ("[tjhe" for "[t]he",
"makfing]" is left alone unless the word says so) and a word cut in two by a line end ("intro duced").

Only where the letters leave one reading: the repaired string must be a known word and the damaged one must not be. Notes, links,
italics and page marks move with the text.

    python scripts/circuit_text_fix.py DIR [--write] [--show N]     DIR holds the reader files (circuit/op); prints counts and samples
"""
import collections
import glob
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ocr_repair import parts  # noqa: E402
from opinion_cleanup import apply_para, read_shard  # noqa: E402
from text_check import known, words  # noqa: E402
from word_spacing import PHRASE, rank  # noqa: E402

LETTER = re.compile(r"\[([A-Za-z])[jJlI1]([a-z]{2,})(?![a-z]*\])(?![A-Za-z])")
ENDING = re.compile(r"(?<![\[\w])([A-Za-z]{2,})[f\[]([a-z]{1,4})\](?!\w)")
TWO = re.compile(r"(?<![\w’'.\[\]-])([A-Za-z][a-z]+) (?=([a-z]{2,})(?![\w’'\[\]]))")


def edits(t):
    ed = []
    for m in LETTER.finditer(t):
        whole = (m[1] + m[2]).lower()
        if known(whole) and not known(t[m.start() + 1:m.end()].lower()) and (rank(whole) is not None):
            ed.append((m.start() + 2, m.start() + 3, ']', 'letter'))
    for m in ENDING.finditer(t):
        if t[m.start() + len(m[1])] == '[':
            continue
        whole = (m[1] + m[2]).lower()
        if known(whole) and not known((m[1] + 'f' + m[2]).lower()) and '[' not in LETTER.sub('', t[max(0, m.start() - 60):m.start()]).rsplit(']', 1)[-1]:
            k = m.start() + len(m[1])
            ed.append((k, k + 1, '[', 'ending'))
    for m in TWO.finditer(t):
        a, b = m[1], m[2]
        whole = (a + b).lower()
        # one of the pieces is no word at all, and the two together are a common one
        if len(whole) < 6 or whole not in words() or rank(whole) is None or rank(whole) >= 9000 or PHRASE.fullmatch(a + ' ' + b):
            continue
        if known(a.lower()) and known(b) or a[0].isupper() and known(b) and len(b) > 3:
            continue
        ed.append((m.end(1), m.start(2), '', 'two'))
    ed.sort()
    return [e for i, e in enumerate(ed) if not i or e[0] >= ed[i - 1][1]]


def fix(path, write):
    head, doc, _ = read_shard(path)
    out = []
    for _, _, p in parts(doc):
        ed = edits(p[0])
        if ed:
            for s, e, r, k in ed:
                a, b = p[0].rfind(' ', 0, max(0, s - (k == 'two'))) + 1, p[0].find(' ', e)
                b = len(p[0]) if b < 0 else b
                out.append((k, p[0][a:b], p[0][a:s] + r + p[0][e:b]))
            p[:] = apply_para(p, ed, [])
    if out and write:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(head + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
    return out


def _one(a):
    try:
        return fix(*a)
    except (ValueError, KeyError, IndexError) as e:
        return [('unreadable', a[0], str(e))]


def main():
    from multiprocessing import Pool
    d, write = sys.argv[1], '--write' in sys.argv
    show = int(sys.argv[sys.argv.index('--show') + 1]) if '--show' in sys.argv else 15
    files = glob.glob(os.path.join(d, '**', '*.js'), recursive=True)
    n, ex, changed = collections.Counter(), collections.defaultdict(list), 0
    with Pool() as pool:
        for out in pool.imap_unordered(_one, ((f, write) for f in files), chunksize=100):
            changed += bool(out)
            for k, a, b in out:
                n[k] += 1
                ex[k].append((a, b))
    print(len(files), 'files,', changed, 'changed', dict(n))
    random.seed(5)
    for k, v in ex.items():
        print(k, '; '.join(f'{a} -> {b}' for a, b in random.sample(v, min(show, len(v)))))


if __name__ == '__main__':
    main()
