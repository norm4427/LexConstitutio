"""Acts of Congress as research objects (PLANS/duet-statutory-research.md): every law the U.S. Code's source credits and
notes name, with the Code sections it enacted, added to other acts, amended or set out as notes, its short titles and
popular names, the regulations issued under those sections, the decisions and articles that cite them, and the laws that
amended them since. Built only from the Code's own data (the Law Revision Counsel's USLM text, as build_uscode.py stores
it), the Parallel Table of Authorities (build_usc_regs.py), the site's citing counts (build_usc_cites.py) and article
citations (article_statutes.py), plus a short hand-kept list of nicknames in data/acts/aliases.json.

    python scripts/build_acts.py            build from data/raw/uscode/shards and docs/data/usc (on the PC after
                                            build_uscode.py; away from it, after build_usc_search.py --fetch-site)
    python scripts/build_acts.py --check    also print the test acts (Title IX, Title VII, the ACA, Section 1983)
    python scripts/build_acts.py --fetch    first, away from the PC: copy the regulation lists, the index of earlier versions
                                            and the CFR outlines from the site's mirror (after build_usc_search.py --fetch-site)
    python scripts/build_acts.py --upload   gzip and copy to r2:statutes/usc/acts/ and usc/data/ (r2_statutes_sync.py)

Outputs
  data/raw/uscode/acts/<b>.js    window.USC_ACTS["<b>"] = {law id: record}, 256 files; a law's file is
                                  fnv1a(law id) % 256 (docs/app-acts.js mirrors it). Record fields are listed in rec().
  docs/data/usc/acts-find-more.js   window.USC_ACTS_FIND_MORE = {v, rows}: the Popular Name Tool's names, same rows
  docs/data/usc/acts-find.js     window.USC_ACTS_FIND = {v, rows: [[name, law, part slug, kind, weight, code link,
                                  sections]]}: every name an act or part of an act goes by, for search. kind: s short title, t the short title of
                                  something inside a law (row 8 names the law),
                                  (the Code's notes), p a titled part of a named act ("Title IX of the Education Amendments
                                  of 1972", from the source credits), c a hand-kept name (aliases.json, with its source),
                                  a initials of a short title, o a name from the Law Revision Counsel's Popular Name Tool
                                  (data/acts/popular-names.json, scripts/usc_tables.py), x a Code section's popular name ("Section 1983").

Relations and where each comes from (stored with the record, shown on the page):
  m   member     the section's source credit starts with this law ("Pub. L. 92-318, title IX, §901"): the section is
                 part of this act, at the act's own section number. Authoritative (Law Revision Counsel).
  a   added      the credit says the section was added to another act by this law ("as added Pub. L. 111-148").
  am  amended    the law is named later in the credit. Authoritative; the Amendments note says what changed.
  n   note       the law's own text is set out as a note under the section ("Pub. L. ... provided that:"): an
                 uncodified provision. Authoritative.
  dv  derived    a revision note's derivation table or a Codification note ("R.S. §1979 derived from act Apr. 20, 1871,
                 ch. 22, §1") says the section was restated from this law. Authoritative, but read from notes text.
"""
import collections, glob, html, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import usc_credits as U
import usc_tables

SHARDS = os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards')
USC = os.path.join(ROOT, 'docs', 'data', 'usc')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'acts')
OUT_TERMS = os.path.join(ROOT, 'data', 'raw', 'uscode', 'acts-terms')
POPULAR = os.path.join(ROOT, 'data', 'acts', 'popular-names.json')
ALIASES = os.path.join(ROOT, 'data', 'acts', 'aliases.json')
NB = 256
GONE = {'repealed', 'omitted', 'transferred', 'reserved', 'vacant', 'renumbered'}


def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h = ((h ^ b) * 0x01000193) & 0xffffffff
    return h


def bucket(law):
    return fnv(law) % NB


def load_js(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=') + 2 if '"]=' in s[:200] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


def write_js(path, var, obj, key=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var}={s};' if key is None else f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]={s};')


def us_titles():
    T = load_js(os.path.join(USC, 'titles.js'))
    return T, [x['t'] for x in T['titles']]


