"""Step 2: resolve the law review citations found by case_cites.py to real articles.
Unique (journal, volume, first page) triples that are not in the site's index are looked up in Crossref (the printed text
before the citation + the citation itself as a bibliographic query). A hit is accepted only if the volume and the first page
agree, the container title looks like the cited journal, and (when the Court printed a year) the year is within 1.
Writes data/raw/casecites/resolved.json {key: {title, authors, journal, vol, issue, page, year, doi, url, cases:[...]}} (resumable).
   python scripts/case_cites_resolve.py"""
import collections, difflib, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosslinks as bc  # noqa: E402
import local_keys  # noqa: E402
OUT = 'data/raw/casecites'
UA = {'User-Agent': 'LexConstitutio/1.0 (mailto:lexconstitutio@users.noreply.github.com)'}
ALIAS = {'texaslrev': 'tlr', 'fordlrev': 'flr', 'uofchilrev': 'uclrev', 'uofpalrev': 'pennlr', 'harvardlawreview': 'hlr',
         'harvlawrev': 'hlr', 'yalelawjournal': 'ylj', 'columbialawreview': 'colr', 'michiganlawreview': 'mlr_mich',
         'stanfordlawreview': 'slr', 'ucalalrev': 'uclalr', 'calawrev': 'calr', 'virginialawreview': 'valr'}
key = lambda j: re.sub(r"[\s.&']", '', j).lower()
def jid(j):
    k = key(j); return bc.ABBR.get(k) or ALIAS.get(k)
def norm(s): return re.sub(r'[^a-z0-9 ]+', ' ', (s or '').lower()).split()

def crossref(q):
    url = 'https://api.crossref.org/works?rows=4&select=title,author,container-title,volume,issue,page,issued,DOI,URL&query.bibliographic=' + urllib.parse.quote(q[:300])
    for att in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))['message']['items']
        except Exception: time.sleep(3 * (att + 1))
    return []

def openalex(g):
    tail = re.sub(r'[^A-Za-z0-9 ]+', ' ', g['pre'])[-110:]
    url = 'https://api.openalex.org/works?per-page=6&select=title,authorships,biblio,publication_year,doi,primary_location&search=' + urllib.parse.quote(tail) + '&api_key=' + os.environ.get('OPENALEX_KEY', '')
    try: items = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))['results']
    except Exception: return None
    for it in items:
        b = it.get('biblio') or {}
        tw = [w for w in norm(it.get('title')) if len(w) > 3]
        tin = sum(w in norm(g['pre']) for w in tw) >= max(2, 0.7 * len(tw)) if tw else False
        yr = it.get('publication_year')
        if str(b.get('volume') or '') == str(g['vol']) and str(b.get('first_page') or '') == str(g['p']) and tin and (not g['y'] or not yr or abs(yr - g['y']) <= 1):
            return {'title': it.get('title'), 'authors': [a['author']['display_name'] for a in it.get('authorships', [])], 'journal': ((it.get('primary_location') or {}).get('source') or {}).get('display_name') or g['j'],
                    'vol': str(g['vol']), 'issue': b.get('issue'), 'page': g['p'], 'year': yr, 'doi': (it.get('doi') or '').replace('https://doi.org/', ''), 'url': it.get('doi')}
    return None


def main():
    rows = [json.loads(l) for l in open(f'{OUT}/cites.jsonl', encoding='utf-8')]
    groups = collections.OrderedDict()
    for r in rows:
        if jid(r['j']): continue
        k = f"{key(r['j'])}|{r['vol']}|{r['p']}"
        g = groups.setdefault(k, {'j': r['j'], 'vol': r['vol'], 'p': r['p'], 'y': r['y'], 'pre': r['pre'], 'cases': set()})
        g['cases'].add(r['case'])
        if r['y'] and not g['y']: g['y'] = r['y']
        if len(r['pre']) > len(g['pre']): g['pre'] = r['pre']
    path = f'{OUT}/resolved.json'
    res = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    print('groups', len(groups), 'done', len(res), flush=True)
    n = 0
    for k, g in groups.items():
        if k in res:
            res[k]['cases'] = sorted(g['cases']); continue
        q = f"{re.sub(r'[“”\"]', '', g['pre'])} {g['vol']} {g['j']} {g['p']} {g['y'] or ''}"
        hit = None
        for it in crossref(q):
            v = str(it.get('volume') or ''); pg = str((it.get('page') or '')).split('-')[0].strip()
            ct = ' '.join(it.get('container-title') or [])
            try: yr = it['issued']['date-parts'][0][0]
            except Exception: yr = None
            if v == str(g['vol']) and pg == str(g['p']) and difflib.SequenceMatcher(None, ' '.join(norm(ct)), ' '.join(norm(g['j']))).ratio() > 0.3 \
                    and (not g['y'] or not yr or abs(yr - g['y']) <= 1):
                hit = {'title': (it.get('title') or [''])[0], 'authors': [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in it.get('author', [])],
                       'journal': ct, 'vol': v, 'issue': it.get('issue'), 'page': it.get('page'), 'year': yr, 'doi': it.get('DOI'), 'url': it.get('URL')}
                break
        if not hit:
            hit = openalex(g)
        res[k] = dict(hit or {}, miss=not hit, cj=g['j'], cvol=g['vol'], cp=g['p'], cy=g['y'], pre=g['pre'], cases=sorted(g['cases']))
        n += 1
        if n % 50 == 0:
            json.dump(res, open(path, 'w', encoding='utf-8')); print(n, sum(1 for x in res.values() if not x['miss']), 'resolved', flush=True)
        time.sleep(0.5)
    json.dump(res, open(path, 'w', encoding='utf-8'))
    print('finished', len(res), sum(1 for x in res.values() if not x['miss']), 'resolved', flush=True)
main()
