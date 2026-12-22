"""Founding-era word search (#/words): a positional word index of the site's founding-era library.

Corpus: the public-domain library texts written 1600-1840 (site-data/lib/*.js chapters, the Federalist, the founding documents
and the Acts of the first Congresses). A chapter is dated by a year in its title when it has one (collections such as
"Charters and Declarations of Liberty"), otherwise by its work's first year. Left out: later translations of older works
(Grotius, Rousseau, Machiavelli, Aristotle, Beccaria, Cicero, Glanvill), later commentary (McKechnie on Magna Carta, Kent in the 1889 revision) and
anything after 1840.

Every block (heading or paragraph) of every chapter is one "passage", numbered in order, so passage p of a chapter that starts
at s is block p - s of that chapter (the reader's ?p= anchor).

Outputs
  docs/data/fws-meta.js   window.FWS_META = {works, ch: [[work, n or key, year, start, title]], words per decade, shard list,
                          top: the most common words (own shards), stop: stopwords left out of nearby-word counts}
  data/raw/fws/<shard>.js window.FWS = window.FWS || {}; FWS["<shard>"] = {"word": "postings", ...}
      postings: entries joined by ";", each "<passage delta base36>:<pos>,<pos delta>..." (positions in base36, the first
      absolute within the passage, the rest as deltas)
  uploaded gzipped to r2:opinions/site/words/ (public base in FWS_META.base) by the "Site data to R2" workflow after a push
  (r2_site_data.py rebuilds the shards there when fws-meta.js is newer than the stored ones), or from the PC with --upload

Tokens: lower case, long s -> s, accents folded, letters and digits (apostrophes inside words kept). Old spellings stay as
printed ("publick", "perswade").

Run from the repo root:  python scripts/build_word_search.py [--upload]
"""
import datetime, json, os, re, subprocess, sys, unicodedata
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(ROOT, 'data', 'raw', 'fws')
BASE = 'https://opinions.lexconstitutio.com/site/words/'
NSHARD = 512
NTOP = 80
LO, HI = 1600, 1840
SKIP = {'grotius', 'rousseau-social-contract', 'machiavelli-discourses', 'aristotle-politics', 'mckechnie-magna-carta',
        'kent-commentaries-1', 'foreign-constitutions', 'conan', 'crs-sidebars', 'scotus-rules', 'scotus-guides',
        'judicial-conduct', 'year-end-reports', 'twentieth-century', 'cicero-republic', 'beccaria', 'glanville'}
STOP = set('''a an and are as at be been but by for from had has have he her his i if in into is it its may might more must
no nor not of on or our shall should so such than that the their them then there these they this those to under upon was we
were which who whom will with would you your all any can could do does did him me my one other same some only own very also
being every each made make much now out up what when where while how us said its being'''.split())


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_assign(path, key):
    s = open(path, encoding='utf-8').read()
    m = s.index(key + '=') + len(key) + 1
    return json.JSONDecoder().raw_decode(s[m:])[0]


def fold(s):
    s = s.replace('ſ', 's').replace('æ', 'ae').replace('Æ', 'Ae').replace('œ', 'oe').replace('’', "'").replace('‘', "'")
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c)).lower()


TOK = re.compile(r"[a-z0-9]+(?:'[a-z]+)*")


def tokens(s):
    return TOK.findall(fold(s))


def first_year(s):
    m = re.search(r'(1[0-9]{3})', str(s))
    return int(m.group(1)) if m else None


def b36(n):
    d = '0123456789abcdefghijklmnopqrstuvwxyz'
    if n == 0:
        return '0'
    o = ''
    while n:
        n, r = divmod(n, 36)
        o = d[r] + o
    return o


def shard_of(w):
    h = 0
    for ch in w:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return 'h' + str(h % NSHARD)


