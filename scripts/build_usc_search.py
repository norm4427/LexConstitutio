"""Full-text search of the U.S. Code ("In the U.S. Code" on the search page, docs/app-search-text.js LexText.code).

The Code pages (#/code, scripts/build_uscode.py) find a section by its number, heading or popular name. This index finds the
sections whose text uses the words: every section of every title, ranked the same way as the search inside opinions
(scripts/build_fulltext_index.py, which this script imports so a word is split the same way in both indexes).

Sources (both public-domain works of the U.S. government):
  site      the default: the site's own section text, data/raw/uscode/shards/<T>/<n>.js (written by build_uscode.py from
            the Law Revision Counsel's release point; away from the PC, --fetch-site copies it from the site's R2 mirror
            together with docs/data/usc/titles.js, cc.js and the outlines). The index then matches what the Code pages show,
            paragraph for paragraph, and each result links to its subsection.
  govinfo   a fallback: the Government Publishing Office's newest edition of each title (www.govinfo.gov/content/pkg/
            USCODE-<year>-title<N>/html/USCODE-<year>-title<N>.htm, one HTML file per title; no key needed), fetched by
            --download into data/raw/usctext_src/ (gitignored). Older than the release point; its paragraphs are its own.
Each section is indexed by its heading (counted twice) and its statutory text; the notes, history and source credits are
left out, so a word found only in an amendment note does not bring a section up.

Outputs (OUT, default data/raw/usctext/; --local writes docs/data/usctext/ for a test without R2):
  p-<n>.js   window.LU_P=window.LU_P||{};LU_P[n]={"word":[df,"postings"],...}   the format of build_fulltext_index.py
             (impact groups "<impact b36>:<entry>,...", entry = <doc delta b36>["/<para b36>" per place])
             para: the index of the paragraph in the section's text (its "b" list on the Code page; govinfo: its <p> order)
  d-<n>.js   window.LU_D=window.LU_D||{};LU_D[n]=[[citation, heading, 2, "<title>/<key>", prior, shard], ...]  (DOCBLOCK
             per file); shard: the Code pages' text file that holds the section (--source site only), so a snippet
             needs no outline; prior: 0 for a repealed or empty section, else from the decisions citing it (cc.js)
  docs/data/usctext-meta.js  window.USCTEXT_META = {v, N, avgdl, cap, shards, block, levels, k1, b, base, built, src,
             titles: {title: [first section, end)}, editions: {title: "Release point 119-149 · November 23, 2026"}, counts}
Upload (PC):  python scripts/build_usc_search.py --upload   (data/raw/usctext -> r2:opinions/search/usctext/, gzip-encoded,
              with r2_opinions_sync.py's staging and rclone)

Run from the repo root (a full build takes about 2 minutes and 1.5 GB of memory):
  python scripts/build_usc_search.py                        build from the site's own text (PC: after build_uscode.py)
  python scripts/build_usc_search.py --fetch-site           first, away from the PC: copy that text from the R2 mirror
  python scripts/build_usc_search.py --download             fetch the govinfo edition (about 450 MB) ...
  python scripts/build_usc_search.py --source govinfo       ... and build from it instead
  python scripts/build_usc_search.py --local --titles 1,18  a small index in docs/data/usctext/ (base '') for a local test
  options: --titles 1,42 (only these titles), --cap N, --out DIR, --base URL, --site DIR, --meta FILE
  tests/usc-search.cjs builds a three-section index this way and runs the browser search against it.
"""
from concurrent.futures import ThreadPoolExecutor
import argparse, collections, glob, html, json, math, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_fulltext_index import words, fnv, b36, LEVELS, REFS, K1, B, DOCBLOCK  # noqa: E402  one tokenizer for both indexes

