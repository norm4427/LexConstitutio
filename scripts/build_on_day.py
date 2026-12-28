"""docs/data/on-day/<MM>.js: one short fact of Supreme Court history for each day of the year, shown on the home page as
"On this day" (docs/app.js mountOnDay).

The facts are written in data/court_history.txt, each with its source. This script stops if a day is missing or doubled, a
fact is too long, or a link names a case or justice the site does not have. scripts/stamp.sh runs it; it writes only files
whose content changed:
    python scripts/build_on_day.py
"""
import datetime, json, os, re

SOURCE = 'data/court_history.txt'
LONGEST = 215     # characters of a fact as read, so that the section stays a few lines long on a phone
LINK = re.compile(r'\[([^\]]+)\]\((case|justice)/([^)]+)\)')


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def read(text):
    """{'01-01': [year, fact, source name, source address]}, or a ValueError naming the line that is wrong."""
    out = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        parts = [p.strip() for p in line.split(' | ')]
        if len(parts) != 4 or not re.fullmatch(r'\d\d-\d\d', parts[0]) or not re.fullmatch(r'1[78]\d\d|19\d\d|20\d\d', parts[1]):
            raise ValueError(f'not "month-day | year | fact | source": {line[:80]}')
        day, year, fact, src = parts
        if day in out:
            raise ValueError(f'{day} is there twice')
        shown = LINK.sub(r'\1', fact)
        if len(shown) > LONGEST or re.search(r'[\[\]]|\]\(', shown):
            raise ValueError(f'{day}: {len(shown)} characters, or a broken link')
        m = re.fullmatch(r'(.+?) <(https://[^>]+)>', src)
        out[day] = [int(year), fact, *((m[1], m[2]) if m else ('Wikipedia', 'https://en.wikipedia.org/wiki/' + src.replace(' ', '_').replace('?', '%3F')))]
    start = datetime.date(2028, 1, 1)     # a leap year
    missing = [d for d in ((start + datetime.timedelta(n)).strftime('%m-%d') for n in range(366)) if d not in out]
    if missing or len(out) != 366:
        raise ValueError(f'days without a fact: {missing}; {len(out)} days in all')
    return out


def broken_links(facts, cases, justices):
    have = {'case': cases, 'justice': justices}
    return [f'{day}: {kind}/{i}' for day, f in facts.items() for _, kind, i in LINK.findall(f[1]) if i not in have[kind]]


def main():
    facts = read(open(SOURCE, encoding='utf-8').read())
    bad = broken_links(facts, {c['id'] for c in load_js('docs/data/scotus.js')['cases']}, {j['id'] for j in load_js('docs/data/justices.js')['justices']})
    if bad:
        raise SystemExit('on this day: no such page: ' + ', '.join(bad))
    os.makedirs('docs/data/on-day', exist_ok=True)
    changed = 0
    for m in range(1, 13):
        mm = f'{m:02d}'
        out = {k[3:]: v for k, v in sorted(facts.items()) if k[:2] == mm}
        text = f'window.ON_DAY=window.ON_DAY||{{}};window.ON_DAY["{mm}"]=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';'
        path = f'docs/data/on-day/{mm}.js'
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
            open(path, 'w', encoding='utf-8', newline='\n').write(text)
            changed += 1
    print(f'on this day: {len(facts)} facts; {changed} files changed')


if __name__ == '__main__':
    main()
