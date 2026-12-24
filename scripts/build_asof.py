"""Writes docs/data/asof.js: the date each main data file was last refreshed, for the "Data as of" line that app.js puts
at the top of every data page (case lists, the docket, justices, statistics, articles, statutes and the rest).

A file's date is its own build date where it records one (generated / updated / gen); otherwise the date of the last
commit that changed it; and today if it differs from the last commit (it was just rebuilt and isn't committed yet).
Run by scripts/stamp.sh, so it is current whenever the site is stamped for a deploy:
    python scripts/build_asof.py
"""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(DATA, 'asof.js')

# key (file in docs/data without .js) -> what it holds, as the page says it
FILES = {
    'scotus': 'Supreme Court cases and decisions',
    'rulings': 'shorter Supreme Court rulings',
    'older-meta': 'descriptions of older appeals decisions',
    'docket': 'the current docket',
    'votes': 'justices’ votes',
    'justices': 'the justices',
    'stats': 'term statistics',
    'models': 'vote predictions',
    'forecasts': 'the forecast record',
    'overruled': 'overruled precedents',
    'circuits': 'circuit court data',
    'splits': 'circuit splits',
    'state-courts': 'state supreme court decisions',
    'district-courts': 'district court decisions',
    'doctrines': 'doctrines',
    'articles': 'law review articles',
    'case_impact': 'article citations',
    'statutes': 'federal statutes',
    'issues': 'issues',
    'elements': 'the elements of each test',
    'state-issues': 'the 50-state surveys',
    'downloads': 'downloads',
    'emergency': 'the emergency docket',
    'sx/meta': 'the search index',
    'citator-flags': 'the citator',
    'csc-index': 'courts of appeals citing data',
}
DATE_KEYS = ('generated', 'updated', 'gen', 'built')
ISO = re.compile(r'^(\d{4}-\d{2}-\d{2})')


def git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    return r.stdout.strip() if r.returncode == 0 else ''


def own_date(path):
    """The build date the file records about itself, from its top-level object only."""
    with open(path, encoding='utf-8') as f:
        s = f.read()
    try:
        obj = json.loads(s[s.index('{'):s.rstrip().rstrip(';').rindex('}') + 1])
    except (ValueError, json.JSONDecodeError):
        return None
    if not isinstance(obj, dict):
        return None
    for k in DATE_KEYS:
        m = ISO.match(str(obj.get(k) or ''))
        if m:
            return m.group(1)
    return None


def commit_date(rel):
    if git('status', '--porcelain', '--', rel):
        return datetime.date.today().isoformat()
    d = git('log', '-1', '--format=%cs', '--', rel)
    return d or None


def main():
    out = {}
    for key, what in FILES.items():
        path = os.path.join(DATA, key + '.js')
        if key == 'articles':      # served from R2 (scripts/r2_site_data.py)
            path = os.path.join(ROOT, 'site-data', 'articles', 'articles.js')
        if key == 'rulings':
            path = os.path.join(ROOT, 'site-data', 'rulings', 'index.js')
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        d = own_date(path) or commit_date(rel)
        if d:
            out[key] = {'d': d, 'what': what}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.AS_OF = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';\n')
    print(f'asof.js: {len(out)} data files dated')


if __name__ == '__main__':
    sys.exit(main())
