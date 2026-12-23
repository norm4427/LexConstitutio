"""Text for the older Supreme Court opinions the site has none for (about 14,600), from CourtListener's public bulk files (Free Law
Project; opinions public domain). The site's other older opinions come from the Caselaw Access Project (build_opinions_r2.py).

  python scripts/build_opinions_cl.py --extract [--stream]   dockets, clusters, citations and opinions dumps -> every Supreme Court
                                      decision with a U.S. Reports cite, data/raw/scotus_cl/cases.jsonl.gz (one pass over each dump;
                                      --stream reads them as they download and keeps no copy)

  python scripts/build_opinions_cl.py --build                 the cases without text (docs/data/op-index.js) -> data/raw/op_r2/<id>.js, in the
                                      reader's format; writes data/raw/scotus_cl/built.json (ids) and prints what is left and why
  python scripts/build_opinions_cl.py --upload                the built files to R2 (GitHub Actions; the workflow holds the keys)
  python scripts/build_opinions_cl.py --index                 add the built ids to docs/data/op-index.js (after they are on R2)

A case is matched by its U.S. Reports cite; when several records share the page, or the names differ, the parties' names and the year
decide, and a case that stays in doubt is left out. The scans with the reports' page numbers (xml_harvard) are used first; a decision with no
readable scan is read from CourtListener's other copy with page numbers (html_lawbox), cut into its opinions at the lines that name an author. Only the opinions are used: CourtListener's syllabus, headnote and summary fields are not read.
"""
import collections, gzip, html, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit_bulk as cb  # noqa: E402

RAW = 'data/raw/scotus_cl'
US = re.compile(r'^\d{1,3} U\.S\. \d{1,4}$')
TEXTS = ('xml_harvard', 'html_lawbox', 'html', 'html_columbia', 'html_anon_2020')   # each kept: one often has pages, another cleaner words
SRC = 'CourtListener (Free Law Project), from the Harvard Law School Library scans; public domain'
SRC_BOX = 'CourtListener (Free Law Project); public domain'
LAST = ('html_with_citations', 'plain_text')                                       # only when there is none of the others


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def do_extract(stream):
    os.makedirs(RAW, exist_ok=True)
    dk = {r['id']: r.get('docket_number') or '' for r in cb.records('dockets', ('id', 'court_id', 'docket_number'), stream) if r.get('court_id') == 'scotus'}
    log(len(dk), 'dockets')
    cl = {}
    for r in cb.records('opinion-clusters', ('id', 'docket_id', 'precedential_status', 'date_filed', 'case_name', 'case_name_full'), stream):
        if r.get('docket_id') in dk:
            cl[r['id']] = {'id': r['id'], 'date': r.get('date_filed') or '', 'name': r.get('case_name') or '', 'full': r.get('case_name_full') or '',
                           'st': r.get('precedential_status') or '', 'docket': dk[r['docket_id']], 'cites': [], 'ops': []}
    log(len(cl), 'clusters')
    for r in cb.records('citations', ('cluster_id', 'volume', 'reporter', 'page'), stream):
        c = cl.get(r.get('cluster_id'))
        if c is not None:
            c['cites'].append(f"{r.get('volume')} {r.get('reporter')} {r.get('page')}")
    cl = {k: c for k, c in cl.items() if any(US.match(x) for x in c['cites'])}
    log(len(cl), 'clusters with a U.S. Reports cite')
    with open(RAW + '/clusters.json', 'w', encoding='utf-8') as f:
        json.dump(list(cl.values()), f, ensure_ascii=False)
    n, seen, t0 = 0, 0, time.time()
    with gzip.open(RAW + '/opinions.jsonl.gz.part', 'wt', compresslevel=4, encoding='utf-8') as f:
        for r in cb.records('opinions', ('id', 'cluster_id', 'type', 'author_str', 'per_curiam', 'joined_by_str') + TEXTS + LAST, stream):
            seen += 1
            if seen % 500000 == 0:
                log(seen, 'opinions read,', n, 'kept', round(time.time() - t0), 's')
                f.flush()
            if r.get('cluster_id') not in cl:
                continue
            tx = {k: r[k] for k in TEXTS if (r.get(k) or '').strip()}
            if not tx:
                k = next((k for k in LAST if (r.get(k) or '').strip()), None)
                tx = {k: r[k]} if k else {}
            f.write(json.dumps({'id': r['id'], 'cluster': r['cluster_id'], 'type': r.get('type') or '', 'author': r.get('author_str') or '',
                                'pc': r.get('per_curiam') or '', 'joined': r.get('joined_by_str') or '', 'tx': tx}, ensure_ascii=False) + '\n')
            n += 1
    os.replace(RAW + '/opinions.jsonl.gz.part', RAW + '/opinions.jsonl.gz')
    log('extract done:', n, 'opinions')