def defined_terms(recs, defs_at, base_of, paths, status, titles, sort_key):
    """rec['df'] = [[term, section, paragraph, scope, definition]] (A-Z) and rec['du'] = {section: [df index, ...]}: the
    terms a section's text uses that a definition elsewhere in its act covers. A definition "for purposes of this
    subchapter" covers the sections under the same subchapter of the Code outline; "this title" the act's own title when
    the section is in one; "this Act" or no stated scope the whole act; "this section" only its own section."""
    UNITS = ('chapter', 'subchapter', 'part', 'subpart', 'division', 'subtitle')
    part_of = {}
    for law, rec in recs.items():
        for x in rec.get('m', []):
            part_of[x[0]] = x[1]

    big = {law for law, rec in recs.items() if law == 'rs' or rec.get('pos')}

    def cover(tk, scope, law):
        path = paths.get(tk) or []
        # a definition with no stated scope, or for its own section, is not carried to other sections; in the Revised
        # Statutes and the positive-law titles "this title" or "this Act" means the Code title, so stay in the chapter
        if scope in ('section', 'subsection', '') or (law in big and scope in ('title', 'act')):
            if scope in ('title', 'act'):
                scope = 'chapter'
            else:
                return ('s', tk)
        if scope in UNITS:
            for i in range(len(path) - 1, -1, -1):
                if path[i][0] == scope:
                    return ('o', tk.split('/')[0], tuple(tuple(n[:2]) for n in path[:i + 1]))
        if scope == 'title':
            top = (part_of.get(tk) or '').split('/')[0]
            if top.startswith('title-'):
                return ('p', top)
        return ('a',)

    def covers(c, tk):
        if c[0] == 's':
            return False
        if c[0] == 'o':
            path = paths.get(tk) or []
            return tk.split('/')[0] == c[1] and tuple(tuple(n[:2]) for n in path[:len(c[2])]) == c[2]
        if c[0] == 'p':
            top = (part_of.get(tk) or '').split('/')[0]
            return top == c[1]
        return True

    by_law = collections.defaultdict(list)
    for tk, ds in defs_at.items():
        law = base_of.get(tk)
        if law in recs:
            for term, anchor, scope, text in ds:
                by_law[law].append([term, tk, anchor, scope, (text[:157] + '…') if len(text) > 160 else text, cover(tk, scope, law)])
    pats = {}
    for law, D in by_law.items():
        D.sort(key=lambda d: (d[0].casefold(), sort_key(d[1])))
        recs[law]['df'] = [d[:5] for d in D]
        pats[law] = [(i, re.compile(r'(?<![\w-])' + re.escape(d[0]) + r'(?:s|es)?(?![\w-])', 0 if d[0][:1].isupper() and not d[0].isupper() and ' ' not in d[0] else re.I), d[5], d[1]) for i, d in enumerate(D)]
    n = 0
    for t, k, sec in sections(titles):
        tk = f'{t}/{k}'
        law = base_of.get(tk)
        if law not in pats or not sec.get('b') or status.get(tk, '') in GONE:
            continue
        text = ' '.join(re.sub(r'<[^>]+>', ' ', b[2]) for b in sec['b'])
        low = text.lower()
        hit, best = [], {}
        for i, rx, c, at in pats[law]:
            if at == tk or not covers(c, tk):
                continue
            term = recs[law]['df'][i][0]
            if term.lower() in low and rx.search(text):
                # one definition per term: the one whose unit is closest to this section
                rank = (2 if c[0] == 'o' else 1 if c[0] == 'p' else 0, len(c[2]) if c[0] == 'o' else 0)
                k = term.lower()
                if k not in best or rank > best[k][0]:
                    best[k] = (rank, i)
        hit = sorted(i for _, i in best.values())[:30]
        if hit:
            recs[law].setdefault('du', {})[tk] = hit
            n += 1
    print(f'{sum(len(D) for D in by_law.values())} defined terms in {len(by_law)} acts; {n} sections use one defined elsewhere in their act', flush=True)


def outline_order(titles):
    """(title, key) -> (title index, leaf index, [chapter path]); and the heading of each leaf."""
    order, heads, paths = {}, {}, {}
    for ti, t in enumerate(titles):
        O = load_js(os.path.join(USC, f't{t}.js'))
        n = [0]

        def walk(nodes, path):
            for c in nodes:
                if isinstance(c[3], list):
                    walk(c[3], path + [[c[0], c[1], c[2]]])
                else:
                    order[(t, c[0])] = (ti, n[0])
                    heads[f'{t}/{c[0]}'] = c[1]
                    paths[f'{t}/{c[0]}'] = path
                    n[0] += 1
        walk(O['tree'], [])
    return order, heads, paths


def sections(titles):
    for t in titles:
        d = os.path.join(SHARDS, t)
        for p in sorted(glob.glob(os.path.join(d, '*.js')), key=lambda p: int(os.path.basename(p)[:-3])):
            for k, sec in load_js(p).items():
                yield t, k, sec


def derivations(note_html):
    """Laws a Historical and Revision note's derivation table names (the first paragraph, up to its prose)."""
    out = []
    for para in re.findall(r'<p>(.*?)</p>', note_html or '', re.S):
        t = U.plain(para)
        if 'Derivation' not in t and 'Statutes at Large' not in t:
            continue
        m = re.search(r'\.(?=[A-Z][a-z])', t)
        t = t[:m.start()] if m else t
        for sm, pre, post in U.segments(t):
            law, label, dt = U.law_of(sm)
            if law == 'rs':
                continue
            parts, sec = U.parts_of(re.split(U.DATE + r'|\d+[A-Z]?\s+Stat\.', post)[0])
            out.append((law, label, dt, parts, sec, U._stat(post)[0]))
        break
    return out


def codification_derivations(note_html):
    """'R.S. § 1979 derived from act Apr. 20, 1871, ch. 22, § 1, 17 Stat. 13.' -> [(law, label, date, sec, stat, rs sec)]."""
    out = []
    t = U.plain(note_html)
    for m in re.finditer(r'R\.\s?S\.\s*§+\s*([\w–-]+)\s+derived from\s+(.{0,300}?\d+\s+Stat\.\s+\d+(?:(?:,|;|,?\s+and)\s+(?:acts?\s+)?.{0,200}?\d+\s+Stat\.\s+\d+)*)', t):
        rs = m.group(1).replace('–', '-')
        for sm, pre, post in U.segments(m.group(2)):
            law, label, dt = U.law_of(sm)
            parts, sec = U.parts_of(re.split(r'\d+\s+Stat\.', post)[0])
            out.append((law, label, dt, sec, U._stat(post)[0], rs))
    return out


def popular_names():
    """[(name, law, parts, act section, date, Stat. cite, Code section)] from the Popular Name Tool."""
    if not os.path.exists(POPULAR):
        return []
    return [(nm, law, [p.replace('-', ' ', 1) for p in slug.split('/')] if slug else [], sec, date, stat, at)
            for nm, law, slug, sec, date, stat, at in json.load(open(POPULAR, encoding='utf-8'))['rows']]


def fetch_inputs():
    """What a build away from the PC needs besides the Code's text, from the site's mirror."""
    import gzip, urllib.error, urllib.request
    base = 'https://statutes.lexconstitutio.com/'
    todo = [(f'usc/data/r{t}.js', os.path.join(USC, f'r{t}.js')) for t in us_titles()[1]] + [('usc/data/hist-index.js', os.path.join(USC, 'hist-index.js'))]
    todo += [(f'cfr/data/t{n}.js', os.path.join(ROOT, 'data', 'raw', 'cfr-outline', f't{n}.js')) for n in range(1, 51)]
    n = 0
    for url, path in todo:
        try:
            b = urllib.request.urlopen(urllib.request.Request(base + url, headers={'User-Agent': 'LexConstitutio/1.0 (static site build script)'}), timeout=60).read()
        except urllib.error.HTTPError as e:   # a title with no regulations, or no CFR title of that number
            if e.code == 404:
                continue
            raise
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
        n += 1
    print(f'{n} of {len(todo)} files fetched')