def corpus():
    """Yields (work id, chapter key, year, chapter title, [block texts])."""
    idx = load_js(os.path.join(DATA, 'lib-index.js'))
    works = []
    for w in idx:
        y0 = first_year(w.get('year'))
        if w['id'] in SKIP or y0 is None or y0 > HI:
            continue
        book = load_assign(os.path.join(ROOT, 'site-data', 'lib', w['id'] + '.js'), f'LIB_BOOKS["{w["id"]}"]')
        chs = []
        for n, (title, _) in enumerate(book['toc'], 1):
            y = first_year(title)
            y = y if (y and 1200 <= y <= 1900) else y0
            if not (LO <= y <= HI):
                continue
            ch = load_assign(os.path.join(ROOT, 'site-data', 'lib', f'{w["id"]}-{n}.js'), f'LIB_CHS["{w["id"]}-{n}"]')
            # a passage that mark_unclear.py marks as unreadable keeps its number but not its words
            chs.append((n, y, ch['t'], ['' if len(x) > 2 and x[2] else x[1] for x in ch['b']]))
        if chs:
            works.append(({'id': w['id'], 't': w['title'], 'a': w.get('author', ''), 'y': w.get('year', ''), 'k': 'book'}, chs))
    fed = load_js(os.path.join(DATA, 'library-federalist.js'))
    works.append(({'id': 'federalist', 't': 'The Federalist', 'a': 'Hamilton, Madison and Jay', 'y': '1787–1788', 'k': 'federalist'},
                  [(f['n'], 1787 if f['n'] <= 32 else 1788, f'No. {f["n"]}: {f["title"]}', f['paras']) for f in fed]))
    docs = load_js(os.path.join(DATA, 'library-documents.js'))
    works.append(({'id': 'documents', 't': 'Founding documents', 'a': '', 'y': '1689–1802', 'k': 'doc'},
                  [(d['id'], int(d['year']), d['title'], d['paras']) for d in docs if LO <= int(d['year']) <= HI]))
    st = load_js(os.path.join(DATA, 'library-statutes.js'))
    works.append(({'id': 'statutes', 't': 'Acts of the first Congresses', 'a': 'Congress', 'y': '1789–1795', 'k': 'statute'},
                  [(s['id'], int(s['year']), f'{s["chap"]}, {s["cong"]}th Congress: {s["title"]}'.replace('1th', '1st').replace('2th', '2nd').replace('3th', '3rd'),
                    s['paras']) for s in st if s.get('year') and LO <= int(s['year']) <= HI]))
    return works


def main():
    works = corpus()
    post = defaultdict(list)          # word -> [(passage, [positions])]
    freq = Counter()
    dec_words = Counter()
    work_words = Counter()
    W, CH = [], []
    pid = 0
    for wi, (meta, chs) in enumerate(works):
        W.append(meta)
        for key, y, title, blocks in chs:
            CH.append([wi, key, y, pid, title])
            for text in blocks:
                toks = tokens(text)
                dec_words[y // 10 * 10] += len(toks)
                work_words[wi] += len(toks)
                where = defaultdict(list)
                for i, t in enumerate(toks):
                    where[t].append(i)
                for t, ps in where.items():
                    post[t].append((pid, ps))
                    freq[t] += len(ps)
                pid += 1
    top = [w for w, _ in freq.most_common(NTOP)]
    topset = set(top)
    shards = defaultdict(dict)
    for w, lst in post.items():
        enc, prev = [], 0
        for p, ps in lst:
            pos = [b36(ps[0])] + [b36(b - a) for a, b in zip(ps, ps[1:])]
            enc.append(b36(p - prev) + ':' + ','.join(pos))
            prev = p
        shards[('w-' + w) if w in topset else shard_of(w)][w] = ';'.join(enc)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.js'):
            os.remove(os.path.join(OUT, f))
    size = 0
    for name, d in shards.items():
        s = 'window.FWS=window.FWS||{};window.FWS[' + json.dumps(name) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';\n'
        open(os.path.join(OUT, name + '.js'), 'w', encoding='utf-8', newline='\n').write(s)
        size += len(s.encode('utf-8'))
    # the 20,000 most common words with their counts, for ranking nearby words against how common each word is overall
    common = {w: c for w, c in freq.most_common(20000)}
    for wi, m in enumerate(W):
        m['w'] = work_words[wi]
    meta = {'v': datetime.datetime.now().strftime('%Y%m%d%H%M'), 'base': BASE, 'nshard': NSHARD, 'works': W, 'ch': CH, 'np': pid, 'dec': dict(sorted(dec_words.items())),
            'total': sum(dec_words.values()), 'top': top, 'stop': sorted(STOP), 'span': [LO, HI]}
    open(os.path.join(DATA, 'fws-meta.js'), 'w', encoding='utf-8', newline='\n').write(
        'window.FWS_META=' + json.dumps(meta, ensure_ascii=False, separators=(',', ':')) + ';\n')
    open(os.path.join(OUT, 'freq.js'), 'w', encoding='utf-8', newline='\n').write(
        'window.FWS=window.FWS||{};window.FWS["freq"]=' + json.dumps(common, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'{len(W)} works, {len(CH)} chapters, {pid:,} passages, {meta["total"]:,} words, {len(post):,} distinct words, '
          f'{len(shards)} shards, {size / 1e6:.1f} MB')
    print('by decade:', meta['dec'])
    if '--upload' in sys.argv:
        subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'r2_opinions_sync.py'), 'words'], check=True)


if __name__ == '__main__':
    sys.exit(main())