# ---------------------------------------------------------------- build

KIND = {'010combined': 'majority', '015unamimous': 'majority', '020lead': 'majority', '025plurality': 'plurality', '030concurrence': 'concurrence',
        '035concurrenceinpart': 'concurring-in-part-and-dissenting-in-part', '040dissent': 'dissent'}
GENERIC = set('the of and v vs in re ex parte united states state co company inc corp corporation et al board commission commissioner city county'.split())


def words(s):
    return {w for w in re.findall(r'[a-z]{3,}', s.lower()) if w not in GENERIC}


def as_cap(xml, kind):
    """One opinion of CourtListener's xml_harvard, rewritten as the Caselaw Access Project HTML that build_opinions.OpParser reads."""
    m = re.search(r'<opinion\b([^>]*)>', xml)
    t = re.search(r'\btype="([^"]+)"', m.group(1)) if m else None
    kind = t.group(1) if t and t.group(1) in KINDS else kind
    x = re.sub(r'</?opinion\b[^>]*>', '', xml)
    x = re.sub(r'<(headnotes|syllabus|summary|attorneys|judges|otherdate|decisiondate|docketnumber|parties|court|citation)\b.*?</\1>', '', x, flags=re.S)
    x = re.sub(r'<page-number\b[^>]*\blabel="([^"]*)"[^>]*>.*?</page-number>', lambda k: f'<a class="page-label" data-label="{k.group(1)}">*</a>', x, flags=re.S)
    # the other markup these scans come in: pages as <span class="star-pagination">, notes as <div class="footnote"> at the end
    x = re.sub(r'<span\b[^>]*\bclass="star-pagination"[^>]*\blabel="([^"]*)"[^>]*>.*?</span>', lambda k: f'<a class="page-label" data-label="{k.group(1)}">*</a>', x, flags=re.S)
    x = re.sub(r'<a class="footnote" href="[^"]*_ref">.*?</a>', '', x, flags=re.S)
    x = re.sub(r'<a class="footnote" href="[^"]*" id="[^"]*">(.*?)</a>', r'<footnotemark>\1</footnotemark>', x, flags=re.S)
    x = re.sub(r'<div class="footnote"[^>]*?\blabel="([^"]*)"[^>]*>(.*?)</div>', r'<footnote label="\1">\2</footnote>', x, flags=re.S)
    x = re.sub(r'<div class="footnotes">|</div>', '', x)
    # a mark goes with the note of the same label; when a label is used again ("*" on two pages), the first with the first
    n = collections.Counter()

    def mark(k):
        lab = re.sub(r'<[^>]+>', '', k.group(1)).strip()
        n[lab] += 1
        return f'<a class="footnotemark" href="#fn_{lab}_{n[lab]}">{lab}</a>'
    f = collections.Counter()

    def note(k):
        lab = k.group(1)
        f[lab] += 1
        return f'<aside class="footnote" data-label="{lab}" id="fn_{lab}_{f[lab]}">'
    x = re.sub(r'<footnotemark\b[^>]*>(.*?)</footnotemark>', mark, x, flags=re.S)
    x = re.sub(r'<footnote\b[^>]*?\blabel="([^"]*)"[^>]*>', note, x)
    x = re.sub(r'<footnote\b[^>]*>', '<aside class="footnote" data-label="" id="fn__0">', x).replace('</footnote>', '</aside>')
    x = re.sub(r'<author\b[^>]*>', '<p class="author">', x).replace('</author>', '</p>')
    x = re.sub(r'<blockquote\b[^>]*>', '<blockquote><p>', x).replace('</blockquote>', '</p></blockquote>')
    x = re.sub(r'<img\b[^>]*>|</?bracketnum>', '', x)
    return f'<article class="opinion" data-type="{kind}">{x}</article>'


