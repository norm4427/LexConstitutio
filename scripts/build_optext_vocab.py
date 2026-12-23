"""Every word in the opinion-text index, so "negligen!" and "wom*n" searches can look up each word they stand for.

Reads the index files of scripts/build_fulltext_index.py: data/raw/optext/p-*.js when they are on this machine, otherwise the
published copies at OPTEXT_META.base (8,192 small files on the site's own mirror; kept in data/raw/optext_words/). Writes
    docs/data/optext-words/<ab>.js   window.OPTEXT_WORDS["<ab>"] = "<n><rest> <count>,..."  the words that start with "ab", in
                                     order: n = letters shared with the word before (one base-36 digit), then the rest of
                                     the word, a space, and the number of opinions that hold it (base 36; left out when 1)
    docs/data/optext-words/index.js  window.OPTEXT_WORDS_INDEX = {"built": ..., "n": words, "files": ["ab", ...]}
"built" repeats the index's date, so the search page can tell when the two disagree. Run after every index build:
    python scripts/build_optext_vocab.py
--state does the same for the state courts' index: from data/raw/statetext/ to its own folder w/ (STATETEXT_WORDS), which is uploaded with it.
Test: node tests/boolean-search.cjs
"""
import collections, concurrent.futures, gzip, json, os, shutil, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'docs', 'data')
LOCAL = os.path.join(ROOT, 'data', 'raw', 'optext')
KEEP = os.path.join(ROOT, 'data', 'raw', 'optext_words')
OUT = os.path.join(D, 'optext-words')
META, VAR = 'optext-meta.js', 'OPTEXT_WORDS'
if '--state' in sys.argv:
    LOCAL = os.path.join(ROOT, 'data', 'raw', 'statetext')
    KEEP, OUT, META, VAR = KEEP + '_state', os.path.join(LOCAL, 'w'), 'statetext-meta.js', 'STATETEXT_WORDS'
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def b36(n):
    s = ''
    while True:
        n, r = divmod(n, 36)
        s = B36[r] + s
        if not n:
            return s


def meta():
    s = open(os.path.join(D, META), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def counts(M, n):
    """{word: opinions} of one index file."""
    local, kept = os.path.join(LOCAL, f'p-{n}.js'), os.path.join(KEEP, M['built'], f'{n}.json')
    if os.path.exists(kept):
        return json.load(open(kept, encoding='utf-8'))
    if os.path.exists(local):
        s = open(local, encoding='utf-8').read()
    else:
        req = urllib.request.Request(f"{M['base']}p-{n}.js?v={M['built']}", headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
        for i in range(5):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    b = r.read()
                break
            except OSError:
                if i == 4:
                    raise
                time.sleep(2 * (i + 1))
        s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
    d = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
    out = {w: e[0] for w, e in d.items() if '_' not in w}      # word pairs are left out
    os.makedirs(os.path.dirname(kept), exist_ok=True)
    json.dump(out, open(kept, 'w', encoding='utf-8'))
    return out


def pack(rows):
    out, prev = [], ''
    for w, n in rows:
        k = 0
        while k < min(len(w), len(prev), 35) and w[k] == prev[k]:
            k += 1
        out.append(B36[k] + w[k:] + (' ' + b36(n) if n > 1 else ''))
        prev = w
    return ','.join(out)


def main():
    M = meta()
    groups = collections.defaultdict(list)
    with concurrent.futures.ThreadPoolExecutor(24) as ex:
        for d in ex.map(lambda n: counts(M, n), range(M['shards'])):
            for w, n in d.items():
                groups[w[:2]].append((w, n))
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    for k, rows in groups.items():
        with open(os.path.join(OUT, k + '.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'(window.{VAR}=window.{VAR}||{{}})[' + json.dumps(k) + ']=' + json.dumps(pack(sorted(rows))) + ';')
    total = sum(map(len, groups.values()))
    with open(os.path.join(OUT, 'index.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{VAR}_INDEX=' + json.dumps({'built': M['built'], 'n': total, 'files': sorted(groups)}, separators=(',', ':')) + ';')
    print(f'{total:,} words in {len(groups)} files')


if __name__ == '__main__':
    main()
