"""Audit the published Supreme Court citing lists against the independent opinion locator.

python scripts/citator_evidence.py [--write] [--csv FILE]
Only suppress a computed treatment when the locator found the cite solely in
separate opinions. Neither locator is a gold standard. Preserve the passage,
depth, verified overrides, and counts for decisions outside a truncated list.
"""
import argparse
import collections
import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'docs' / 'data'


def reconcile(records, parts):
    """In-place. Returns the evidence for every label suppressed."""
    conflicts = []
    for target, rec in records.items():
        placed = parts.get(target, {})
        lost = collections.Counter()
        for row in rec.get('l', []):
            source, _, _, label, passage = row
            where = placed.get(source)
            if label not in ('o', 'l', 'q', 'd', 'f') or not where or set(where) - set('cdx'):
                continue
            conflicts.append((target, source, where, label, passage))
            lost[label] += 1
            row[3] = 'c'
        if not lost:
            continue
        # p counts all citing decisions including those omitted from l.
        if lost['f']:
            pos = rec.get('p', 0) - lost['f']
            if pos < 0:
                raise ValueError(f'{target}: inconsistent positive count')
            if pos:
                rec['p'] = pos
            else:
                rec.pop('p', None)
        # build_citator keeps every negative row, even beyond the list cap.
        if any(lost[k] for k in 'olq'):
            flags = sorted((r for r in rec['l'] if r[3] in 'olq'),
                           key=lambda r: ('olq'.index(r[3]), -r[1]))
            if flags:
                rec['f'] = [[r[3], r[0], r[1], r[4]] for r in flags[:3]]
            else:
                rec.pop('f', None)
        if rec.get('s') != 'r':
            if rec.get('f'):
                rec['s'] = 'o' if rec['f'][0][0] in 'ol' else 'y'
            elif rec.get('p'):
                rec['s'] = 'g'
            else:
                rec.pop('s', None)
    return conflicts


def read_parts(year):
    path = DATA / 'citator-parts' / f'{year}.js'
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8').split('CITATOR_PARTS,', 1)[1].rsplit(')', 1)[0])


def audit(write=False):
    conflicts = []
    counts = collections.Counter()
    years = json.loads((DATA / 'citator-index.js').read_text().split('=', 1)[1].strip().rstrip(';'))
    if not years:
        raise ValueError('empty citator index')
    for year in years:
        path = DATA / 'citator' / f'{year}.js'
        prefix, data = path.read_text(encoding='utf-8').split('CITATOR,', 1)
        records = json.loads(data.rsplit(')', 1)[0])
        parts = read_parts(year)
        for target, rec in records.items():
            for row in rec.get('l', []):
                where = parts.get(target, {}).get(row[0])
                counts['listed'] += 1
                if not where:
                    counts['unplaced'] += 1
                    counts['unplaced treatment'] += int(row[3] != 'c')
        changes = reconcile(records, parts)
        conflicts.extend(changes)
        if changes and write:
            out = json.dumps(records, ensure_ascii=False, separators=(',', ':'))
            tmp = path.with_suffix('.tmp')
            tmp.write_text(prefix + 'CITATOR,' + out + ');', encoding='utf-8')
            tmp.replace(path)
    return counts, conflicts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='suppress conflicts, then rebuild citator extras separately')
    parser.add_argument('--csv', type=Path, help='write conflicting edges for review')
    args = parser.parse_args()
    counts, conflicts = audit(args.write)
    if args.csv:
        with args.csv.open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(['cited', 'citing', 'parts', 'prior_label', 'passage'])
            w.writerows(conflicts)
    print(dict(counts), 'conflicts:', len(conflicts), dict(collections.Counter(r[3] for r in conflicts)))
    raise SystemExit(int(bool(conflicts) and not args.write))
