"""Follow and alerts: the digest the browser compares against, and the feeds for followed things and saved searches.

Readers follow a Supreme Court case, a doctrine, a major federal statute or a circuit split; what they follow is kept in
their browser only (localStorage, no account, nothing uploaded). On each visit docs/app-alerts.js loads only the digest
shards that hold the things they follow, compares each one with the snapshot kept when they followed it (or last marked it
seen), and says what changed. This script writes that digest and the feeds.

  docs/data/follow/<0-31>.js   window.FOLLOW: key -> signature, split into 32 shards by an FNV-1a hash of the key (the same
                               hash as shardOf() in app-alerts.js), so a visit loads a few KB instead of the whole digest.
    c:<case id>     [Supreme Court decisions citing it, courts of appeals decisions citing it, citator flag]
                    (data/citator/*.js, site-data/csc/*.js, data/citator-flags.js; flag letters as in app-flags.js; 'a' added
                    when it relies on an overruled precedent). Cases nothing cites and nothing flags are left out.
    d:<doctrine>    [cases, articles, newest case [id, name, year], newest article [id, title, year], text hash]
                    (data/doctrines.js with its full lists in data/doctrine-lists/; newest article = first in articles.js, which lists newest first;
                    text hash = CRC-32 of the doctrine's governing texts in data/doctrine-texts.js)
    s:<statute>     [cases, newest case [id, name, year]] (data/statutes.js cases + data/statute-notes.js)
    p:<split id>    [circuits per side "ca1 ca4|ca3", decisions noting the split, newest [date, court, name],
                     Supreme Court cases that resolved it, cases the Court agreed to hear, petitions "docket:status"]
                    (data/splits.js, data/certwatch-links.js)
    The key "_g" in every shard is the date the digest was built.

  docs/feeds/ (Atom, same format as scripts/build_feeds.py)
    doctrine-<id>.xml   the newest cases and articles in each doctrine (30 entries)
    journal-<id>.xml    the 30 newest articles in each journal with at least JOURNAL_MIN articles in the index
    clause-<id>.xml     the 30 newest articles tagged with each constitutional clause (data/clause-articles.js)
    circuit-splits.xml  the 40 circuit splits with the latest activity; a new decision on a split makes a new entry
  The feed list in docs/data/feeds.js (window.FEEDS, written by build_feeds.py) gets these feeds added, so the Data page
  and the saved-search feed links can find them.

No abstracts or opinion text go into feeds. Run from the repo root after the data files are rebuilt:
  python scripts/build_follow.py            (build_feeds.py also runs it at the end)
"""
import datetime, json, os, re, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_feeds import feed, load_js, ROOT, OUT  # noqa: E402

DATA = os.path.join(ROOT, 'docs', 'data')
SHARDS = 32
JOURNAL_MIN = 25
PREFIXES = ('doctrine-', 'journal-', 'clause-', 'circuit-splits')
NAME_MAX = 90


def shard_of(key):
    """FNV-1a over the key's characters; app-alerts.js computes the same number."""
    h = 0x811c9dc5
    for ch in key:
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xffffffff
    return h % SHARDS


def short(s):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    return s if len(s) <= NAME_MAX else s[:NAME_MAX - 1].rsplit(' ', 1)[0] + '…'


def load_parts(folder, glob_name):
    """Merge the per-year files that use window.X=window.X||{};Object.assign(window.X,{...});"""
    out = {}
    d = os.path.join(DATA, folder)
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        if not f.endswith('.js'):
            continue
        s = open(os.path.join(d, f), encoding='utf-8').read()
        i = s.index('Object.assign(window.' + glob_name + ',') + len('Object.assign(window.' + glob_name + ',')
        out.update(json.loads(s[i:].rstrip().rstrip(';').rstrip(')')))
    return out


def case_date(c):
    return c.get('dec') or (str(c.get('y') or '') + '-01-01' if c.get('y') else '')


