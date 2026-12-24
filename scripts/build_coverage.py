"""What each collection holds, by court and decade: docs/data/coverage.js for the "What's covered" page (#/coverage, docs/app-coverage.js).
Everything is counted from the site's own data files. Run it after cases, opinion text, articles or courts change; stamp.sh runs it too.

  python scripts/build_coverage.py

COVERAGE = {sc: {decade: [cases, with opinion text, citing lists]}, ca: {court: {decade: decisions}}, st: [[key, name, decisions, constitutional,
first year, last year]], ar: {decade: [articles, with an abstract]}, jn: journals, n: {single counts}}
"""
import collections, json, os, re

DATA = os.path.join(os.path.dirname(__file__), '..', 'docs', 'data')


def js(path):
    with open(path if os.path.isabs(path) else os.path.join(DATA, path), encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def dec(y):
    y = str(y or '')[:4]
    return y[:3] + '0' if re.match(r'^(1[6-9]|20)\d\d$', y) else ''


def main():
    ix, S = js('op-index.js'), js('scotus.js')
    text, cases = set(ix['ids']) | set(ix['r2']), S if isinstance(S, list) else S['cases']
    sc = collections.defaultdict(lambda: [0, 0])
    for c in cases:
        d = dec(c.get('dec') or c.get('y'))
        if d:
            sc[d][0] += 1
            sc[d][1] += c['id'] in text
    ca = {}
    for k, v in js('circuits.js')['courts'].items():
        m = collections.Counter()
        for y, n in v['y'].items():
            m[dec(y)] += n
        m.pop('', None)
        ca[k] = dict(sorted(m.items()))
    SC = js('state-courts.js')['courts']
    st = [[k, v['name'], v['n'], v['nc'], int(v['from']), int(v['to'])] for k, v in SC.items()]
    st.sort(key=lambda r: r[1].replace('Supreme Court of ', '').replace('Supreme Judicial Court of ', ''))
    A = js(os.path.abspath(os.path.join(DATA, '..', '..', 'site-data', 'articles', 'articles.js')))
    ar = collections.defaultdict(lambda: [0, 0])
    for a in A['articles']:
        d = dec(a.get('y'))
        if d:
            ar[d][0] += 1
            ar[d][1] += bool((a.get('ab') or '').strip())
    G = js('guidance/index.js')
    with open(os.path.join(DATA, 'state-regs.json'), encoding='utf-8') as f:
        regs = json.load(f)
    n = {'usc': js('usctext-meta.js')['N'], 'regs': [[k, v['state'], v['live'], v['got']] for k, v in sorted(regs.items(), key=lambda x: x[1]['state'])],
         'splits': 0, 'guidance': sum(a[1] for a in G['agencies']), 'searchable': js('optext-meta.js')['counts'], 'arttext': js('arttext-meta.js')['N']}
    dc = [[k, v['name'], v['n'], v['nc'], int(v['from']), int(v['to']), v['nap'], v.get('gap', '')] for k, v in js('district-courts.js')['courts'].items()]
    out = {'dc': dc, 'sc': dict(sorted(sc.items())), 'ca': ca, 'st': st, 'ar': dict(sorted(ar.items())), 'jn': len(A['journals']), 'n': n}
    s = 'window.COVERAGE=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
    with open(os.path.join(DATA, 'coverage.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print('coverage:', sum(v[0] for v in sc.values()), 'cases,', sum(v[1] for v in sc.values()), 'with text;', sum(sum(m.values()) for m in ca.values()),
          'circuit decisions;', len(st), 'state courts;', sum(v[0] for v in ar.values()), 'articles;', n['guidance'], 'guidance')


if __name__ == '__main__':
    main()
