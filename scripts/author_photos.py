"""Find portrait photos for author pages from Wikipedia / Wikimedia Commons (free licences only). Resumable; cache data/raw/authors/photos.json.

For each site author with 2+ articles (or already carrying an OpenAlex ID), look up the English Wikipedia article titled with their
name (full canonical name, then "First Last" without middle names/suffix; redirects followed). The page is accepted only when
  * it is not a disambiguation page,
  * its Wikidata short description is about a lawyer/legal academic/judge/official (law, legal, jurist, judge, attorney, lawyer,
    justice, solicitor, constitutional, political scientist, ...), so a same-name person in another field is skipped, and
  * the lead image is a Wikimedia Commons file under a free licence (CC BY / CC BY-SA / CC0 / public domain), whose artist,
    licence and file page are recorded for the credit line.
Non-free (fair-use) images live only on English Wikipedia and are never used. Images are hot-linked from upload.wikimedia.org.
Names are tried once and recorded either way, so each run only looks up new authors; re-run daily (media_daily.ps1 does).
Run from the repo root:  python scripts/author_photos.py [--retry] [--max-minutes N]   then   python scripts/build_authors.py
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, html, datetime

CACHE = 'data/raw/authors/photos.json'
UA = {'User-Agent': 'LexConstitutio/1.0 (static law-review index; author photos from Wikipedia)'}
LEGAL = re.compile(r'\b(law|legal|jurist|judge|attorney|lawyer|justice|solicitor|constitutional|barrister|advocate|political scientist|public defender|prosecutor|clerk|dean)\b', re.I)
FREE = re.compile(r'^(CC[ -]BY|CC0|Public domain|PD|Attribution|No restrictions|GFDL.*CC|Copyrighted free use)', re.I)
SUFFIX = re.compile(r',?\s+(Jr|Sr|II|III|IV)\.?$', re.I)


def api(host, params):
    url = f'https://{host}/w/api.php?' + urllib.parse.urlencode(dict(params, format='json', formatversion=2))
    for n in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = min(float(e.headers.get('Retry-After') or 0) or 30 * (n + 1), 300) if e.code == 429 else 5 * (n + 1)
            print('  api error:', e, f'(waiting {wait:.0f}s)', flush=True); time.sleep(wait)
        except Exception as e:
            print('  api error:', e, flush=True); time.sleep(5 * (n + 1))
    return None


def variants(name):
    n = SUFFIX.sub('', name).strip()
    toks = n.split()
    out = [n]
    if len(toks) > 2:
        out.append(f'{toks[0]} {toks[-1]}')
    return out


def main():
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    arts = json.loads(s[s.index('{'):s.rindex('}') + 1])['articles']
    cnt, canon = {}, {}
    for a in arts:
        for n in a.get('a') or []:
            k = re.sub(r'\s+', ' ', n.lower().replace('.', '').replace(',', '')).strip()
            cnt[k] = cnt.get(k, 0) + 1
            canon[k] = n
    info = {}
    if os.path.exists('docs/data/author-info.js'):
        t = open('docs/data/author-info.js', encoding='utf-8').read()
        info = json.loads(t[t.index('{'):t.rindex('}') + 1])
    todo = [k for k in cnt if (cnt[k] >= 2 or 'o' in info.get(k, {})) and (k not in cache or ('--retry' in sys.argv and not cache[k]))
            and len(canon[k].split()) >= 2 and not re.search(r'\b(review|editors?|board|university|school|committee)\b', canon[k], re.I)]
    todo.sort(key=lambda k: -cnt[k])                       # prolific authors first
    cap = float(sys.argv[sys.argv.index('--max-minutes') + 1]) * 60 if '--max-minutes' in sys.argv else None
    t0 = time.time()
    print(f'{len(todo)} authors to look up', flush=True)
    for i in range(0, len(todo), 25):
        if cap and time.time() - t0 > cap:
            print('time cap reached; resumes next run', flush=True)
            break
        batch = todo[i:i + 25]
        titles = {}
        for k in batch:
            for v in variants(canon[k]):
                titles.setdefault(v, []).append(k)
        r = api('en.wikipedia.org', {'action': 'query', 'redirects': 1, 'titles': '|'.join(titles), 'prop': 'pageimages|description|pageprops',
                                     'piprop': 'thumbnail|name', 'pithumbsize': 300, 'ppprop': 'disambiguation'})
        if not r:
            print('request failed; stopping', flush=True)
            break
        q = r['query']
        fwd = {}
        for x in q.get('normalized', []):
            fwd[x['from']] = x['to']
        for x in q.get('redirects', []):
            fwd[x['from']] = x['to']
        pages = {p['title']: p for p in q.get('pages', []) if not p.get('missing')}
        found = {}                                           # author key -> page (first variant that qualifies)
        for v, ks in titles.items():
            t = v
            for _ in range(3):
                t = fwd.get(t, t)
            p = pages.get(t)
            if not p or 'pageprops' in p or not p.get('thumbnail') or not p.get('pageimage'):
                continue
            if not LEGAL.search(p.get('description') or ''):
                continue
            for k in ks:
                found.setdefault(k, (p, v))
        files = sorted({p['pageimage'] for p, _ in found.values()})
        meta = {}
        if files:
            c = api('commons.wikimedia.org', {'action': 'query', 'titles': '|'.join('File:' + f for f in files), 'prop': 'imageinfo', 'iiprop': 'extmetadata|url'})
            for p in (c or {}).get('query', {}).get('pages', []):
                if p.get('missing') or not p.get('imageinfo'):
                    continue
                m = p['imageinfo'][0].get('extmetadata') or {}
                lic = (m.get('LicenseShortName') or {}).get('value', '')
                art = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', (m.get('Artist') or {}).get('value', '')))).strip()
                if FREE.match(lic):
                    meta[p['title'].split(':', 1)[1].replace(' ', '_')] = {'l': lic, 'a': art[:120], 'f': p['imageinfo'][0].get('descriptionurl')}
        for k in batch:
            hit = found.get(k)
            if hit and hit[0]['pageimage'].replace(' ', '_') in meta:
                p = hit[0]
                m = meta[p['pageimage'].replace(' ', '_')]
                cache[k] = {'u': p['thumbnail']['source'], 'w': p['thumbnail']['width'], 'h': p['thumbnail']['height'], 'wp': p['title'], 'd': p.get('description'), **m}
            else:
                cache[k] = None
        if (i // 25) % 10 == 0:
            print(f'  {i + len(batch)}/{len(todo)}; {sum(1 for v in cache.values() if v)} photos', flush=True)
            json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
        time.sleep(3)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'{sum(1 for v in cache.values() if v)} photos of {len(cache)} authors looked up')


if __name__ == '__main__':
    main()
