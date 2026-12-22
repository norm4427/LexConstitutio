"""The byline of a Supreme Court opinion, read back when the scan misread it: "Me. Chief Justice Fullee" -> "Mr. Chief Justice Fuller",
"Mb. Justice Hablan" -> "Mr. Justice Harlan". Used by build_opinions_cl.py for new opinions and, for those already on R2:

    python scripts/justice_names.py [DIR ...] [--write] [--show N]     default docs/data/op data/raw/op_r2; without --write only samples

A name is changed only when, among the Justices who sat when the case was decided (docs/data/justices.js), one and only one looks like
it. The words after the name (", dissenting") stay. An opinion whose byline changes keeps its old address (`id`), so saved passage links work.
"""
import collections, difflib, glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = re.compile(r'''^[\W\d_]*(?P<mr>M\s?[A-Za-z]{1,2}\s?[.,:;]*\s*[^\w\s]*\s*)?(?P<ch>(?:the\s+)?C[A-Za-z]{2}[A-Za-z]{2}[\s\-]+)?J\s?[uoü][.]?[sa][.]?t[il1]?[.]?[cio][ceo][eo]?\s*[^\w\s]*\s*''', re.I)
NAME = re.compile(r"(?:Van\s*De[a-z]+|M[c’'‘]{1,2}\s?[A-Za-z]+|O[’'‘]\s?[A-Za-z]+|[^\W\d_][^\W\d_’'.\-]*(?:[.\-][^\W\d_]{2,})?)", re.I)
# letters the scans take for one another in small capitals
ALIKE = str.maketrans({'r': 'e', 'b': 'e', 'c': 'e', 'n': 'h', 'k': 'h', 'l': 'i', 't': 'i', 'j': 'i', '1': 'i', 'g': 'o', 'd': 'o', 'q': 'o', '0': 'o', 'v': 'y', 'u': 'y'})
_J = None


def justices():
    global _J
    if _J is None:
        with open(os.path.join(ROOT, 'docs/data/justices.js'), encoding='utf-8') as f:
            s = f.read()
        _J = []
        for j in json.JSONDecoder().raw_decode(s, s.index('=') + 1)[0]['justices']:
            for r in j['roles']:
                a = re.search(r'\d{4}', r.get('start') or '')
                z = re.search(r'\d{4}', r.get('end') or '')
                if a:
                    _J.append((re.sub(r',?\s+(?:Jr\.?|Sr\.?|I{1,3})$', '', j['last']), 'Chief' in r['pos'], int(a[0]), int(z[0]) if z else 9999))
    return _J


def plain(s):
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', s.lower())


def like(a, b):
    a, b = plain(a), plain(b)
    if a == b:
        return 1.0
    return max(difflib.SequenceMatcher(None, a, b).ratio(), difflib.SequenceMatcher(None, a.translate(ALIKE), b.translate(ALIKE)).ratio() - .02)


def byline(a, year):
    """the byline with the Justice's name as it should read, or as it is when that can't be told"""
    m = HEAD.match(a or '')
    n = m and NAME.match(a, m.end())
    if not n or not year:
        return a
    chief = bool(m['ch'])
    sat = {j[0] for j in justices() if j[2] - 1 <= year <= j[3] + 1 and (not chief or j[1])}
    if not sat:
        return a
    best = sorted(((like(n[0], x), x) for x in sat), reverse=True)
    if best[0][0] < 1 and (best[0][0] < .72 or len(best) > 1 and best[0][0] - best[1][0] < .15):
        return a
    tail = a[n.end():].strip()
    if re.match(r'\W*[A-Z]?[a-z]*\W*$', tail) and not re.search(r'[a-z]{4}', tail):
        tail = ''                                     # stray marks after the name
    out = ('Mr. ' if m['mr'] else '') + ('Chief Justice ' if chief else 'Justice ') + best[0][1].replace("'", '’')
    return out + (tail if tail[:1] in ',;:.' else ' ' + tail if tail else '')


def fix(d, year, keep_id=False):
    """a whole opinion file's data; the number of bylines changed"""
    n = 0
    for o in d['ops']:
        old = o.get('a') or ''
        new = byline(old, year)
        if re.fullmatch(r'\W*(?:\d+\s+)?P[eo][re]\W*C[uü][ert][il1][ae]m\W*', old, re.I):
            new = 'Per Curiam'
        if new == old:
            continue
        trim = lambda s: re.sub(r'[,.:;\s]+$', '', s or '')  # noqa: E731
        p = o['p'][0]
        if trim(p[0]) == trim(old):                   # the byline opens the text too: change both, unless something is pinned to a letter in it
            if any(len(p) > k and p[k] for k in (2, 3, 4)) or any((x[0] if isinstance(x, list) else x) for x in p[1] or []):
                continue
            p[0] = new
        if keep_id:
            o.setdefault('id', '-'.join(x for x in (o['k'], re.sub(r'\s+', ' ', old).strip()) if x))
        o['a'] = new
        n += 1
    return n


def main():
    os.chdir(ROOT)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    show = int(args.pop(args.index(sys.argv[sys.argv.index('--show') + 1]))) if '--show' in sys.argv else 60
    with open('docs/data/scotus.js', encoding='utf-8') as f:
        s = f.read()
    year = {c['id'].replace('/', '_'): int(str(c.get('dec') or c.get('y') or '0')[:4] or 0) for c in json.JSONDecoder().raw_decode(s, s.index('=') + 1)[0]['cases']}
    seen, left, files, n = collections.Counter(), collections.Counter(), 0, 0
    for path in sorted(p for d in args or ['docs/data/op', 'data/raw/op_r2'] for p in glob.glob(d + '/*.js')):
        with open(path, encoding='utf-8') as f:
            s = f.read()
        i = s.index(']={') + 2
        d, end = json.JSONDecoder().raw_decode(s, i)
        y = year.get(os.path.basename(path)[:-3], 0)
        was = [o.get('a') for o in d['ops']]
        k = fix(d, y, keep_id=True)
        for a, o in zip(was, d['ops']):
            if a != o.get('a'):
                seen[f"{a} -> {o['a']}"] += 1
            elif a and not re.match(r"(?:Mr\. )?(?:Chief )?Justice [A-Z]|Per Curiam$", a):
                left[a] += 1
        if k:
            files, n = files + 1, n + k
            if '--write' in sys.argv:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(s[:i] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(n, 'bylines in', files, 'files')
    print('\n'.join(f'{c:5} {a}' for a, c in seen.most_common(show)))
    print('left as they are:', left.most_common(show))


if __name__ == '__main__':
    main()
