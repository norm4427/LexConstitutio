"""Related regulations for the U.S. Code (PLANS/statutes.md, phase 3): the CFR parts issued under, or interpreting, each Code
section, from the Office of the Federal Register's Parallel Table of Authorities and Rules (CFR Index and Finding Aids, GovInfo;
public domain). The table is revised as of January 1 each year; agencies supply the citations, so a few are stale or broad.

  python scripts/build_usc_regs.py [--year 2025]

Output: docs/data/usc/r<title>.js   window.USC_R[title] = {section key: "21:10,12;40:18"} (CFR title: parts), and the edition
in window.USC_R._ed. Ranges ("201--262") are expanded to every Code section between the two in the title's own order.
Cached: data/raw/uscode/ptoa/idx<year>.htm
"""
import collections, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
RAW = 'data/raw/uscode/ptoa'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build script)'}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))


def leaves(t):
    p = f'docs/data/usc/t{t}.js'
    if not os.path.exists(p):
        return []
    out = []
    def walk(n):
        for c in n:
            if isinstance(c[3], list):
                walk(c[3])
            else:
                out.append(c[0])
    walk(load_js(p)['tree'])
    return out


def main():
    year = sys.argv[sys.argv.index('--year') + 1] if '--year' in sys.argv else '2025'
    os.makedirs(RAW, exist_ok=True)
    path = f'{RAW}/idx{year}.htm'
    if not os.path.exists(path):
        url = f'https://www.govinfo.gov/content/pkg/GPO-CFR-INDEX-{year}/html/GPO-CFR-INDEX-{year}.htm'
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(path, 'wb') as f:
            f.write(r.read())
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    start = next(i for i, l in enumerate(lines) if 'PARALLEL TABLE OF AUTHORITIES AND RULES' in l and i > 200)
    entries = []          # (usc title, section token, refs text)
    title, cur = None, None
    for l in lines[start:]:
        if re.match(r'^\d+ Stat\.|^UNITED STATES STATUTES|^Public Law|^PUBLIC LAW', l.strip()) and title:
            if re.match(r'^\d+ Stat\.$', l.strip()):
                break
        m = re.match(r'^(\d+) U\.S\.C\.\s*$', l)
        if m:
            title, cur = m.group(1), None
            continue
        if not title or not l.strip() or l.startswith('[[Page') or l.startswith('<'):
            continue
        m = re.match(r'^  (\d[\w\-–]*(?:--\d[\w\-–]*)?)((?: note| et seq\.?)?)\.{2,}\s*(.*)$', l)
        if m:
            cur = [title, m.group(1), m.group(3).strip()]
            entries.append(cur)
        elif cur and l.startswith('    '):
            cur[2] += ' ' + l.strip()
    print(len(entries), 'table entries')
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    order = {}
    bad = 0
    for t, tok, refs in entries:
        if tok.endswith(' note'):
            tok = tok[:-5]
        if t not in order:
            ks = leaves(t)
            order[t] = (ks, {k: i for i, k in enumerate(ks)})
        ks, at = order[t]
        if '--' in tok:
            a, b = tok.split('--', 1)
            a, b = a.replace('–', '-'), b.replace('–', '-')
            if a in at and b in at and at[a] <= at[b] and at[b] - at[a] <= 400:
                secs = ks[at[a]:at[b] + 1]
            else:
                secs = [x for x in (a, b) if x in at]
        else:
            tok = tok.replace('–', '-')
            secs = [tok] if tok in at else []
        if not secs:
            bad += 1
            continue
        for m in re.finditer(r'(\d+)\s+Parts?\s+([\d\w,\s\-–]+?)(?=\s+\d+\s+Parts?\b|$)', refs):
            ct = m.group(1)
            parts = [p.strip() for p in m.group(2).replace('–', '-').split(',') if re.fullmatch(r'\d+[A-Za-z]?(?:-\d+)?', p.strip())]
            for s in secs:
                out[t][s].update((ct, p) for p in parts)
    os.makedirs('docs/data/usc', exist_ok=True)
    import glob
    for p in glob.glob('docs/data/usc/t[0-9]*.js'):   # every title gets a file (empty when no regulation cites it)
        out[re.match(r't(\w+)\.js', os.path.basename(p)).group(1)]
    n = 0
    for t, m in out.items():
        enc = {}
        for s, prs in m.items():
            by = collections.defaultdict(list)
            for ct, p in prs:
                by[ct].append(p)
            enc[s] = ';'.join(f'{ct}:' + ','.join(sorted(ps, key=lambda x: (int(re.match(r'\d+', x).group()), x))) for ct, ps in sorted(by.items(), key=lambda x: int(x[0])))
            n += 1
        with open(f'docs/data/usc/r{t}.js', 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'window.USC_R=window.USC_R||{{}};window.USC_R._ed={json.dumps(year)};window.USC_R[{json.dumps(t)}]=' + json.dumps(enc, separators=(',', ':')) + ';')
    print(f'{n} sections with related regulations in {len(out)} titles; {bad} table entries name a section not in the current Code')


if __name__ == '__main__':
    main()