D = os.path.join(ROOT, 'docs', 'data')
RAW = os.path.join(ROOT, 'data', 'raw')
SRC = os.path.join(RAW, 'usctext_src')
SITE = os.path.join(RAW, 'uscode', 'shards')
BASE = 'https://opinions.lexconstitutio.com/search/usctext/'
REMOTE = 'r2:opinions/search/usctext/'
GOV = 'https://www.govinfo.gov/'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build script)'}
DEAD = re.compile(r'^\s*(?:\[?\s*(?:repealed|omitted|transferred|renumbered|vacant|reserved)\b)', re.I)


def log(*x):
    print('[%5.0fs]' % (time.time() - T0), *x, flush=True)


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                if r.status != 200 or '/error' in r.geturl():
                    raise IOError('HTTP %s %s' % (r.status, r.geturl()))
                return r.read()
        except Exception as e:
            if i == tries - 1 or '403' in str(e) or '404' in str(e):
                raise
            time.sleep(5 * (i + 1))


# ---------------------------------------------------------------- govinfo download

def editions():
    """{title id ("1", "42"): year} for the newest govinfo edition that has the title (govinfo's USCODE sitemaps)."""
    idx = get(GOV + 'sitemap/USCODE_sitemap_index.xml').decode('utf-8')
    years = sorted({int(y) for y in re.findall(r'USCODE_(\d{4})_sitemap\.xml', idx)}, reverse=True)[:3]
    out = {}
    for y in years:
        sm = get(GOV + 'sitemap/USCODE_%d_sitemap.xml' % y).decode('utf-8')
        for t in re.findall(r'USCODE-%d-title(\w+)' % y, sm):
            out.setdefault(t, y)
    return out


def download(only):
    os.makedirs(SRC, exist_ok=True)
    ed = editions()
    todo = sorted((t for t in ed if not only or t in only), key=lambda t: (int(re.match(r'\d+', t).group()), t))
    log('govinfo editions: %s' % ', '.join('%s:%d' % (t, ed[t]) for t in todo))
    for t in todo:
        y = ed[t]
        dst = os.path.join(SRC, 'title%s.htm' % t)
        name = 'USCODE-%d-title%s' % (y, t)
        if os.path.exists(dst) and open(dst, encoding='utf-8', errors='replace').read(4000).find('USCODE') >= 0 \
                and os.path.exists(dst + '.year') and open(dst + '.year').read().strip() == str(y):
            continue
        data = get(GOV + 'content/pkg/%s/html/%s.htm' % (name, name))
        with open(dst + '.part', 'wb') as f:
            f.write(data)
        os.replace(dst + '.part', dst)
        with open(dst + '.year', 'w') as f:
            f.write(str(y))
        log('title %s (%d): %.1f MB' % (t, y, len(data) / 1e6))
        time.sleep(1)


# ---------------------------------------------------------------- the site's own text, from its R2 mirror

SITE_R2 = 'https://statutes.lexconstitutio.com/usc/'   # app-code.js R2 (bucket "statutes")


def leaves(nodes):
    for n in nodes:
        if len(n) > 3 and isinstance(n[3], list):
            yield from leaves(n[3])
        else:
            yield n


