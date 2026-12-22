"""Red flags for statutes the Supreme Court held unconstitutional in whole or in part, from the Constitution Annotated's
"Table of Laws Held Unconstitutional in Whole or in Part by the Supreme Court" (Congressional Research Service, a U.S.
government work). Reads the table from the CONAN appendix text already on disk (data/raw/conan/g42.txt, extracted from
the govinfo PDF), finds the code sections each entry's description cites (U.S. Code and the state codes on the site,
with the same patterns and year rules as build_usc_cites.py), and links each entry to the decision's page.

    python scripts/build_usc_unconst.py        # writes docs/data/usc/unconst.js (window.USC_UNCONST)

Each key ("18/924", "utcons/I-11") maps to [[case name, site case id or '', decision year, federal/state, description,
constitutional provision invoked]]. Run after build_state_codes.py / build_uscode.py (needs the outlines for the keys).
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_usc_cites as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'raw', 'conan', 'g42.txt')
OUT = os.path.join(ROOT, 'docs', 'data', 'usc', 'unconst.js')
# Entries whose cited section is wrong in the table itself (left out rather than flag the wrong section):
# Carrington v. Rash concerned Tex. Const. art. VI, § 2 (voting), which the table prints as art. IV, § 2.
SKIP = {('txcons/IV-2', 'Carrington v. Rash')}
ENTRY = re.compile(r'^(1[789]\d\d|20[0-2]\d)\s+(\S.*)$')
AUTHOR = re.compile(r'[A-Z]{4,}|ALITO|[A-Z]{3,},')
CUT = re.compile(r"\s(?:[A-Z][A-Z'’.]+,(?:\s|$)|PER CURIAM|ALITO\b|[A-Z]{4,}(?:\s|$))")
NOISE = re.compile(r'^\s*(TABLE OF LAWS HELD UNCONSTITUTIONAL.*|OR IN PART BY THE SUPREME COURT|Supreme\s+Case.*|Court\s+of Main.*|'
                   r'Opinion|October\s+Provision\(s\)|Term|continues|\d{4})\s*$')


def entries():
    lines = open(SRC, encoding='utf-8', errors='replace').read().replace('�', '§').split('\n')
    a = next(i for i, l in enumerate(lines) if l.strip() == 'TABLE OF LAWS HELD UNCONSTITUTIONAL IN WHOLE')
    b = next(i for i, l in enumerate(lines) if i > a and l.strip() == 'TABLE OF SUPREME COURT JUSTICES')
    cur = None
    for l in lines[a:b]:
        m = ENTRY.match(l)
        if m and AUTHOR.search(l):
            if cur:
                yield cur
            cur = {'term': m.group(1), 'head': [m.group(2)], 'cols': [' ' * 10 + m.group(2)], 'desc': [], 'prov': '', 'part': 'head'}
            continue
        if cur is None:
            continue
        s = l.strip()
        if s.startswith('Constitutional Provision(s) Invoked:'):
            cur['prov'] = s.split(':', 1)[1].strip()
            cur['part'] = 'prov'
        elif s.startswith('Constitutional Clause(s) Invoked:'):
            cur['part'] = 'clause'
        elif s.startswith('Description of Unconstitutional Provision(s):'):
            cur['desc'].append(s.split(':', 1)[1].strip())
            cur['part'] = 'desc'
        elif cur['part'] == 'head' and s:
            cur['cols'].append(l)
        elif cur['part'] == 'desc' and s and not NOISE.match(l):
            cur['desc'].append(s)
    if cur:
        yield cur


def case_name(cols):
    parts = []
    for i, l in enumerate(cols):
        body = l[10:] if i == 0 else l
        if i and len(l) - len(l.lstrip()) > 30:
            continue   # a line holding only the author or subject columns
        piece = re.split(r'\s{2,}', body.strip())[0]
        c = CUT.search(' ' + piece)
        if c:
            piece = piece[:max(0, c.start())]
        parts.append(piece.strip())
    return re.sub(r'\s+', ' ', ' '.join(parts)).strip()


def norm(x):
    return re.sub(r'[^a-z0-9]+', ' ', x.lower().replace('’', "'")).strip()


def main():
    keys = B.code_keys()
    sc = B.load_js(os.path.join(ROOT, 'docs', 'data', 'scotus.js'))['cases']
    by_dock, by_us = {}, {}
    for c in sc:
        if c.get('d'):
            by_dock.setdefault(c['d'], []).append(c)
        m = re.match(r'(\d+) U\.\s?S\. (\d+)', c.get('cit') or '')
        if m and not c.get('sp'):
            by_us[(m.group(1), m.group(2))] = c
    by_name = {}
    for c in sc:
        by_name.setdefault(norm(c.get('n') or ''), []).append(c)
    out, n, linked, matched = {}, 0, 0, 0
    for e in entries():
        n += 1
        full = case_name(e['cols'])
        desc = re.sub(r'\s+', ' ', ' '.join(e['desc'])).strip()
        tails = ' '.join(re.split(r'\s{2,}', l.strip())[-1] for l in e['cols'])
        fed = bool(re.search(r'\bFederal\b', tails))
        state = bool(re.search(r'\bState\b|& Local', tails))
        y = re.search(r'\((?:U\.S\.\s+)?[^()]*?(\d{4})\)\s*$', full)
        year = int(y.group(1)) if y else int(e['term']) + 1
        case = None
        d = re.search(r'No\.\s+(\d+-\d+)', full)
        if d:
            case = next((c for c in by_dock.get(d.group(1), []) if abs((c.get('y') or 0) - year) <= 1), None)
        u = re.search(r'(\d+) U\.\s?S\.(?: \([^)]*\))? (\d+)', full)
        if not case and u:
            case = by_us.get((u.group(1), u.group(2)))
        name = re.split(r',\s+(?:No\.|\d+ U\.\s?S\.|\d+ S\.\s?Ct\.|\d+\s*$|\d+ \()', full)[0].strip().rstrip(',')
        if not case:
            nk = norm(name)
            case = next((c for c in by_name.get(nk, []) if abs((c.get('y') or 0) - year) <= 1), None)
        if case:
            linked += 1
        hits = B.scan(desc, year, keys)
        if not hits:
            continue
        matched += 1
        kind = 'Federal & State' if fed and state else ('Federal' if fed else 'State')
        for k in hits:
            if (k, name) in SKIP:
                continue
            out.setdefault(k, []).append([name, case['id'] if case else '', year, kind, desc, e['prov']])
    # a flagged section since moved ("editorially reclassified as section 10303 of Title 52"): flag where it went too
    moved = 0
    titles_needed = {k.split('/')[0] for k in out if k.split('/')[0].isdigit()}
    for t in titles_needed:
        for p in glob.glob(os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards', t, '*.js')):
            for sec, body in B.load_js(p).items():
                k = f'{t}/{sec}'
                if k not in out or body.get('st') not in ('transferred', 'renumbered'):
                    continue
                for note in body.get('notes', []):
                    for dest in re.findall(r'href="#/code/(\d+/[^"/]+)"', note[2]):
                        if dest in keys and dest not in out:
                            out[dest] = [list(r) for r in out[k]]
                            moved += 1
    print(f'{moved} flags carried to sections the original was moved to')
    for v in out.values():
        v.sort(key=lambda r: -r[2])
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_UNCONST=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{n} table entries; {linked} linked to case pages; {matched} name a section on the site; {len(out)} sections flagged')


if __name__ == '__main__':
    main()
