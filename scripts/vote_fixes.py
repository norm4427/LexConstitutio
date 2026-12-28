"""Corrects docs/data/votes.js where the database's record contradicts the opinions themselves: a justice who filed or joined a dissent
counted in the majority, one who concurred counted as dissenting, or the wrong author of the opinion of the Court.

data/vote_fixes.json: {cases: {id: {case, was, author?, dissent?: {justice: 1 when that justice wrote, else 0}, majority?: {justice: 1 when that justice
wrote separately, else 0}, judgment?: [those of them who agreed with the result only], absent?: [justices who took no part], now: the corrected vote, says: the headings in the opinions that show it}}}. Names are spelled as in votes.js. Safe to run again.
build_votes.py runs this at its end. After it: build_stats.py, build_analytics.py, build_page_picks.py (justice pages), build_justice_profiles.py, flashcard_fixes.py.
    python scripts/vote_fixes.py            apply
    python scripts/vote_fixes.py --scan DIR list contradictions between votes.js and the opinion files in DIR (docs/data/op, data/raw/op_lookup)
"""
import glob, json, os, re, sys, unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PATH = 'docs/data/votes.js'
NOTE = '; some lineups corrected from the opinions themselves'


def read(path):
    s = open(path, encoding='utf-8', newline='').read()
    i = s.index('=') + 1
    return s[:i], json.loads(s[i:].rstrip().rstrip(';')), s[len(s.rstrip().rstrip(';')):]


def corrected(r, fix, idx):
    """the record with each named justice on the right side and the right author marked."""
    maj, mino = [list(x) for x in r[2]], [list(x) for x in r[3]]
    n = [r[0], r[1]]
    for side, to, other, k in (('dissent', mino, maj, 3), ('majority', maj, mino, 2)):
        for name, wrote in fix.get(side, {}).items():
            j = idx[name]
            here = [x for x in other if x[0] == j]
            if here:
                other.remove(here[0])
                to.append([j, k if wrote else 0])
                n[0 if side == 'majority' else 1] += 1
                n[1 if side == 'majority' else 0] -= 1
    for name in fix.get('absent', []):
        if any(x[0] == idx[name] for x in maj):
            maj = [x for x in maj if x[0] != idx[name]]
            n[0] -= 1
    if fix.get('author'):
        for x in maj:
            x[1] = 1 if x[0] == idx[fix['author']] else 0 if x[1] == 1 else x[1]
    return n + [maj, mino, 1] + r[5:]   # 1: the case page credits the Court's opinion, not the database


def main():
    os.chdir(ROOT)
    F = json.load(open('data/vote_fixes.json', encoding='utf-8'))['cases']
    head, V, tail = read(PATH)
    idx = {j[0]: k for k, j in enumerate(V['j'])}
    done = 0
    for cid, fix in F.items():
        if cid in V['c']:
            new = corrected(V['c'][cid], fix, idx)
            done += new != V['c'][cid]
            V['c'][cid] = new
    if NOTE not in V['src']:
        V['src'] += NOTE
    open(PATH, 'w', encoding='utf-8', newline='').write(head + json.dumps(V, ensure_ascii=False, separators=(',', ':')) + tail)
    for path in glob.glob('docs/data/advocates/*.js') + glob.glob('docs/data/amici/*.js') + ['docs/data/caseindex.js']:   # "Reversed · 7–2" in a list of cases
        s = new = open(path, encoding='utf-8', newline='').read()
        for cid, fix in F.items():
            new = re.sub(r'(\["%s",(?:(?!\["[\w-]+/).){0,500}?"(?:[^"]* · )?)%s(?=")' % (re.escape(cid), fix['was'].replace('-', '–')),
                         lambda m: m[1] + fix['now'].replace('-', '–'), new)
        if new != s:
            open(path, 'w', encoding='utf-8', newline='').write(new)
    print(f'vote fixes: {done} lineups changed, {len(F)} on file')