def fetch_site(only):
    """Copy what the PC has after build_uscode.py from the site's R2 mirror: docs/data/usc/{titles,cc,t<T>}.js and every
    text shard into data/raw/uscode/shards/<T>/<n>.js. For a build away from the PC (the cloud)."""
    import gzip
    out = os.path.join(D, 'usc')
    os.makedirs(out, exist_ok=True)

    def fetch(url):
        data = get(url)
        return gzip.decompress(data) if data[:2] == b'\x1f\x8b' else data

    tj = fetch(SITE_R2 + 'data/titles.js')
    open(os.path.join(out, 'titles.js'), 'wb').write(tj)
    T = json.loads(tj.decode('utf-8').split('=', 1)[1].rstrip().rstrip(';'))
    rp = '%s&b=%s' % (T.get('rp', ''), T.get('built', ''))
    open(os.path.join(out, 'cc.js'), 'wb').write(fetch(SITE_R2 + 'data/cc.js'))
    total = 0
    for x in T['titles']:
        t = x['t']
        if only and t not in only:
            continue
        ol = fetch(SITE_R2 + 'data/t%s.js' % t)
        open(os.path.join(out, 't%s.js' % t), 'wb').write(ol)
        O = json.loads(ol.decode('utf-8').split('USC_T["%s"]=' % t, 1)[1].rstrip().rstrip(';'))
        shards = sorted({lf[3] for lf in leaves(O.get('tree') or []) if len(lf) > 3 and isinstance(lf[3], int)})
        d = os.path.join(SITE, t)
        os.makedirs(d, exist_ok=True)

        def one(n, t=t, d=d):
            f = os.path.join(d, '%d.js' % n)
            if os.path.exists(f):
                return 0
            data = fetch(SITE_R2 + 'text/%s/%d.js?rp=%s' % (t, n, rp))
            with open(f + '.part', 'wb') as g:
                g.write(data)
            os.replace(f + '.part', f)
            return len(data)
        with ThreadPoolExecutor(8) as ex:
            total += sum(ex.map(one, shards))
        log('title %s: %d shards' % (t, len(shards)))
    log('release point %s; %.0f MB of text' % (T.get('rp'), total / 1e6))


# ---------------------------------------------------------------- documents

_TAG = re.compile(r'<[^>]+>')
_WS = re.compile(r'\s+')


def plain(s):
    return _WS.sub(' ', html.unescape(_TAG.sub(' ', s))).strip()


def govinfo_docs(only):
    """Yield (title, key, heading, [paragraph text], edition note, None) for every section of the downloaded titles."""
    files = sorted(glob.glob(os.path.join(SRC, 'title*.htm')),
                   key=lambda f: (int(re.search(r'title(\d+)', f).group(1)), f))
    if not files:
        sys.exit('no govinfo download in %s (run with --download first)' % SRC)
    for f in files:
        t = re.search(r'title(\w+)\.htm$', f).group(1)
        if only and t not in only:
            continue
        s = open(f, encoding='utf-8', errors='replace').read()
        m = re.search(r'AUTHORITIES-PUBLICATION-NAME:([^>]*?)\s*-->', s)
        m2 = re.search(r'AUTHORITIES-LAWS-ENACTED-THROUGH-DATE:(\d{8})', s)
        note = ' · '.join(x for x in [m and m.group(1).strip(),
                                      m2 and 'laws through %s-%s-%s' % (m2.group(1)[:4], m2.group(1)[4:6], m2.group(1)[6:])] if x)
        parts = re.split(r'<!-- documentid:', s)
        for p in parts[1:]:
            head = p[:p.index('-->')]
            if 'usckey:' not in head:
                continue
            did = head.split()[0]                                   # "42_1983", "5a_..."
            if '_' not in did:
                continue
            tid, key = did.split('_', 1)
            if not key or key.startswith('-'):
                continue
            key = key.replace('\u2013', '-')
            hm = re.search(r'<h3 class="section-head">(.*?)</h3>', p, re.S)
            heading = plain(hm.group(1)) if hm else ''
            heading = re.sub(r'^(?:§+|Rule|Sec\.)\s*[\w.\-\u2013]+\.?\s*', '', heading).strip()
            body = re.search(r'<!-- field-start:statute -->(.*?)<!-- field-end:statute -->', p, re.S)
            paras = []
            if body:
                for blk in re.findall(r'<(p|h4|h5|td)\b[^>]*>(.*?)</\1>', body.group(1), re.S):
                    x = plain(blk[1])
                    if x:
                        paras.append(x)
            yield tid.lower(), key, heading, paras, note, None


