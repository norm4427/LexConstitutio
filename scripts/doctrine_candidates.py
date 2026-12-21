"""Propose doctrine links for constitutional cases and thin minor lists. Does not approve links."""
import json
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'docs' / 'data'


def load(path):
    return json.loads(path.read_text(encoding='utf8').split('=', 1)[1].strip().rstrip(';'))


def candidates():
    cases = {c['id']: c for c in load(DATA / 'scotus.js')['cases']}
    membership = defaultdict(set)
    leading = defaultdict(set)
    minor = set()
    for d in load(DATA / 'doctrines.js')['d']:
        did = d['id']
        if d.get('minor'):
            minor.add(did)
        for cid, bits in load(DATA / 'doctrine-lists' / (did + '.js'))['c']:
            if bits & ~128:
                membership[cid].add(did)
            if bits & 1:
                leading[cid].add(did)

    hits = defaultdict(lambda: defaultdict(set))
    for path in sorted((DATA / 'citator').glob('*.js')):
        raw = path.read_text(encoding='utf8').strip()
        records = json.loads(raw.split('Object.assign(window.CITATOR,', 1)[1].removesuffix(');'))
        for lead, rec in records.items():
            if lead not in leading:
                continue
            for cid, *_ in rec.get('l', []):
                if cid == lead or cid not in cases:
                    continue
                for did in leading[lead] - membership[cid]:
                    if (cases[cid].get('con') and not membership[cid]) or did in minor:
                        hits[cid][did].add(lead)
    for cid in sorted(hits):
        proposals = {k: sorted(v) for k, v in sorted(hits[cid].items()) if len(v) >= 2}
        if proposals:
            c = cases[cid]
            yield dict(id=cid, name=c['n'], gap=bool(c.get('con') and not membership[cid]),
                       q=c.get('q'), h=c.get('h'), ds=c.get('ds'), matches=proposals)


if __name__ == '__main__':
    for row in candidates():
        print(json.dumps(row, ensure_ascii=False))