# html_lawbox: the whole decision on one page, with the reports' page numbers. An opinion starts at a line that names its author.
NAME = r"(?:(?:the )?(?:mrs?\.? )?(?:chief )?justice(?: (?!delivered|announced|also)[a-z][\w’'-]+)?|[a-z][\w’']{2,}, ?(?:chief justice|ch\.? ?j\b\.?|c\. ?j\.|justice|j\.))"
LEAD = re.compile(r"(?-i:[A-Z’']{4,}, (?:Ch\. ?)?J\.) |per curiam\b|by the court\b|" + NAME + r"(?:\W*$|:|[^.]{0,90}?\b(?:delivered the|announced the|made the following)\b)", re.I)
APART = re.compile(NAME + r",?\s*(?:(?:with whom|joined by)\b.{0,260}?)?,?\s*(?:also )?(concurring|dissenting|concurs|dissents|dissented|concurred)\b(.{0,160})$", re.S | re.I)


OWN = re.compile(r"((?:mrs?\. )?(?:chief )?justice [a-z’']+),? delivered (?:the|an|a) ", re.I)


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<span class="star-pagination">.*?</span>', '', h, flags=re.S)))).strip()


def lawbox_title(x):
    m = re.search(r'<h1\b[^>]*>(.*?)</h1>', x, re.S)
    return plain(re.sub(r'<br\s*/?>', ' ', m.group(1))) if m else ''


def characters(x):
    """Characters saved in the wrong code page: a Thai letter for "§", a control character for a dash; and `quoted' words."""
    x = html.unescape(x.replace('&lt;', '&amp;lt;').replace('&gt;', '&amp;gt;').replace('&amp;', '&amp;amp;'))
    x = ''.join(chr(ord(k) - 0xE00 + 0xA0) if 0xE01 <= ord(k) <= 0xE5B else k for k in x)
    x = re.sub(r'[\xc2-\xef][\x80-\xbf]+', lambda k: k.group(0).encode('latin-1').decode('utf-8', 'replace') if '\ufffd' not in k.group(0).encode('latin-1').decode('utf-8', 'replace') else k.group(0), x)
    x = re.sub(r'[\x80-\x9f]', lambda k: k.group(0).encode('latin-1').decode('cp1252', 'ignore'), x)
    return re.sub(r"`([^`'’<>]{1,400})'", r'‘\1’', x)


