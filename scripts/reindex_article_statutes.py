"""Repair the article-side index after a journal import promotes citation stubs.

python scripts/reindex_article_statutes.py           # report changes only
python scripts/reindex_article_statutes.py --write   # in a clean checkout

The source is the already published section-to-article list, including its
identifiers. Never infer identity from titles, or match a stub to a real article.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from audit_research_coverage import ROOT, load_js, shard


def projection(folder, index, journal):
    def name(key):
        if not re.fullmatch(r'[\w.-]+', key):
            raise ValueError(f'Invalid shard key {key!r}')
        return key

    old, new, targets = {}, defaultdict(dict), {}
    for j in index['j']:
        for a, refs in shard(folder / f'a-{name(j)}.js').items():
            if a in old:
                raise ValueError(f'Duplicate source article {a}')
            old[a] = j, refs
    for title, n in index['t'].items():
        sections = shard(folder / f't-{name(title)}.js')
        if len(sections) != n:
            raise ValueError(f'Incomplete title {title}')
        for section, refs in sections.items():
            key = f'{title}/{section}'
            for a, count, *_ in refs:
                if a not in journal or key in new[a] or not isinstance(count, int) or count <= 0:
                    raise ValueError(f'Check article {a} and section {key}')
                new[a][key] = count

    # This command only repairs id and journal drift, never changed citations.
    before = Counter(tuple(sorted(map(tuple, rows))) for _, rows in old.values())
    after = Counter(tuple(sorted(refs.items())) for refs in new.values())
    if before != after or len(new) != index['n']:
        raise ValueError('Citation sets differ. Review source data before rebuilding.')
    for a in old.keys() & new.keys():
        if sorted(map(tuple, old[a][1])) != sorted(new[a].items()):
            raise ValueError(f'Citations changed on {a}')
    # Keep the existing order in otherwise unchanged files.
    for a, (j, rows) in old.items():
        if a in new and journal[a] == j:
            targets.setdefault(j, {})[a] = rows
    for a, refs in sorted(new.items()):
        if a not in old or old[a][0] != journal[a]:
            rows = sorted(refs.items(), key=lambda r: (-r[1], r[0]))
            targets.setdefault(name(journal[a]), {})[a] = rows
    return targets


def repair(root, write=False):
    folder = root / 'docs/data/stat-art'
    index = load_js(folder / 'index.js')
    articles = load_js(root / 'site-data/articles/articles.js')['articles']
    journal = {a['id']: a['j'] for a in articles}
    if len(journal) != len(articles):
        raise ValueError('Duplicate article id')
    targets = projection(folder, index, journal)
    changed = []
    for j, records in targets.items():
        path = folder / f'a-{j}.js'
        if j not in index['j'] and path.exists():
            raise ValueError(f'Untracked shard {path.name}')
        content = ('window.STAT_ART_A=window.STAT_ART_A||{};window.STAT_ART_A['
                   + json.dumps(j) + ']=' + json.dumps(records, separators=(',', ':')) + ';')
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            changed.append((path, content))
    if index['j'] != sorted(targets):
        updated = dict(index, j=sorted(targets))
        changed.append((folder / 'index.js', 'window.STAT_ART_INDEX=' + json.dumps(updated, separators=(',', ':')) + ';'))
    obsolete = [folder / f'a-{j}.js' for j in index['j'] if j not in targets]
    if write:
        for path, content in changed:
            tmp = path.with_suffix('.js.tmp')
            tmp.write_text(content, encoding='utf-8')
            tmp.replace(path)
        for path in obsolete:
            path.unlink()
    return len(changed), len(obsolete)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    count, retired = repair(ROOT, args.write)
    print('Applied' if args.write else 'Proposed', count, 'new or changed files and', retired, 'retired journal shards')
