"""Write docs/data/home-court.js: the Term's argument days with their cases, for "Next arguments at the Court" on the home page.
The home page needs only names and addresses, and docket.js is twenty times this size.
Run from the repo root after docs/data/docket.js changes (scotus_daily.py and stamp.sh do):  python scripts/build_home_court.py"""
import json


def build(k):
    by = {c['d']: c for c in k['cases']}
    days = [[d['date'], [[by[c]['id'], by[c]['n']] for c in d['cases'] if c in by]] for s in k['sittings'] for d in s['days']]
    return {'n': len(k['cases']), 'days': sorted((d for d in days if d[1]), key=lambda d: d[0])}


if __name__ == '__main__':
    s = open('docs/data/docket.js', encoding='utf-8').read()
    out = build(json.loads(s[s.index('{'):s.rindex('}') + 1]))
    with open('docs/data/home-court.js', 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.HOME_COURT=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f"home-court.js: {len(out['days'])} argument days, {out['n']} cases")
