"""Python stand-in for build.ps1 on OpenAlex and repository (OAI) sources, for sessions without PowerShell (the cloud).

Reads data/raw/openalex/<id>/works.json (scripts/journal_harvest.py; or works.tsv from openalex.sh and openalex_flatten.pl)
for the `openalex` rows of a sources file, and the pages listed in data/raw/<id>/manifest.json (journal_harvest.py) for the
`oai` rows, and writes the same record format as `build.ps1 -SourcesFile ... -OutFile ...`. The taxonomy, the constitutional-law test and the junk
title test are read from build.ps1 itself, so the two cannot drift apart; the rules (inclusion, topic scoring, abstract
length, probable book reviews) follow build.ps1 line by line. WordPress sources are skipped with a note: build.ps1 on
the PC builds those.

Repository records keep the repository's own article number (<journal>-o<number>, with the set's position added when the
journal has several sets), so their ids stay the same in every rebuild. OpenAlex records are <journal>-<n> with n counted
within this build, so they differ from a full build.ps1 run; merge_new.py matches records again by journal and title.

Repository records take their citation count and first page from the journal's OpenAlex works (cite_index): same title, and
the same volume or, where either has none, a year within 2; short titles ("Constitutional Law") need the volume. A title
that is a book on the site's shelf, or that says it is a review, is flagged as a book review and gets no count; a longer
title that also appears in another journal gets no count either, since OpenAlex may have mixed the two up.

Usage (repo root):
  python scripts/build_new_openalex.py [--sources scripts/sources_new.tsv] [--out data/raw/new_articles.js] [ids ...]
With ids, only those journals are built (merge_new.py then leaves every other added journal as it is).
"""
import collections, html, json, os, re, sys, time
import xml.etree.ElementTree as ET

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


SUFFIX = r'(?:Jr|Sr|II|III|IV)\b\.?'
NOT_A_PERSON = re.compile(r'\b(Law Review|Law Journal|Law School|School of Law|College of Law|Bar Association|Editorial Board|'
                          r'Editors|Staff|University of|Committee|Department of)\b', re.I)


def flip(n):
    """"Last, First" as "First Last", with what repositories put after or between the names: suffixes go last ("Fallon, Jr.,
    Richard H."), religious orders are kept, degrees and titles are dropped, and an organisation is no author ('')."""
    if n.isupper() and len(re.sub(r'[^A-Z]', '', n)) > 7:           # "GARTNER, ALAN" -> "Gartner, Alan"
        n = re.sub(r"[^\W\d_]+(?:[’'](?=S\b))?", lambda m: m.group() if len(m.group()) == 1 or re.fullmatch('II|III|IV', m.group()) else m.group().capitalize(), n)
        n = re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m.group(1).upper(), n)
    given = re.match(r'^([^,]+), (([A-Z]\.\s?)+)$', n.strip())     # "de la Cruz, J.D.": initials, not a degree
    if given:
        return f'{given.group(2)} {given.group(1)}'
    n = re.sub(r',?\s*\b(Esq|Ph\.?\s?D|M\.?D|J\.?D|Ed\.?D|LL\.?M|M\.?A|M\.?B\.?A|Hon)\b\.?(?=\s*(,|$))', '', n).strip(' ,')
    parts = [x.strip() for x in n.split(',') if x.strip()]
    if len(parts) == 1:
        return '' if NOT_A_PERSON.search(n) else parts[0]
    suf = [x for x in parts[1:] if re.fullmatch(SUFFIX, x)]
    order = [x for x in parts[1:] if re.fullmatch(r'S\.\s?J\.?|O\.\s?P\.?', x)]
    rest = [x for x in parts[1:] if x not in suf + order]
    tail = ''.join(f', {x}' for x in suf + order)
    if not rest:                                  # "John Smith, Jr."
        return parts[0] + tail
    if NOT_A_PERSON.search(rest[0]) or NOT_A_PERSON.search(parts[0]):
        return ''
    first = re.sub(r'^(Professor|Prof\.|Dean|Judge|Hon\.)\s+', '', rest[0])
    return f'{first} {parts[0]}{tail}'


OWN_CITE = re.compile(r",?\s*\(?\b\d{1,3} [A-Z][\w.&' -]{2,40}(?:L\. ?Rev\.|L\. ?J\.) (\d{1,4})(?: \((\d{4})\))?\)?\.?$")


def norm_title(t):
    return re.sub(r'[^a-z0-9]', '', clean(t).lower())[:90]


def abstract_text(inv):
    words = {}
    for w, at in (inv or {}).items():
        for i in at:
            words[i] = w
    return ' '.join(words[i] for i in sorted(words))


