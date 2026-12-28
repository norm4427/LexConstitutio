"""Gives the lists that carry their own copy of a Supreme Court citation the site's current one (docs/data/scotus.js "citUS", the
U.S. Reports page, else "cit"): amicus filer pages (docs/data/amici) and overruled pairs (docs/data/overruled.js). Those copies kept
"596 U.S. ___", blanks and a few wrong volumes. Safe to run again. Run after build_amicus_filers.py or build_overruled.py:
    python scripts/sync_case_cites.py
"""
import glob, json, os, re

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def read(p):
    s = open(p, encoding='utf-8', newline='').read()
    i, tail = re.search(r'=(?=[\[{])', s).end(), s[len(s.rstrip().rstrip(';')):]
    return s, s[:i], json.loads(s[i:len(s) - len(tail)]), tail


def write(p, s, head, data, tail):
    t = head + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + tail
    if t != s:
        open(p, 'w', encoding='utf-8', newline='').write(t)


def main():
    cite = {c['id']: c.get('citUS') or c.get('cit') or '' for c in read('docs/data/scotus.js')[2]['cases']}
    n = 0

    def put(row, k):
        u = cite.get(row[0])
        if u and row[k] != u:
            row[k] = u
            return 1
        return 0
    for p in glob.glob('docs/data/amici/*.js'):
        s, head, data, tail = read(p)
        for v in data.values():
            if isinstance(v, dict):
                n += sum(put(r, 2) for r in v.get('cases', []))
        write(p, s, head, data, tail)
    p = 'docs/data/overruled.js'
    s, head, data, tail = read(p)
    n += sum(put(x[k], 2) for x in data['pairs'] for k in 'og')
    write(p, s, head, data, tail)
    print('citations brought up to date:', n)


if __name__ == '__main__':
    main()
