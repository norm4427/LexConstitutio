#!/usr/bin/env python3
"""The act each much-cited U.S. Code section belongs to, in the words lawyers use ("Title VII of the Civil Rights Act of
1964" for 42 U.S.C. 2000e-2), for the statutes lists on case, circuit and article pages (docs/app-code.js).

  python scripts/build_act_names.py            write docs/data/act-names.js (ACT_NAMES) and act-aliases.js (ACT_ALIASES)
  python scripts/build_act_names.py --check    print samples only

Reads the act records (scripts/build_acts.py, data/raw/uscode/acts/) and the citing counts (cc.js); a missing file is
fetched from the statutes mirror. Only sections a court on this site has cited. A section restated in a positive-law title
takes the act it was restated from (5 U.S.C. 706: Administrative Procedure Act); a law without a name of its own is left
out. {n: [[name, law id, part]], s: {title: {section: n index}}}. Rerun after build_acts.py, then tests/act-names.cjs."""
import collections, concurrent.futures, gzip, json, os, re, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'uscode')
R2 = 'https://statutes.lexconstitutio.com/usc/'

POSITIVE = set('1 3 4 5 9 10 11 13 14 17 18 23 28 31 32 35 36 37 38 39 40 41 44 46 49 51 54'.split())
# Names courts use that the Code's credits and short-title notes don't give for these sections: title, first and last section,
# name, law id (empty: no act page), part. 18 U.S.C. ch. 44 was added in June 1968 and rewritten that October by the Gun Control
# Act (Pub. L. 90-618, title I, § 102).
KNOWN = [('18', 921, 931, 'Gun Control Act of 1968', 'pl-90-618', ''), ('18', 1030, 1030, 'Computer Fraud and Abuse Act', 'pl-99-474', ''),
         ('18', 1951, 1951, 'Hobbs Act', '', ''), ('18', 2510, 2523, 'Wiretap Act', '', ''), ('18', 2701, 2713, 'Stored Communications Act', 'pl-99-508', 'title-ii'),
         ('20', 1400, 1482, 'Individuals with Disabilities Education Act', 'pl-91-230', 'title-vi'), ('21', 801, 904, 'Controlled Substances Act', 'pl-91-513', 'title-ii'),
         ('28', 1602, 1611, 'Foreign Sovereign Immunities Act', 'pl-94-583', ''), ('28', 1491, 1491, 'Tucker Act', '', ''), ('28', 2671, 2680, 'Federal Tort Claims Act', '', ''),
         ('28', 2201, 2202, 'Declaratory Judgment Act', '', ''), ('28', 1651, 1651, 'All Writs Act', '', ''),
         ('31', 3729, 3733, 'False Claims Act', '', ''), ('33', 1251, 1389, 'Clean Water Act', '1948-06-30-ch758', ''),
         ('42', 3601, 3619, 'Fair Housing Act', 'pl-90-284', 'title-viii'), ('42', 7401, 7671, 'Clean Air Act', '1955-07-14-ch360', '')]


