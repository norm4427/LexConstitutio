"""Close the gaps that some PDFs' text has inside words: "th eir A djournm ent", "o f the P ocket V eto C lause", "M e m o r a n d u m".

The letters never change; only a space between two pieces goes, and only when a piece is not a word by itself and the pieces together
are one (scripts/text_words.txt.gz). Text without such gaps is returned as it is.

    from word_spacing import close_gaps
    python scripts/word_spacing.py FILE.js ... [--write]     the site's data files; without --write it reports and shows samples
    python scripts/word_spacing.py --abstracts [--write]     the other way round: spaces lost at line ends in article abstracts
"""
import collections
import html
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_check import known, words  # noqa: E402

TOKEN = re.compile(r"^([(\[“\"‘']*)([A-Za-z]+(?:[’'][a-z]{1,2})?)([)\]”\"’',.;:?!—-]*(?:\d{1,2})?)$")
LABEL = set('''part title class type section subsection subpart exhibit appendix schedule group clause paragraph subparagraph article chapter count
category item plan vitamin tab form table step phase option model grade level version hepatitis'''.split())
SHORT = set('am an as at be by do go he if in is it me my no of on or so to up us we id re vs dr mr ms jr st et al la de no'.split())
PHRASE = re.compile(r'(?:per|pro|inter) se|en (?:banc|masse|route|suite)|(?:or|quod|quo) ad|ad (?:hoc|litem|valorem|idem)|ex (?:post|parte|rel|officio)', re.I)
SMALL = set('the for of to by in it if no on or as at an is be we he his her not any all its was our one two may are had has who and'.split())
ONES = {'a', 'A', 'I', 'O'}


def word(w):
    """is this string a word on its own"""
    b = re.sub(r"[’'][a-z]{1,2}$", '', w)
    l = b.lower()
    if len(l) == 1:
        return b in ONES
    if len(l) == 2:
        return l in SHORT
    if not (b.islower() or b.isupper() or b[1:].islower()):
        return False
    return l in words() or len(l) > 6 and known(l)


ABBR = {'ct', 'cl', 'cf', 'ch', 'pt', 'sec', 'art', 'cir', 'dist', 'app', 'supp', 'stat', 'rev', 'reg', 'ed', 'eds', 'div', 'dep', 'gen', 'cong', 'op', 'const',
        'pp', 'ff', 'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'xi', 'xii', 'xiii', 'xiv'}


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'text_common.txt'), encoding='utf-8') as _f:
    COMMON = set(_f.read().split()) | ONES         # the 9,000 commonest words in the Supreme Court's opinions


def alone(p):
    """cost of leaving a token as it stands"""
    pre, w, post = p
    if word(w) and not (w.lower() in ABBR and post[:1] != '.' and not w.isupper()):
        return 1.0
    if post[:1] == '.' and (len(w) == 1 or w.lower() in ABBR):
        return 1.0
    if w[0].isupper() and len(w) >= 5 and w[1:].islower():      # a name
        return 1.6
    return 3.0