def from_lawbox(x):
    """The opinions of one html_lawbox page as the articles as_cap writes, without the reporter's lineup and the lawyers' names, or ''."""
    x = re.sub(r'<h2>\s*NOTES\s*</h2>', '<NOTES>', x)
    x = characters(x)
    x = re.sub(r"`(?=s\b)", '’', re.sub(r"(?<=\w)'(?=\w)", '’', x))
    body, _, notes = x.partition('<NOTES>')
    body = re.sub(r'<h[1-6]\b[^>]*>(.*?)</h[1-6]>', r'<p>\1</p>', re.sub(r'</?(?:div|center)\b[^>]*>', '', body), flags=re.S)
    parts = [q for q in re.split(r'(?=<p\b|<blockquote\b)', body) if plain(q)]
    lead = [i for i, q in enumerate(parts) if LEAD.match(plain(q))]
    if not lead:
        return ''
    # "Rehnquist, C. J., delivered the opinion of the Court, in which ..." is the lineup; the opinion's own line has "Justice" and no votes
    first = next((i for i in lead if not re.search(r'\bJJ?\., (?:joined|filed)|, post, p', plain(parts[i]))), None)
    if first is None:
        return ''
    ops = [['majority', []]]
    if 'announced' in plain(parts[first])[:90] and not re.search(r'opinion of the Court', plain(parts[first])):
        ops[0][0] = 'plurality'
    for i, q in enumerate(parts[first:]):
        s = plain(q)
        m = APART.match(s) if i and len(s) < 420 else None
        if m and not re.search(r'\bante\b|\bpost\b|\bsupra\b', m.group(2)):
            both = m.group(1).startswith('concur') and 'dissent' in m.group(2)
            ops.append(['concurring-in-part-and-dissenting-in-part' if both else 'dissent' if m.group(1).startswith('dissent') else 'concurrence', []])
        elif i and (re.match(NAME + r"\W*$", s, re.I) and s[:4].isupper() or OWN.match(s) and OWN.match(s).group(1).lower() not in plain(parts[first]).lower()[:60]):
            ops.append(['dissent' if re.search(r'\bdissent', s) else 'other', []])   # one justice's own opinion, not said to agree or not
        ops[-1][1].append(q)
    used, seen = collections.Counter(), collections.Counter()

    def mark(k):
        lab = k.group(1)
        used[lab] += 1
        return f'<a class="footnotemark" href="#fn_{lab}_{used[lab]}">{lab}</a>'
    out = []
    for kind, qs in ops:
        h = re.sub(r'<span class="star-pagination">\s*\*?(\d+)\s*</span>', r'<a class="page-label" data-label="\1">*</a>', ''.join(qs))
        h = re.sub(r'<sup>\[([^\]]{1,4})\]</sup>', mark, h)
        h = re.sub(r'<blockquote\b[^>]*>(?!\s*<p)', '<blockquote><p>', h)
        # the author's name on its own line, then "delivered the opinion of the Court."
        h = re.sub(r'</?(?:b|strong|i|em)>', '', h[:260]) + h[260:]
        head = re.match(r'(\s*)<p\b[^>]*>((?:\s|<a class="page-label".*?</a>)*)(' + NAME + r'|per curiam)[\s,.:]*', re.sub(r'</?(?:b|strong)>', '', h), re.I | re.S)
        if head:
            h = head.group(1) + f'<p class="author">{head.group(2)}{head.group(3)}</p><p>' + re.sub(r'</?(?:b|strong)>', '', h)[head.end():]
        out.append([kind, h])
    asides, cur = [], None
    for q in re.split(r'(?=<p\b|<blockquote\b)', re.sub(r'</?(?:div|center|h[1-6])\b[^>]*>', '', notes)):
        m = re.match(r'<p\b[^>]*>\s*(?:<sup>)?\[([^\]]{1,4})\](?:</sup>)?\s*', q)
        if m:
            seen[m.group(1)] += 1
            cur = [m.group(1), seen[m.group(1)], '<p>' + q[m.end():]]
            asides.append(cur)
        elif cur and plain(q):
            cur[2] += q
    tail = ''.join(f'<aside class="footnote" data-label="{a}" id="fn_{a}_{n}">{h}</aside>' for a, n, h in asides)
    return ''.join(f'<article class="opinion" data-type="{k}">{h}{tail if i == len(out) - 1 else ""}</article>' for i, (k, h) in enumerate(out))


def first_page(xml):
    m = re.search(r'<(?:page-number|span)\b[^>]*\blabel="(\d+)"', xml)
    return int(m.group(1)) if m else 10 ** 6


ALIAS = {'2010/09-1279': 'Federal Communications Commission v. AT&T Inc.'}


SCAN_ONLY = {'1995/95-129'}   # the other copy of Exxon v. Sofec runs on into the next decisions
TABLES = {'1999/84_orig'}     # United States v. Alaska: a decree of 5,000 map coordinates


def pick(c, cands, ops, rivals=()):
    """The record that is this case, or (None, reason). rivals: the site's other cases that begin on the same page, whose own
    record this one must not be (Christy v. Young and Christy v. Findley, 55 U.S. 296)."""
    have = [x for x in cands if ops.get(x['id'])]
    if not cands:
        return None, 'no record with this cite'
    if not have:
        return None, 'record without text'
    w, year = words(c['n']), int(str(c.get('dec') or c.get('y') or '0')[:4] or 0)
    of = lambda x, k: sum(len(o['tx'].get(k, '')) for o in ops[x['id']])  # noqa: E731
    flat = lambda s: re.sub(r'\bet al\b|[^a-z0-9]', '', s.lower())  # noqa: E731
    name = ALIAS.get(c['id'], c['n'])
    w = words(name)
    good = [x for x in have if w & words(x['name'] + ' ' + x['full']) and abs(int(x['date'][:4] or 0) - year) <= 1 or flat(name) == flat(x['name'])]
    shared = lambda n, x: len(words(n) & words(x['name'] + ' ' + x['full']))  # noqa: E731
    good = [x for x in good if all(shared(o['n'], x) < shared(name, x) for o in rivals)]
    if not good:
        return None, 'names or years differ'
    # CourtListener can hold a decision twice, once with the reports' page numbers and once without: the numbered copy comes first,
    # unless it is only a piece of the opinion
    if c['id'] in SCAN_ONLY:
        good = [x for x in good if of(x, 'xml_harvard')] or good
    top = max(max(of(x, 'html_lawbox'), of(x, 'html')) for x in good)
    good.sort(key=lambda x: (len(w & words(x['name'] + ' ' + x['full'])), of(x, 'xml_harvard') > max(800, top / 4), of(x, 'html_lawbox'), of(x, 'xml_harvard')), reverse=True)
    return good[0], ''


