"""Build static Atom feeds in docs/feeds/ (alerts without accounts or email: readers subscribe in any feed reader).

  new-articles.xml      the 60 newest articles in the index (the data file lists newest first)
  decided-cases.xml     the 60 most recently decided Supreme Court cases
  overruled.xml         the 40 most recent overrulings
  topic-<id>.xml        the 30 newest articles for each topic (29 topics + parents; about 10 KB each)
  author-<slug>.xml     the 30 newest articles by each author with at least 15 articles in the index (about 140 feeds; the other ~15,000
                        authors would be ~15,000 files, so they are not built; the slug is the site's author-page key, see author_slug)

Entries carry the article's or case's title, authors/citation and a link into the site (https://lexconstitutio.com/#/...).
No abstracts are copied into feeds (they belong to the journals). Entry ids are stable, so readers show only new items.
Run from the repo root after the data files are rebuilt:  python scripts/build_feeds.py
The feed list is written to docs/data/feeds.js (window.FEEDS) for the Data page.
"""
import datetime, json, os, re, sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://lexconstitutio.com/'
OUT = os.path.join(ROOT, 'docs', 'feeds')


def load_js(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def author_slug(name):
    k = re.sub(r'\s+', ' ', re.sub(r'[.,]', '', name.lower())).strip()   # same key as normName() in app.js
    return re.sub(r'[^a-z0-9]+', '-', k).strip('-')


AUTHOR_MIN = 15


def ts(d):
    return d + 'T12:00:00Z'


def feed(fid, title, subtitle, entries, updated):
    """entries: [(id, title, href, date 'YYYY-MM-DD', summary)]"""
    x = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
         f'<title>{escape(title)}</title>', f'<subtitle>{escape(subtitle)}</subtitle>',
         f'<id>tag:lexconstitutio.com,2026:{fid}</id>', f'<updated>{ts(updated)}</updated>',
         f'<link rel="self" type="application/atom+xml" href="{SITE}feeds/{fid}.xml"/>', f'<link rel="alternate" href="{SITE}"/>',
         '<author><name>Lex Constitutio</name></author>']
    for eid, t, href, d, summ in entries:
        x.append(f'<entry><title>{escape(t)}</title><id>tag:lexconstitutio.com,2026:{escape(eid)}</id><link href="{escape(SITE + href)}"/>'
                 f'<updated>{ts(d)}</updated><summary>{escape(summ)}</summary></entry>')
    x.append('</feed>')
    open(os.path.join(OUT, fid + '.xml'), 'w', encoding='utf-8', newline='\n').write('\n'.join(x) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.xml'):
            os.remove(os.path.join(OUT, f))
    D = load_js('../../site-data/articles/articles.js')
    arts, topics, journals = D['articles'], D['topics'], {j['id']: j['name'] for j in D['journals']}
    gen = D.get('generated') or datetime.date.today().isoformat()
    today = datetime.date.today().isoformat()

    def aentry(a):
        au = ', '.join(a.get('a') or []) or 'Author not listed'
        jr = journals.get(a['j'], '')
        d = f"{a['y']}-01-01" if a.get('y') and a['y'] < int(today[:4]) else gen
        return (a['id'], a['t'], '#/article/' + a['id'], d, f"{au}. {jr}{', ' + str(a['y']) if a.get('y') else ''}.")

    listing = []

    def add(fid, title, sub, entries, upd):
        feed(fid, title, sub, entries, upd)
        listing.append({'id': fid, 'title': title, 'n': len(entries)})

    add('new-articles', 'Lex Constitutio: new articles', 'The newest constitutional law articles added to the index.', [aentry(a) for a in arts[:60]], gen)
    byt = {}
    for a in arts:
        for t in a.get('tp') or []:
            byt.setdefault(t, []).append(a)
    for t in topics:
        xs = byt.get(t['id'], [])
        if t.get('parent') is None:  # a parent topic also gathers its children's articles
            kids = {k['id'] for k in topics if k.get('parent') == t['id']}
            xs = [a for a in arts if set(a.get('tp') or []) & (kids | {t['id']})]
        if xs:
            add('topic-' + t['id'], f"Lex Constitutio: {t['name']}", f"The newest articles on {t['name']}.", [aentry(a) for a in xs[:30]], gen)
    bya, names = {}, {}
    for a in arts:
        for n in a.get('a') or []:
            bya.setdefault(author_slug(n), []).append(a)
            names.setdefault(author_slug(n), n)
    for k, xs in sorted(bya.items()):
        if k and len(xs) >= AUTHOR_MIN:
            add('author-' + k, f'Lex Constitutio: articles by {names[k]}', f'The newest articles by {names[k]} in the index.', [aentry(a) for a in xs[:30]], gen)
    S = load_js('scotus.js')
    cases = sorted((c for c in S['cases'] if c.get('dec')), key=lambda c: c['dec'], reverse=True)[:60]
    add('decided-cases', 'Lex Constitutio: newly decided Supreme Court cases', 'The most recently decided Supreme Court cases.',
        [(c['id'], c['n'], '#/case/' + c['id'], c['dec'], f"Decided {c['dec']}" + (f"; {c['cit']}" if c.get('cit') else '') + '.') for c in cases], cases[0]['dec'] if cases else gen)
    O = load_js('overruled.js')
    pairs = sorted(O['pairs'], key=lambda p: p.get('y') or 0, reverse=True)[:40]
    ents = [('ov-' + (p['o'][0] or p['o'][1]) + '-' + (p['g'][0] or p['g'][1]), f"{p['g'][1]} overruled {p['o'][1]}" + (' in part' if p.get('p') else ''),
             '#/overruled?q=' + re.sub(r'\s+', '+', p['o'][1].split(' v. ')[0]), gen, f"{p['o'][1]} ({p['o'][2] or 'no citation'}) overruled by {p['g'][1]} ({p.get('y')}).") for p in pairs]
    add('overruled', 'Lex Constitutio: overruled precedents', 'The most recent Supreme Court overrulings.', ents, gen)
    open(os.path.join(ROOT, 'docs', 'data', 'feeds.js'), 'w', encoding='utf-8', newline='\n').write('window.FEEDS=' + json.dumps({'generated': today, 'feeds': listing}, separators=(',', ':')) + ';\n')
    print(f'{len(listing)} feeds written to docs/feeds/')
    # the follow feeds (doctrine-, journal-, clause-, circuit-splits) and the follow digest are rebuilt with them, since the
    # loop above clears docs/feeds/ (scripts/build_follow.py)
    try:
        import build_follow
        build_follow.main()
    except Exception as e:   # the main feeds are written; a follow rebuild failure shouldn't undo them
        print(f'build_follow.py failed: {e}')


if __name__ == '__main__':
    sys.exit(main())
