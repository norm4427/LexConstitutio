"""Article links whose PDF turned out to be a different article: the journal's own site serves the wrong file (Virginia named its
files by first page alone, so one volume's page 301 replaced another's). data/pdf_fixes.tsv lists each one, with the right copy
where its title and author were read and agree, or nothing, which removes the link. Found by comparing the title with the
first pages of the files article_copies.py downloaded.

merge_new.py calls this, so a rebuild can't bring a wrong link back. By hand, from the repo root:
    python scripts/pdf_links.py        # then stamp.sh
"""
import json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fix_articles(arts):
    """Returns how many links were changed."""
    with open(os.path.join(HERE, 'data', 'pdf_fixes.tsv'), encoding='utf-8') as f:
        rows = {r[0]: r for r in (l.rstrip('\n').split('\t') for l in list(f)[1:])}
    n = 0
    for a in arts:
        r = rows.get(a['id'])
        if not r:
            continue
        for k in ('pdf', 'oa'):
            if a.get(k) == r[1]:
                del a[k]
                if k == 'oa':
                    a.pop('oav', None)
                if r[3]:
                    a[r[2]] = r[3]
                    if r[2] == 'oa':
                        a['oav'] = 'publishedVersion'
                n += 1
                break
    return n


def main():
    path = 'site-data/articles/articles.js'
    s = open(path, encoding='utf-8', newline='').read()
    k = s.index('=') + 1
    d, end = json.JSONDecoder().raw_decode(s, k + len(s[k:]) - len(s[k:].lstrip()))
    n = fix_articles(d['articles'])
    if n:
        open(path, 'w', encoding='utf-8', newline='').write(s[:k] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(n, 'wrong PDF links fixed')


if __name__ == '__main__':
    main()
