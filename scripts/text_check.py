"""Find garbled text before readers or the search index see it: scanning errors, broken encodings, words cut or run together.

    python scripts/text_check.py PATH ...             files or folders (.js, .json, .jsonl, .txt, .gz of these); worst passages first
        --min 5       report passages with at least this many odd words per 100 (default 5)
        --show 20     how many to print
        --fail 0.5    exit with an error when more than this percent of the passages are garbled (for a build step)

    from text_check import check, is_garbled, drop_garbled
    check(text)        -> {'words', 'odd', 'rate', 'marks', 'verdict', 'samples'}   verdict: ok, suspect or garbled
    is_garbled(text)   -> True when a passage should not be shown or indexed as it stands

It only finds; it never changes a word. Law Latin, names, bracketed alterations ("[s]tate") and long-s printings are not counted
as odd words. The word list (scripts/text_words.txt.gz) is the SCOWL dictionaries plus words the courts' typeset opinions use.
"""
import collections
import gzip
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
_W = {}
TOK = re.compile(r"(?<![\w\[\]’'./@-])[a-z]{2,}(?![\w\[\]@/]|[’'][a-rt-z]|\.[a-z])")
ENCODING = re.compile('[\ufffd\ue000-\uf8ff\x00-\x08\x0b\x0c\x0e-\x1f]|\\(cid:\\d+\\)|Ã[\x80-\xbf©¨¡]|â€')
TAG = re.compile(r'</?[a-z][a-z0-9]*(?:\s[^<>]*)?/?>', re.I)
HTML = re.compile(r'&(?:nbsp|quot|lt|gt|amp;\w+|#\d+);')
SCAN = re.compile(r'[■•^~|¦\\¬«»□▪♦¿¡](?=\w)|(?<=\w)[■^~|¦\\¬«»□▪♦]')
BROKEN = re.compile('[a-z]\xad\\s+[a-z]')                   # a line-end hyphen left inside a word


def words():
    if not _W:
        _W['w'] = frozenset(gzip.open(os.path.join(HERE, 'text_words.txt.gz'), 'rt', encoding='utf-8').read().split('\n'))
    return _W['w']


def known(w):
    L = words()
    if w in L:
        return True
    for suf, rep in (('s', ''), ('es', ''), ('ed', ''), ('ed', 'e'), ('ing', ''), ('ing', 'e'), ('ly', ''), ('ness', ''), ('ability', 'able')):
        if len(w) > len(suf) + 3 and w.endswith(suf) and w[:-len(suf)] + rep in L:
            return True
    for pre in ('non', 'un', 're', 'pre', 'over', 'under', 'sub', 'co', 'inter', 'anti', 'mis', 'counter', 'post', 'multi'):
        if len(w) > len(pre) + 3 and w.startswith(pre) and w[len(pre):] in L:
            return True
    # old printings set the long s, which the scans read as f: "fuch" for "such"
    return 'f' in w and any(w[:i] + 's' + w[i + 1:] in L for i, c in enumerate(w) if c == 'f') and len(w) > 3


def check(text):
    text = TAG.sub(' ', text or '')
    t = ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c))
    toks = TOK.findall(t)
    odd = [w for w in toks if not known(w)]
    marks = collections.Counter()
    for name, rx in (('encoding', ENCODING), ('html', HTML), ('scan marks', SCAN), ('broken words', BROKEN)):
        n = len(rx.findall(text or ''))
        if n:
            marks[name] = n
    n = len(toks)
    rate = 100 * len(odd) / n if n else 0
    hard = marks['encoding'] + marks['scan marks'] / 2
    # letters apart ("t h e") and mostly-symbol text do not reach the word count
    alone = len(re.findall(r'(?:\b[A-Za-z] ){5,}', t))
    letters = sum(c.isalpha() or c.isspace() for c in text or '')
    symbols = len(text or '') > 80 and letters < 0.55 * len(text) and not re.search(r'\d{2}', text)
    # one repeated name or foreign term is not a scan error: count different words
    kinds = len(set(odd))
    if n >= 8 and kinds >= 3 and (rate >= 12 or (rate >= 6 and hard >= 2)) or hard >= max(3, n / 25) or alone or symbols:
        v = 'garbled'
    elif kinds >= 2 and rate >= 4 or hard >= 1 or marks['html'] or marks['broken words']:
        v = 'suspect'
    else:
        v = 'ok'
    return {'words': n, 'odd': len(odd), 'rate': round(rate, 1), 'marks': dict(marks), 'verdict': v, 'samples': list(dict.fromkeys(odd))[:8]}