def text(local, url):
    if not os.path.exists(local):
        os.makedirs(os.path.dirname(local), exist_ok=True)
        b = urllib.request.urlopen(urllib.request.Request(R2 + url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip'}), timeout=60).read()
        open(local, 'wb').write(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
    return open(local, encoding='utf-8').read()


def main():
    dec = json.JSONDecoder()
    s = text(os.path.join(ROOT, 'docs', 'data', 'usc', 'cc.js') if os.path.exists(os.path.join(ROOT, 'docs', 'data', 'usc', 'cc.js')) else os.path.join(RAW, 'cc.js'), 'data/cc.js')
    cited = dec.raw_decode(s, s.index('USC_CC=') + 7)[0]
    with concurrent.futures.ThreadPoolExecutor(12) as ex:
        files = list(ex.map(lambda i: text(os.path.join(RAW, 'acts', f'{i}.js'), f'acts/{i}.js'), range(256)))
    acts = {}
    for t in files:
        acts.update(dec.raw_decode(t, t.index(']=') + 2)[0])

    def name(rec, part):
        """The part's own name when it has one, else the act's; '' for a law with no name."""
        if part:
            top = part.split('/')[0]
            c = [x for x in rec.get('nm', []) if x[1] == top and x[2] == 'c' and not re.fullmatch(r'[A-Z.&]{2,7}', x[0]) and len(x[0]) < 90]
            c.sort(key=lambda x: (x[0].startswith('Title ') and ' of the ' not in x[0], -len(x[0])))
            if c:
                return c[0][0], top
        n = rec.get('nm0') or ''
        return (n, '') if n and not n.startswith(('Pub. L.', 'Act of')) else ('', '')

    names, idx, out = [], {}, collections.defaultdict(dict)
    def put(tk, n, law, part):
        key = (n, law, part)
        if key not in idx:
            idx[key] = len(names)
            names.append(list(key))
        t, k = tk.split('/', 1)
        out[t][k] = idx[key]
    for law, rec in sorted(acts.items()):
        if law == 'rs':
            continue
        for m in rec.get('m', []):
            tk = m[0]
            if tk not in cited:
                continue
            src = next(((acts[d[0]], d[0]) for d in (m[4] if len(m) > 4 and m[4] else []) if acts.get(d[0], {}).get('nm0') and not acts[d[0]].get('nmo')), None)
            if src:
                n, p = name(src[0], '')
                law2 = src[1]
            elif rec.get('pos') and tk.split('/')[0] in [str(x) for x in rec['pos']]:
                continue
            elif tk.split('/')[0] == '26':
                (n, p), law2 = name(acts['1954-08-16-ch736'], ''), '1954-08-16-ch736'
            else:
                (n, p), law2 = name(rec, m[1]), law
                # in a title enacted as law, a section added later goes by its title, not by the act that added it, unless that
                # act or its part has a name courts use (the hand-kept list)
                if tk.split('/')[0] in POSITIVE and not (p and any(x[1] == p and x[2] == 'c' for x in rec['nm'])):
                    continue
            if n:
                put(tk, n, law2, p)
    for tt, a, b, n, law, part in KNOWN:
        for tk in cited:
            t, k = tk.split('/', 1)
            m = re.match(r'(\d+)', k)
            if t == tt and m and a <= int(m.group(1)) <= b:
                put(tk, n, law, part)
    used = sorted({i for v in out.values() for i in v.values()})
    names = [names[i] for i in used]
    out = {t: {k: used.index(i) for k, i in v.items()} for t, v in out.items()}
    data = {'n': names, 's': out}
    for _, _, _, n, law, _ in KNOWN:
        if law and law not in acts:
            sys.exit(f'{n}: no act {law}')
    print(f"{sum(len(v) for v in out.values())} of {len(cited)} cited sections, {len(names)} names")
    for tk in ('42/2000e-2', '20/1681', '5/706', '29/158', '18/922', '42/12112', '8/1252', '15/1', '47/230', '42/1983', '21/841', '28/2254', '42/2000bb-1', '26/501', '15/78j', '52/10301'):
        t, k = tk.split('/')
        print('  ', tk, names[out[t][k]] if k in out.get(t, {}) else '-')
    if '--check' in sys.argv:
        return
    p = os.path.join(ROOT, 'docs', 'data', 'act-names.js')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.ACT_NAMES=' + json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';\n')
    print(p, os.path.getsize(p))
    # names of single sections ("FOIA", "Clean Water Act", "Section 1983") from the hand-kept list, in the finder's row format, so
    # a name added there is found before the next build_acts.py run on the PC
    al = json.load(open(os.path.join(ROOT, 'data', 'acts', 'aliases.json'), encoding='utf-8'))
    rows = [[n, 'code:' + e['code'], '', 'x', 75, e['code'], 1, e['src']] for e in al['sections'] for n in e['names']]
    p = os.path.join(ROOT, 'docs', 'data', 'act-aliases.js')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.ACT_ALIASES=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(p, os.path.getsize(p))


if __name__ == '__main__':
    main()
