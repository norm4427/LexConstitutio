"""Build crawler-visible records, an HTML directory, sitemaps and robots.txt.

Serve doctrine and statute pages as static HTML. The Worker renders case and
article records from JSON shards. Both load the app at the original pathname.
Use --stubs only when replacing the Worker with static files.

Descriptions use public-domain text only (the Court's own holding on supremecourt.gov, or the U.S. Reports syllabus or
headnotes); cases without one get a plain description from the name, citation and year. Oyez text (CC BY-NC) and
AI-written summaries are never copied into these pages.

Cases and articles (some 70,000 pages) are not static files any more: their title, description and text go into 256
small files each, docs/data/seo/c/<xx>.json and docs/data/seo/a/<xx>.json (picked by the FNV-1a hash of the id, as in
build_case_shards.py), and the Cloudflare Worker in workers/seo/ builds each page from them when it is asked for,
answering with the app itself (no second load). Pass --stubs to write the old static case and article pages as well.

Writes only files whose content changed, and removes stubs for cases or doctrines no longer on the site.
Outputs: docs/case/**/index.html, docs/doctrines/, docs/statutes/, docs/article/ (*/index.html), docs/sitemap.xml (index) + docs/sitemaps/*.xml,
docs/robots.txt. Run from the repo root after build_case_index.py and the doctrine build:
    python scripts/build_seo.py
"""
import glob, html, json, os, re, sys

SITE = 'https://lexconstitutio.com'
DOCS = 'docs'
PD_BLOCKS = [('Holding', 'supremecourt.gov'), ('Syllabus', None), ('Headnotes', None)]   # public-domain sources only


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_assign(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('Object.assign(')
    j = s.index(',', i + 14)
    return json.loads(s[j + 1:s.rindex(')')])


def cut(t, n):
    t = re.sub(r'\s+', ' ', t or '').strip()
    return t if len(t) <= n else re.sub(r'\s+\S*$', '', t[:n - 1]) + '…'


def page(path, title, desc, route, body):
    e = html.escape
    url = f'{SITE}/{path}/'
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}">'
            f'<link rel="canonical" href="{e(url)}"><meta property="og:title" content="{e(title)}"><meta property="og:url" content="{e(url)}">'
            f'<link rel="icon" href="/img/favicon.svg" type="image/svg+xml">'
            f'<script src="/stub.js" data-route="{e(route)}"></script></head>'
            f'<body><main id="stub">{body}<p><a href="/{e(route)}">Open on Lex Constitutio</a></p></main></body></html>\n')


def write(path, text, keep):
    keep.add(os.path.normpath(path))
    try:
        if open(path, encoding='utf-8').read() == text:
            return 0
    except FileNotFoundError:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    return 1


def bucket(cid, n=256):
    """FNV-1a over the id's UTF-16 code units, modulo n, as two hex digits (workers/seo/worker.js does the same)."""
    h = 0x811c9dc5
    b = cid.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xffffffff
    return format(h % n, '02x')


def directory(groups, keep):
    """Give every record a stable, ordinary link within two hops of /browse/."""
    e = html.escape
    def emit(path, title, body):
        markup = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
                  '<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{e(title)} | Lex Constitutio</title>'
                  f'<link rel="canonical" href="{SITE}/{path}/">'
                  '<link rel="stylesheet" href="/browse.css"></head><body><main>'
                  '<nav><a href="/">Lex Constitutio</a> / <a href="/browse/">Browse the index</a></nav>'
                  f'<h1>{e(title)}</h1>{body}</main></body></html>\n')
        write(f'{DOCS}/{path}/index.html', markup, keep)

    sections = []
    for key, label, rows in groups:
        links = []
        rows.sort(key=lambda row: (row[1].casefold(), row[0]))
        for start in range(0, len(rows), 250):
            chunk = rows[start:start+250]
            number = start // 250 + 1
            path = f'browse/{key}/{number}'
            span = f'{cut(chunk[0][1], 36)} – {cut(chunk[-1][1], 36)}'
            links.append(f'<li><a href="/{path}/">{e(span)}</a></li>')
            items = ''.join(f'<li><a href="/{url}/">{e(name)}</a></li>' for url, name in chunk)
            pager = []
            if start:
                pager.append(f'<a href="/browse/{key}/{number-1}/">← Previous</a>')
            if start+250 < len(rows):
                pager.append(f'<a href="/browse/{key}/{number+1}/">Next →</a>')
            emit(path, f'{label} · {number}', f'<p>{e(span)}</p><ol start="{start+1}">{items}</ol><nav>{" · ".join(pager)}</nav>')
        sections.append(f'<section><h2>{label} ({len(rows):,})</h2><ol>{"".join(links)}</ol></section>')
    emit('browse', 'Browse the index', '<p>Choose an alphabetical range to open a list of records.</p>' + ''.join(sections))
    for p in glob.glob(f'{DOCS}/browse/*/*/index.html'):
        if os.path.normpath(p) not in keep:
            os.remove(p)