def cfr_headings():
    """(CFR title, part) -> (part heading, agency) from the site's CFR outlines (app-cfr.js data: on the PC
    data/raw/cfr/out/data/t<N>.js from publish_cfr_r2.py; away from it, copied from the mirror's cfr/data/ into
    data/raw/cfr-outline/). Optional: without them the regulation lists show part numbers only."""
    out = {}
    paths = glob.glob(os.path.join(ROOT, 'data', 'raw', 'cfr', 'out', 'data', 't*.js')) or \
        glob.glob(os.path.join(ROOT, 'data', 'raw', 'cfr-outline', 't*.js'))
    for p in paths:
        t = re.match(r't(\d+)\.js', os.path.basename(p))
        if not t:
            continue
        s = open(p, encoding='utf-8').read()
        tree = json.loads(s[s.index('= ', s.index('CFR_T[')) + 2:].strip().rstrip(';'))

        def walk(nodes, agency):
            for c in nodes:
                if len(c) > 2 and isinstance(c[2], list):
                    walk(c[2], (c[1] or '').split(' · ')[-1] or agency)
                else:
                    out[(t.group(1), str(c[0]))] = (c[1], agency)
        walk(tree, '')
    return out


def B_sort(t):
    m = re.match(r'(\d+)(\w*)', t)
    return (int(m.group(1)), m.group(2))


def initials(name):
    """'Health Insurance Portability and Accountability Act of 1996' -> {'HIPAA'}; small words dropped, 'and' kept or not."""
    w = re.sub(r'\s+of\s+\d{4}$|,?\s+\d{4}$', '', name)
    w = re.sub(r'[^\w\s-]', ' ', w).replace('-', ' ').split()
    if len(w) < 3:
        return set()
    out = set()
    for drop in ({'of', 'the', 'in', 'for', 'on', 'to', 'by', 'with', 'from', 'a', 'an', 'and'},):
        a = ''.join(x[0].upper() for x in w if x.lower() not in drop and not x.isdigit())
        if 3 <= len(a) <= 7 and a.isalpha():
            out.add(a)
    return out


