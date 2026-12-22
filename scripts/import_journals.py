"""Publish the reviewed Cambridge journal records in data/journal-expansion.json.

Run from the repository root: python scripts/import_journals.py [--check]
Then run site_stats.py to update the lightweight article index.
The manifest keeps publisher abstracts and URLs, exact-DOI OpenAlex counts,
editorial doctrine links, and references checked against the publisher text.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs' / 'data'
MANIFEST = ROOT / 'data' / 'journal-expansion.json'
MAX_DOCTRINE_ARTICLES = 300
CC_BY = 'https://creativecommons.org/licenses/by/4.0/'


def read_manifest():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))


def read_js(path):
    raw = path.read_text(encoding='utf-8')
    return json.loads(raw.partition('=')[2].rstrip().removesuffix(';'))


def js(var, data):
    return f'window.{var}=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';'


def write_changed(path, text):
    if path.exists() and path.read_text(encoding='utf-8') == text:
        return
    next_path = path.with_suffix(path.suffix + '.tmp')
    next_path.write_text(text, encoding='utf-8')
    next_path.replace(path)


def validate(manifest, index, articles, cases, doctrines):
    journals = {j['id']: j for j in manifest['journals']}
    topics = {t['id'] for t in index['topics']}
    identities = set()
    dois = set()
    for row in manifest['articles']:
        aid, doi = row['id'], row['doi']
        hosts = {urlsplit(row[k]).hostname for k in ('pub', 'oa', 'pdf')}
        if (aid in identities or doi in dois or row['j'] not in journals
                or row['license'] != CC_BY or row['oav'] != 'publishedVersion'
                or hosts != {'www.cambridge.org'} or row['u'] != 'https://doi.org/' + doi
                or any(urlsplit(row[k]).scheme != 'https' for k in ('pub', 'oa', 'pdf'))
                or not row['t'] or not row['a'] or not row['ab']
                or not re.fullmatch(r'https://openalex\.org/W\d+', row['co'])
                or type(row['c']) is not int or row['c'] < 0):
            raise ValueError(f'Unverified or duplicate article record: {aid}')
        if row['lp'] < row['fp'] or not row['y'] or not date.fromisoformat(row['online']):
            raise ValueError(f'Invalid publication metadata: {aid}')
        if set(row['tp']) - topics or set(row['dj']) - doctrines:
            raise ValueError(f'Unrecognized taxonomy value: {aid}')
        for key, catalog in [('a', articles), ('c', cases)]:
            refs = row['ft'][key]
            if (len({entry[0] for entry in refs}) != len(refs)
                    or any(target not in catalog or target == aid or type(n) is not int or n < 1
                           for target, n in refs)):
                raise ValueError(f'Invalid citation targets: {aid} ({key})')
        if row['ft']['n'] < len(row['ft']['a']):
            raise ValueError(f'Invalid reference count: {aid}')
        identities.add(aid)
        dois.add(doi)


def article_index(index, reviewed):
    current = {a['id']: a for a in index['articles']}
    reviewed_ids = {a['id'] for a in reviewed}
    existing_dois = {a.get('doi') or a.get('u', '').removeprefix('https://doi.org/')
                     for a in index['articles'] if a['id'] not in reviewed_ids}
    order = list(current)
    for a in reversed(reviewed):
        aid = a['id']
        previous = current.get(aid, {})
        if a['doi'] in existing_dois or (previous and previous.get('doi') != a['doi']):
            raise ValueError(f'Article already indexed under a different identity: {aid}')
        record = {k: v for k, v in a.items() if k != 'ft'}
        # A later DOI-based OpenAlex count refresh may have updated the site copy.
        if 'c' in previous and previous.get('co') == a['co']:
            record['c'] = previous['c']
        current[aid] = {**previous, **record}
        if not previous:
            insert_at = next((i for i, other in enumerate(order) if (current[other].get('y') or 0) <= a['y']), len(order))
            order.insert(insert_at, aid)
    index['articles'] = [current[aid] for aid in order]
    return current


def add_doctrine_articles(doctrines, reviewed):
    by_doctrine = defaultdict(list)
    for a in reviewed:
        for did in a['dj']:
            by_doctrine[did].append(a)
    for d in doctrines['d']:
        new_rows = by_doctrine[d['id']]
        if not new_rows:
            continue
        new_ids = {a['id'] for a in new_rows}
        cur = [aid for aid in d['articles'][:d['nCurArt']] if aid not in new_ids]
        other = [aid for aid in d['articles'][d['nCurArt']:] if aid not in new_ids]
        d['nArticles'] += len(new_ids - set(d['articles']))
        cur += [a['id'] for a in new_rows]
        d['nCurArt'] = len(cur)
        d['articles'] = (cur + other)[:MAX_DOCTRINE_ARTICLES]
        for a in new_rows:
            methods = [t for t in a['tp'] if t in ('originalism', 'living')]
            if methods:
                d['method'][a['id']] = methods


def citation_files(ft_index, articles, cases, reviewed):
    shards = {}

    def shard(kind, key):
        key = str(key)
        name = f'{kind}-{key}'
        if name not in shards:
            var = {'art': 'FT_ART', 'case': 'FT_CASE'}[kind]
            path = DATA / 'ft' / f'{name}.js'
            prefix = f'window.{var}=window.{var}||{{}};Object.assign(window.{var},'
            data = json.loads(path.read_text(encoding='utf-8').split(prefix, 1)[1].rsplit(')', 1)[0]) if path.exists() else {}
            shards[name] = (path, prefix, data)
            if key not in ft_index[kind]:
                ft_index[kind] = sorted([*ft_index[kind], key])
        return shards[name][2]

    def article(aid):
        return shard('art', (articles[aid].get('y') or 0) // 10 * 10).setdefault(aid, {})

    def citing_case(cid):
        c = cases[cid]
        return shard('case', c.get('y') or (c.get('dec') or '0000')[:4])

    for a in reviewed:
        aid = a['id']
        old = article(aid)
        new = a['ft']
        target_counts = dict(new['a'])
        for target in sorted(set(dict(old.get('a', []))) | set(target_counts)):
            if target not in articles:
                continue
            incoming = article(target)
            by = [source for source in incoming.get('b', []) if source != aid]
            if target in target_counts:
                by.append(aid)
            if by:
                incoming['b'] = sorted(by, key=lambda x: (-(articles.get(x, {}).get('y') or 0), x))
            else:
                incoming.pop('b', None)

        case_counts = dict(new['c'])
        for cid in sorted(set(dict(old.get('c', []))) | set(case_counts)):
            if cid not in cases:
                continue
            data = citing_case(cid)
            refs = [r for r in data.get(cid, []) if r[0] != aid]
            if cid in case_counts:
                refs.append([aid, case_counts[cid]])
            if refs:
                data[cid] = sorted(refs, key=lambda r: (-r[1], -(articles.get(r[0], {}).get('c') or 0)))
            else:
                data.pop(cid, None)
        old['n'] = new['n']
        for key in ('a', 'c'):
            if new[key]:
                old[key] = new[key]
            else:
                old.pop(key, None)

    for path, prefix, data in shards.values():
        yield path, prefix + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ');'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate without writing files')
    args = parser.parse_args()
    manifest = read_manifest()
    index = read_js(ROOT / 'site-data' / 'articles' / 'articles.js')
    doctrines = read_js(DATA / 'doctrines.js')
    doctrine_index = read_js(DATA / 'doctrines-index.js')
    ft_index = read_js(DATA / 'ft-index.js')
    cases = {c['id']: c for c in read_js(DATA / 'scotus.js')['cases']}
    reviewed = manifest['articles']
    articles = article_index(index, reviewed)
    validate(manifest, index, articles, cases, {d['id'] for d in doctrines['d']})
    counts = Counter(a['j'] for a in articles.values())
    journals = {j['id']: j for j in index['journals']}
    for j in manifest['journals']:
        journals[j['id']] = dict(j, count=counts[j['id']])
    index['journals'] = list(journals.values())
    add_doctrine_articles(doctrines, reviewed)
    totals = {d['id']: d['nArticles'] for d in doctrines['d']}
    for row in doctrine_index['d']:
        row[5] = totals[row[0]]
    files = list(citation_files(ft_index, articles, cases, reviewed))
    files += [(DATA / name, js(var, value)) for name, var, value in (
        ('../../site-data/articles/articles.js', 'CL_DATA', index), ('doctrines.js', 'DOCTRINES', doctrines),
        ('doctrines-index.js', 'DOCTRINES_INDEX', doctrine_index), ('ft-index.js', 'FT_INDEX', ft_index))]
    if not args.check:
        for path, data in files:
            write_changed(path, data)
    print(f'{len(reviewed)} reviewed articles across {len(manifest["journals"])} journals; '
          f'{sum(len(a["ft"]["a"]) for a in reviewed)} article citations and '
          f'{sum(len(a["ft"]["c"]) for a in reviewed)} case citations')


if __name__ == '__main__':
    main()
