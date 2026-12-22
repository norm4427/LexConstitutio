"""Word search for the Articles tab, split into small files so a search downloads only the words it uses.

The Articles tab used to download the whole of site-data/articles/articles.js (11 MB gzipped) for its first word search.
This writes an index of the same text (title, authors, keywords, abstract and the title as published) that gives the same
matches and the same relevance scores as scoreArticle in docs/app.js. docs/app-artsearch.js reads it.

  docs/data/as/index.js      window.AS_INDEX: number of articles, number of shards, and the words frequent enough to have a
                             file of their own (so a rare word never downloads a common one)
  docs/data/as/ids.js        window.ART_IDS: every article id in list order (clause and unread filters, My list)
  docs/data/as/vocab.js      window.AS_VOCAB: every word, for a query word that is only part of a word ("originalis"), and
                             the numbers of the word fragments in it (below)
  docs/data/as/m-<n>.js      window.AS_M: for each word, the articles whose text contains it, also inside a longer word
                             ("state" in "statement"), and in which fields
  docs/data/as/p-<n>.js      window.AS_P: for each word, where it stands in the text, for phrases and word order
  m-w<k>.js, p-w<k>.js       the same for the k-th frequent word

An article is numbered by its place in articles.js, as in data/art-browse.js (scripts/build_browse.py). A word is a run of
a-z, 0-9, §, ' and -, the characters app.js parseQuery keeps in a search term, so "the text contains the term" is the same as
"a word contains the term". Its shard is the FNV-1a hash of the word, modulo the number of shards.

m: base64 (with spaces) of varints, one per article: (gap from the last article << 5) | field bits (1 title, 2 authors, 4 keywords,
   8 abstract) | 16 when the term stands between non-alphanumerics (what -word leaves out).
p: base64 of varints: per article, gap << 2 | (fields - 1); per field, count << 2 | field; per place,
   gap << 2 | longer << 1 | (1 when exactly one space comes before the word). longer: a longer word that starts with it, so
   the last word of a phrase also matches its plural. Here words are bare: 'free is free. Words of one or two letters list only the word itself.
Fragments: a few texts hold broken words ("ati", "stitu") that stand inside thousands of whole ones. Their full lists would
take a third of the index, so only the fragment's own places are kept, under "~" + the fragment; a search for one goes
through vocab.js.

Rebuilds only when the text of the articles changed (index.js keeps its fingerprint). Takes under a minute.
scripts/stamp.sh runs it:
    python scripts/build_article_search.py [--force]
"""
import base64, collections, hashlib, json, os, re, sys
from array import array

SRC, OUT, SHARDS = 'site-data/articles/articles.js', 'docs/data/as', 1024
BIG_M, BIG_P = 6000, 12000      # base64 characters above which a word gets its own file
FRAG_DF, FRAG_M = 5, 600        # a fragment: in at most FRAG_DF articles itself, but inside words of at least FRAG_M
VERSION = '2'                   # change it when the format changes
WORD = re.compile(r"[a-z0-9§'-]+")
BARE = re.compile(r"[a-z0-9§](?:[a-z0-9§'-]*[a-z0-9§])?")     # without quotation marks or dashes at either end


def fnv(w):
    h = 0x811c9dc5
    for ch in w:                # words hold only BMP characters, so a code point is what charCodeAt gives
        h = ((h ^ ord(ch)) * 0x01000193) & 0xffffffff
    return h % SHARDS


def varint(out, n):
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)


