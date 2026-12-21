"""Which doctrine pages list each article, for the "Doctrines" section on article pages.

Turns the doctrine pages' full article lists (docs/data/doctrine-lists/<id>.js, scripts/build_doctrines.py; no caps, so an
article past a doctrine page's first 300 still names the doctrine) around: for every article listed on a research doctrine
page (#/doctrines/<id>), the doctrines that list it and how the article got on each list. No new matching and no new text:
every row is copied from those lists.

How (bits, as in doctrine-lists): 1 on the doctrine's reading list (the Guide or Advanced reading lists, or assigned to the
doctrine by hand in articles.js "dj"), 2 the title names the doctrine, 4 the abstract names it (the article carries one of
the doctrine's topics).

Output: docs/data/art-doctrines/<x>.js, 16 one-line files, window.ART_DOC_<x> = {"<article id>": [[doctrine id, bits],
...], ...}, rows in doctrine-page order (reading lists first, then title, then abstract matches). An article goes to the
file named by the first hex digit of the FNV-1a hash of its id (the same hash as docs/data/art/, build_article_shards.py and
app.js articleShard), so the article page knows which file to ask for. Doctrine names come from docs/data/doctrines-index.js
at run time. Writes only files whose content changed.

Run from the repo root after build_doctrines.py:  python scripts/build_article_doctrines.py
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_article_shards import bucket   # noqa: E402

LISTS, OUT = 'docs/data/doctrine-lists', 'docs/data/art-doctrines'


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def build(lists=LISTS, out=OUT):
    per = {}
    for fn in sorted(os.listdir(lists)):
        if not fn.endswith('.js'):
            continue
        did = fn[:-3]
        for aid, bits in load_js(os.path.join(lists, fn))['a']:
            per.setdefault(aid, []).append([did, bits])
    for rows in per.values():
        rows.sort(key=lambda r: (0 if r[1] & 1 else 1 if r[1] & 2 else 2))   # stable: doctrine order within a kind
    shards = {format(i, 'x'): {} for i in range(16)}
    for aid, rows in per.items():
        shards[bucket(aid)[0]][aid] = rows
    os.makedirs(out, exist_ok=True)
    total = changed = 0
    for k, recs in shards.items():
        text = f'window.ART_DOC_{k}=' + json.dumps(dict(sorted(recs.items())), ensure_ascii=False, separators=(',', ':')) + ';\n'
        path = os.path.join(out, k + '.js')
        total += len(text.encode('utf-8'))
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
            changed += 1
    kinds = {b: sum(1 for rs in per.values() for r in rs if r[1] & b) for b in (1, 2, 4)}
    print(f'{len(per)} articles on doctrine pages; {sum(len(r) for r in per.values())} rows (reading list {kinds[1]}, '
          f'title {kinds[2]}, abstract {kinds[4]}); {total // 1024} KB in 16 files ({changed} changed)')
    return per


if __name__ == '__main__':
    build()
