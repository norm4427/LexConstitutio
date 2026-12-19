"""Python stand-in for build.ps1 on OpenAlex sources, for sessions without PowerShell (the Duet cloud sessions).

Reads data/raw/openalex/<id>/works.tsv (scripts/openalex_flatten.pl) for the `openalex` rows of a sources file and writes
the same record format as `build.ps1 -SourcesFile ... -OutFile ...`. The taxonomy, the constitutional-law test and the junk
title test are read from build.ps1 itself, so the two cannot drift apart; the rules (inclusion, topic scoring, abstract
length, probable book reviews) follow build.ps1 line by line. OAI and WordPress sources are skipped with a note: build.ps1
on the PC builds those.

Article ids are <journal>-<n> with n counted within this build, so they differ from a full build.ps1 run; merge_new.py
matches records again by journal and title, so a later full build replaces these records without duplicates.

Usage (repo root):
  python scripts/build_new_openalex.py [--sources scripts/sources_new.tsv] [--out data/raw/new_articles.js] [ids ...]
With ids, only those journals are built (merge_new.py then leaves every other added journal as it is).
"""
import html, json, os, re, sys, time

PS1 = 'scripts/build.ps1'


def ps_rx(p):
    # .NET allows lookbehinds of different lengths in one group; Python needs one lookbehind per alternative
    p = re.sub(r'\(\?<!\(([^()]+)\)-\)', lambda m: ''.join(f'(?<!{a}-)' for a in m.group(1).split('|')), p)
    return re.compile(p, re.I)


def read_ps1():
    s = open(PS1, encoding='utf-8').read()
    tax = []
    for m in re.finditer(r"@\{ id='(\w+)';\s*name='([^']*)';\s*parent=(\$null|'(\w+)');\s*(desc='([^']*)'|re='([^']*)')", s):
        t = {'id': m.group(1), 'name': m.group(2), 'parent': m.group(4)}
        if m.group(6) is not None:
            t['desc'] = m.group(6)
        else:
            t['rx'] = ps_rx(m.group(7))
        tax.append(t)
    conlaw = ps_rx(re.search(r"\$conlawRx = New-Rx \('([^']*)'\)", s).group(1))
    junk = ps_rx(re.search(r"\$junkRx = New-Rx '([^']*)'", s).group(1))
    spec = re.findall(r"'(\w+)'", re.search(r"\$conlawJournals = @\(([^)]*)\)", s).group(1))
    subj = re.compile(re.search(r"\$subjText -match '([^']*)'", s).group(1), re.I)
    return tax, conlaw, junk, set(spec), subj


def clean(s):
    if not s:
        return ''
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    s = re.sub(r'\[(&hellip;|…|\.\.\.)\]', '…', s)
    return re.sub(r'\s+', ' ', s).strip()


def flip(n):
    n = n.strip()
    m = re.match(r'^([^,]+),\s*(.+)$', n)
    if not m:
        return n
    last, first = m.groups()
    if re.match(r'^(Jr\.?|Sr\.?|II|III|IV)$', first):
        return n
    m2 = re.match(r'^(.*?),\s*(Jr\.?|Sr\.?|II|III|IV)$', first)
    if m2:
        return f'{m2.group(1)} {last}, {m2.group(2)}'
    return f'{first} {last}'


def norm_title(t):
    return re.sub(r'[^a-z0-9]', '', clean(t).lower())[:90]


