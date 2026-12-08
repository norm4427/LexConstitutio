"""Builds docs/data/class-syllabi.js from scripts/class_syllabi.tsv: real course syllabi that law schools and universities
post publicly, shown under Learning > Class syllabi (route #/class-syllabi). The site only links out to them: nothing is
copied or re-hosted. Rows marked "dead" in the checked column are left out.

  python scripts/build_class_syllabi.py           build the data file
  python scripts/build_class_syllabi.py --check   first fetch every link (GET, browser-like headers, 30 s timeout);
                                                  a link that answers 200 gets today's date, one that answers 404/410
                                                  twice is marked dead, anything else (403, timeout) is reported and
                                                  left as it was, so a blocked check never hides a syllabus.
"""
import json, re, sys, os, datetime, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'scripts', 'class_syllabi.tsv')
OUT = os.path.join(ROOT, 'docs', 'data', 'class-syllabi.js')
COLS = ['url', 'school', 'course', 'instructor', 'term', 'casebook', 'area', 'level', 'checked']
AREAS = [
    ('conlaw1', 'Con Law I', 'Constitutional Law I and survey courses', 'Judicial review, Congress, the President and federalism; many schools teach the whole subject in one survey course.'),
    ('conlaw2', 'Con Law II', 'Constitutional Law II: rights', 'Due process, equal protection and the Fourteenth Amendment.'),
    ('firstam', 'First Amendment', 'First Amendment: speech and religion', 'Free speech, the press, and the Religion Clauses.'),
    ('crimpro', 'Criminal procedure', 'Criminal procedure', 'The Fourth, Fifth and Sixth Amendments in police investigation and prosecution.'),
    ('fedcourts', 'Federal courts', 'Federal courts', 'Article III, justiciability, sovereign immunity and the power of the federal courts.'),
    ('structure', 'Structure and national security', 'Separation of powers, federalism and national security', 'Executive power, the political branches, federalism and war powers.'),
    ('election', 'Election law', 'Election law and democracy', 'Voting rights, districting, campaign finance and the law of elections.'),
    ('history', 'History and interpretation', 'Constitutional history and interpretation', 'The founding, Reconstruction, and the debate over originalism.'),
    ('advanced', 'Advanced and seminars', 'Advanced topics, litigation and seminars', 'Advanced constitutional law, constitutional litigation, the Supreme Court, and the Second Amendment.'),
    ('other', 'State and comparative', 'State and comparative constitutional law', 'State constitutions and constitutions abroad.'),
]
SEASON = {'winter': 0, 'spring': 1, 'summer': 2, 'fall': 3, 'autumn': 3}


def read():
    rows = []
    for ln in open(SRC, encoding='utf-8'):
        if not ln.strip() or ln.startswith('#'): continue
        f = ln.rstrip('\n').split('\t')
        f += [''] * (len(COLS) - len(f))
        rows.append(dict(zip(COLS, f)))
    return rows


def write(rows):
    head = [ln for ln in open(SRC, encoding='utf-8') if ln.startswith('#')]
    with open(SRC, 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(head)
        for r in rows: fh.write('\t'.join(r[c] for c in COLS) + '\n')


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) LexConstitutio-linkcheck', 'Accept': '*/*'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read(2048); return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception as e: return type(e).__name__


def check(rows):
    today = datetime.date.today().isoformat(); bad = []
    for r in rows:
        if r['checked'] == 'dead': continue
        st = fetch(r['url'])
        if st in (404, 410):
            time.sleep(2); st = fetch(r['url'])
        if st == 200: r['checked'] = today
        elif st in (404, 410): r['checked'] = 'dead'; bad.append((st, r))
        else: bad.append((st, r))
        time.sleep(0.5)
    for st, r in bad: print(f"  {st}  {r['school']} | {r['course']} | {r['url']}")
    print(f"checked {len(rows)} links: {len(bad)} not OK ({sum(1 for s, _ in bad if s in (404, 410))} marked dead)")
    write(rows)


def term_key(t):
    m = re.search(r'(19|20)\d\d', t); y = int(m.group(0)) if m else 0
    s = next((v for k, v in SEASON.items() if k in t.lower()), 1)
    return y * 10 + s


def build(rows):
    keep = [r for r in rows if r['checked'] and r['checked'] != 'dead']
    known = {a[0] for a in AREAS}  # (id, short label for the filter chips, heading, description)
    for r in keep:
        if r['area'] not in known: sys.exit(f"unknown area {r['area']!r}: {r['url']}")
        if r['level'] not in ('law', 'univ'): sys.exit(f"unknown level {r['level']!r}: {r['url']}")
    keep.sort(key=lambda r: (-term_key(r['term']), r['school'], r['course']))
    items = [[r['url'], r['school'], r['course'], r['instructor'], r['term'], r['casebook'], r['area'], 1 if r['level'] == 'univ' else 0, r['checked']] for r in keep]
    data = {'generated': datetime.date.today().isoformat(),
            'areas': [[a, n, d, sh] for a, sh, n, d in AREAS],
            'cols': ['url', 'school', 'course', 'instructor', 'term', 'casebook', 'area', 'univ', 'checked'],
            'items': items}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.CLASS_SYLLABI = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    schools = len({r['school'] for r in keep})
    print(f"wrote {OUT}: {len(items)} syllabi from {schools} schools ({len(rows) - len(keep)} hidden)")


if __name__ == '__main__':
    rows = read()
    if '--check' in sys.argv: check(rows)
    build(rows)
