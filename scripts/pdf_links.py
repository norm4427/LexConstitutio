"""Article links whose PDF turned out to be a different article: the journal's own site serves the wrong file (Virginia named its
files by first page alone, so one volume's page 301 replaced another's). data/pdf_fixes.tsv lists each one, with the right copy
where its title and author were read and agree, or nothing, which removes the link. Found by comparing the title with the
first pages of the files article_copies.py downloaded.

The University of Pennsylvania's old addresses (PENN below) now open its archive's
search page or an error. data/penn_links.tsv gives each article's page in the new archive, matched by title and checked against
the author and citation shown there; an old link with no page listed is removed when the article has another. For the web links on case pages the first column is the old address; with no page listed they open a Google Scholar
title search, or go when they have no title.

merge_new.py and build_media.py call this, so a rebuild can't bring a wrong link back. By hand, from the repo root:
    python scripts/pdf_links.py        # then stamp.sh
"""
import glob, json, os, re, urllib.parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENN = re.compile(r'^https?://(scholarship\.law\.upenn\.edu/|(www\.)?law\.upenn\.edu/journals/)')


def penn_pages():
    """Article id, or a case page link's old address: the page in Penn's new archive."""
    with open(os.path.join(HERE, 'data', 'penn_links.tsv'), encoding='utf-8') as f:
        return dict(line.rstrip('\n').split('\t') for line in list(f)[1:])


def fix_web(cases):
    """Old Penn addresses among the web links of the case pages' "In the media" tab. Returns how many were changed."""
    page, n = penn_pages(), 0
    for m in cases:
        for x in list(m.get('web', [])):
            if not PENN.match(x['u']):
                continue
            n += 1
            if x['u'] in page:
                x['u'] = page[x['u']]
            elif 'upenn.edu/' in x['t']:
                m['web'].remove(x)
            else:
                x['u'] = 'https://scholar.google.com/scholar?q=' + urllib.parse.quote('"' + x['t'] + '"')
    return n


def fix_penn(arts):
    page, n = penn_pages(), 0
    for a in arts:
        old = [k for k in ('u', 'pdf', 'oa') if PENN.match(a.get(k) or '')]
        new = page.get(a['id'])
        if new and 'u' in old:
            a['u'] = new
        for k in ('pdf', 'oa'):
            if k in old:
                del a[k]
        if new and 'u' not in old and old:             # the archive's page shows the article in its own reader: a free copy, not a PDF
            a['oa'] = new
            a.setdefault('oav', 'publishedVersion')
        elif 'oa' in old:
            a.pop('oav', None)
        n += bool(old)
    return n


def fix_articles(arts):
    """Returns how many articles' links were changed."""
    with open(os.path.join(HERE, 'data', 'pdf_fixes.tsv'), encoding='utf-8') as f:
        rows = {r[0]: r for r in (l.rstrip('\n').split('\t') for l in list(f)[1:])}
    n = fix_penn(arts)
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
    print(n, 'articles with a wrong or dead link fixed')
    done, start = 0, 'window.MEDIA=window.MEDIA||{};Object.assign(window.MEDIA,'
    for f in glob.glob('docs/data/media/*.js'):
        s = open(f, encoding='utf-8', newline='').read()
        if 'law.upenn.edu/' not in s or not s.startswith(start):
            continue
        d, end = json.JSONDecoder().raw_decode(s, len(start))
        n = fix_web(d.values())
        if n:
            done += n
            open(f, 'w', encoding='utf-8', newline='').write(start + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(f'case pages: {done} web links')


if __name__ == '__main__':
    main()