def write(c, doc, src, out):
    """Save one parsed decision in the reader's format, or say why not."""
    if not any(o['k'] in ('majority', 'plurality', 'percuriam') for o in doc):
        return 'separate opinions only'
    if not doc[0]['a'] and sum(len(p[0]) for o in doc for p in o['p']) < 500:
        return 'a few lines with no author'
    if not doc or sum(len(o['p']) for o in doc) < 2 or sum(len(p[0]) for o in doc for p in o['p']) < 200:
        return 'a line or two only'
    d = {'v': 1, 'cite': us(c), 'first': int(us(c).rsplit(' ', 1)[1]), 'src': src, 'ops': doc}
    __import__('opinion_cleanup').clean_doc(d, 'scotus')
    __import__('page_marks').fix(d)
    __import__('justice_names').fix(d, int(str(c.get('dec') or c.get('y') or '0')[:4] or 0))
    s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(c['id']) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
    with open(f"{out}/{c['id'].replace('/', '_')}.js", 'w', encoding='utf-8', newline='') as f:
        f.write(s)


def again(cases, by, ops, page, lk, out):
    """Decisions whose scan could not be read, from the copy that is not a scan (html_lawbox)."""
    import build_opinions as b
    ok = []
    for c in cases:
        x, _ = pick(c, by[us(c)], ops, [o for o in page[us(c)] if o['id'] != c['id']])
        box = max((o['tx'].get('html_lawbox', '') for o in ops[x['id']]), key=len, default='')
        h = from_lawbox(box) if box and words(c['n']) & words(lawbox_title(box)) else ''
        if h and not write(c, b.parse_case(h, c, lk), SRC_BOX, out):
            ok.append(c['id'])
    log(len(ok), 'of these read from another copy:', ', '.join(ok))
    return ok


def us(c):
    return c.get('citUS') or c.get('cit') or ''