def main():
    T, titles = us_titles()
    order, heads, paths = outline_order(titles)
    cc = {}
    if os.path.exists(os.path.join(USC, 'cc.js')):
        m = re.search(r'window\.USC_CC=(\{.*?\});', open(os.path.join(USC, 'cc.js'), encoding='utf-8').read(), re.S)
        cc = json.loads(m.group(1)) if m else {}
    regs = {}
    for t in titles:
        p = os.path.join(USC, f'r{t}.js')
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            m = re.search(r'window\.USC_R\[' + re.escape(json.dumps(t)) + r'\]=(\{.*\});?\s*$', s, re.S)
            if m:
                regs[t] = json.loads(m.group(1))
    hist = set()
    hp = os.path.join(USC, 'hist-index.js')
    if os.path.exists(hp):
        for t, ks in load_js(hp).get('t', {}).items():
            hist |= {f'{t}/{k}' for k in ks}
    arts = {}
    for p in glob.glob(os.path.join(ROOT, 'docs', 'data', 'stat-art', 't-*.js')):
        t = os.path.basename(p)[2:-3]
        if t in titles:
            for k, rows in load_js(p).items():
                arts[f'{t}/{k}'] = rows

    L = collections.defaultdict(lambda: {'m': [], 'a': [], 'am': [], 'n': [], 'dv': [], 'nm': [], 'labels': collections.Counter(),
                                         'dates': collections.Counter(), 'stats': collections.Counter()})
    names = []                      # (name, law, parts, kind, src, at)
    refs = []                       # (section, law its text names, part, the name the text uses)
    defs_at = {}                    # section -> [(term, anchor, scope, definition text)]
    base_of, status = {}, {}
    nsec = 0
    t0 = time.time()
    for t, k, sec in sections(titles):
        tk = f'{t}/{k}'
        nsec += 1
        st = (sec.get('st') or '').lower()
        status[tk] = st
        if sec.get('src'):
            cr = U.parse_credit(sec['src'])
            b, ad = cr['base'], cr['added']
            if b:
                base_of[tk] = b['law']
                rec = L[b['law']]
                rec['m'].append([tk, U.part_slug(b['parts']), b['sec'], st])
                for x in (b,):
                    rec['labels'][x['label']] += 1
                    if x['date']:
                        rec['dates'][x['date']] += 1
                    if x['stat']:
                        rec['stats'][x['stat']] += 1
            if ad and b and ad['law'] != b['law']:
                r = L[ad['law']]
                r['a'].append([tk, b['law'], U.part_slug(b['parts']), b['sec'], U.part_slug(ad['parts']), ad['sec']])
                r['labels'][ad['label']] += 1
                if ad['date']:
                    r['dates'][ad['date']] += 1
                if ad['stat']:
                    r['stats'][ad['stat']] += 1
            seen = set()
            for x in cr['am']:
                if x['law'] in seen or (b and x['law'] == b['law'] and not x.get('sec')):
                    continue
                seen.add(x['law'])
                r = L[x['law']]
                r['am'].append([tk, U.part_slug(x['parts']), x['sec'], x.get('verb', 'amended'), x['date']])
                r['labels'][x['label']] += 1
                if x['date']:
                    r['dates'][x['date']] += 1
                if x['stat']:
                    r['stats'][x['stat']] += 1
        if sec.get('b') and st not in GONE:
            ds, seen_t = [], set()
            for term, anchor, scope, text in U.definitions(sec['b']):
                if term.lower() not in seen_t:
                    seen_t.add(term.lower())
                    ds.append((term, anchor, scope, text))
            if ds:
                defs_at[tk] = ds
        for nt in sec.get('notes') or []:
            topic, head, body = nt[0], nt[1] or '', nt[2]
            if topic in ('shortTitle', 'shortTitleOfAmendment') or head.startswith('Short Title'):
                for r in U.short_titles(body, head):
                    law = r['law']
                    if law.startswith('date:'):
                        b = base_of.get(tk)
                        law = b if b and (L[b]['dates'] and r['date'] in L[b]['dates'] or (re.match(r'\d{4}-\d\d-\d\d-ch', b or '') and b.startswith(r['date']))) else None
                        if not law:
                            continue
                    for nm in r['names']:
                        # a name for a part the citation does not show ("This subtitle", cited only as title VII) stays
                        # with the whole law but is never taken as the law's own name
                        sc = r['scope'] if r['scope'] in ('act', 'section') or r['parts'] else 'part?'
                        if r['inner']:
                            sc = 'part?'
                        names.append((nm, law, r['parts'], 's', '', tk, sc, head))
                    if r['date']:
                        L[law]['dates'][r['date']] += 3
                    if r['stat']:
                        L[law]['stats'][r['stat']] += 1
                    if r['label']:
                        L[law]['labels'][r['label']] += 1
            if topic in ('historicalAndRevision', 'derivation'):
                for law, label, dt, parts, s2, stat in derivations(body if topic != 'derivation' else '<p>Derivation ' + U.plain(body) + '</p>'):
                    L[law]['dv'].append([tk, 'rev', U.part_slug(parts), s2])
                    L[law]['labels'][label] += 1
                    if dt:
                        L[law]['dates'][dt] += 1
                    if stat:
                        L[law]['stats'][stat] += 1
            elif topic == 'codification':
                for law, label, dt, s2, stat, rs in codification_derivations(body):
                    L[law]['dv'].append([tk, 'rs ' + rs, '', s2])
                    L[law]['labels'][label] += 1
                    if dt:
                        L[law]['dates'][dt] += 1
                    if stat:
                        L[law]['stats'][stat] += 1
            elif topic == 'referencesInText':
                # the law this section's text names: a reference from the section's own act to that law, and the name the
                # text uses for it
                for nm, law, label, dt, stat, parts in U.ref_names(body):
                    refs.append((tk, law, U.part_slug(parts), nm))
                    L[law]['labels'][label] += 1
                    if dt:
                        L[law]['dates'][dt] += 1
                    if stat:
                        L[law]['stats'][stat] += 1
            elif topic not in ('amendments', 'priorProvisions'):
                for law, label, parts, s2, dt, stat in U.note_laws(body):
                    L[law]['n'].append([tk, U.part_slug(parts), s2, head])
                    L[law]['labels'][label] += 1
                    if dt:
                        L[law]['dates'][dt] += 1
                    if stat:
                        L[law]['stats'][stat] += 1
    print(f'{nsec} sections, {len(L)} laws, {len(names)} short titles ({time.time() - t0:.0f}s)', flush=True)

    # ---------------------------------------------------------------- hand-kept names
    A = json.load(open(ALIASES, encoding='utf-8'))
    problems = []
    for grp, kind in (('acts', 'c'), ('parts', 'c'), ('nicknames', 'c')):
        for e in A[grp]:
            law = e['law']
            if law not in L:
                problems.append(f'{grp}: {law} ({e["names"][0]}) is not in the Code data')
                continue
            parts = [e['part']] if e.get('part') else []
            if parts and not any(m[1] == U.part_slug(parts) or m[1].startswith(U.part_slug(parts) + '/') for m in L[law]['m'] + [[a[0], a[4]] for a in L[law]['a']]):
                problems.append(f'{grp}: {law} has no section in {parts[0]}')
            for nm in e['names']:
                names.append((nm, law, parts, kind, e['src'], '', 'act' if not parts else 'part', ''))
    for e in A.get('main', []):
        if e['law'] not in L:
            problems.append(f'main: {e["law"]} ({e["name"]}) is not in the Code data')
        elif e['name']:
            names.append((e['name'], e['law'], [], 'c', e['src'], '', 'act', ''))
    for e in A['sections']:
        t, k = e['code'].split('/', 1)
        if (t, k) not in order:
            problems.append(f'sections: {e["code"]} is not in the Code')
            continue
        for nm in e['names']:
            names.append((nm, 'code:' + e['code'], [], 'x', e['src'], e['code'], 'section', ''))
    if problems:
        print('aliases.json problems:\n  ' + '\n  '.join(problems))
        if '--strict' in sys.argv:
            sys.exit(1)

    # ---------------------------------------------------------------- the Popular Name Tool
    known = {(re.sub(r'^the ', '', n[0].lower()), n[1]) for n in names}
    more = []                       # names of laws that have left no trace in the Code's own notes and credits
    for nm, law, parts, sec, date, stat, at in popular_names():
        if (nm.lower(), law) in known:
            continue
        if law.startswith('code:'):
            if tuple(at.split('/', 1)) in order:
                names.append((nm, law, [], 'x', 'Popular Name Tool', at, 'section', ''))
        elif law in L:
            at = at if tuple(at.split('/', 1)) in order else ''
            names.append((nm, law, parts, 'o', 'Popular Name Tool', at, 'part' if parts else 'part?' if sec else 'act', ''))
            if date:
                L[law]['dates'][date] += 1
        else:
            more.append((nm, law, parts))
    print(f'{sum(1 for n in names if n[3] == "o")} more names from the Popular Name Tool, {len(more)} for laws not in the Code', flush=True)

    # ---------------------------------------------------------------- names the Code's text uses
    # "The Sherman Act, referred to in ..., is act July 2, 1890, ch. 647": a name counts when at least two notes use it
    # for the same law (or one note, for a law with no other name) and no other law takes more than a fifth of its uses
    use = collections.defaultdict(collections.Counter)
    spell = collections.defaultdict(collections.Counter)
    first_at = {}
    for tk, law, slug, nm in refs:
        use[nm.lower()][(law, slug)] += 1
        spell[(nm.lower(), law, slug)][nm] += 1
        first_at.setdefault((nm.lower(), law, slug), tk)
    known = {n[1] for n in names if n[3] != 'o'}
    nref = 0
    for key, c in use.items():
        ((law, slug), n), total = c.most_common(1)[0], sum(c.values())
        if law not in L or n < total * 0.8 or (n < 2 and law in known):
            continue
        nm = spell[(key, law, slug)].most_common(1)[0][0]
        parts = [p.replace('-', ' ', 1) for p in slug.split('/')] if slug else []
        names.append((nm, law, parts, 'r', f'used for this {"part" if slug else "law"} in {n} References in Text note{"s" if n > 1 else ""}',
                      first_at[(key, law, slug)], 'part' if slug else 'act', ''))
        nref += 1
    print(f'{nref} names from References in Text notes', flush=True)

    # ---------------------------------------------------------------- the Major statutes pages
    major = {}
    by_number = usc_tables.major_laws()
    sp = os.path.join(ROOT, 'docs', 'data', 'statutes.js')
    if os.path.exists(sp):
        for x in load_js(sp)['statutes']:
            law = by_number.get(x['id'])
            part = re.match(r'(Title [IVX]+)\b', x.get('n') or '')
            g = re.search(r'govinfo\.gov/link/uscode/(\w+)/([\w\-]+)', (x.get('link') or {}).get('url', ''))
            if not law and g:
                law = base_of.get(f'{g.group(1).lower()}/{g.group(2)}')
            if law and law in L and law != 'rs':
                key = (law, U.part_slug([part.group(1).replace('Title', 'title')]) if part else '')
                major.setdefault(key, x['id'])

    # ---------------------------------------------------------------- records
    def weight(tks):
        w = 0
        for tk in tks:
            c = cc.get(tk)
            if c:
                w += c[0] * 5 + c[1]
        return w

    def sort_key(tk):
        t, k = tk.split('/', 1)
        return order.get((t, k), (999, 0))

    # each law's own name: the Code's main short-title note for the whole act ("This Act may be cited as ..."), before
    # names from amendment notes, then a hand-kept name
    name_of = {e['law']: (e['name'], 'c') for e in A.get('main', [])}
    for pref in (lambda h: h == 'Short Title', lambda h: True):
        for nm, law, parts, kind, src, at, scope, head in names:
            if kind == 's' and scope == 'act' and not parts and law not in name_of and pref(head):
                name_of[law] = (nm, 's')
    for e in A['acts']:
        if e['law'] in L and e['law'] not in name_of:
            name_of[e['law']] = (e['names'][0], 'c')
    # a law with no short title or hand-kept name takes the name the Code's text uses most for it ("Sherman Act")
    for nm, law, parts, kind, src, at, scope, head in sorted((x for x in names if x[3] == 'r'), key=lambda x: -int(re.search(r'\d+', x[4]).group())):
        if law not in name_of:
            name_of[law] = (nm, 'r')
    # then the first the Popular Name Tool gives it, without the tag that tells it from others ("Clayton Act (Antitrust)")
    for nm, law, parts, kind, src, at, scope, head in names:
        if kind == 'o' and scope == 'act' and law not in name_of:
            name_of[law] = (re.sub(r' \([^()]*\)$', '', nm), 'o')

    def label_of(law, r):
        if law == 'rs':
            return 'Revised Statutes'
        lab = r['labels'].most_common(1)
        return lab[0][0] if lab else law

    def date_of(law, r):
        m = re.match(r'(\d{4}-\d\d-\d\d)-ch', law)
        if m:
            return m.group(1)
        if law == 'rs':
            return '1874-06-22'
        d = r['dates'].most_common(1)
        return d[0][0] if d else ''

    def stat_of(r, date):
        # the lowest page among the law's own citations: close to where the law begins in the Statutes at Large
        best = None
        for s, n in r['stats'].items():
            m = re.match(r'(\d+)([A-Z]?) Stat\. (\d+)', s)
            if m:
                v = (int(m.group(1)), m.group(2), int(m.group(3)))
                if best is None or v < best:
                    best = v
        return f'{best[0]}{best[1]} Stat. {best[2]}' if best else ''

    def ranges(tks):
        """Live sections in Code order -> [[title, first key, last key, count]] runs of consecutive sections."""
        live = sorted({tk for tk in tks if status.get(tk, '') not in GONE}, key=sort_key)
        out = []
        for tk in live:
            t, k = tk.split('/', 1)
            o = order.get((t, k))
            if out and out[-1][0] == t and o and out[-1][4] is not None and o[1] == out[-1][4] + 1:
                out[-1][2], out[-1][3], out[-1][4] = k, out[-1][3] + 1, o[1]
            else:
                out.append([t, k, k, 1, o[1] if o else None])
        return [r[:4] for r in out]

    recs = {}
    for law, r in L.items():
        if not (r['m'] or r['a'] or r['am'] or r['n'] or r['dv']):
            continue
        date = date_of(law, r)
        rec = {'id': law, 'l': label_of(law, r), 'd': date}
        m = re.match(r'pl-(\d+)-', law)
        rec['c'] = int(m.group(1)) if m else U.congress_of(date) if law != 'rs' else 43
        s = stat_of(r, date)
        if s:
            rec['s'] = s
        if name_of.get(law, ('',))[0]:
            rec['nm0'] = name_of[law][0]
            if name_of[law][1] == 'o':
                rec['nmo'] = 1          # known only from the Popular Name Tool
        r['m'].sort(key=lambda x: sort_key(x[0]))
        r['a'].sort(key=lambda x: sort_key(x[0]))
        r['am'].sort(key=lambda x: sort_key(x[0]))
        for f in ('m', 'a', 'am', 'n', 'dv'):
            if r[f]:
                rec[f] = r[f]
        mine = [x[0] for x in r['m']] + [x[0] for x in r['a']]
        if mine:
            rec['rg'] = ranges([x[0] for x in r['m']]) if r['m'] else []
            if r['a']:
                rec['rga'] = ranges([x[0] for x in r['a']])
        if r['dv'] and not r['m']:
            rec['rgd'] = ranges([x[0] for x in r['dv']])
        recs[law] = rec

    # parts of each act: their own Code ranges, names and weights
    for law, rec in recs.items():
        parts = collections.OrderedDict()
        for x in rec.get('m', []):
            if x[1]:
                top = x[1]
                parts.setdefault(top, []).append(x[0])
                if '/' in top:
                    parts.setdefault(top.split('/')[0], []).append(x[0])
        if parts:
            rec['p'] = {slug: {'rg': ranges(tks), 'n': len(tks), 'w': weight(tks)} for slug, tks in parts.items()}

    # names on their records, and the search rows
    rows, seen = [], set()
    for nm, law, parts, kind, src, at, scope, head in names:
        if law.startswith('code:'):
            tk = law[5:]
            t, k = tk.split('/', 1)
            key = (nm.lower(), law)
            if key in seen:
                continue
            seen.add(key)
            c = cc.get(tk) or [0, 0]
            rows.append([nm, law, '', 'x', min(99, int(10 * math.log10(1 + c[0] * 5 + c[1])) + 40), tk, 1, src])
            continue
        rec = recs.get(law)
        if not rec:
            continue
        slug = U.part_slug(parts)
        rec.setdefault('nm', [])
        if not any(n[0].lower() == nm.lower() and n[1] == slug for n in rec['nm']):
            # [name, part slug, kind, scope, source or note heading, section where the note sits]
            rec['nm'].append([nm, slug, kind, scope, src or head, at])
    # titled parts of named acts: "Title IX of the Education Amendments of 1972"
    for law, rec in recs.items():
        base = rec.get('nm0')
        if not base or not rec.get('p'):
            continue
        for slug, P in rec['p'].items():
            m = re.fullmatch(r'title-([ivxlc]+)', slug)
            if not m:
                continue
            nmp = f'Title {m.group(1).upper()} of the {base}'
            if m and P['n'] >= 2 and not any(n[0].lower() == nmp.lower() for n in rec.get('nm', [])):
                rec.setdefault('nm', []).append([nmp, slug, 'p', 'part', '', ''])
    acr = []
    for law, rec in recs.items():
        mine = [x[0] for x in rec.get('m', [])] + [x[0] for x in rec.get('a', [])]
        dvd = [x[0] for x in rec.get('dv', [])]
        w_law = weight(mine or dvd)
        for n in rec.get('nm', []):
            nm, slug, kind, scope, at = n[0], n[1], n[2], n[3], n[5]
            tks = [x[0] for x in rec.get('m', []) if not slug or x[1] == slug or x[1].startswith(slug + '/')]
            if not slug:
                tks += [x[0] for x in rec.get('a', [])] or dvd
            # the page a name opens first: the act's first section in the title that holds most of it
            live = sorted([tk for tk in tks if status.get(tk, '') not in GONE], key=sort_key)
            if live:
                main = collections.Counter(tk.split('/')[0] for tk in live).most_common(1)[0][0]
                live = [tk for tk in live if tk.split('/')[0] == main]
            first = live[0] if live else (tks[0] if tks else at or (rec.get('am') or rec.get('n') or [['']])[0][0])
            w = weight(tks) if slug else w_law
            # a name of something inside the law (kind 't'), so the finder never presents it as the whole act
            inner = kind in ('s', 'o') and not slug and nm != rec.get('nm0') and (scope != 'act' or law in name_of and not name_of[law][0])
            ww = min(99, int(12 * math.log10(1 + w)) + min(20, len(tks) // 5) + (8 if kind == 'c' else 0) - (10 if scope == 'part?' else 0))
            if (nm.lower(), law, slug) in seen:
                continue
            seen.add((nm.lower(), law, slug))
            # a nickname or initials carry the act's own name, for the search results ("Obamacare": the Patient
            # Protection and Affordable Care Act)
            canon = ''
            if kind in ('c', 'a'):
                pn = ''
                # "Title IX of the Education Amendments of 1972" before a later honorary short title
                for ok in (lambda n2: n2[2] == 'p' or (n2[2] == 'c' and ' of ' in n2[0] and n2[0].lower().startswith(('title ', 'part ', 'subtitle '))), lambda n2: n2[2] == 's'):
                    pn = pn or next((n2[0] for n2 in rec.get('nm', []) if slug and n2[1] == slug and ok(n2) and n2[0] != nm), '')
                part = ' '.join(w.upper() if re.fullmatch(r'[ivxlc]+', w) else w.title() for w in slug.split('/')[-1].split('-')) if slug else ''
                canon = pn or (f'{part} of the ' if slug else '') + (rec.get('nm0') or rec['l'])
                if canon == nm:
                    canon = ''
            if inner:
                rows.append([nm, law, slug, 't', max(0, ww), at or first, 0, rec.get('nm0') or rec['l']])
                if ww >= 25:
                    acr += [[a, law, slug, 'a', max(0, ww - 15), first, 0, nm] for a in initials(nm)]
                continue
            if nm == rec.get('nm0') and not slug:
                ww = min(99, ww + 1)
            rows.append([nm, law, slug, kind, max(0, ww), first, len(tks)] + ([canon] if canon else []))
            if kind in ('s', 'p') and ww >= 25:
                for a in initials(nm):
                    acr.append([a, law, slug, 'a', max(0, ww - 15), first, len(tks), nm])
        mj = major.get((law, '')) or None
        if mj:
            rec['mj'] = mj
        for (l2, slug), sid in major.items():
            if l2 == law and slug:
                rec.setdefault('mjp', {})[slug] = sid

    # initials of short titles, after every hand-kept name, so "RFRA" is the curated row and not a second one
    for r in acr:
        if (r[0].lower(), r[1], r[2]) not in seen:
            seen.add((r[0].lower(), r[1], r[2]))
            rows.append(r)

    # laws the Code no longer shows: their pages come from Table III (scripts/usc_tables.py)
    for nm, law, parts in more:
        slug = U.part_slug(parts)
        if (nm.lower(), law, slug) not in seen:
            seen.add((nm.lower(), law, slug))
            rows.append([nm, law, slug, 'o', 0, '', 0])
    for nm, law, parts, kind, *_ in names:
        if kind == 'o' and law not in recs and (nm.lower(), law, U.part_slug(parts)) not in seen:
            seen.add((nm.lower(), law, U.part_slug(parts)))
            rows.append([nm, law, U.part_slug(parts), 'o', 0, '', 0])

    # aggregates: regulations, citing decisions, articles, earlier versions, the amending laws; for each law and each of
    # its titled parts
    am_by = collections.defaultdict(list)
    for law, rec in recs.items():
        for x in rec.get('am', []):
            am_by[x[0]].append((law, x[4] if len(x) > 4 else ''))
    cfr_head = cfr_headings()

    def agg(law, tks, out):
        cfr = collections.Counter()
        for tk in tks:
            t, k = tk.split('/', 1)
            for g in (regs.get(t, {}).get(k) or '').split(';'):
                if ':' in g:
                    ct, ps = g.split(':')
                    for p in ps.split(','):
                        cfr[(ct, p)] += 1
        if cfr:
            out['cfr'] = [[ct, p, n] + list(cfr_head.get((ct, p), ('', ''))) for (ct, p), n in
                          sorted(cfr.items(), key=lambda x: (-x[1], int(x[0][0]), x[0][1]))[:80]]
            out['cfrN'] = len(cfr)
        tops = sorted(((tk, cc[tk]) for tk in tks if tk in cc), key=lambda x: -(x[1][0] * 5 + x[1][1]))
        if tops:
            out['top'] = [[tk, c[0], c[1]] for tk, c in tops[:12]]
            out['cc'] = [sum(c[0] for _, c in tops), sum(c[1] for _, c in tops)]
        ac = collections.Counter()
        for tk in tks:
            for row in arts.get(tk, []):
                ac[row[0]] += row[1]
        if ac:
            out['ar'] = [[a, n] for a, n in ac.most_common(40)]
            out['arN'] = len(ac)
        hv = [tk for tk in tks if tk in hist]
        if hv:
            out['hv'] = hv
        tl = collections.defaultdict(set)
        for tk in tks:
            for l2, dt in am_by.get(tk, []):
                if l2 != law:
                    tl[l2].add(tk)
        if tl:
            out['tl'] = sorted(([l2, recs[l2]['d'] if l2 in recs else '', len(v)] for l2, v in tl.items()), key=lambda x: (x[1], x[0]))

    for law, rec in recs.items():
        mine = [x[0] for x in rec.get('m', [])] + [x[0] for x in rec.get('a', [])]
        agg(law, mine or [x[0] for x in rec.get('dv', [])], rec)
        for slug, P in (rec.get('p') or {}).items():
            agg(law, [x[0] for x in rec.get('m', []) if x[1] == slug or x[1].startswith(slug + '/')], P)
    # names of the other laws a record mentions, so a page can label them without loading their files
    # references between acts, from References in Text notes: a section of act A names act B ("the Civil Rights Act of
    # 1964, referred to in subsec. (a)") -> A refers to B, and B is referred to by A
    rf = collections.defaultdict(lambda: collections.defaultdict(list))
    for tk, law, slug, nm in refs:
        a = base_of.get(tk)
        if a and a != law and a in recs and law in recs:
            rf[a][(law, slug)].append(tk)
    rb = collections.defaultdict(lambda: collections.defaultdict(list))
    for a, outs in rf.items():
        for (b, slug), tks in outs.items():
            rb[b][a].extend(tks)
    for a, outs in rf.items():
        rows_ = sorted(outs.items(), key=lambda x: (-len(x[1]), x[0][0]))
        recs[a]['rf'] = [[b, slug, len(tks), sorted(tks, key=sort_key)[0]] for (b, slug), tks in rows_[:60]]
        recs[a]['rfN'] = len({b for b, _ in outs})
    for b, ins in rb.items():
        rows_ = sorted(ins.items(), key=lambda x: (-len(x[1]), x[0]))
        recs[b]['rb'] = [[a, len(tks), sorted(tks, key=sort_key)[0]] for a, tks in rows_[:60]]
        recs[b]['rbN'] = len(ins)

    for law, rec in recs.items():
        others = {x[1] for x in rec.get('a', [])} | {x[0] for x in rec.get('tl', [])} | {x[0] for P in (rec.get('p') or {}).values() for x in P.get('tl', [])}
        others |= {x[0] for x in rec.get('rf', [])} | {x[0] for x in rec.get('rb', [])}
        ln = {}
        for o in others:
            if o in recs:
                ln[o] = [recs[o].get('nm0') or '', recs[o]['l'], recs[o]['d']]
        if ln:
            rec['ln'] = ln
    # laws that enacted a whole title of the Code as positive law (title 5 by Pub. L. 89-554): most of the title's sections
    # name them first
    live_in = collections.Counter(t for (t, k), st in ((tuple(tk.split('/', 1)), st) for tk, st in status.items()) if st not in GONE)
    pos_titles = {x['t'] for x in T['titles'] if x.get('pos')}
    for law, rec in recs.items():
        per = collections.Counter(x[0].split('/')[0] for x in rec.get('m', []) if not x[1] and not x[2])
        pt = [t for t, n in per.items() if t in pos_titles and n >= 0.3 * max(1, live_in[t])]
        if pt:
            rec['pos'] = sorted(pt, key=lambda t: B_sort(t))
    # defined terms: each act's definitions ("The term “employer” means ..."), and for each of its sections the terms
    # defined elsewhere in the act, for the part the definition covers, that its text uses
    if '--no-terms' not in sys.argv:
        defined_terms(recs, defs_at, base_of, paths, status, titles, sort_key)
    # headings of the sections a record lists (its own, added, restated), so its pages need no outline files
    # how many lines Table III has for the law: the page's "Every section" tab (data/raw/uscode/acts-t3/)
    for law, x in usc_tables.laws().items():
        if law in recs:
            recs[law]['t3'] = len(x['r'])
            # a mistyped citation in one credit can put the law in the wrong volume of the Statutes at Large
            if x['s'] and x['s'].split(' Stat.')[0] != recs[law].get('s', '').split(' Stat.')[0]:
                recs[law]['s'] = x['s']
    for law, rec in recs.items():
        h = {}
        for f in ('m', 'a', 'dv'):
            for x in rec.get(f, []):
                if x[0] in heads:
                    h[x[0]] = heads[x[0]]
        if h:
            rec['h'] = h
    # Revised Statutes and positive-law titles: on each member section, the laws it was derived from
    dv_by = collections.defaultdict(list)
    for law, rec in recs.items():
        for x in rec.get('dv', []):
            dv_by[x[0]].append([law, x[1], x[3]])
    for law, rec in recs.items():
        extra = {}
        for x in rec.get('m', []):
            if x[0] in dv_by:
                x.append(dv_by[x[0]][:6])
                for d in dv_by[x[0]][:6]:
                    if d[0] in recs:
                        extra[d[0]] = [recs[d[0]].get('nm0') or '', recs[d[0]]['l'], recs[d[0]]['d']]
        if extra:
            rec.setdefault('ln', {}).update(extra)

    # ---------------------------------------------------------------- write
    import shutil
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    # defined terms in files of their own (the act page's Defined terms tab and the Code section page read them)
    if os.path.isdir(OUT_TERMS):
        shutil.rmtree(OUT_TERMS)
    tb = collections.defaultdict(dict)
    for law, rec in recs.items():
        if rec.get('df'):
            tb[bucket(law)][law] = {'df': rec.pop('df'), 'du': rec.pop('du', {})}
            rec['dfN'] = len(tb[bucket(law)][law]['df'])
    for b, d in tb.items():
        write_js(os.path.join(OUT_TERMS, f'{b}.js'), 'USC_ACT_TERMS', d, str(b))
    buckets = collections.defaultdict(dict)
    for law, rec in recs.items():
        buckets[bucket(law)][law] = rec
    for b, d in buckets.items():
        write_js(os.path.join(OUT, f'{b}.js'), 'USC_ACTS', d, str(b))
    tsz = sum(os.path.getsize(os.path.join(OUT_TERMS, f)) for f in os.listdir(OUT_TERMS)) if tb else 0
    print(f'defined terms: {len(tb)} files ({tsz / 1e6:.1f} MB)')
    rows.sort(key=lambda r: (-r[4], r[0].lower()))
    built = time.strftime('%Y%m%d%H%M')
    # the Popular Name Tool's "... Act" names go in a second file, which the searches load only for such words (ACT_WORD in app-acts.js)
    more = [r for r in rows if r[3] == 'o' and re.search(r'\b(acts?|laws?|amendments?|resolutions?)\b', r[0], re.I)]
    seen = {id(r) for r in more}
    write_js(os.path.join(USC, 'acts-find.js'), 'USC_ACTS_FIND', {'v': built, 'rp': T.get('rp'), 'nb': NB, 'rows': [r for r in rows if id(r) not in seen]})
    write_js(os.path.join(USC, 'acts-find-more.js'), 'USC_ACTS_FIND_MORE', {'v': built, 'rows': more})
    sizes = sorted(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(f'{len(recs)} law records in {len(buckets)} files ({sum(sizes) / 1e6:.1f} MB, largest {sizes[-1] / 1e3:.0f} KB); '
          f'{len(rows)} search names ({os.path.getsize(os.path.join(USC, "acts-find.js")) / 1e3:.0f} KB); '
          f'{sum(1 for r in recs.values() if r.get("nm"))} named laws; {len(major)} Major statutes pages linked')
    if '--check' in sys.argv:
        check(recs, rows)


def check(recs, rows):
    for law, slug in (('pl-92-318', 'title-ix'), ('pl-88-352', 'title-vii'), ('pl-111-148', ''), ('rs', ''), ('1871-04-20-ch22', ''),
                      ('pl-103-141', ''), ('1946-06-11-ch324', '')):
        r = recs.get(law)
        if not r:
            print(law, 'MISSING')
            continue
        p = (r.get('p') or {}).get(slug) if slug else None
        print(f"\n{law} {r['l']} {r['d']} {r.get('s', '')} cong {r['c']} :: {r.get('nm0')}")
        print('  names:', [n[0] for n in r.get('nm', [])][:8])
        print('  ranges:', (p or r).get('rg', [])[:8], 'added:', r.get('rga', [])[:6], 'derived:', r.get('rgd', [])[:6])
        print('  members', len(r.get('m', [])), 'added', len(r.get('a', [])), 'amended', len(r.get('am', [])), 'notes', len(r.get('n', [])), 'derived', len(r.get('dv', [])))
        print('  cfr:', r.get('cfr', [])[:6], ' top:', r.get('top', [])[:4], ' tl:', len(r.get('tl', [])), ' articles', r.get('arN'), ' mj', r.get('mj'), r.get('mjp'))
    for q in ('title ix', 'obamacare', 'rfra', 'hipaa', 'sherman', 'section 1983', 'administrative procedure act', 'dodd-frank', 'section 230', 'ada'):
        hits = [r for r in rows if r[0].lower() == q or r[0].lower().startswith(q)][:4]
        print(f'{q!r}:', [(h[0], h[1], h[2], h[3], h[4]) for h in hits])


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch_inputs()
    elif '--upload' in sys.argv:
        import r2_statutes_sync
        r2_statutes_sync.main(['acts', 'acts-terms', 'data'])
    else:
        main()
