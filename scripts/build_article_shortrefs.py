"""Titles, authors and citation counts of just the articles a page lists, so it needn't download all 59,000 (3 MB):

  docs/data/doctrine-arts/<doctrine>.js   ARTICLE_SUB["d/<doctrine>"]: the articles a doctrine page opens with (doctrines.js)
  docs/data/op-articles.js                ARTICLE_SUB["op"]: the articles cited in the Supreme Court opinions on the site
                                          (data/op_article_ids.json, kept by build_cited_together.py)

Rows are copied unchanged from docs/data/article-refs.js. Writes only files whose content changed. scripts/stamp.sh runs it
(not with "code"):
    python scripts/build_article_shortrefs.py
"""
import glob, json, os

DATA, OUT = 'docs/data', 'docs/data/doctrine-arts'


def load(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    return json.JSONDecoder().raw_decode(s, s.index('=') + 1)[0]


def write(path, key, rows):
    text = f'(window.ARTICLE_SUB=window.ARTICLE_SUB||{{}})[{json.dumps(key)}]=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';\n'
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return 0
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return 1


def main():
    keep = ('id', 't', 'y', 'j', 'c', 'rv', 'a')
    refs = {a['id']: {k: a[k] for k in keep if k in a} for a in load(f'{DATA}/article-refs.js')}
    os.makedirs(OUT, exist_ok=True)
    docs, changed = load(f'{DATA}/doctrines.js')['d'], 0
    for d in docs:
        ids = dict.fromkeys([*d['articles'], *(d.get('lab') or {}).get('a', {}), *(d.get('method') or {})])
        changed += write(f"{OUT}/{d['id']}.js", 'd/' + d['id'], [refs[i] for i in ids if i in refs])
    names = {d['id'] for d in docs}
    for f in glob.glob(OUT + '/*.js'):
        if os.path.basename(f)[:-3] not in names:
            os.remove(f)
    with open('data/op_article_ids.json', encoding='utf-8') as f:
        ids = json.load(f)
    changed += write(f'{DATA}/op-articles.js', 'op', [refs[i] for i in ids if i in refs])
    print(f'short article lists: {len(docs)} doctrines, {len(ids)} articles cited in opinions; {changed} files changed')


if __name__ == '__main__':
    main()