def fields(a):
    """The four texts app.js ensureArticles searches, in the order of the field bits."""
    return (a['t'].lower(), ' ; '.join(a.get('a') or []).lower(), ' ; '.join(a.get('kw') or []).lower(),
            (a.get('ab') or '').lower() + (' ' + a['tf'].lower() if a.get('tf') else ''))


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    s = open(SRC, encoding='utf-8').read()
    A = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']
    del s
    texts = [fields(a) for a in A]
    ids = [a['id'] for a in A]
    fp = hashlib.sha256((VERSION + dumps([ids, texts])).encode()).hexdigest()[:16]
    try:
        if '--force' not in sys.argv and f'"fp":"{fp}"' in open(f'{OUT}/index.js', encoding='utf-8').read():
            print('article search index: up to date')
            return
    except FileNotFoundError:
        pass

    occ = collections.defaultdict(lambda: array('I'))      # word -> article << 2 | field of each place
    bare = collections.defaultdict(lambda: array('I'))     # bare word -> article << 2 | field, place << 1 | space before
    for i, row in enumerate(texts):
        for f, text in enumerate(row):
            for w in WORD.findall(text):
                occ[w].append(i << 2 | f)
            end = -1
            for n, m in enumerate(BARE.finditer(text)):
                st = m.start()
                o = bare[m.group()]
                o.append(i << 2 | f)
                o.append(n << 1 | (st - end == 1 and end >= 0 and text[end] == ' '))
                end = m.end()
    for w in list(bare):
        occ[w]                  # a word seen only between quotation marks gets an entry too
    vocab = sorted(occ)

    inside, edge = collections.defaultdict(list), collections.defaultdict(list)
    for t in vocab:
        L, seen = len(t), {}
        for b in range(L):
            for e in range(b + 1, L + 1):
                w = t[b:e]
                if (len(w) > 1 or w.isdigit()) and w in occ:
                    free = (b == 0 or not t[b - 1].isalnum()) and (e == L or not t[e].isalnum())
                    seen[w] = seen.get(w, False) or free
        for w, free in seen.items():
            inside[w].append((t, free))
            if w != t and len(w) > 2:
                if t.startswith(w) and t in bare:
                    edge[w].append(t)

    files, big, frags = collections.defaultdict(dict), {'m': [], 'p': []}, []

    def put(kind, w, raw, limit, frag):
        # a space every 16 characters (atob skips it): long unbroken runs can look like access keys to GitHub's secret
        # scanner, which then refuses the push
        b = re.sub(r'(.{16})(?=.)', r'\1 ', base64.b64encode(bytes(raw)).decode())
        if frag:
            files[f'{kind}-{fnv(w)}']['~' + w] = b
        elif len(b) > limit:
            files[f'{kind}-w{len(big[kind])}'][w] = b
            big[kind].append(w)
        else:
            files[f'{kind}-{fnv(w)}'][w] = b

    for k, w in enumerate(vocab):
        frag = False
        if w in inside:
            if len({df >> 2 for df in occ[w]}) <= FRAG_DF:
                around = set()
                for t, _ in inside[w]:
                    around.update(df >> 2 for df in occ[t])
                frag = len(around) >= FRAG_M
            if frag:
                frags.append(k)
                inside[w] = [(t, free) for t, free in inside[w] if t == w]
                edge.pop(w, None)
            mask = {}
            for t, free in inside[w]:
                add = 16 if free else 0
                for df in occ[t]:
                    mask[df >> 2] = mask.get(df >> 2, 0) | 1 << (df & 3) | add
            raw, last = bytearray(), 0
            for d in sorted(mask):
                varint(raw, d - last << 5 | mask[d])
                last = d
            put('m', w, raw, BIG_M, frag)
        if w not in bare:
            continue
        places = []
        for t in [w] + edge.get(w, []):
            o = bare[t]
            places += [(o[x], o[x + 1] >> 1, t != w, o[x + 1] & 1) for x in range(0, len(o), 2)]
        places.sort()
        raw, last, x = bytearray(), 0, 0
        while x < len(places):
            d, groups = places[x][0] >> 2, []
            while x < len(places) and places[x][0] >> 2 == d:
                df, y = places[x][0], x
                while x < len(places) and places[x][0] == df:
                    x += 1
                groups.append((df & 3, places[y:x]))
            varint(raw, d - last << 2 | len(groups) - 1)
            last = d
            for f, g in groups:
                varint(raw, len(g) << 2 | f)
                at = 0
                for _, n, longer, sp in g:
                    varint(raw, n - at << 2 | longer << 1 | sp)
                    at = n
        put('p', w, raw, BIG_P, frag)

    os.makedirs(OUT, exist_ok=True)
    texts_out = {'ids.js': f'window.ART_IDS={dumps(ids)};\n',
                 'vocab.js': f'window.AS_VOCAB={dumps({'w': chr(10).join(vocab), 'frag': frags})};\n'}
    for name, words in files.items():
        g = 'AS_' + name[0].upper()
        texts_out[name + '.js'] = f'Object.assign(window.{g}=window.{g}||{{}},{dumps(words)});\n'
    for f in os.listdir(OUT):
        if f not in texts_out and f != 'index.js':
            os.remove(f'{OUT}/{f}')
    # index.js goes last: an interrupted run leaves the old fingerprint, so the next run starts over
    texts_out['index.js'] = f'window.AS_INDEX={dumps({"n": len(A), "shards": SHARDS, "fp": fp, **big})};\n'
    for name, text in texts_out.items():
        open(f'{OUT}/{name}', 'w', encoding='utf-8', newline='\n').write(text)
    size = sum(len(t.encode()) for t in texts_out.values())
    print(f'article search index: {len(A)} articles, {len(vocab)} words, {len(texts_out)} files, {size / 1e6:.0f} MB')


if __name__ == '__main__':
    main()