def do_build():
    global KINDS
    import build_opinions as b
    KINDS = set(b.OPTYPE)
    ix = b.load_js('docs/data/op-index.js')
    have = set(ix['ids']) | set(ix['r2'])
    want = [c for c in b.load_js('docs/data/scotus.js', 'cases') if c['id'] not in have and c['id'] not in TABLES and US.match(us(c))]
    cites = {us(c) for c in want}
    page = collections.defaultdict(list)
    for c in b.load_js('docs/data/scotus.js', 'cases'):
        if us(c) in cites:
            page[us(c)].append(c)
    with open(RAW + '/clusters.json', encoding='utf-8') as f:
        cl = {x['id']: x for x in json.load(f) if cites & set(x['cites'])}
    by, ops = collections.defaultdict(list), collections.defaultdict(list)
    for x in cl.values():
        for k in set(x['cites']) & cites:
            by[k].append(x)
    for path in (RAW + '/opinions.jsonl.gz', RAW + '/opinions.jsonl.gz.part'):
        if os.path.exists(path):
            try:
                for line in gzip.open(path, 'rt', encoding='utf-8'):
                    o = json.loads(line)
                    if o['cluster'] in cl and o['tx']:
                        ops[o['cluster']].append(o)
            except (EOFError, ValueError):   # the extraction is still writing it
                pass
            break
    log(len(want), 'cases wanted;', len(ops), 'records with text')
    lk, out, why, built, chars = b.Linker(), 'data/raw/op_r2', collections.Counter(), [], 0
    os.makedirs(out, exist_ok=True)
    for c in want:
        x, reason = pick(c, by[us(c)], ops, [o for o in page[us(c)] if o['id'] != c['id']])
        if not x:
            why[reason] += 1
            continue
        xs = [o for o in ops[x['id']] if 'xml_harvard' in o['tx']]
        box = '' if c['id'] in SCAN_ONLY else max((o['tx']['html_lawbox'] for o in ops[x['id']] if 'html_lawbox' in o['tx']), key=len, default='')
        if sum(len(o['tx']['xml_harvard']) for o in xs) < max(800, len(box) / 4) and box:
            if not words(ALIAS.get(c['id'], c['n'])) & words(lawbox_title(box)):   # two decisions on one page, and this is the other's text
                why['the page holds another decision'] += 1
                continue
            page_html = from_lawbox(box)
            src = SRC_BOX
        else:
            page_html, src = None, SRC
        if page_html == '' or page_html is None and not xs:
            why['no page-numbered text: ' + ', '.join(sorted({k for o in ops[x['id']] for k in o['tx']}))] += 1
            continue
        xs.sort(key=lambda o: (KIND.get(o['type']) not in ('majority', 'plurality'), first_page(o['tx']['xml_harvard']), int(o['id'])))
        try:
            doc = b.parse_case(page_html or ''.join(as_cap(o['tx']['xml_harvard'], KIND.get(o['type'], 'other')) for o in xs), c, lk)
        except Exception as e:
            why['parse error'] += 1
            print('parse error', c['id'], e, flush=True)
            continue
        if page_html is None and doc and not doc[0]['a'] and box and from_lawbox(box):   # the scan starts with the reporter's headnotes
            doc, src = b.parse_case(from_lawbox(box), c, lk), SRC_BOX
        reason = write(c, doc, src, out)
        if reason:
            why[reason] += 1
            continue
        built.append(c['id'])
        chars += os.path.getsize(f"{out}/{c['id'].replace('/', '_')}.js")
        if len(built) % 1000 == 0:
            log(len(built), 'built')
    kept = hold_unreadable(out, built)
    lost = set(built) - set(kept)
    built = kept + again([c for c in want if c['id'] in lost], by, ops, page, lk, out)
    with open(RAW + '/built.json', 'w', encoding='utf-8') as f:
        json.dump(built, f)
    log('built', len(built), 'of', len(want), f'({chars / 1e6:.0f} MB);', 'left:', dict(why.most_common()))


# Georgia v. Brailsford (1792 and 1793): the scan misreads a word in most lines, too many for the check above
POOR_SCAN = {'scdb/1792-003', 'scdb/1793-003'}


def hold_unreadable(out, built):
    """Read the long s of the 1790s (long_s.py), then leave out an opinion in which the scan of a page can't be read."""
    import subprocess
    import text_check as tc
    subprocess.run([sys.executable, '-u', 'scripts/long_s.py', out, '--write'], check=True)
    held = []
    for i in built:
        path = f"{out}/{i.replace('/', '_')}.js"
        if any('.p[' in loc and r['garbled'] and r['marks'].get('scan marks', 0) >= 5 for _, _, loc, r, _ in tc._file(path)[2]):
            os.remove(path)
            held.append(i)
    for i in set(built) & POOR_SCAN:
        os.remove(f"{out}/{i.replace('/', '_')}.js")
        held.append(i)
    log('left out,', len(held), 'with unreadable pages:', ', '.join(held))
    return [i for i in built if i not in held]


def do_upload():
    import opinion_text_job as j
    with open(RAW + '/built.json', encoding='utf-8') as f:
        names = [i.replace('/', '_') + '.js' for i in json.load(f)]
    j.stage('data/raw/op_r2', names)
    j.put('r2:opinions/scotus/op/', names)
    log('uploaded', len(names))


def do_index():
    p = 'docs/data/op-index.js'
    with open(p, encoding='utf-8') as f:
        s = f.read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    with open(RAW + '/built.json', encoding='utf-8') as f:
        d['r2'] = sorted(set(d['r2']) | set(json.load(f)))
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write('window.OPINION_INDEX=' + json.dumps(d, separators=(',', ':')) + ';')
    log('op-index.js:', len(d['ids']), 'local,', len(d['r2']), 'on R2')


if __name__ == '__main__':
    if '--build' in sys.argv:
        do_build()
    elif '--upload' in sys.argv:
        do_upload()
    elif '--index' in sys.argv:
        do_index()
    elif '--extract' in sys.argv:
        do_extract('--stream' in sys.argv)
    else:
        print(__doc__)