def main():
    e = html.escape
    stubs = '--stubs' in sys.argv
    seo = {'c': {format(i, '02x'): {} for i in range(256)}, 'a': {format(i, '02x'): {} for i in range(256)}}
    CI = load_js('docs/data/caseindex.js')
    sums = {}
    for p in glob.glob('docs/data/casesum/*.js'):
        sums.update(load_assign(p))
    keep, urls, changed = set(), {'cases': [], 'doctrines': [], 'statutes': [], 'articles': []}, 0

    case_names = {}
    for cid, name, cit, year, *_ in CI['n']:
        blocks = sums.get(cid) or []
        pd = None
        for lab, src in PD_BLOCKS:
            pd = next((b for b in blocks if b[0] == lab and (src is None or b[1] == src) and 'AI' not in b[1]), None)
            if pd:
                break
        when = f' ({year})' if year else ''
        title = f'{name}, {cit}{when}' if cit else f'{name}{when}'
        case_names[cid] = title
        lead = f'{name}, {cit + ", " if cit else ""}a Supreme Court decision{" of " + str(year) if year else ""}.'
        desc = cut(pd[2], 155) if pd else cut(lead + ' Summary, opinion text, citing decisions and related scholarship.', 155)
        body = (f'<h1>{e(name)}</h1><p>Supreme Court of the United States{", " + e(cit) if cit else ""}{", " + str(year) if year else ""}.</p>'
                + (f'<p>{e(cut(pd[2], 400))}</p><p><small>{e(pd[0])}: {e(pd[1])}, public domain.</small></p>' if pd else ''))
        path = f'case/{cid}'
        seo['c'][bucket(cid)][cid] = [title + ' | Lex Constitutio', desc, body]
        if stubs:
            changed += write(f'{DOCS}/{path}/index.html', page(path, title + ' | Lex Constitutio', desc, f'#/case/{cid}', body), keep)
        urls['cases'].append(path)

    def related(ids):
        links = [f'<li><a href="/case/{cid}/">{e(case_names[cid])}</a></li>'
                 for cid in ids if cid in case_names][:12]
        return '<h2>Related Supreme Court cases</h2><ul>' + ''.join(links) + '</ul>' if links else ''

    details = {d['id']: d for d in load_js('docs/data/doctrines.js')['d']}
    D = load_js('docs/data/doctrines-index.js')
    for did, name, _g, _desc, ncases, narts, *_ in D["d"]:
        desc = f'{name}: the leading Supreme Court cases ({ncases:,}) and law review articles ({narts:,}) on this doctrine, with its timeline and camps.'
        body = f'<h1>{e(name)}</h1><p>{ncases:,} Supreme Court cases and {narts:,} law review articles.</p>'
        body += f'<p>{e(_desc)}</p>' + related(row[0] for row in details[did]['cases'])
        path = f'doctrines/{did}'
        changed += write(f'{DOCS}/{path}/index.html', page(path, f'{name} | Lex Constitutio', desc, f'#/doctrines/{did}', body), keep)
        urls['doctrines'].append(path)

    ST = load_js('docs/data/statutes.js')
    for st in ST['statutes']:
        n = len(st.get('cases') or [])
        desc = f'{st["n"]}: what it provides, a link to its text, and the {n:,} Supreme Court case{"" if n == 1 else "s"} on this site that turned on it.'
        body = f'<h1>{e(st["n"])}</h1><p>A federal statute, with {n:,} Supreme Court case{"" if n == 1 else "s"} that interpreted or reviewed it.</p>'
        source = st.get('link') or {}
        if (source.get('url') or '').startswith('https://'):
            body += f'<p><a href="{e(source["url"])}">{e(source.get("label") or "Read the statute")}</a></p>'
        body += related(st.get('cases') or [])
        path = f'statutes/{st["id"]}'
        changed += write(f'{DOCS}/{path}/index.html', page(path, f'{st["n"]} | Lex Constitutio', desc, f'#/statutes/{st["id"]}', body), keep)
        urls['statutes'].append(path)

    # articles: title, authors, journal and year only (abstracts belong to their publishers)
    A = load_js('site-data/articles/articles.js')
    jname = {j['id']: j['name'] for j in A['journals']}
    for a in A['articles']:
        au = a.get('a') or []
        who = ', '.join(au[:3]) + (' et al.' if len(au) > 3 else '')
        j = jname.get(a.get('j'), '')
        where = ' '.join(x for x in (f'{a["v"]} {j}' if a.get('v') and j else j, f'{a["fp"]}' if a.get('fp') and a.get('v') and j else '') if x)
        yr = f' ({a["y"]})' if a.get('y') else ''
        cite = f'{where}{yr}'.strip()
        title = cut(a['t'], 90) + (f', {who.split(",")[0]}' if who else '')
        desc = cut(f'{a["t"]}{", by " + who if who else ""}{", " + cite if cite else ""}. Abstract, free copies, citations and related cases.', 155)
        body = f'<h1>{e(a["t"])}</h1>' + (f'<p>{e(who)}</p>' if who else '') + (f'<p>{e(cite)}</p>' if cite else '')
        path = f'article/{a["id"]}'
        seo['a'][bucket(a['id'])][a['id']] = [f'{title} | Lex Constitutio', desc, body]
        if stubs:
            changed += write(f'{DOCS}/{path}/index.html', page(path, f'{title} | Lex Constitutio', desc, f'#/article/{a["id"]}', body), keep)
        urls['articles'].append(path)

    directory([
        ('doctrines', 'Constitutional doctrines', [('doctrines/' + d[0], d[1]) for d in D['d']]),
        ('statutes', 'Federal statutes', [('statutes/' + st['id'], st['n']) for st in ST['statutes']]),
        ('cases', 'Supreme Court cases', [('case/' + cid, title) for cid, title in case_names.items()]),
        ('articles', 'Law review articles', [('article/' + a['id'], a['t']) for a in A['articles']])
    ], keep)
    for kind, shards in seo.items():
        os.makedirs(f'{DOCS}/data/seo/{kind}', exist_ok=True)
        for k, recs in shards.items():
            changed += write(f'{DOCS}/data/seo/{kind}/{k}.json', json.dumps(dict(sorted(recs.items())), ensure_ascii=False, separators=(',', ':')) + '\n', keep)

    removed = 0
    for root in ('case', 'doctrines', 'statutes', 'article'):
        for p in glob.glob(f'{DOCS}/{root}/**/index.html', recursive=True):
            if os.path.normpath(p) not in keep:
                os.remove(p)
                removed += 1

    # sitemaps: at most 50,000 URLs a file
    os.makedirs(f'{DOCS}/sitemaps', exist_ok=True)
    files = []
    head = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    main_urls = [f'{SITE}/', f'{SITE}/browse/']
    for kind, paths in urls.items():
        allu = (main_urls if kind == 'doctrines' else []) + [f'{SITE}/{p}/' for p in paths]
        for k in range(0, len(allu), 45000):
            fn = f'sitemaps/{kind}-{k // 45000 + 1}.xml'
            text = head + ''.join(f'<url><loc>{html.escape(u)}</loc></url>\n' for u in allu[k:k + 45000]) + '</urlset>\n'
            write(f'{DOCS}/{fn}', text, keep)
            files.append(fn)
    for p in glob.glob(f'{DOCS}/sitemaps/*.xml'):
        if os.path.normpath(p) not in keep:
            os.remove(p)
    idx = ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + ''.join(f'<sitemap><loc>{SITE}/{f}</loc></sitemap>\n' for f in files) + '</sitemapindex>\n')
    write(f'{DOCS}/sitemap.xml', idx, keep)
    write(f'{DOCS}/robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n', keep)
    print('stubs: ' + ', '.join(f'{len(v)} {k}' for k, v in urls.items()) + f'; {changed} written, {removed} removed; sitemaps: {len(files)}')


if __name__ == '__main__':
    main()
