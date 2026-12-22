"""Harvest additional journals without curl or PowerShell: repository metadata (OAI-PMH) and OpenAlex records.

For journals in scripts/sources_new.tsv (added by journal_gap.py --apply):
  oai       every record of the journal's set(s) in its school's repository -> data/raw/<id>/page-NNNN.xml. Several sets joined
            by commas are one journal under successive titles. A set is complete only when its last page has no resumption
            token; otherwise the journal is reported and its manifest is not written, so the build skips it.
  openalex  every work OpenAlex holds for the journal -> data/raw/openalex/<id>/works.json. For an `oai` journal these only
            supply citation counts and first pages (the OpenAlex source id comes from ops/journal-gap.csv).
A repository whose robots.txt bars its record feed is reported and skipped (robots_ok.py; every Digital Commons one, Dec 22, 2026).
Requests are one a second per host; different hosts run side by side. A manifest (data/raw/<id>/manifest.json) lists the
pages of the last complete harvest, and nothing is deleted: a rerun overwrites pages and the manifest says which count.

Usage (repo root):  python scripts/journal_harvest.py <id> [<id> ...]     (--cites: only the OpenAlex part)
Then: python scripts/build_new_openalex.py <ids>, python scripts/merge_new.py.
"""
import collections, concurrent.futures, csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import robots_ok

UA = 'ConLawIndex/1.0 (academic metadata harvester)'
# predecessors and successors of a listed journal, which ops/journal-gap.csv does not have
MORE_OA = {'dicklr': 'S4306507967', 'lwlr': 'S4306518098', 'wyolj': 'S4306535041', 'tamulr': 'S4387286616'}
SEL = 'id,doi,title,publication_year,cited_by_count,authorships,biblio,primary_location,abstract_inverted_index,primary_topic'


def get(url, tries=4, feed=False):
    for n in range(tries):
        try:
            with (robots_ok.open_url(url, UA, 120) if feed else urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120)) as r:
                return r.read().decode('utf-8', 'replace')
        except PermissionError:                     # robots.txt bars it
            raise
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):          # refused or gone: stop, never work around it
                raise
        except Exception:
            pass
        time.sleep(4 * (n + 1))
    raise IOError(f'no answer: {url}')


def harvest_oai(j):
    d = f'data/raw/{j["id"]}'
    os.makedirs(d, exist_ok=True)
    pages = []
    for st in j['set'].split(','):
        url = f'https://{j["host"]}/do/oai/?verb=ListRecords&metadataPrefix=oai_dc&set=publication:{st}'
        while url:
            x = get(url, feed=True)
            if '</OAI-PMH>' not in x:
                raise IOError(f'{st}: incomplete page')
            if '<record>' not in x:
                raise IOError(f'{st}: no records')
            f = f'page-{len(pages) + 1:04d}.xml'
            open(f'{d}/{f}', 'w', encoding='utf-8').write(x)
            pages.append(f)
            m = re.search(r'<resumptionToken[^>]*>([^<]+)</resumptionToken>', x)
            url = f'https://{j["host"]}/do/oai/?verb=ListRecords&resumptionToken={m.group(1)}' if m else None
            time.sleep(1)
    json.dump({'pages': pages, 'sets': j['set'], 'date': time.strftime('%Y-%m-%d')}, open(f'{d}/manifest.json', 'w'))
    return f'{j["id"]}: {len(pages)} pages'


def harvest_openalex(j):
    key = os.environ.get('OPENALEX_KEY', '')
    out = []
    for page in range(1, 51):                  # page numbers work without a key, up to 10,000 works
        q = urllib.parse.urlencode({'filter': f'primary_location.source.id:{j["oa"]}', 'select': SEL, 'per_page': 200,
                                    'page': page, **({'api_key': key} if key else {})})
        r = json.loads(get('https://api.openalex.org/works?' + q))
        out += r['results']
        if len(out) >= r['meta']['count'] or not r['results']:
            break
        time.sleep(0.2)
    d = f'data/raw/openalex/{j["id"]}'
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(f'{d}/works.json', 'w', encoding='utf-8'), ensure_ascii=False)
    return f'{j["id"]}: {len(out)} OpenAlex works'


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    gap = {r['id']: r for r in csv.DictReader(open('ops/journal-gap.csv', encoding='utf-8')) if r['id']}
    js = []
    for line in open('scripts/sources_new.tsv', encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if f[0] in ids:
            oa = f[3] if f[1] == 'openalex' else (gap.get(f[0]) or {}).get('openalex_id') or MORE_OA.get(f[0], '')
            js.append(dict(id=f[0], kind=f[1], host=f[2], set=f[3], oa=oa))
    hosts = collections.defaultdict(list)
    if '--cites' not in sys.argv:
        for j in js:
            if j['kind'] == 'oai':
                hosts[j['host']].append((harvest_oai, j))
    hosts['api.openalex.org'] = [(harvest_openalex, j) for j in js if j['oa']]

    def run(jobs):
        for fn, j in jobs:
            try:
                print(fn(j), flush=True)
            except Exception as e:
                print(f'FAILED {j["id"]} ({fn.__name__}): {e}', flush=True)
    with concurrent.futures.ThreadPoolExecutor(24) as p:
        list(p.map(run, hosts.values()))
    print('no OpenAlex source:', ' '.join(j['id'] for j in js if not j['oa']) or 'none')


if __name__ == '__main__':
    main()