CHIEFS = [(1789, 'jay'), (1796, 'ellsworth'), (1801, 'marshall'), (1836, 'taney'), (1864, 'chase'), (1874, 'waite'), (1888, 'fuller'), (1910, 'white'),
          (1921, 'taft'), (1930, 'hughes'), (1941, 'stone'), (1946, 'vinson'), (1953, 'warren'), (1969, 'burger'), (1986, 'rehnquist'), (2005, 'roberts')]
fold = lambda s: ''.join(ch for ch in unicodedata.normalize('NFD', s) if not unicodedata.combining(ch))


def surname(s):
    s = re.sub(r'\b(Jr|Sr|II|III)\b\.?', '', fold(s)).replace(',', '').split()
    return re.sub(r'[^a-z]', '', s[-1].lower()) if s else ''


def scan(folder):
    """headings such as "Justice Scalia, with whom Justice Thomas joins, dissenting." against the record. Partial dissents are skipped: the database
    counts them by the judgment."""
    os.chdir(ROOT)
    V, cases = read(PATH)[1], {c['id']: c for c in read('docs/data/scotus.js')[1]['cases']}
    J = [surname(j[0]) for j in V['j']]
    out = []
    for path in sorted(glob.glob(folder + '/*.js')):
        s = open(path, encoding='utf-8').read()
        m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=\s*', s)
        r = m and V['c'].get(m[1])
        if not r or not r[2]:
            continue
        ops = json.JSONDecoder().raw_decode(s, m.end())[0].get('ops', [])
        maj, mino = {J[x[0]] for x in r[2]}, {J[x[0]] for x in r[3]}
        c = cases.get(m[1], {})
        chief = ['burger'] if '1969-07' < (c.get('dec') or '') < '1986-09-26' else [b for a, b in CHIEFS if a <= int(c.get('y') or 0)][-1:]
        author = {J[x[0]] for x in r[2] if x[1] == 1}
        lead = surname(ops[0].get('a', '')) if ops and ops[0]['k'] == 'majority' else ''
        found = []
        if author and lead in set(J) - author and not (lead == 'wayne' and 'swayne' in author):   # "Mr. Justice S WAYNE"
            found.append(f"author {ops[0]['a']}")
        for op in ops[1:]:
            text = ' '.join(x[0] if isinstance(x, list) else x for x in op['p'][:3])
            h = re.match(r'(.{0,330}?)\b(dissenting|dissents?|dissented|concurring|concurs?)\b([^.]{0,120})\.', text, re.S | re.I)
            if not h or not re.match(r'\W*(the separate opinion of )?(m\w{1,2}\W* )?(chief )?justice', h[1], re.I) or re.search(r'in part|except|not .{0,30}concur|cannot|unable|my brother|concur with the chief|\bnos?\.|with respect|insofar|as to|with whom.{0,12}concur', h[0], re.I) or \
                    'dissent' in h[0].lower() and 'concur' in h[0].lower() or len(h[1]) > 60 and not re.search('join|with whom', h[1], re.I):
                continue
            letters = re.sub(r'[^a-z ]', '', fold(h[1]).lower().replace('-', ''))
            who = {x for x in maj | mino if re.search(rf'\b{x}\b', letters)} | ({surname(op.get('a', ''))} & (maj | mino))
            who |= set(chief) & (maj | mino) if 'the chief justice' in letters or surname(op.get('a', '')) == 'justice' else set()
            wrong = who & (maj - mino) if 'dissent' in h[0].lower() else who & (mino - maj)
            if wrong:
                found.append(f"{'dissent' if 'dissent' in h[0].lower() else 'majority'} {', '.join(sorted(wrong))}: {h[0][:200]}")
        if found:
            out.append((m[1], cases.get(m[1], {}).get('n'), r[:2], found))
    return out


if __name__ == '__main__':
    if sys.argv[1:2] == ['--scan']:
        for x in scan(os.path.abspath(sys.argv[2])):
            print(x[0], x[1], f'{x[2][0]}-{x[2][1]}', ' || '.join(x[3]), sep=' | ')
    else:
        main()