FOREIGN = re.compile(r'\b(?:que|del|los|las|una|por|para|qui|quod|cum|vel|sive|aut|nec|sunt|esse|dans|les|des|une|est|und|der|die|von|leur|dont)\b')


def is_garbled(text):
    r = check(text)
    if r['verdict'] != 'garbled':
        return False
    return not (len(FOREIGN.findall(text)) >= max(3, r['words'] / 12) and not r['marks'])     # a passage in Latin, French or Spanish


def drop_garbled(passages, get=lambda x: x):
    """the passages fit to show or index"""
    return [p for p in passages if not is_garbled(get(p))]


# ---------------------------------------------------------------- reading any data file
def strings(x, path=''):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from strings(v, f'{path}[{i}]')
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from strings(v, f'{path}.{k}')


def read(path):
    op = gzip.open if path.endswith('.gz') else open
    s = op(path, 'rt', encoding='utf-8', errors='replace').read()
    base = path[:-3] if path.endswith('.gz') else path
    if base.endswith('.txt'):
        return [(f'¶{i}', p) for i, p in enumerate(re.split(r'\n\s*\n|\f', s))]
    if base.endswith('.jsonl'):
        return [y for i, l in enumerate(s.splitlines()) if l.strip() for y in strings(json.loads(l), f'{i}')]
    out, dec = [], json.JSONDecoder()
    i = 0
    if base.endswith('.js'):                              # one or more  window.X = {...};  or  X[...] = {...};
        while True:
            m = re.compile(r'[=(,]\s*(?=[\[{]["\[{\d])').search(s, i)
            if not m:
                break
            try:
                v, i = dec.raw_decode(s, m.end())
                out += strings(v)
            except ValueError:
                i = m.end()
        return out
    return list(strings(json.loads(s)))


def _file(path):
    n, bad = 0, []
    try:
        items = read(path)
    except Exception as e:
        return path, 0, [(100, path, '', {'verdict': 'unreadable: ' + str(e)[:60], 'rate': 100, 'samples': []}, '')]
    for loc, t in items:
        if len(t) < 60 or ' ' not in t or t.startswith('http') or len(t) > 200 and t.count(' ') < len(t) / 40:
            continue
        for k in range(0, len(t), 4000):                  # long texts in pieces, so one bad page stands out
            piece = t[k:k + 4000]
            n += 1
            r = check(piece)
            if r['verdict'] != 'ok':
                r['garbled'] = is_garbled(piece)
                bad.append((r['rate'] + 5 * sum(r['marks'].values()), path, loc + (f'+{k}' if k else ''), r, piece[:160]))
    return path, n, bad


def opt(name, d):
    return type(d)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else d


def main():
    from multiprocessing import Pool
    lo, show, fail = opt('--min', 5.0), opt('--show', 20), opt('--fail', -1.0)
    skip = {sys.argv[sys.argv.index(o) + 1] for o in ('--min', '--show', '--fail') if o in sys.argv}
    files = []
    for a in (x for x in sys.argv[1:] if not x.startswith('--') and x not in skip):
        if os.path.isdir(a):
            files += [os.path.join(d, f) for d, _, fs in os.walk(a) for f in fs if re.search(r'\.(?:js|json|jsonl|txt)(?:\.gz)?$', f)]
        else:
            files.append(a)
    total, garbled, suspect, worst = 0, 0, 0, []
    words()
    by = collections.Counter()
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for path, n, bad in pool.imap_unordered(_file, files, chunksize=8):
            total += n
            for b in bad:
                if b[3].get('garbled') or b[3]['verdict'].startswith('unread'):
                    garbled += 1
                    by[path] += 1
                else:
                    suspect += 1
                if b[0] >= lo:
                    worst.append(b)
    worst.sort(key=lambda b: (-bool(b[3].get('garbled')), -b[0]))
    pct = 100 * garbled / total if total else 0
    print(f'{len(files)} files, {total} passages: {garbled} garbled ({pct:.2f}%), {suspect} to look at')
    for f, n in by.most_common(8):
        print(f'  {n:5d}  {f}')
    for _, path, loc, r, t in worst[:show]:
        print(f"{r['verdict']} {r['rate']}% {path} {loc} {r['samples']} {r.get('marks') or ''}\n    {t!r}")
    if fail >= 0 and pct > fail:
        sys.exit(f'more than {fail}% garbled')


if __name__ == '__main__':
    main() if len(sys.argv) > 1 else print(__doc__)