def site_docs(only):
    """The same from the site's own text shards: data/raw/uscode/shards/<T>/<n>.js, window.USC_S["T/n"] = {key: section}."""
    files = glob.glob(os.path.join(SITE, '*', '*.js'))
    if not files:
        sys.exit('no site text shards in %s (run scripts/build_uscode.py first)' % SITE)

    def order(f):
        t, n = os.path.relpath(f, SITE).replace('\\', '/')[:-3].split('/')
        m = re.match(r'(\d+)(\w*)', t)
        return (int(m.group(1)) if m else 999, t, int(n) if n.isdigit() else 0)

    # federal titles only: the same folder holds the state codes ("dc1", "va18.2" ...), which the Code pages also show
    rp, federal = '', None
    tj = os.path.join(D, 'usc', 'titles.js')
    if os.path.exists(tj):
        try:
            T = json.loads(open(tj, encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
            rp = ' · '.join(x for x in ['Release point %s' % T.get('rp', ''), T.get('date', '')] if x)
            federal = {x['t'] for x in T.get('titles') or []}
        except Exception:
            pass
    for f in sorted(files, key=order):
        t, n = os.path.relpath(f, SITE).replace('\\', '/')[:-3].split('/')
        if (only and t not in only) or not (t in federal if federal else re.match(r'^\d+a?$', t)):
            continue
        s = open(f, encoding='utf-8').read()
        obj = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
        for key, sec in obj.items():
            paras = [plain(x[2]) if len(x) > 2 else '' for x in (sec.get('b') or [])]
            yield t, key, plain(sec.get('h') or ''), paras, rp, int(n)


def citing_counts():
    """{"T/key": decisions citing the section} from docs/data/usc/cc.js (window.USC_CC = {"18/924": [Supreme Court,
    courts of appeals], ...}), present on the PC and after --fetch-site; {} without it."""
    f = os.path.join(D, 'usc', 'cc.js')
    if not os.path.exists(f):
        return {}
    s = open(f, encoding='utf-8').read()
    i = s.find('window.USC_CC=')
    try:
        cc = json.JSONDecoder().raw_decode(s, i + len('window.USC_CC='))[0] if i >= 0 else {}
    except ValueError:
        return {}
    return {k: sum(x for x in (v if isinstance(v, list) else [v]) if isinstance(x, (int, float))) for k, v in cc.items()}


RULES = {'App': 'Fed. R. App. P.', 'Civil': 'Fed. R. Civ. P.', 'Evid': 'Fed. R. Evid.', 'Crim': 'Fed. R. Crim. P.',
         'Bkr': 'Fed. R. Bankr. P.'}


def cite(t, key):
    m = re.match(r'^(App|Civil|Evid|Crim|Bkr)-(.+)$', key)
    if m:                                                         # court rules in 18a and 28a: "Civil-12"
        r = m.group(2)
        supp = 'Supp. Soc. Sec. R. ' if r.startswith('SS') else 'Supp. R. ' if m.group(1) == 'Civil' and r in 'ABCDEFG' else ''
        return '%s %s%s' % (RULES[m.group(1)], supp, r.replace('SS', '') if supp else r)
    if key.startswith('plan-'):
        return 'Reorg. Plan %s (%s U.S.C. App.)' % (key[5:], t.rstrip('a'))
    if t.endswith('a') and t[:-1].isdigit():
        return '%s U.S.C. App. § %s' % (t[:-1], key)
    return '%s U.S.C. § %s' % (t, key)


# ---------------------------------------------------------------- index

def tokenize(heading, paras, bi):
    tf = collections.Counter()
    refs = {}
    dl = 0
    units = [(heading, None), (heading, None)] + [(p, i) for i, p in enumerate(paras)]
    for text, ref in units:
        ws = words(text)
        dl += len(ws)
        prev = None
        for w in ws:
            for term in ([w, prev + '_' + w] if prev is not None and bi and (prev + '_' + w) in bi else [w]):
                tf[term] += 1
                if ref is not None:
                    r = refs.setdefault(term, [])
                    if len(r) < REFS and (not r or r[-1] != ref):
                        r.append(ref)
            prev = w
    return dl, tf, refs


def choose_phrases(toks, cap):
    """Adjacent content-word pairs that act as legal phrases ("due process", "united states" ...): frequent, more
    frequent than chance, and with at least one word common enough that its own list is cut (where a phrase helps)."""
    N = len(toks)
    wdf = collections.Counter()
    for ws in toks:
        wdf.update(set(ws))
    big = {w for w, c in wdf.items() if c >= cap * 0.5}
    freq = {w for w, c in wdf.items() if c >= max(20, N // 1000)}
    bdf = collections.Counter()
    for ws in toks:
        bdf.update({a + '_' + b for a, b in zip(ws, ws[1:]) if a != b and a in freq and b in freq and (a in big or b in big)})
    keep = []
    for bw, c in bdf.items():
        a, b = bw.split('_')
        if c < 40:
            continue
        if c < 1.5 * wdf[a] * wdf[b] / N and c < 0.3 * min(wdf[a], wdf[b]):
            continue
        keep.append((c, bw))
    keep.sort(reverse=True)
    return {bw for _, bw in keep[:100000]}


def clear_out(out):
    os.makedirs(out, exist_ok=True)
    mine = re.compile(r'^[pd]-\d+\.js$')
    other = [f for f in os.listdir(out) if not mine.match(f)]
    if other:
        sys.exit('%s holds other files (%s ...); choose another --out' % (out, other[0]))
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))


def build(a, only):
    out = a.out or (os.path.join(D, 'usctext') if a.local else os.path.join(RAW, 'usctext'))
    base = a.base if a.base is not None else ('' if a.local else BASE)
    clear_out(out)
    src = list(site_docs(only) if a.source == 'site' else govinfo_docs(only))
    seen, docs = set(), []
    for t, key, heading, paras, note, shard in src:
        if (t, key) in seen:
            continue
        seen.add((t, key))
        docs.append((t, key, heading, paras, note, shard))
    N = len(docs)
    if not N:
        sys.exit('no sections found')
    cc = citing_counts()
    cap = a.cap or (2500 if N > 20000 else max(50, N // 8))
    log('sections: %d in %d titles; cap %d; citing counts for %d sections' % (N, len({d[0] for d in docs}), cap, len(cc)))

    sample = [words(' '.join([h, h] + p)) for _, _, h, p, _, _ in docs]
    bi = choose_phrases(sample, cap)
    del sample
    log('phrases kept: %d' % len(bi))

    P = collections.defaultdict(list)          # term -> [(n, tf, refs)]
    dls = []
    for n, (t, key, heading, paras, _, _) in enumerate(docs):
        dl, tf, refs = tokenize(heading, paras, bi)
        dls.append(dl)
        for term, c in tf.items():
            P[term].append((n, c, refs.get(term) or ()))
    avgdl = sum(dls) / max(1, sum(1 for x in dls if x))
    norm = [K1 * (1 - B + B * dl / avgdl) for dl in dls]
    log('tokenized; avg length %.0f words; %d terms' % (avgdl, len(P)))

    est = sum(min(len(L), cap) for L in P.values()) * 6
    nb = 64
    while nb < 8192 and est > nb * 64000:
        nb *= 2
    buckets = collections.defaultdict(dict)
    top = K1 + 1
    kept = 0
    for term, L in P.items():
        rows = []
        for n, c, rs in L:
            w = c * top / (c + norm[n])
            rows.append((max(1, min(LEVELS, int(round(w / top * LEVELS)))), n, '/'.join(b36(r) for r in rs)))
        df = len(rows)
        rows.sort(key=lambda x: (-x[0], x[1]))
        rows = rows[:cap]
        kept += len(rows)
        groups, i = [], 0
        while i < len(rows):
            q = rows[i][0]
            j = i
            while j < len(rows) and rows[j][0] == q:
                j += 1
            prev, ents = 0, []
            for _, n, rs in sorted(rows[i:j], key=lambda x: x[1]):
                ents.append(b36(n - prev) + ('/' + rs if rs else ''))
                prev = n
            groups.append(b36(q) + ':' + ','.join(ents))
            i = j
        buckets[fnv(term) % nb][term] = [df, ';'.join(groups)]
    del P
    pbytes = big = 0
    for k in range(nb):
        s = 'window.LU_P=window.LU_P||{};LU_P[%d]=%s;' % (k, json.dumps(buckets.get(k, {}), ensure_ascii=False, separators=(',', ':')))
        with open(os.path.join(out, 'p-%d.js' % k), 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        pbytes += len(s.encode('utf-8'))
        big = max(big, len(s.encode('utf-8')))
    log('postings: %d kept; %.1f MB in %d files (largest %d KB)' % (kept, pbytes / 1e6, nb, big // 1000))

    dbytes = 0
    for blk in range(0, N, DOCBLOCK):
        rows = []
        for t, key, heading, paras, _, shard in docs[blk:blk + DOCBLOCK]:
            k = '%s/%s' % (t, key)
            if DEAD.match(heading) or not paras:
                prior = 0
            else:
                prior = round(min(1.0, 0.15 + math.log10(cc.get(k, 0) + 1) / 3.5), 2)
            rows.append([cite(t, key), heading, 2, k, prior] + ([shard] if shard is not None else []))
        s = 'window.LU_D=window.LU_D||{};LU_D[%d]=%s;' % (blk // DOCBLOCK, json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        with open(os.path.join(out, 'd-%d.js' % (blk // DOCBLOCK)), 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        dbytes += len(s.encode('utf-8'))
    log('documents: %.1f MB in %d files' % (dbytes / 1e6, (N + DOCBLOCK - 1) // DOCBLOCK))

    eds, ranges = {}, {}
    for n, (t, _, _, _, note, _) in enumerate(docs):
        eds.setdefault(t, note)
        ranges.setdefault(t, [n, n])[1] = n + 1
    assert sum(b - a for a, b in ranges.values()) == N, 'sections of a title must be consecutive'
    meta = {'v': 1, 'N': N, 'avgdl': round(avgdl, 1), 'cap': cap, 'shards': nb, 'block': DOCBLOCK, 'levels': LEVELS,
            'k1': K1, 'b': B, 'base': base, 'built': time.strftime('%Y-%m-%d'), 'src': a.source,
            'titles': ranges, 'editions': eds, 'counts': {'titles': len(eds), 'phrases': len(bi)}}
    with open(a.meta or os.path.join(D, 'usctext-meta.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.USCTEXT_META=%s;' % json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
    log('wrote', os.path.relpath(a.meta or os.path.join(D, 'usctext-meta.js'), ROOT))


def upload():
    import r2_opinions_sync as R
    src = os.path.join(RAW, 'usctext')
    dst = os.path.join(R.STAGE, 'usctext')
    log('%d files gzipped' % R.stage(src, dst))
    subprocess.run([R.RCLONE, 'copy', dst, REMOTE, '--include', '*.js', '--checksum', *R.FLAGS,
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


def main():
    global T0
    T0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument('--download', action='store_true')
    ap.add_argument('--fetch-site', action='store_true')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--source', choices=['govinfo', 'site'], default='site')
    ap.add_argument('--titles', default='')
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--cap', type=int, default=0)
    ap.add_argument('--out', default='')
    ap.add_argument('--base', default=None)
    ap.add_argument('--site', default='', help='text shards to read with --source site (default data/raw/uscode/shards)')
    ap.add_argument('--meta', default='', help='where to write the meta file (default docs/data/usctext-meta.js)')
    a = ap.parse_args()
    if a.site:
        global SITE
        SITE = os.path.abspath(a.site)
    only = {x.strip().lower() for x in a.titles.split(',') if x.strip()}
    if a.download:
        return download(only)
    if a.fetch_site:
        return fetch_site(only)
    if a.upload:
        return upload()
    build(a, only)


if __name__ == '__main__':
    main()
