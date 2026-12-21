"""Links from the Learning pages to the research doctrine pages that cover the same subject.

Each research doctrine page (#/doctrines/<id>, scripts/doctrine_taxonomy.py via build_doctrines.py) already names the
Beginner's Guide topics and Advanced doctrine sections it draws on, and links to them. This turns those lists around so the
Learning side can link back: an Advanced doctrine section (#/doctrine/<part>/<section>) shows "Research page: ..." under its
heading, and a Guide topic (#/guide/<id>) gets a "Research pages" panel. No new matching: every pair is copied from
docs/data/doctrines.js. Names and counts come from docs/data/doctrines-index.js at run time.

Output: docs/data/doctrine-learn.js, window.DOCTRINE_LEARN = {"a": {"<part>/<section>": [doctrine id, ...]},
"g": {"<guide topic>": [doctrine id, ...]}} (about 2 KB).

Run from the repo root after build_doctrines.py:  python scripts/build_doctrine_learn.py
"""
import json

SRC, OUT = 'docs/data/doctrines.js', 'docs/data/doctrine-learn.js'


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def build(src=SRC, out=OUT):
    D = load_js(src)
    a, g = {}, {}
    for d in D['d']:
        for x in d.get('adv') or []:
            a.setdefault(x[0], []).append(d['id'])
        for x in d.get('guide') or []:
            g.setdefault(x[0], []).append(d['id'])
    data = {'a': dict(sorted(a.items())), 'g': dict(sorted(g.items()))}
    text = 'window.DOCTRINE_LEARN=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print(f'{len(a)} Advanced doctrine sections and {len(g)} Guide topics linked to research doctrine pages; {len(text)} bytes')
    return data


if __name__ == '__main__':
    build()