def main():
    args = sys.argv[1:]
    src_file, out = 'scripts/sources_new.tsv', 'data/raw/new_articles.js'
    if '--sources' in args:
        i = args.index('--sources'); src_file = args[i + 1]; del args[i:i + 2]
    if '--out' in args:
        i = args.index('--out'); out = args[i + 1]; del args[i:i + 2]
    only = set(args)
    tax, conlaw, junk, special, subj_rx = read_ps1()
    leaves = [t for t in tax if t.get('parent')]
    sources = []
    for line in open(src_file, encoding='utf-8'):
        if line.strip():
            f = line.rstrip('\n').split('\t')
            sources.append(dict(id=f[0], kind=f[1], host=f[2], set=f[3], name=f[4]))
    if only:
        sources = [s for s in sources if s['id'] in only]
    arts, seen, stats = [], set(), {}

    def add(src, title, authors, abstract, date, url, pdf, subjects, vol, iss, extra):
        title = clean(title)
        if not title or len(title) < 6 or junk.search(title):
            return
        abstract = clean(abstract)
        subj = ' | '.join(subjects)
        hits = {m.group(0).lower() for m in conlaw.finditer(abstract)}
        if not (src['id'] in special or subj_rx.search(subj) or conlaw.search(title) or len(hits) >= 2):
            return
        key = src['id'] + '|' + re.sub(r'[^a-z0-9]', '', title.lower())
        if key in seen:
            return
        seen.add(key)
        scores = {}
        for t in leaves:
            sc = 3 * len(t['rx'].findall(title)) + 2 * len(t['rx'].findall(subj)) + min(3, len(t['rx'].findall(abstract)))
            if sc > 0:
                scores[t['id']] = sc
        ranked = sorted(scores, key=lambda k: -scores[k])            # stable: taxonomy order breaks ties
        topics = [k for k in ranked if scores[k] >= 2][:4] or ranked[:1] or ['general']
        if len(topics) > 1 and 'general' in topics:
            topics = [k for k in topics if k != 'general']
        m = re.search(r'(\d{4})', date or '')
        year = int(m.group(1)) if m else None
        if len(abstract) > 1100:
            abstract = re.sub(r'\s+\S*$', '', abstract[:1100]) + '…'
        o = {'id': f"{src['id']}-{len(arts)}", 't': title, 'a': [flip(a) for a in authors if a], 'y': year, 'j': src['id'],
             'ab': abstract, 'u': url}
        if pdf:
            o['pdf'] = pdf
        if vol:
            o['v'] = vol
        if iss:
            o['i'] = iss
        o['tp'] = topics
        for k, v in extra.items():
            if v is not None and v != '':
                o[k] = v
        arts.append(o)
        stats[src['id']] = stats.get(src['id'], 0) + 1

    oa_ids = [s['id'] for s in sources if s['kind'] == 'openalex']
    for src in sources:
        if src['kind'] != 'openalex':
            print(f"skipped {src['id']} ({src['kind']}): build.ps1 builds OAI and WordPress sources")
            continue
        tsv = f"data/raw/openalex/{src['id']}/works.tsv"
        if not os.path.exists(tsv):
            print(f"no raw data for {src['id']}: run scripts/openalex.sh and openalex_flatten.pl")
            continue
        for line in open(tsv, encoding='utf-8'):
            f = line.rstrip('\n').split('\t')
            if len(f) < 11 or not f[0]:
                continue
            vol = int(f[6]) if f[6].isdigit() else None
            iss = int(f[7]) if f[7].isdigit() else None
            extra = {'c': int(f[2] or 0), 'fp': int(f[8]) if f[8].isdigit() else None}
            add(src, f[0], [a for a in f[3].split(';') if a], f[10], f[1], f[4], f[5], [f[9]] if f[9] else [], vol, iss,
                extra)

    # probable book reviews: a title repeated across OpenAlex journals (build.ps1, "book reviews")
    by = {}
    for a in arts:
        by.setdefault(norm_title(a['t']), []).append(a)
    reviews = 0
    for g in by.values():
        if len(g) > 1:
            for a in g:
                if a['j'] in oa_ids and not re.match(r'(?i)^(foreword|comment|note|introduction)', a['t']):
                    a.pop('c', None); a['rv'] = 1; reviews += 1
    if os.path.exists('data/review_flags.tsv'):
        conf = {l.split('\t')[0] for l in open('data/review_flags.tsv', encoding='utf-8') if l.strip()}
        for a in arts:
            k = a['j'] + '|' + re.sub(r'[^a-z0-9]', '', re.sub(r'^(the|a|an)\s+', '', clean(a['t']).lower()))
            if k in conf and not a.get('rv'):
                a.pop('c', None); a['rv'] = 1; reviews += 1
    print(f'Flagged {reviews} probable book reviews')

    journals = [{'id': s['id'], 'name': s['name'], 'host': s['host'], 'count': stats.get(s['id'], 0),
                 'specialist': s['id'] in special} for s in sources if s['kind'] == 'openalex']
    topics = [dict({'id': t['id'], 'name': t['name']}, **({'parent': t['parent']} if t.get('parent') else {'desc': t['desc']}))
              for t in tax]
    arts.sort(key=lambda a: -(a['y'] or 0))
    payload = {'generated': time.strftime('%Y-%m-%d'), 'journals': journals, 'topics': topics, 'articles': arts}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('window.CL_DATA=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'Wrote {len(arts)} articles to {out}')
    for j in journals:
        print(f"  {j['name']}: {j['count']}")


if __name__ == '__main__':
    main()
