"""Finding an issue under a statute from its name, and the issues a case is filed under: the way into the notes of decisions
that scripts/build_issue_notes.py sorts by issue.

data/issue_patterns.txt says which searches mean an issue (same patterns as data/plain_topics.txt, matched by docs/app-plain.js).

    python scripts/build_issue_index.py            # after build_issue_notes.py or a change to the patterns

docs/data/issue-index.js: window.ISSUE_INDEX = {
  s: {"9/2": what the notes are on},
  t: [{t: heading, k: section, i: place on the page, n: decisions, p: patterns, c: the first four [case id, name, cite, year]}, ...]}
data/issue_cases.json: {case id: [place in t, ...]}, which scripts/build_case_extras.py copies into each case's own file (stamp.sh).
Stops on a heading it cannot find.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_plain_topics import DATA, fold, load   # noqa: E402

NAMES = {'5/552': 'Freedom of Information Act', '28/1257': 'Review of state court judgments', '28/1291': 'Appeals from final decisions', '28/1331': 'Federal question jurisdiction',
         '28/1332': 'Diversity jurisdiction', '28a/Civil-23': 'Class actions', '35/101': 'Patent law', '42/12112': 'Americans with Disabilities Act', '5/706': 'Administrative Procedure Act', '9/2': 'Federal Arbitration Act', '15/1': 'Sherman Act', '15/78j': 'Section 10(b) and Rule 10b-5',
         '18/924': 'Firearms penalties and the Armed Career Criminal Act', '18/1341': 'Mail and wire fraud', '28/2254': 'Federal habeas corpus',
         '28/2680': 'Federal Tort Claims Act', '29/158': 'National Labor Relations Act', '29/207': 'Fair Labor Standards Act', '29/1132': 'ERISA',
         '42/1983': 'Section 1983', '42/1988': 'Attorney’s fees in civil rights cases', '42/2000e-2': 'Title VII', '52/10301': 'Voting Rights Act',
         '8/1227': 'Deportation and removal',
         '11/523': 'Bankruptcy law',
         '15/1125': 'Trademarks and the Lanham Act',
         '17/106': 'Copyright',
         '18/1962': 'RICO',
         '28/1441': 'Removal from state to federal court',
         '28/2241': 'Habeas corpus',
         '28/2255': 'Motions to vacate a federal sentence',
         '28a/Civil-12': 'Motions to dismiss',
         '28a/Civil-56': 'Summary judgment',
         '29/623': 'Age Discrimination in Employment Act',
         '42/1981': 'Section 1981 and Section 1982',
         '42/4332': 'National Environmental Policy Act',
         '45/51': 'Federal Employers’ Liability Act and Jones Act'}


def main():
    topics, by, place, bad = [], {}, {}, []
    for f in sorted(os.listdir(os.path.join(DATA, 'usc-issues'))):
        key = f[:-3].replace('_', '/')
        s = open(os.path.join(DATA, 'usc-issues', f), encoding='utf-8').read()
        d = json.JSONDecoder().raw_decode(s, s.index(']=') + 2)[0]
        if key not in NAMES:
            bad.append(f'no name for {key}')
        for i, (head, rows) in enumerate(d['t']):
            place[key, head] = len(topics)
            for r in rows:
                by.setdefault(r[0], []).append(len(topics))
            topics.append({'t': head, 'k': key, 'i': i, 'n': len(rows), 'p': [], 'c': [[r[0], r[1], r[3], r[2]] for r in rows[:4]]})
    cur = None
    for ln, line in enumerate(open(os.path.join(ROOT, 'data', 'issue_patterns.txt'), encoding='utf-8'), 1):
        line = line.strip()
        if line.startswith('='):
            key, start = [x.strip() for x in line[1:].split('|')]
            hit = [n for (k, h), n in place.items() if k == key and h.startswith(start)]
            cur = topics[hit[0]] if len(hit) == 1 else None
            if cur is None:
                bad.append(f'line {ln}: {key} has {len(hit)} headings that start with "{start}"')
        elif line.startswith('~') and cur is not None:
            cur['p'].append([fold(g).replace('-', '') for g in line[1:].split()])
    if bad:
        sys.exit('\n'.join(bad))
    out = os.path.join(DATA, 'issue-index.js')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.ISSUE_INDEX=' + json.dumps({'s': NAMES, 't': topics}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    with open(os.path.join(ROOT, 'data', 'issue_cases.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(by, f, separators=(',', ':'))
    print(f"{len(topics)} issues of {len(NAMES)} sections, {sum(bool(t['p']) for t in topics)} with patterns; {len(by)} cases; {os.path.getsize(out) // 1024} KB")


if __name__ == '__main__':
    main()