def main():
    today = datetime.date.today().isoformat()
    S = load_js('scotus.js')
    cases = {c['id']: c for c in S['cases']}
    D = load_js('../../site-data/articles/articles.js')
    arts = D['articles']
    art_pos = {a['id']: i for i, a in enumerate(arts)}
    art_by = {a['id']: a for a in arts}
    gen = D.get('generated') or today
    digest = {}

    # ---- cases
    CT = load_parts('citator', 'CITATOR')
    CC = load_parts('../../site-data/csc', 'CSC')
    F = load_js('citator-flags.js')
    flag = {}
    for k in ('y', 'o', 'p', 'r'):          # the strongest flag wins (same order as app-flags.js)
        for cid in F.get(k, []):
            flag[cid] = k
    relies = set(F.get('a', []))
    for cid in set(CT) | set(CC) | set(flag) | relies:
        sc = (CT.get(cid) or {}).get('n') or 0
        cc = (CC.get(cid) or {}).get('n') or 0
        fl = flag.get(cid, '') + ('a' if cid in relies else '')
        if sc or cc or fl:
            digest['c:' + cid] = [sc, cc, fl]
    n_cases = sum(1 for k in digest if k.startswith('c:'))

    def case_ref(cid):
        c = cases.get(cid)
        return [cid, short(c['n']), int(str(c.get('y') or 0)[:4] or 0)] if c else 0

    def newest_case(ids):
        known = [i for i in ids if i in cases]
        return max(known, key=lambda i: (case_date(cases[i]), i)) if known else None

    # ---- doctrines
    DO = load_js('doctrines.js')
    for d in DO['d']:
        # the newest case and article come from the doctrine's full lists (doctrine-lists/<id>.js): doctrines.js keeps only
        # the most cited 400 cases and 300 articles, which leaves out most new decisions and new scholarship
        try:
            FL = load_js(os.path.join('doctrine-lists', d['id'] + '.js'))
            d['cases'], d['articles'] = FL['c'], [a for a, _ in FL['a']]
        except (OSError, ValueError):
            pass
    try:
        TX = load_js('doctrine-texts.js').get('d', {})
    except (OSError, ValueError):
        TX = {}
    for d in DO['d']:
        cids = [c[0] for c in d.get('cases', [])]
        nc = newest_case(cids)
        aids = [a for a in d.get('articles', []) if a in art_pos]
        na = min(aids, key=art_pos.get) if aids else None
        th = format(zlib.crc32(json.dumps(TX.get(d['id'], {}), sort_keys=True).encode()) & 0xffffffff, '08x') if d['id'] in TX else ''
        digest['d:' + d['id']] = [d.get('nCases', len(cids)), d.get('nArticles', len(aids)), case_ref(nc) if nc else 0,
                                  [na, short(art_by[na]['t']), art_by[na].get('y') or 0] if na else 0, th]

    # ---- major federal statutes
    ST = load_js('statutes.js')
    try:
        NOTES = load_js('statute-notes.js').get('s', {})
    except (OSError, ValueError):
        NOTES = {}
    for s in ST['statutes']:
        ids = list(dict.fromkeys(list(s.get('cases') or []) + [r[0] for r in NOTES.get(s['id'], [])]))
        ids = [i for i in ids if i in cases]
        nc = newest_case(ids)
        digest['s:' + s['id']] = [len(ids), case_ref(nc) if nc else 0]

    # ---- circuit splits
    SP = load_js('splits.js')
    try:
        CW = load_js('certwatch-links.js')
    except (OSError, ValueError):
        CW = {}
    split_rows = []
    for x in SP['s']:
        ds = x.get('ds') or []
        newest = max(ds, key=lambda d: (str(d[2]), str(d[0]))) if ds else None
        sides = '|'.join(' '.join(sorted(sd.get('c') or [])) for sd in x.get('sides') or [])
        cert = sorted({f"{CW[str(d[0])][0]}:{CW[str(d[0])][1]}" for d in ds if str(d[0]) in CW})
        digest['p:' + x['id']] = [sides, len(ds), [str(newest[2]), newest[1], short(newest[3])] if newest else 0,
                                  ','.join(x.get('sc') or []), ','.join(p[0] for p in x.get('pd') or []), ' '.join(cert)]
        if newest:
            split_rows.append((str(newest[2]), x, newest))

    # ---- write the digest shards
    out_dir = os.path.join(DATA, 'follow')
    os.makedirs(out_dir, exist_ok=True)
    parts = [{'_g': today} for _ in range(SHARDS)]
    for k, v in digest.items():
        parts[shard_of(k)][k] = v
    for i, p in enumerate(parts):
        body = json.dumps(p, ensure_ascii=False, separators=(',', ':'))
        open(os.path.join(out_dir, f'{i}.js'), 'w', encoding='utf-8', newline='\n').write(
            'window.FOLLOW=window.FOLLOW||{};Object.assign(window.FOLLOW,' + body + ');\n')
    sizes = [os.path.getsize(os.path.join(out_dir, f'{i}.js')) for i in range(SHARDS)]

    # ---- feeds
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.xml') and f.startswith(PREFIXES):
            os.remove(os.path.join(OUT, f))
    journals = {j['id']: j['name'] for j in D['journals']}
    listing = []

    def aentry(a):
        au = ', '.join(a.get('a') or []) or 'Author not listed'
        d = f"{a['y']}-01-01" if a.get('y') and a['y'] < int(today[:4]) else gen
        return (a['id'], a['t'], '#/article/' + a['id'], d, f"{au}. {journals.get(a['j'], '')}{', ' + str(a['y']) if a.get('y') else ''}.")

    def centry(c):
        return (c['id'], c['n'], '#/case/' + c['id'], case_date(c) or gen,
                'Supreme Court case' + (f", {c['cit']}" if c.get('cit') else '') + (f", decided {c['dec']}" if c.get('dec') else '') + '.')

    def add(fid, title, sub, entries, upd):
        feed(fid, title, sub, entries, upd)
        listing.append({'id': fid, 'title': title, 'n': len(entries)})

    for d in DO['d']:
        cs = sorted((cases[c[0]] for c in d.get('cases', []) if c[0] in cases), key=lambda c: (case_date(c), c['id']), reverse=True)[:15]
        as_ = sorted((art_by[a] for a in d.get('articles', []) if a in art_by), key=lambda a: art_pos[a['id']])[:15]
        ents = sorted([centry(c) for c in cs] + [aentry(a) for a in as_], key=lambda e: e[3], reverse=True)
        if ents:
            add('doctrine-' + d['id'], f"Lex Constitutio: {d['name']}", f"The newest cases and articles on {d['name']}.", ents, max(e[3] for e in ents))
    by_j = {}
    for a in arts:
        by_j.setdefault(a['j'], []).append(a)
    for jid, xs in sorted(by_j.items()):
        if len(xs) >= JOURNAL_MIN and jid in journals:
            add('journal-' + jid, f"Lex Constitutio: {journals[jid]}", f"The newest constitutional law articles in {journals[jid]}.", [aentry(a) for a in xs[:30]], gen)
    try:
        CA = load_js('clause-articles.js')
    except (OSError, ValueError):
        CA = {'names': {}, 'ids': {}}
    for cl, name in CA.get('names', {}).items():
        xs = sorted((art_by[a] for a in CA.get('ids', {}).get(cl, []) if a in art_by), key=lambda a: art_pos[a['id']])[:30]
        if xs:
            add('clause-' + cl, f"Lex Constitutio: {name}", f"The newest articles on the {name}.", [aentry(a) for a in xs], gen)
    split_rows.sort(key=lambda r: (r[0], r[1]['id']), reverse=True)
    ents = []
    for date, x, nd in split_rows[:40]:
        sides = ' to '.join(str(len(sd.get('c') or [])) for sd in x.get('sides') or [])
        ents.append((f"split-{x['id']}-{date}-{nd[0]}", x['q'], '#/split/' + x['id'], date[:10],
                     f"Circuits on each side: {sides}. Latest decision noting it: {nd[3]} ({nd[1].upper()}, {date[:10]})."))
    if ents:
        add('circuit-splits', 'Lex Constitutio: circuit splits', 'Circuit splits with new decisions in the federal courts of appeals.', ents, ents[0][3])

    # ---- add these feeds to the list in docs/data/feeds.js (kept by build_feeds.py)
    fp = os.path.join(DATA, 'feeds.js')
    try:
        FE = load_js('feeds.js')
    except (OSError, ValueError):
        FE = {'generated': today, 'feeds': []}
    FE['feeds'] = [f for f in FE['feeds'] if not f['id'].startswith(PREFIXES)] + listing
    open(fp, 'w', encoding='utf-8', newline='\n').write('window.FEEDS=' + json.dumps(FE, separators=(',', ':')) + ';\n')

    kinds = {}
    for k in digest:
        kinds[k[0]] = kinds.get(k[0], 0) + 1
    print(f"follow digest: {n_cases} cases, {kinds.get('d', 0)} doctrines, {kinds.get('s', 0)} statutes, {kinds.get('p', 0)} splits "
          f"in {SHARDS} shards ({min(sizes) // 1024}-{max(sizes) // 1024} KB each, {sum(sizes) // 1024} KB in all)")
    print(f"{len(listing)} follow feeds written to docs/feeds/")


if __name__ == '__main__':
    sys.exit(main())
