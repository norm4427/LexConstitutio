"""Offline audit of the reader, official opinion list and scholarship links.

Run python scripts/audit_research_coverage.py [--json] in a full checkout.
See ops/coverage-comparison.md for the inventory, definitions and limitations.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from court_list import dk_norm, us_report  # noqa: E402
from build_coverage import js as load_js  # noqa: E402

INVENTORY = ROOT / 'tests/scotus-opinions-2018-25.tsv'


def official_rows(cases, reader, inventory):
    """A shared first page is not proof two decisions are interchangeable."""
    by_docket, by_cite, by_date = defaultdict(list), defaultdict(list), defaultdict(list)
    for c in cases:
        docket = dk_norm(c.get('d'))
        by_docket[str(c['t']), docket].append(c)
        by_date[c.get('dec'), docket].append(c)
        cite = us_report(c.get('citUS')) or us_report(c.get('cit'))
        if cite:
            by_cite[cite].append(c['id'])
    totals, review = defaultdict(Counter), []
    for row in inventory:
        term = row['term']
        n = totals[term]
        n['rows'] += 1
        # The Court sometimes includes a secondary application in parentheses.
        docket = dk_norm(row['docket'].split(' (')[0])
        matches = by_docket[term, docket]
        exact = [c for c in matches if c.get('dec') == row['date']]
        cite_ids = by_cite[row['cite']]
        issues = []
        if not exact:
            # Re-argument can leave the reader keyed to an earlier Term.
            candidates = [c for c in by_date[row['date'], docket] if c['id'] in cite_ids]
            if len(candidates) == 1:
                exact = matches = candidates
                issues.append('different_term')
        if len(exact) == 1:
            key = exact[0]['id']
            n['docket_date'] += 1
            if key in reader:
                n['indexed'] += 1
            else:
                issues.append('no_reader_entry')
            if key in cite_ids:
                n['citation'] += 1
            else:
                issues.append('citation_mismatch')
        else:
            issues.append('ambiguous' if exact else 'date_mismatch' if matches else 'unmatched')
        if issues:
            review.append(dict(row, issues=issues, docket_ids=[c['id'] for c in matches],
                               citation_ids=cite_ids))
    return {'terms': totals, 'review': review}


def case_stats(cases, reader):
    terms, volumes = defaultdict(Counter), defaultdict(Counter)
    for case in cases:
        cite = us_report(case.get('citUS')) or us_report(case.get('cit'))
        vol = cite.split()[0] if cite else 'unknown'
        for n in (terms[str(case['t'])], volumes[vol]):
            n['cases'] += 1
            n['indexed'] += case['id'] in reader
            n['missing_date'] += not case.get('dec')
            n['missing_us'] += not cite
    return {'terms': terms, 'volumes': volumes,
            'not_indexed': sorted({c['id'] for c in cases} - reader),
            'orphan_reader': sorted(reader - {c['id'] for c in cases})}


def shard(path):
    """Read JSON payloads without executing JS (Object.assign or keyed assignment)."""
    s = path.read_text(encoding='utf-8').strip()
    if ';Object.assign(' in s:
        return json.loads(s.split(';Object.assign(', 1)[1].split(',', 1)[1].removesuffix(');'))
    return json.loads(s.split(']=', 1)[1].removesuffix(';'))


def link_check(forward, reverse, article_ids, case_ids=None):
    # Count both missing links and disagreements about the number of mentions.
    invalid = [(a, b) for a, b in forward.keys() | reverse.keys()
               if a not in article_ids or (case_ids is not None and b not in case_ids)]
    return {'forward': len(forward), 'reverse': len(reverse), 'unknown_ids': sorted(invalid),
            'forward_only': sorted(forward.keys() - reverse.keys()),
            'reverse_only': sorted(reverse.keys() - forward.keys()),
            'count_conflicts': sorted(k for k in forward.keys() & reverse.keys() if forward[k] != reverse[k])}


def scholarship(data, articles, cases):
    ids = {a['id']: a['j'] for a in articles}
    ft = load_js(data / 'ft-index.js')
    parsed, case_links, reverse = set(), {}, {}
    for decade in ft['art']:
        for a, rec in shard(data / f'ft/art-{decade}.js').items():
            if 'n' in rec:
                parsed.add(a)
            for key, count in rec.get('c', []):
                case_links[a, key] = count
    for year in ft['case']:
        for key, refs in shard(data / f'ft/case-{year}.js').items():
            for a, count in refs:
                reverse[a, key] = count
    checks = {'case': link_check(case_links, reverse, ids, {c['id'] for c in cases})}
    links = {'case': {a for a, key in case_links}}
    del case_links, reverse
    folder = data / 'stat-art'
    index = load_js(folder / 'index.js')
    misplaced = []
    for kind in ('statute_rule', 'cfr'):
        forward, backward = {}, {}
        if kind == 'statute_rule':
            by_article = ((j, shard(folder / f'a-{j}.js')) for j in index['j'])
            by_title = ((t, shard(folder / f't-{t}.js')) for t in index['t'])
        else:
            by_article = [(None, json.loads((folder / 'c-articles.json').read_text(encoding='utf-8')))]
            by_title = ((p.stem[2:], json.loads(p.read_text(encoding='utf-8'))['p'])
                        for p in sorted(folder.glob('c-[0-9]*.json')))
        for j, values in by_article:
            for a, refs in values.items():
                if j and ids.get(a) != j:
                    misplaced.append((a, j, ids.get(a), len(refs)))
                for key, count, *_ in refs:
                    forward[a, key] = count
        for title, parts in by_title:
            for section, refs in parts.items():
                for a, count, *_ in refs:
                    backward[a, f'{title}/{section}'] = count
        checks[kind] = link_check(forward, backward, ids)
        links[kind] = {a for a, key in forward}
    journals, total = defaultdict(lambda: defaultdict(Counter)), Counter()
    dois = defaultdict(list)
    for a in articles:
        doi = a.get('doi') or (a.get('u') if re.match(r'https?://(?:dx\.)?doi\.org/', a.get('u') or '', re.I) else '')
        doi = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', doi.strip(), flags=re.I).casefold()
        if doi:
            dois[doi].append(a['id'])
        for n in (total, journals[a['j']][str(a.get('y') or 'unknown')]):
            n['records'] += 1
            n['court_supplement'] += bool(a.get('ct'))
            n['abstract'] += bool((a.get('ab') or '').strip())
            n['author'] += bool(a.get('a'))
            n['doi_or_url'] += bool(doi)
            n['footnotes_scanned'] += a['id'] in parsed
            for kind, linked in links.items():
                n[kind] += a['id'] in linked
    return {'journals': journals, 'total': total, 'links': checks, 'misplaced': sorted(misplaced),
            'doi_collisions': {k: v for k, v in dois.items() if len(v) > 1}}


def audit(root):
    data = root / 'docs/data'
    def read(name):
        return load_js(data / (name + '.js'))

    cases = read('scotus')['cases']
    index = read('op-index')
    reader = set(index['ids']) | set(index['r2'])
    with INVENTORY.open(encoding='utf-8', newline='') as f:
        official = official_rows(cases, reader, csv.DictReader(f, delimiter='\t'))
    articles = load_js(root / 'site-data/articles/articles.js')['articles']
    courts = {}
    for name in ('circuits', 'district-courts', 'state-courts'):
        courts[name] = {k: {field: c[field] for field in ('n', 'y', 'dec', 'gap', 'last') if field in c}
                        for k, c in read(name)['courts'].items()}
    regs = json.loads((data / 'state-regs.json').read_text(encoding='utf-8'))
    usc = read('usctext-meta')
    return {'official': official, 'scotus': case_stats(cases, reader),
            'scholarship': scholarship(data, articles, cases),
            'duplicate_ids': {k: sorted(i for i, count in Counter(x['id'] for x in rows).items() if count > 1)
                              for k, rows in [('scotus', cases), ('articles', articles)]},
            'courts': courts,
            'state_regs': {k: {key: v.get(key) for key in ('live', 'chapters', 'got')} for k, v in regs.items()},
            'usc_search': {'built': usc['built'], 'titles': {k: end - start for k, (start, end) in usc['titles'].items()}},
            'guidance': read('guidance/index')['agencies']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='include all dimensions and review lists')
    parser.add_argument('--root', type=Path, default=ROOT, help='checkout containing all published indexes')
    args = parser.parse_args()
    report = audit(args.root)
    if args.json:
        print(json.dumps(report, sort_keys=True, indent=2))
    else:
        print('Court inventory by term', dict(report['official']['terms']))
        print('Rows for review', len(report['official']['review']))
        print('Cases outside reader index', len(report['scotus']['not_indexed']))
        print('Scholarship', report['scholarship']['total'])
        for kind, checks in report['scholarship']['links'].items():
            print(kind, {k: len(v) if isinstance(v, list) else v for k, v in checks.items()})
        print('Use --json for court, volume, journal, year, agency, title and record details.')


if __name__ == '__main__':
    main()