def openalex_works(jid):
    """The journal's OpenAlex works as rows of works.tsv: title, year, cites, authors, url, pdf, volume, issue, first page,
    topic, abstract."""
    f = f'data/raw/openalex/{jid}/works.json'
    if os.path.exists(f):
        for w in json.load(open(f, encoding='utf-8')):
            loc, b = w.get('primary_location') or {}, w.get('biblio') or {}
            yield [x if x is not None else '' for x in (
                w.get('title'), str(w.get('publication_year') or ''), w.get('cited_by_count') or 0,
                ';'.join(a['author'].get('display_name') or '' for a in w.get('authorships') or []),
                w.get('doi') or loc.get('landing_page_url') or w.get('id'), loc.get('pdf_url'), str(b.get('volume') or ''),
                str(b.get('issue') or ''), str(b.get('first_page') or ''), (w.get('primary_topic') or {}).get('display_name'),
                abstract_text(w.get('abstract_inverted_index')))]
        return
    f = f'data/raw/openalex/{jid}/works.tsv'
    if os.path.exists(f):
        for line in open(f, encoding='utf-8'):
            yield line.rstrip('\n').split('\t')


def cite_index(jid):
    by = {}
    for f in openalex_works(jid):
        if len(f) >= 11 and f[0]:
            by.setdefault(norm_title(f[0]), []).append(
                dict(y=int(f[1]) if f[1].isdigit() else None, c=int(f[2] or 0), v=int(f[6]) if f[6].isdigit() else None,
                     fp=int(f[8]) if f[8].isdigit() else None))
    return by


def cite_match(by, title, year, vol):
    k = norm_title(title)
    best = None
    for w in by.get(k, []):
        if vol and w['v']:
            ok = vol == w['v']
        else:
            ok = len(k) >= 25 and year and w['y'] and abs(year - w['y']) <= 2
        if ok and (best is None or w['c'] > best['c']):
            best = w
    return best


DC = '{http://purl.org/dc/elements/1.1/}'
OAI = '{http://www.openarchives.org/OAI/2.0/}'


def oai_records(src):
    """(id suffix, landing page, pdf, volume, issue, title, creators, description, date, subjects) of the last harvest."""
    d = f"data/raw/{src['id']}"
    sets = src['set'].split(',')
    for page in json.load(open(f'{d}/manifest.json', encoding='utf-8'))['pages']:
        x = open(f'{d}/{page}', encoding='utf-8').read()
        x = re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', '', x)          # characters XML does not allow
        for rec in ET.fromstring(x).iter(OAI + 'record'):
            h = rec.find(OAI + 'header')
            if h.get('status') == 'deleted':
                continue
            g = lambda n: [(e.text or '').strip() for e in rec.iter(DC + n) if (e.text or '').strip()]
            urls = [u for u in g('identifier') if re.match(r'https?://', u)]
            landing = next((u for u in urls if not re.search(r'viewcontent|\.pdf', u)), None)
            m = landing and re.search('/(' + '|'.join(map(re.escape, sets)) + ')/', landing)
            num = re.search(r'-(\d+)$', h.findtext(OAI + 'identifier') or '')
            if not m or not num:
                continue
            i = sets.index(m.group(1))
            vi = re.search(r'/vol(\d+)/iss(\d+)', landing)
            yield (f"o{num.group(1)}" + (f'-{i}' if i else ''), landing, next((u for u in urls if u != landing and re.search(r'viewcontent|\.pdf', u)), None),
                   int(vi.group(1)) if vi else None, int(vi.group(2)) if vi else None, (g('title') or [''])[0], g('creator'),
                   ' '.join(g('description')), (g('date') or [''])[0], g('subject'))


STAMP = {'Courts', 'Judges', 'State and Local Government Law', 'Supreme Court of the United States'}


def drop_template_subjects(recs):
    """Some repositories stamp one list of subjects on every article of an issue ("Courts", "Judges", "Supreme Court of the
    United States" on a piece about wastewater). A list of four or more that at least 8 articles of the journal share word
    for word says nothing about any one of them, so it is left out. Richmond adds one real subject to its list, so its fixed
    part (STAMP) is taken out wherever all of it appears."""
    recs = [r[:-1] + ([x for x in r[-1] if x not in STAMP],) if STAMP <= set(r[-1]) else r for r in recs]
    n = collections.Counter(tuple(r[-1]) for r in recs)
    return [r[:-1] + ([],) if len(r[-1]) >= 4 and n[tuple(r[-1])] >= 8 else r for r in recs]


# pieces that are not articles, beyond build.ps1's list, and journals whose unsigned pieces are digests of court decisions
# (Touro's yearly New York constitutional law issues: "People v. Johnson", "Speedy Trial")
NOT_ARTICLE = re.compile(r"^(appendix( [ivx\d]+)?|fore?ward|forword|editor[’']?s[’']? note|(opening|closing) remarks|acknowledge?ments?|"
                         r"miscellaneous|contributors)[.:]?$", re.I)
DIGESTS = {'tourolr'}
# year of volume 0, for repositories that date (much of) the back file by the day they put it online; Maine's old series
# (volumes 1-13, 1908-1920) has its own
VOL0 = {'wyolj': 1946, 'akronlr': 1967, 'mainelr': 1948, 'stjohnlr': 1926, 'onulr': 1974}