def join_run(ps):
    """ps: [(before, letters, after)] -> list of merged tokens, cheapest reading"""
    n = len(ps)
    costs = [alone(p) for p in ps]
    best = [(0.0, None)] + [(1e9, None)] * n
    for j in range(1, n + 1):
        best[j] = (best[j - 1][0] + costs[j - 1], j - 1)
        s = ps[j - 1][1]
        for i in range(j - 2, max(-1, j - 19), -1):
            a = ps[i]
            if a[2] or ps[i + 1][0]:                            # punctuation between the pieces
                break
            s = a[1] + s
            if len(s) > 18:
                break
            frag = ps[i:j]
            if all(c == 1.0 for c in costs[i:j]):
                continue
            up = [p[1] for p in frag[1:] if p[1][0].isupper()]
            if up and not s.isupper():
                continue
            if not word(s) or s.lower() in ABBR or len(s) == 2 and s.lower() not in SHORT:
                continue
            if len(frag) == 2 and len(a[1]) == 1 and costs[i + 1] == 1.0:
                before = ps[i - 1][1] if i else ''
                if before.lower() in LABEL or a[1].isupper() and before[:1].isupper() and before[1:].islower() and s.lower() not in ('the', 'that', 'this', 'these', 'those'):
                    continue                                    # "Part B and", "John F or"
            if len(frag) == 2 and len(a[1]) == 1 and costs[i + 1] == 1.0 and len(s) < 4 and s.lower() not in SMALL or s.lower() not in COMMON and len(s) < 4:
                continue                                        # "Part C at"
            if len(frag) == 2 and len(a[1]) == 1 and a[1].isupper() and frag[1][1] in SMALL | {'are', 'as', 'ad'} and (1e6 if rank(s) is None else rank(s)) >= 2500:
                continue                                        # "Exhibits A, B and C", "C as a"
            if i and PHRASE.fullmatch(ps[i - 1][1] + ' ' + a[1]) or any(PHRASE.fullmatch(frag[q][1] + ' ' + frag[q + 1][1]) for q in range(len(frag) - 1)):
                continue                                        # "per se"
            if len(s) == 2 and s.isupper():
                continue                                        # "U S"
            # a whole word at either end, with the rest a word too: "m ay be", "fo r a"
            if len(frag) > 2 and (frag[-1][1] in COMMON and s[:-len(frag[-1][1])] in COMMON or frag[0][1] in COMMON and s[len(frag[0][1]):] in COMMON):
                continue
            c = best[i][0] + (0.95 if s.lower() in SMALL else 1.0 if s.lower() in COMMON else 1.5) + 0.01 * (len(frag) - 1)
            if c < best[j][0]:
                best[j] = (c, i)
    out, j = [], n
    while j:
        i = best[j][1]
        out.append(ps[i][0] + ''.join(p[1] for p in ps[i:j]) + ps[j - 1][2])
        j = i
    return out[::-1]


def close_gaps(text, always=False):
    toks = re.split(r'( )', text)
    ps = [TOKEN.match(t) for t in toks[::2]]
    odd = sum(1 for m in ps if m and alone(m.groups()) == 3.0)
    n = sum(1 for m in ps if m)
    if not always and (odd < 3 or odd < 0.004 * n):
        return text
    out, run = [], []

    def flush():
        if run:
            out.extend(join_run(run))
            run.clear()
    for t, m in zip(toks[::2], ps):
        if m:
            run.append(m.groups())
        else:
            flush()
            out.append(t)
    flush()
    return ' '.join(out)


ENTITY = re.compile(r'&(?:amp|[lr][sd]quo|sect|nbsp|[mn]dash|hellip|#8\d{3}|[a-zA-Z](?:acute|grave|uml|circ|tilde|cedil));')
_RANK = {}


def rank(w):
    """how common a word is (0 = most common); 1e6 for a word that is only in the big list, None for no word"""
    if not _RANK:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'text_common.txt'), encoding='utf-8') as f:
            _RANK.update({v.strip(): i for i, v in enumerate(f)})
        _RANK.update({'a': 5})
    w = re.sub(r"[’']s$|[’']$", '', w).lower()
    return _RANK.get(w, 1e6 if len(w) > 4 and known(w) else None)


RUN = re.compile(r"[A-Za-z]{5,}(?:[’'][a-z]{1,2})?")


