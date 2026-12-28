"""docs/data/on-day/<MM>.js: for each day of the year, the Supreme Court decisions handed down on it that later opinions
cite most. The home page shows them as "On this day" (docs/app.js mountOnDay).

From docs/data/scotus.js (decision dates) and docs/data/case_impact.js (later Supreme Court citations). No summaries are
copied. scripts/stamp.sh runs it; writes only files whose content changed:
    python scripts/build_on_day.py
"""
import collections, json, os

PER = 4     # cases kept for each day


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def main():
    cases = load_js('docs/data/scotus.js')['cases']
    cited = load_js('docs/data/case_impact.js')['c']
    days = collections.defaultdict(list)
    for c in cases:
        d = c.get('dec') or ''
        n = (cited.get(c['id']) or [0, 0, 0])[2]
        if len(d) == 10 and n and ' v. ' in c['n']:
            days[d[5:]].append((-n, d, c['id'], c['n']))
    os.makedirs('docs/data/on-day', exist_ok=True)
    changed = 0
    for m in range(1, 13):
        mm = f'{m:02d}'
        out = {k[3:]: [[i, name, int(d[:4]), -n] for n, d, i, name in sorted(v)[:PER]]
               for k, v in sorted(days.items()) if k[:2] == mm}
        text = f'window.ON_DAY=window.ON_DAY||{{}};window.ON_DAY["{mm}"]=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';'
        path = f'docs/data/on-day/{mm}.js'
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
            open(path, 'w', encoding='utf-8', newline='\n').write(text)
            changed += 1
    print(f'on this day: {sum(map(len, days.values()))} decisions over {len(days)} days; {changed} files changed')


if __name__ == '__main__':
    main()
