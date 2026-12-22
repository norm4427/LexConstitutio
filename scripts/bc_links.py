"""Boston College's law journals left lawdigitalcommons.bc.edu, and every old article link there now opens the new
repository's home page. This gives each such link the article's current page (bclawreview.bc.edu or lira.bc.edu), or, where no sure match is
known, a Google Scholar search for its title (an article page then hides its "View at" button).

data/bc_links.tsv holds the sure matches: the article's id (or, for a web link on a case page, its old address), its
page and its title as listed there, which was compared with ours by hand. A long listed title may be cut short. The pages were found with an ordinary web search: robots.txt on bclawreview.bc.edu and
lira.bc.edu bars automated readers, so never fetch either site from a script.

merge_new.py and build_media.py call this, so a rebuild can't bring an old link back. By hand, from the repo root:
    python scripts/bc_links.py        # then stamp.sh and build_downloads.py
"""
import glob, json, os, re, urllib.parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = re.compile(r'^https?://lawdigitalcommons\.bc\.edu/(.*)$')


def pages():
    with open(os.path.join(HERE, 'data', 'bc_links.tsv'), encoding='utf-8') as f:
        return {k: u for k, u, _ in (line.rstrip('\n').split('\t') for line in list(f)[1:])}


def new_link(old, key, title, author='', known=None):
    """The address to use instead of `old`; `old` itself when it isn't one of the dead links."""
    m = OLD.match(old or '')
    if not m:
        return old
    known = pages() if known is None else known
    last = author.split()[-1:]
    return known.get(key) or known.get(m[1]) or 'https://scholar.google.com/scholar?q=' + urllib.parse.quote(' '.join([f'"{title}"', *last]))


def fix_articles(arts):
    """Returns how many links now open the article's page, and how many a search."""
    known, n = pages(), [0, 0]
    for a in arts:
        u = new_link(a.get('u'), a['id'], a['t'], (a.get('a') or [''])[0], known)
        if u != a.get('u'):
            a['u'] = u
            n['scholar.google.' in u] += 1
    return tuple(n)


def fix_web(cases):
    """The same for the web links of the case pages' "In the media" tab."""
    known, n = pages(), 0
    for m in cases:
        for x in m.get('web', []):
            u = new_link(x['u'], None, x['t'], '', known)
            if u != x['u']:
                x['u'], x['o'] = u, 'Boston College Law Review' if 'lawdigitalcommons' in x.get('o', '') else x.get('o', '')
                n += 1
    return n


def main():
    path = 'site-data/articles/articles.js'
    s = open(path, encoding='utf-8', newline='').read()
    k = s.index('=') + 1
    d, end = json.JSONDecoder().raw_decode(s, k + len(s[k:]) - len(s[k:].lstrip()))
    n = fix_articles(d['articles'])
    if any(n):
        open(path, 'w', encoding='utf-8', newline='').write(s[:k] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(f'articles: {n[0]} links to the article, {n[1]} to a title search')
    done, start = 0, 'window.MEDIA=window.MEDIA||{};Object.assign(window.MEDIA,'
    for f in glob.glob('docs/data/media/*.js'):
        s = open(f, encoding='utf-8', newline='').read()
        if '//lawdigitalcommons.bc.edu/' not in s or not s.startswith(start):
            continue
        d, end = json.JSONDecoder().raw_decode(s, len(start))
        done += fix_web(d.values())
        open(f, 'w', encoding='utf-8', newline='').write(start + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(f'case pages: {done} web links')


if __name__ == '__main__':
    main()
