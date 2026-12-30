"""Looks for Social Security numbers printed in the texts the site keeps on R2.

    python scripts/private_scan.py DIR report.json     # every file under DIR; prints counts only
    python scripts/private_scan.py DIR --fix OUT       # the files private_numbers.mask() changes, gzipped into OUT, to go back to R2
Runs on GitHub (.github/workflows/private-scan.yml). Its log and files are public, so the report is encrypted there
for the one session that reads it (scripts/private_scan.pem is a public key; its private half is in no repository).
"""
import collections, gzip, json, multiprocessing, os, re, sys

from private_numbers import OUT, mask

D = '[-\u2010-\u2015\u2212]'
FORM = re.compile(rf'(?<![\w.$§/-])\d{{3}} ?{D} ?\d\d ?{D} ?\d{{4}}(?![\w/]|{D}\d)')
NAMED = re.compile(r'(?:[Ss]ocial [Ss]ecurity|SOCIAL SECURITY|\bSSA?N\b|\bS\.S\. ?(?:N\.|No|#)|\bSS ?(?:No|#))[^"{}\[\]]{0,60}?(?<![\w.$-])(\d{3}[ .–—-]{0,3}[\dA-Z]\d[ .–—-]{0,3}\d{4})(?![\w-])')

# numbers a scanner broke up: a letter for a digit, stray spaces, or the number set in the next box of a form
X = r'[\dOoIlSBAZ]'
S = r'[ .–—-]{0,3}'
BROKEN = re.compile(r'(?:[Ss]ocial [Ss]ecurity|SOCIAL SECURITY|\bSSA?N\b|\bS\.S\. ?(?:N\.|No|#)|\bSS ?(?:No|#)).{0,150}?(?<![\w.$])((?:' + X + S + '){8}' + X + r')(?!\w)')
SPACED = re.compile(rf'(?<![\w.$§/%-])\d ?\d ?\d ?{D} ?\d ?\d ?{D} ?\d ?\d ?\d ?\d(?![\w/%]|{D}\d)')


def broken(t):
    for m in BROKEN.finditer(t):
        if sum(c.isdigit() for c in m[1]) >= 7 and (re.search(D, m[1]) or not re.search(r'[ .]', m[1])):
            yield m.start(1), m.end(1)
    for m in SPACED.finditer(t):
        yield m.span()


def one(p):
    with open(p, 'rb') as f:
        b = f.read()
    try:
        b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
    except (OSError, EOFError):
        return p, None
    t = b.decode('utf-8', 'replace')
    if '\\u20' in t:
        t = re.sub(r'\\u(20[0-9a-fA-F]{2})', lambda m: chr(int(m[1], 16)), t)
    t = re.sub(r'\\[nrt]|\s', ' ', t)
    at = {m.start(): (m.end(), 'form') for m in FORM.finditer(t)}
    at.update({m.start(1): (m.end(1), 'named') for m in NAMED.finditer(t)})
    for a, b in broken(t):
        at.setdefault(a, (b, 'broken'))
    return p, [[k, t[a:b], t[max(0, a - 110):b + 50]] for a, (b, k) in sorted(at.items())]


def fix(a):
    p, to = a
    with open(p, 'rb') as f:
        b = f.read()
    b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
    try:
        t = b.decode('utf-8')
    except UnicodeDecodeError:
        return 0
    new = mask(t)
    if new == t:
        return 0
    json.loads(new[new.index(']=') + 2:].rstrip().rstrip(';') if new.startswith('window.OPINIONS') else new if p.endswith('.json') else '0')
    os.makedirs(os.path.dirname(to), exist_ok=True)
    with open(to, 'wb') as f:
        f.write(gzip.compress(new.encode(), 9, mtime=0))
    return new.count(OUT) - t.count(OUT)


def main():
    top, out = sys.argv[1], sys.argv[-1]
    files = [os.path.join(d, f) for d, _, fs in os.walk(top) for f in fs if not f.lower().endswith(('.pdf', '.mp3', '.png', '.jpg', '.bin'))]
    if '--fix' in sys.argv:
        with multiprocessing.Pool() as pool:
            n = [x for x in pool.imap_unordered(fix, [(p, os.path.join(out, os.path.relpath(p, top))) for p in files if p.endswith(('.js', '.json'))], 50) if x]
        return print(len(files), 'files read;', len(n), 'changed;', sum(n), 'numbers taken out', flush=True)
    got, bad, n = {}, 0, collections.Counter()
    with multiprocessing.Pool() as pool:
        for p, x in pool.imap_unordered(one, files, 50):
            if x is None:
                bad += 1
            elif x:
                got[os.path.relpath(p, top)] = x
                n.update(k for k, *_ in x)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(got, f, ensure_ascii=False)
    print(len(files), 'files read;', bad, 'unreadable;', len(got), 'files with something to look at;', dict(n), flush=True)


if __name__ == '__main__':
    main()
