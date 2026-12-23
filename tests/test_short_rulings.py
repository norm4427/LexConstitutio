"""The shorter rulings (scripts/short_rulings_pdf.py, build_short_rulings.py, docs/app-rulings.js): case names read from
the order lists, the text file a ruling is in, and the published list. Run: python tests/test_short_rulings.py"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, 'scripts')
import build_short_rulings as b  # noqa: E402
import short_rulings_pdf as p  # noqa: E402

for entry, name in {
        'No. 00–949 (00A504). Bush et al. v. Gore et al. Sup. Ct. Fla. Application for stay granted.': 'Bush v. Gore',
        'No. 25A97. NetChoice, LLC v. Fitch, Attorney General of Mississippi. C. A. 5th Cir.': 'NetChoice, LLC v. Fitch',
        'No. 09–1163. Smith et ux. v. Jones. C. A. 9th Cir. Certiorari denied.': 'Smith v. Jones'}.items():
    assert b.short(p.name_of(entry)) == name, (entry, b.short(p.name_of(entry)))

IDS = ['o110010', 'v531-1046-00949', 'n20261215-26A458', 'o9161637']
JS = "global.window=global;global.LexCore={};require('./docs/app-rulings.js');console.log(JSON.stringify(%s.map(LexRulings._test.shard)))" % json.dumps(IDS)
got = subprocess.run(['node', '-e', JS], capture_output=True, text=True)
assert got.returncode == 0, got.stderr[-600:]
assert json.loads(got.stdout) == [b.shard(i) for i in IDS]

rows = json.loads(re.sub(r'^window\.RULINGS\s*=\s*|;\s*$', '', open('site-data/rulings/index.js', encoding='utf8').read()))['rows']
assert len(rows) > 9000 and len({r[0] for r in rows}) == len(rows)
for r in rows:
    assert r[1] in 'cds' and r[2] and re.fullmatch(r'\d{4}-\d\d-\d\d', r[4]), r
for i in [rows[0][0], rows[len(rows) // 2][0], rows[-1][0], 'v531-1046-00949']:
    assert i in b.read_js(f'{b.OUT}/t/{b.shard(i)}.js'), i
print('ok', len(rows), 'rulings')
