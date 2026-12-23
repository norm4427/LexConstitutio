#!/usr/bin/env python3
"""The headings and everyday names of the U.S. Code sections courts cite most, for the U.S. Code search.

The word index (build_usc_search.py) ranks sections by the words in their text. This small list lets the search recognise a
section by what it is called: its heading, whatever the word endings ("threatening the president" and "Threats against
President"), or the name people use when the heading says something else ("mail fraud", data/usc_names.txt).
Read by docs/app-usc-heads.js.

Reads   docs/data/usc/cc.js and t<title>.js (built by build_uscode.py; --fetch copies them from the site's R2 mirror)
        and data/usc_names.txt
Writes  docs/data/usc-heads.js   window.USC_HEADS={"built":date,"s":[[title/section, heading, decisions citing it, [names]]]}
        docs/data/usc-forms.js   window.USC_FORMS="counterfeiting counterfeit counterfeits|..."  (--forms: the other endings of
        a word that the Code uses, most common first, read from data/raw/uscode/shards; build_usc_search.py --fetch-site copies it)

  python scripts/build_usc_heads.py            build (rerun after a U.S. Code refresh)
  python scripts/build_usc_heads.py --fetch    first, where docs/data/usc is missing
  python scripts/build_usc_heads.py --forms    the word endings (under a minute)
  python scripts/build_usc_heads.py --names    print every hand-kept name beside its section's heading
Test: tests/usc-heads.cjs
"""
from concurrent.futures import ProcessPoolExecutor
import collections
import datetime
import glob
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USC = os.path.join(ROOT, 'docs', 'data', 'usc')
SHARDS = os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards')
R2 = 'https://statutes.lexconstitutio.com/usc/data/'
LEAST = 8   # decisions citing a section


def value(text, after):
    return json.JSONDecoder().raw_decode(text[text.index(after) + len(after):])[0]


def read(name):
    return open(os.path.join(USC, name), encoding='utf-8').read()


def fetch():
    os.makedirs(USC, exist_ok=True)

    def get(name):
        q = urllib.request.Request(R2 + name, headers={'User-Agent': 'LexConstitutio/1.0 (static site build script)'})
        with urllib.request.urlopen(q, timeout=120) as r, open(os.path.join(USC, name), 'wb') as f:
            data = r.read()
            if data[:2] == b'\x1f\x8b':
                import gzip
                data = gzip.decompress(data)
            f.write(data)
    get('titles.js')
    get('cc.js')
    for t in value(read('titles.js'), 'USC_TITLES=')['titles']:
        get(f"t{t['t']}.js")


def common(path):
    """How many sections of one text file use each word."""
    from build_fulltext_index import words
    text = open(path, encoding='utf-8').read()
    seen = collections.Counter()
    for sec in json.JSONDecoder().raw_decode(text[text.index(']=') + 2:])[0].values():
        body = ' '.join(re.sub('<[^>]+>', ' ', x[2]) for x in sec.get('b') or [] if len(x) > 2 and x[2])
        seen.update(set(words(html.unescape(sec.get('h', '') + ' ' + body))))
    return seen


# words that share a beginning, not a meaning
APART = [('general', 'generat'), ('organ', 'organiz'), ('univers', 'universit'), ('commun', 'communit'), ('import', 'importan'), ('author', 'authorit'),
         ('author', 'authoriz'), ('part', 'partie'), ('state', 'station'), ('stat', 'statement'), ('part', 'partition'), ('part', 'partly'), ('part', 'parte'), ('inter', 'interest'), ('mean', 'meaning'), ('present', 'presentl')]


def forms():
    from build_points_index import stem
    total = collections.Counter()
    with ProcessPoolExecutor(4) as pool:
        for c in pool.map(common, glob.glob(os.path.join(SHARDS, '*', '*.js')), chunksize=20):
            total.update(c)
    groups = collections.defaultdict(list)
    for w, n in total.items():
        if n >= 2 and w.isalpha() and len(w) >= 4:
            s = stem(w)
            if len(s) > 5 and s[-1] == s[-2] and s[-1] in 'lrtp':
                s = s[:-1]   # cancell(ation), transferr(ed)
            groups[s].append(w)

    def apart(a, b):
        same = len(os.path.commonprefix([a, b]))
        return same < min(len(a), len(b)) - 1 or any(
            (x.startswith(p) and not x.startswith(q) and y.startswith(q)) for x, y in ((a, b), (b, a)) for p, q in APART)
    out = set()
    for ws in groups.values():
        ws.sort(key=lambda w: (-total[w], w))
        while ws:
            head = ws[0]
            near = [w for w in ws if w == head or not apart(head, w)]
            ws = [w for w in ws if w not in near]
            if len(near) > 1:
                out.add(' '.join(near[:6]))
    path = os.path.join(ROOT, 'docs', 'data', 'usc-forms.js')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_FORMS=' + json.dumps('|'.join(sorted(out))) + ';\n')
    print(f'{len(out)} words with other endings, {os.path.getsize(path) // 1024} KB')


def main():
    if '--forms' in sys.argv:
        return forms()
    if '--fetch' in sys.argv:
        fetch()
    cites = value(read('cc.js'), 'USC_CC=')
    heads = {}
    for t in value(read('titles.js'), 'USC_TITLES=')['titles']:
        t = t['t']
        path = os.path.join(USC, f't{t}.js')
        if not os.path.exists(path):
            continue

        def walk(nodes):
            for n in nodes or []:
                if isinstance(n[3], list):
                    walk(n[3])
                elif not n[2]:   # not repealed, omitted or transferred
                    heads[f'{t}/{n[0]}'] = re.sub(r'\s+', ' ', n[1]).strip()
        walk(value(read(f't{t}.js'), f'USC_T["{t}"]=')['tree'])
    names, bad = {}, []
    for ln, line in enumerate(open(os.path.join(ROOT, 'data', 'usc_names.txt'), encoding='utf-8'), 1):
        line = line.strip()
        if not line or line[0] == '#':
            continue
        key, _, rest = line.partition('=')
        key = key.strip()
        if key not in heads or key in names:
            bad.append(f'line {ln}: {key} ' + ('is listed twice' if key in names else 'is not a section in force'))
        names[key] = [x.strip() for x in rest.split(';') if x.strip()]
    if bad:
        sys.exit('\n'.join(bad))
    if '--names' in sys.argv:
        for k, v in names.items():
            print(f'{k:12} {heads[k][:80]:80} | {"; ".join(v)}')
        return
    rows = []
    for k, h in heads.items():
        n = sum(cites.get(k, [0]))
        if n >= LEAST or k in names:
            rows.append([k, h, n] + ([names[k]] if k in names else []))
    rows.sort(key=lambda r: -r[2])
    out = os.path.join(ROOT, 'docs', 'data', 'usc-heads.js')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_HEADS=' + json.dumps({'built': datetime.date.today().isoformat(), 's': rows}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'{len(rows)} sections, {len(names)} with names, {os.path.getsize(out) // 1024} KB')


if __name__ == '__main__':
    main()