def open_runs(text, least=4):
    """put back the space that a PDF's line ends lost ("theground that", "supportsome"). Only in a text with at least `least` such places,
    and only where two common words make up a string that is no word. A repeated one is taken for a name or a coinage ("Fishkin",
    "gunmaking") unless one of its halves is a small word."""
    done, seen = set(), collections.Counter(RUN.findall(text or ''))

    def split(m):
        w = m.group(0)
        if known(re.sub(r"[’'].*$", '', w).lower()):
            return w
        best = None
        for i in range(1, len(w) - 1):
            a, b = w[:i], w[i:]
            if i == 1 and a not in 'aA':
                continue
            if any(c.isupper() for c in b[1:]) or (b[0].isupper() and a[-1].isupper()):
                continue
            x, y = rank(a), rank(b)
            if x is None or y is None or x + y >= 2e6:
                continue
            if not (b[0].isupper() and (a.islower() or min(len(a), len(b)) > 3 and max(x, y) < 3000)):
                if w[0].isupper() and not (min(x, y) < 40 and max(x, y) < 9000 and (len(b) > 3 or b in ('the', 'and', 'of', 'to', 'that')) and len(a) > 1):
                    continue
                if seen[w] > 1 and min(x, y) >= 40:
                    continue
            if i == 1 and y >= 9000 or re.fullmatch(r"\w{1,3}[’']s", b):
                continue
            k = (not b[0].isupper(), x + y)
            if best is None or k < best[0]:
                best = (k, a + ' ' + b)
        if best:
            done.add(best[1])
        return best[1] if best else w
    new = RUN.sub(split, text or '')
    small = sum(any(rank(p) is not None and rank(p) < 150 for p in d.split()) for d in done)
    return new if len(done) >= least and small * 3 >= len(done) else text


def abstracts(write):
    """open_runs over the article abstracts (site-data/articles/articles.js, field ab; build_article_shards.py copies them on), and
    character codes such as &rsquo; in any field turned into the character"""
    path, n, k, e = 'site-data/articles/articles.js', 0, 0, 0
    with open(path, encoding='utf-8', newline='') as f:
        s = f.read()
    i = s.index('=') + 1
    data, end = json.JSONDecoder().raw_decode(s, i)

    def plain(x):
        if isinstance(x, str):
            return ENTITY.sub(lambda m: html.unescape(m.group(0)), x)
        return [plain(v) for v in x] if isinstance(x, list) else x
    for r in data['articles']:
        for key, v in r.items():
            new = plain(v)
            if new != v:
                r[key] = new
                e += 1
        if isinstance(r.get('ab'), str):
            new = open_runs(r['ab'])
            if new != r['ab']:
                k += new.count(' ') - r['ab'].count(' ')
                r['ab'] = new
                n += 1
    if write and (n or e):
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(s[:i] + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(n, 'abstracts,', k, 'lost spaces put back;', e, 'fields with character codes')


def main():
    if '--abstracts' in sys.argv:
        return abstracts('--write' in sys.argv)
    write, st, ex = '--write' in sys.argv, collections.Counter(), []
    for path in (a for a in sys.argv[1:] if not a.startswith('--')):
        s = open(path, encoding='utf-8').read()
        m = list(re.finditer(r'\]\s*=\s*(?=[\[{])|^window\.\w+\s*=\s*(?=[\[{])', s))
        if not m:
            continue
        i = m[0].end() if len(m) == 1 else m[-1].end()
        data, end = json.JSONDecoder().raw_decode(s, i)

        def fix(x):
            if isinstance(x, str) and len(x) > 40 and not x.startswith('http'):
                y = close_gaps(x)
                if y != x:
                    st['passages'] += 1
                    st['gaps closed'] += x.count(' ') - y.count(' ')
                    ex.append((x, y))
                return y
            if isinstance(x, list):
                return [fix(v) for v in x]
            if isinstance(x, dict):
                return {k: fix(v) for k, v in x.items()}
            return x
        new = fix(data)
        if new != data:
            st['files'] += 1
            if write:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(s[:i] + json.dumps(new, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print(dict(st))
    random.seed(3)
    for x, y in random.sample(ex, min(8, len(ex))):
        import difflib
        a, b = x.split(' '), y.split(' ')
        ch = [(' '.join(a[i1:i2]), ' '.join(b[j1:j2])) for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if t != 'equal']
        print('  ', ' | '.join(f'{p} -> {q}' for p, q in ch[:12]))


if __name__ == '__main__':
    main()