def fix_dates(arts, jid):
    """Year from the volume number where the repository's date cannot be right (1657, or a 1960s note dated 2019): when at
    least 60% of a journal's articles, over 5 or more volumes, sit within a year of volume + offset, an article more than 3
    years off takes volume + offset."""
    xs = [a for a in arts if a['j'] == jid and a.get('v') and a['y'] and a['v'] < 1800]
    if jid in VOL0:
        for a in xs:
            a['y'] = a['v'] + (1907 if jid == 'mainelr' and a['v'] < 14 else VOL0[jid])
        return len(xs)
    if not xs:
        return 0
    off = collections.Counter(a['y'] - a['v'] for a in xs).most_common(1)[0][0]
    ok = [a for a in xs if abs(a['y'] - a['v'] - off) <= 1]
    n = 0
    if len(ok) >= 0.6 * len(xs) and len({a['v'] for a in ok}) >= 5:
        for a in xs:
            if abs(a['y'] - a['v'] - off) > 3:
                a['y'] = a['v'] + off; n += 1
    return n


def known_titles():
    """Titles already on the site by journal, and the titles of the books on its shelf."""
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    arts = {}
    for a in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']:
        arts.setdefault(norm_title(a.get('tf') or a['t']), set()).add(a['j'])
    books = {norm_title(t) for b in json.load(open('scripts/books.json', encoding='utf-8'))
             for t in (b['title'], re.split(r'[:(]', b['title'])[0]) if len(t) > 20}
    return arts, books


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

    def add(src, title, authors, abstract, date, url, pdf, subjects, vol, iss, extra, num=None):
        title = clean(title)
        if not title or len(title) < 6 or junk.search(title) or NOT_ARTICLE.search(title):
            return
        if src['id'] in DIGESTS and not authors:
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
        o = {'id': f"{src['id']}-{num or len(arts)}", 't': title, 'a': [x for x in map(flip, authors) if x], 'y': year, 'j': src['id'],
             'ab': abstract, 'u': url}
        if pdf:
            o['pdf'] = pdf
        if vol:
            o['v'] = vol
        if iss:
            o['i'] = iss
        o['tp'] = topics
        kw = list(dict.fromkeys(x for x in subjects if x and len(x) < 60))[:8] if src['kind'] == 'oai' else []
        if kw:
            o['kw'] = kw
        for k, v in extra.items():
            if v is not None and v != '':
                o[k] = v
        arts.append(o)
        stats[src['id']] = stats.get(src['id'], 0) + 1

    oa_ids = [s['id'] for s in sources if s['kind'] == 'openalex']
    for src in sources:
        if src['kind'] == 'oai':
            if not os.path.exists(f"data/raw/{src['id']}/manifest.json"):
                print(f"no complete harvest for {src['id']}: run scripts/journal_harvest.py")
                continue
            cites = cite_index(src['id'])
            for num, url, pdf, vol, iss, title, authors, ab, date, subjects in drop_template_subjects(list(oai_records(src))):
                m = re.search(r'(1[89]|20)\d\d', date)
                own = OWN_CITE.search(clean(title))          # "..., 40 J. Marshall L. Rev. 45 (2006)" after the title
                if own:
                    title = clean(title)[:own.start()]
                w = cite_match(cites, title, int(m.group(0)) if m else None, vol) or {}
                add(src, title, authors, ab, date, url, pdf, subjects, vol, iss, {'c': w.get('c'), 'fp': w.get('fp') or (int(own.group(1)) if own else None)}, num)
            n = fix_dates(arts, src['id'])
            if n:
                print(f"{src['id']}: {n} years taken from the volume number")
            continue
        if src['kind'] != 'openalex':
            print(f"skipped {src['id']} ({src['kind']}): build.ps1 builds WordPress sources")
            continue
        rows = list(openalex_works(src['id']))
        if not rows:
            print(f"no raw data for {src['id']}: run scripts/journal_harvest.py")
            continue
        for f in rows:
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
    if any(s['kind'] == 'oai' for s in sources):
        onsite, books = known_titles()
        said = shared = 0
        for a in arts:
            k = norm_title(a['t'])
            if a['j'] in oa_ids or a.get('rv'):
                continue
            if re.search(r'\bbook reviews?\b|^review of\b', a['t'], re.I) or k in books:
                a.pop('c', None); a['rv'] = 1; said += 1
            elif len(k) > 25 and a.get('c') and ({x['j'] for x in by[k]} | onsite.get(k, set())) - {a['j']}:
                a.pop('c'); shared += 1
        print(f'Repository records: {said} book reviews; {shared} counts dropped because another journal has the same title')

    journals = [{'id': s['id'], 'name': s['name'], 'host': s['host'], 'count': stats.get(s['id'], 0),
                 'specialist': s['id'] in special} for s in sources if s['kind'] in ('openalex', 'oai')]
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
