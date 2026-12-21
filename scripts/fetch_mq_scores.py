"""Fetch the official Martin-Quinn Supreme Court ideal-point scores (1937-2024 release)
from Washington University in St. Louis into data/raw/mq/ so scripts/build_ratings.py can
rebuild docs/data/ratings.js (currently stops at 2021).

Source: Andrew D. Martin and Kevin M. Quinn, https://sites.law.wustl.edu/mqscores/measures/

Run on the owner's PC, then rerun scripts/build_ratings.py:
    python scripts/fetch_mq_scores.py
    python scripts/build_ratings.py
"""
import csv, io, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT_DIR = os.path.join(ROOT, 'data', 'raw', 'mq')
BASE = 'https://sites.law.wustl.edu/mqscores/media/2024/'
FILES = {
    'justices.csv': ('term', 'justice', 'justiceName', 'post_mn', 'post_sd'),
    'court.csv': ('term', 'med'),
}
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}


def fetch(name):
    url = BASE + name
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main():
    check_only = '--check' in sys.argv
    if not check_only:
        os.makedirs(OUT_DIR, exist_ok=True)
    for name, req_cols in FILES.items():
        raw = fetch(name)
        text = raw.decode('utf-8-sig')
        rows = list(csv.DictReader(io.StringIO(text)))
        if not rows:
            raise SystemExit(f'{name}: empty CSV')
        missing = [c for c in req_cols if c not in rows[0]]
        if missing:
            raise SystemExit(f'{name}: missing expected columns {missing}; got {list(rows[0].keys())}')
        terms = sorted({int(r['term']) for r in rows if r.get('term', '').isdigit()})
        print(f'{name}: {len(rows)} rows, terms {terms[0]}-{terms[-1]} ({len(raw)/1024:.1f} KB)')
        if not check_only:
            dest = os.path.join(OUT_DIR, name)
            with open(dest, 'wb') as fh:
                fh.write(raw)
            print(f'  saved -> {dest}')
    if not check_only:
        print('\nNext step: python scripts/build_ratings.py')


if __name__ == '__main__':
    main()
