"""The Court's shorter rulings (#/rulings): what it or one Justice wrote outside the full decisions. Three kinds, never mixed with cases:
  c  opinions in chambers (one Justice deciding an application)
  d  opinions on an order (dissents from a denial of review, statements respecting one, writings on a stay)
  s  summary rulings (an appeal affirmed, reversed or dismissed in a paragraph or a line, without argument)

  python scripts/build_short_rulings.py --daily       adds the slip opinions on orders that short_rulings_pdf.py --new found (scotus_daily.py runs both)
  python scripts/build_short_rulings.py [--check]     site-data/rulings/index.js and t/<00-ff>.js; --check prints samples and counts only

Sources: CourtListener's bulk files (data/raw/scotus_cl, build_opinions_cl.py --extract; the scans are the Harvard Law School Library's)
for everything up to 501 U.S. and all chambers opinions and summary rulings, and the Court's own volumes (short_rulings_pdf.py) for
opinions on orders since 1991. Left out: plain denials of review, orders that vacate and remand in light of another case,
rehearings, disbarments, anything before 1890, and whatever is already a case on the site (same page and party, same day and
docket). In a death penalty case the one-line dissents Justices Brennan and Marshall repeated are left out too.
"""
import collections
import glob
import gzip
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_opinions as b  # noqa: E402
import build_opinions_cl as bc  # noqa: E402
import build_opinions_slip  # noqa: E402
import justice_names  # noqa: E402
import opinion_cleanup  # noqa: E402
import page_marks  # noqa: E402
import short_rulings_pdf  # noqa: E402

CL = 'data/raw/scotus_cl'
OUT = 'site-data/rulings'
SRC_CL = 'CourtListener (Free Law Project), from the Harvard Law School Library scans; public domain'
SRC_SC = 'supremecourt.gov, U.S. Reports'
SMALL = 350                      # a separate opinion shorter than this is a line or two
CHAMBERS = re.compile(r'in chambers|circuit justice', re.I)
SEPARATE = re.compile(r'\b(dissenting|concurring|respecting the denial|with whom|statement of|filed a dissent)', re.I)
AFFIRMED = re.compile(r'\b(?:judgments?|decrees?|orders?)\b[^.]{0,120}?\b(affirmed|reversed)|^(?:per curiam[.: ]*)?(affirmed|reversed)\b|\b(affirmed|reversed) (?:on appeal|up)on', re.I)
DISMISSED = re.compile(r'(?:appeals?|writs? of error|cases?|causes?)\b[^.]{0,200}\bdismissed[^.]{0,120}for (?:the |a )?(?:want|lack) of (?:a |any )?(?:properly[- ]presented )?(?:a )?'
                       r'(?:substantial |final |proper )?(?:federal|jurisdiction|judgment|question)|dismissed[^.]{0,60}for (?:the )?(?:want|lack) of (?:a )?(?:properly presented )?'
                       r'(?:substantial )?(?:federal question|jurisdiction)', re.I)
DENIED = re.compile(r'[Rr]ehearing denied|[Cc]ertiorari denied|writs? of certiorari[^.]{0,250}denied|Certio-?rari de-?nied|Petitions? for (?:writs? of )?(?:certiorari|habeas|mandamus)[^.]*denied')
QUICK = re.compile(r'ertiorari denied|ehearing denied|petition[^.]{0,200}denied', re.I)      # a plain denial: most of the records
REMAND = re.compile(r'(?:further |re)consideration in (?:the )?light|granted limited|limited to [Qq]uestions?', re.I)
DISBAR = re.compile('disbar|suspended from the practice', re.I)
BOILER = re.compile(r'Adhering to (?:our|my) views?|expressed in (?:my|his|their) dissenting opinions? in (?:Furman|Gregg)|Brown v\. Herald Co|cruel and unusual punishment prohibited by the Eighth', re.I)
BY = re.compile(r'^(?:Memorandum (?:of|by) |Statement of |Opinion of )?(?:The )?(?:M[rs]{1,2}s?\. ?)?(?:Chief )?Justice .{3,240}?\b(?:dissenting|concurring|dissents?|joins?|respecting|Circuit Justice)\b[^.]{0,160}[.:]$', re.I)
KINDS = {'majority': 'ruling', 'percuriam': 'ruling', 'plurality': 'ruling', 'other': 'ruling'}


def usc(x):
    for k in x['cites']:
        m = re.match(r'(\d+) U\.S\. (\d+)$', k)
        if m:
            return int(m[1]), int(m[2])
    return 0, 0


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def html_text(h):
    """a page in the older HTML form (caption, then numbered paragraphs) as the XML that as_cap reads"""
    h = re.sub(r'<(script|style)\b.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<(?:span|a)\b[^>]*class="star-pagination"[^>]*>\s*\*?(\d+)\s*</(?:span|a)>', r'<page-number label="\1">*\1</page-number>', h)
    ps = [p for p in re.split(r'</?(?:p|div|center|h\d|blockquote|pre|ul|li|br)\b[^>]*>', h) if plain(p)]
    keep, on = [], False
    for p in ps:
        t = plain(p)
        if not on:
            on = bool(re.match(r'^(?:\d+ )?(?:PER CURIAM|M[rs]{1,2}s?\. (?:CHIEF )?JUSTICE|(?:CHIEF )?JUSTICE|Appeals? from|The (?:appeal|judgment|motion|petition)|Affirmed|Reversed|Judgment|Dismissed|On (?:petition|application))', t, re.I))
            if not on:
                continue
        if re.match(r'^\d+$', t) or re.match(r'^(?:\[\d+\]|NOTES|Footnotes?:?)$', t, re.I):
            continue
        t = re.sub(r'<(?!/?(?:em|i|page-number)\b)[^>]+>', '', p)
        keep.append('<p>' + re.sub(r'^\s*\d{1,2}\s+(?=[A-Z])', '', t) + '</p>')
    return '<opinion type="majority">' + ''.join(keep) + '</opinion>' if keep else ''


SMALLW = {'of', 'the', 'and', 'for', 'in', 'on', 'to', 'by', 'ex', 'rel', 'et', 'al', 'a', 'an', 'at', 'v'}


TITLES = ('(?:Acting |U\\. S\\. |State |Penitentiary |Correctional |District |Assistant |Deputy |Former |County |City )*(?:Warden|Superintendent|Director|Secretary|Attorney|Individually|Governor|'
          'Commissioners?|Sheriff|Administrat(?:or|rix)|Executor|Executrix|Judge|President|Corrections?|Chairman|Guardian|Trustee|Clerk|Mayor|Chief|Receiver|Collector|Treasurer|Comptroller|'
          'Auditor|District Attorney|General of the Army|Prosecut|Marshal|Postmaster|Registrar|Alias|Aka)')


def cap(w):
    if w.lower().strip('.,') in SMALLW:
        return w.lower()
    if re.fullmatch(r"(?:[A-Z]\.)+,?|(?:II|III|IV|USA|LLC|NAACP|AFL|CIO|AFL-CIO|NLRB|ICC|FCC|FTC|SEC|IRS|CBS|NBC|ABC|AT&T|RCA|N\.|NY|DC),?", w):
        return w
    w = '-'.join(x[:1].upper() + x[1:].lower() for x in w.split('-'))
    return re.sub(r"^(Mc|O[’'])([a-z])", lambda m: m[1] + m[2].upper(), w)


# CourtListener records left out: the text belongs to another case, which is listed under its own name (the first two lines), or the same opinion is listed from a better record
WRONG_OR_TWICE = set("""107929 108442 108453 110008 110011 111036 111082 111089 112442
105616 2620887
108241 108455 109233 112686 118041 212968 8167878 9194648 9194671 9226496 9226498""".split())


def tidy(s):
    """a party's name as the site writes it"""
    s = re.sub(r'\s+', ' ', s).strip(' .,;')
    s = re.sub(r',? No\. A-\d+$', '', s)
    s = re.sub(r', V\.? (?=[A-Z])', ' v. ', s)
    s = re.sub(r',? (?:Applicants?|Petitioners?|Appellants?)?,? V$', '', s)
    s = re.sub(r',? Etc\b\.?(?=$| v\.)', '', s)
    s = s.replace('; And ', '; and ')
    sides = []
    for x in re.split(r' [vV]s?\. ', s):
        if len(re.findall(r'[A-Z]', x)) > 3 and len(re.findall(r'[a-z]', x)) <= 3:      # "BELLOTTI, ATTORNEY GENERAL, ..."
            x = ' '.join(cap(w) for w in short(x).split())
            x = x[:1].upper() + x[1:]
        sides.append(x)
    s = ' v. '.join(re.sub(r", (?:The )?(?:%s)\b.*$" % TITLES, '', x, flags=re.I) for x in sides)
    s = re.sub(r'\b(ET|Et) (AL|Al)\b\.?', 'et al.', s)
    s = re.sub(r',? et al\.?(?=$| v\.|,)', '', s)
    return re.sub(r'\bAfl-Cio\b', 'AFL-CIO', re.sub(r'\bIii\b', 'III', re.sub(r'\bDba\b', 'dba', s))).strip(' ,;')


def short(name):
    """'Caldwell et al. v. Quarterman, Director, Texas Department of ...' -> 'Caldwell v. Quarterman'"""
    name = re.split(r'; (?:and )?|\. No\. ', name)[0]
    out = []
    for side in name.split(' v. '):
        side = re.sub(r'\s*\(\d{2}[-A]\d+\)', '', side)
        side = re.sub(r',? et (?:al|ux|vir)\b\.?.*$', '', side)
        m = re.match(r"^(.*?), (?!(?:Inc|LLC|L\. ?L\. ?C|L\. ?P|LP|Ltd|Co|Corp|N\. ?A|S\. ?A|P\. ?C|Jr|Sr|II|III)\b)", side)
        out.append((m.group(1) if m else side).strip(' ,'))
    return re.sub(r' Sup$', '', ' v. '.join(out)).replace('- ', '-')


def last_names(ops, year):
    seen = []
    for o in ops:
        t = re.split(r',? (?:with|joined by|whom)\b', o.get('who') or o['a'])[0].replace('’', "'")
        for n in {j[0] for j in justice_names.justices() if j[2] - 1 <= year <= j[3] + 1}:
            if re.search(r'\b' + re.escape(n.replace('’', "'")) + r'\b', t, re.I) and n not in seen:
                seen.append(n)
        if not seen and re.search(r'\bChief Justice\b', t):
            seen += [j[0] for j in justice_names.justices() if j[1] and j[2] <= year <= j[3]][:1]
    return seen


def site():
    """the site's cases: by U.S. page and by day"""
    page, day = collections.defaultdict(list), collections.defaultdict(list)
    for c in b.load_js('docs/data/scotus.js', 'cases'):
        for k in {c.get('cit'), c.get('citUS')} - {None, ''}:
            page[k].append(c)
        if c.get('dec'):
            day[c['dec']].append(c)
    return page, day


NUM = lambda s: set(re.findall(r'\d+[A-Z]?\d*', re.sub(r'\b\d{2}[-–](?=\d)', '', s or '')))  # noqa: E731
DOCK = lambda s: set(re.findall(r'\d+(?:[-A]\d+)?', (s or '').replace('–', '-').upper()))  # noqa: E731


def on_site(x, page, day, long):
    w = bc.words(x['name'] + ' ' + x.get('full', ''))
    for k in x['cites']:
        for c in page.get(k, []):
            if w & bc.words(c['n']) or DOCK(x['docket']) & DOCK(c.get('d')) or (long and c.get('dec') == x['date']):
                return c
    for c in day.get(x['date'], []):
        if DOCK(x['docket']) & DOCK(c.get('d')) and w & bc.words(c['n']):
            return c
    return None


def kind_of(x, ops):
    """c, d, s or None, from the opinions' plain text"""
    v, p = usc(x)
    if x['date'] < '1890' or 0 < v <= 130 or not ops:
        return None
    ts = [plain(o['x']) for o in ops]
    t, n = ' '.join(ts), max(map(len, ts))
    if n > 400 and (CHAMBERS.search(t[:700]) and not re.match(r'.{0,60}It is ordered', t) or 1300 < p < 1420 or 400 <= v < 430 and 1200 < p < 1260):
        return 'c'
    sep = [k for o, k in zip(ops, ts) if o['type'][:3] in ('030', '035', '040') and len(k) >= SMALL]
    if DISBAR.search(t[:900]):
        return None
    if sep and any(not BOILER.search(k) or len(k) > 1500 for k in sep) or not sep and n > 700 and SEPARATE.search(t) and not (BOILER.search(t) and n < 1500) \
            or n > 700 and re.match(r'(?:Memorandum of |\W*)M[rs]{1,2}s?\. (?:Chief )?Justice', t) and 'delivered the opinion' not in t[:200]:
        return None if 'delivered the opinion' in t[:600] else 'd'
    if len(t) > 4000 or 'delivered the opinion' in t[:600]:
        return None
    if DISMISSED.search(t):
        return 's'
    if DENIED.search(t) or REMAND.search(t):
        return None
    return 's' if AFFIRMED.search(t) else None


def result_of(t):
    if re.search(r'equally divided', t):
        return 'Affirmed by an equally divided Court'
    m = DISMISSED.search(t)
    if m:
        s = t[m.start():m.end() + 60].lower()
        s = s[s.index('dismissed'):]
        r = 'Dismissed: no substantial federal question' if 'substantial' in s else 'Dismissed: federal question not properly presented' if 'presented' in s \
            else 'Dismissed: no final judgment' if 'final' in s else 'Dismissed: no jurisdiction' if 'jurisdiction' in s else 'Dismissed: no federal question'
        return r
    m = AFFIRMED.search(t)
    if not m:
        return ''
    w = {g.lower() for g in re.findall(r'\b(affirmed|reversed)\b', t, re.I)}
    return 'Affirmed in part, reversed in part' if len(w) == 2 and 'in part' in t else '' if len(w) == 2 else (m.group(1) or m.group(2) or m.group(3)).capitalize()


NAMED = r"(?:(?:Memorandum|Statement|Opinion) (?:of|by) )?(?:The )?(?:M[rsbek]{1,2}s?\. ?)?(?:(?:The )?Chief Justice|(?:Chief )?Justice [A-Z][\w’'-]+(?: [A-Z][\w’'-]+)?)"
BARE = re.compile('^' + NAMED + r'[,.:]?$')
PART = re.compile(r'^(?:Memorandum|Statement|Opinion) (?:of|by)$')


def glue(p, q):
    n = len(p[0]) + 1
    move = lambda xs: [[x[0] + n] + list(x[1:]) for x in xs]  # noqa: E731
    return [p[0] + ' ' + q[0], p[1] + move(q[1]), p[2] + move(q[2]), p[3] + [[a + n, z + n] for a, z in q[3]],
            p[4] + [[x[0] + n, x[1] + n] + list(x[2:-1]) + [x[-1] + n if len(x) > 5 else x[-1]] for x in q[4]], p[5]]


def whole_bylines(ps):
    """'Mr. Justice Douglas,' / 'with whom Mr. Justice Black joins,' / 'dissenting.' is one line"""
    out = []
    for p in ps:
        if out and len(p[0]) < 220 and (PART.match(out[-1][0]) or len(out[-1][0]) < 260 and not out[-1][0].endswith('.') and re.match(r'^' + NAMED, out[-1][0])
                                        and re.match(r'^(?:with|whom|and|joins?|joined|dissent|concur|respect|in con|Circuit|has filed|would|as |took)', p[0])):
            out[-1] = glue(out[-1], p)
        else:
            out.append(p)
    return out


def split_ops(ops):
    """a dissent printed in the same block as the order becomes its own opinion"""
    out = []
    for o in ops:
        ps = whole_bylines(o['p'])
        cur = {**o, 'p': [], 'fn': []}
        out.append(cur)
        at = {}
        for i, p in enumerate(ps):
            if len(p[0]) < 320 and (BARE.match(p[0]) or BY.match(p[0])) and i + 1 < len(ps) and len(ps[i + 1][0]) > 60 and (i or o['k'] == 'ruling'):
                s = p[0].lower()
                k = 'chambers' if 'circuit justice' in s else 'part' if 'dissenting' in s and 'concurring' in s else 'dissent' if 'dissent' in s else 'concurrence' if 'concurring' in s else 'statement'
                if cur['p']:
                    cur, at = {'k': k, 'a': '', 'p': [], 'fn': []}, {}
                    out.append(cur)
                cur['k'], cur['a'] = k, b.author_label(p[0])
            for m in p[2]:
                if m[1] not in at:
                    at[m[1]] = len(cur['fn'])
                    cur['fn'].append(o['fn'][m[1]])
                m[1] = at[m[1]]
            cur['p'].append(p)
    return [o for o in out if o['p']]


def from_cl(page, day, lk, why):
    with open(CL + '/clusters.json', encoding='utf-8') as f:
        cl = {x['id']: x for x in json.load(f)}
    ops = collections.defaultdict(list)
    with gzip.open(os.environ.get('RULINGS_OPS') or CL + '/opinions.jsonl.gz', 'rt', encoding='utf-8') as f:
        for line in f:
            o = json.loads(line)
            tx = o['tx']
            x = tx.get('xml_harvard')
            if not x:
                k = next((k for k in ('html_lawbox', 'html', 'html_columbia', 'html_anon_2020', 'html_with_citations') if tx.get(k)), None)
                x = html_text(tx[k]) if k else ''
            if x and not (len(x) < 900 and QUICK.search(x) and not re.search('appeal|error|affirmed|reversed|dismissed', x, re.I)):
                ops[o['cluster']].append({'id': int(o['id']), 'type': o['type'], 'author': o['author'], 'x': x, 'cap': 'xml_harvard' in tx})
    best = {}
    for i, os_ in ops.items():
        x = cl.get(i)
        if not x:
            continue
        full = any(o['type'][:3] != '010' for o in os_)
        os_ = [o for o in os_ if not (full and o['type'][:3] == '010')]        # the same text again, all in one
        k = kind_of(x, os_)
        if not k:
            continue
        v, p = usc(x)
        if k == 'd' and v >= 502:
            why['on an order, read from the Court’s volumes'] += 1
            continue
        if on_site(x, page, day, sum(len(o['x']) for o in os_) > 3000):
            why['already a case on the site'] += 1
            continue
        if not v and not re.match(r'\d', x['docket'] or ''):
            why['no cite and no docket number'] += 1
            continue
        key = (v, p, min(DOCK(x['docket']), default='') or min(bc.words(x['name']), default='')) if v else (x['date'], min(DOCK(x['docket'])))
        size = (any(o['cap'] for o in os_), sum(len(plain(o['x'])) for o in os_))
        if key in best:
            why['the same ruling twice'] += 1
        if key not in best or size > best[key][0]:
            best[key] = (size, x, os_, k)
    twice = collections.defaultdict(list)                                        # the same party on the same page under two docket numbers
    for key, r in best.items():
        twice[(key[0], key[1]) if key[0] and len(key) == 3 else key].append((key, r))
    for rs in twice.values():
        for a in range(len(rs)):
            for z in range(a):
                if rs[z][0] in best and rs[a][0] in best and bc.words(rs[a][1][1]['name']) == bc.words(rs[z][1][1]['name']) and (not rs[a][1][1]['docket'] or not rs[z][1][1]['docket']):
                    del best[min((rs[a], rs[z]), key=lambda q: q[1][0])[0]]
                    why['the same ruling twice'] += 1
    bc.KINDS = set(b.OPTYPE)
    for size, x, os_, k in best.values():
        os_.sort(key=lambda o: (o['type'][:3] not in ('010', '015', '020', '025'), bc.first_page(o['x']), o['id']))
        c = {'id': 'r/o' + x['id'], 'dec': x['date']}
        cap = []
        for o in os_:
            y = re.sub(r'<judges\b[^>]*>(.*?)</judges>', r'<p>\1</p>', o['x'], flags=re.S)
            y = re.sub(r'(<author\b[^>]*>)((?:(?!</author>).)*)</author>\s*<p\b[^>]*>((?:with whom|joined by)(?:(?!</p>).){0,200})</p>', r'\1\2 \3</author>', y, flags=re.S)
            y = re.sub(r'(<author\b[^>]*>)((?:(?!</author>).)*)</author>\s*<p\b[^>]*>((?:dissenting|concurring|respecting|Circuit Justice)\b(?:(?!</p>).){0,200})</p>', r'\1\2 \3</author>', y, flags=re.S)
            cap.append(bc.as_cap(y, bc.KIND.get(o['type'], 'other')))
        try:
            doc = b.parse_case(''.join(cap), c, lk)
        except Exception as e:
            why['parse error'] += 1
            print('parse error', x['id'], e, flush=True)
            continue
        for o in doc:
            o['k'] = KINDS.get(o['k'], o['k'])
        doc = split_ops(doc)
        for o in doc[:1]:
            if k == 'c' and (o['k'] == 'statement' or o['k'] == 'ruling' and re.search(r'Circuit Justice|in chambers', ' '.join(p[0] for p in o['p'][:4])[:600], re.I)):
                o['k'] = 'chambers'
        if k == 'c' and doc[0]['k'] != 'chambers' and re.match(r'(?:on application|opinion$|mr\. justice [\w’\']+\.$)', doc[0]['p'][0][0], re.I) and usc(x)[1] > 1200:
            doc[0]['k'] = 'chambers'
        if k == 'c' and doc[0]['k'] != 'chambers':
            why['no Circuit Justice named'] += 1
            print('not in chambers?', x['id'], x['name'], usc(x), doc[0]['p'][0][0][:120])
            k = 'd'
        if k == 'd' and all(o['k'] == 'ruling' for o in doc) and not any(justice_names.HEAD.match(o['a']) for o in doc):
            t = ' '.join(p[0] for o in doc for p in o['p'])                       # a longer order of the whole Court
            k = 's' if (DISMISSED.search(t) or AFFIRMED.search(t)) and not DENIED.search(t) and not REMAND.search(t) else None
            if not k:
                why['a longer order, no Justice named'] += 1
                continue
        if not doc or sum(len(p[0]) for o in doc for p in o['p']) < 15:
            why['no text left'] += 1
            continue
        if x['id'] in WRONG_OR_TWICE:
            why['another case\'s text, or listed already'] += 1
            continue
        v, p = usc(x)
        cite = f'{v} U.S. {p}' if v else next((q for q in x['cites'] if 'S. Ct.' in q), x['cites'][0] if x['cites'] else '')
        yield 'o' + x['id'], k, tidy(x['name'] if ' v. ' in x['name'] or ' v. ' not in x.get('full', '') else x['full']), cite, x['date'], re.sub(r'\bNos?\. ?', '', x['docket']), doc, SRC_CL, None


def from_court(page, day, lk, why, only='*.json'):
    ids = set()
    seen = set()                                                                 # a slip opinion now in a volume
    for f in sorted(glob.glob('data/raw/orders/items/' + only)):
        with open(f, encoding='utf-8') as h:
            items = json.load(h)
        for x in items:
            if not x['date']:
                why['order without a date'] += 1
                continue
            n = sum(len(p[0]) for o in x['ops'] for p in o['p'])
            if n < SMALL or n < 1500 and any(BOILER.search(p[0]) for o in x['ops'] for p in o['p']):
                why['a line or two'] += 1
                continue
            x['name'] = short_rulings_pdf.name_of(x['entry']) if x['entry'] else x['name']
            y = {'cites': [f"{x['vol']} U.S. {x['page']}"] if x['vol'] else [], 'name': x['name'], 'docket': x['docket'], 'date': x['date']}
            hit = on_site(y, page, day, False)
            if hit:
                why['on an order, but the ruling is a case on the site'] += 1
                continue
            year = int(x['date'][:4])
            if (x['date'], min(DOCK(x['docket']), default='')) in seen and not x['vol']:
                continue
            seen.add((x['date'], min(DOCK(x['docket']), default='')))
            i = 'n%s-%s' % (x['date'].replace('-', ''), re.sub(r'\W+', '', x['docket'])) if not x['vol'] else 'v%d-%s-%s' % (x['vol'], x['page'], re.sub(r'\W+', '', x['docket'].split(',')[0].split(' ')[0]) or 'x')
            if i in ids:                                                          # two prints of one volume
                continue
            ids.add(i)
            lab = lambda o: 'statement' if o['k'] == 'concurrence' and 'concurring' not in o['label'].lower() else o['k']  # noqa: E731
            doc = [{'k': lab(o), 'a': b.author_label(o['label']), 'p': [[t, st, nn, it, lk.find(t, year, 'r/' + i), fl] for t, st, nn, it, fl in o['p']],
                    'fn': [[l, [[t, [], [], it, lk.find(t, year, 'r/' + i), fl] for t, it, fl in ps]] for l, ps in o['fn']]} for o in x['ops']]
            order = [t for t in re.split(r'(?<=[a-z\d]\.) (?=[A-Z])', x['entry']) if re.search(r'denied|granted|vacated|dismissed|affirmed|noted|stay|order', t, re.I)]
            url = x['pdf'] if not x['vol'] else ('boundvolumes/' if 'US' not in x['pdf'] else 'preliminaryprint/') + x['pdf'] + '#page=%d' % x['at']
            yield i, 'd', short(x['name']), y['cites'][0] if x['vol'] else '', x['date'], x['docket'], doc, SRC_SC, {'u': url, 'o': ' '.join(order)[:900]}


def shard(i):
    """the text file a ruling is in (the same sum as shard() in docs/app-rulings.js)"""
    h = 0
    for ch in i:
        h = (h * 31 + ord(ch)) & 0xffffffff
    return '%02x' % (h & 255)


def read_js(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index('=', s.index(']') if s.startswith('(') and ')["' in s[:60] else 0) + 1:].rstrip().rstrip(';'))


def words_known():
    """opinion_cleanup rejoins words the scans broke at a line end ("cer-tiorari") by how often each spelling occurs; without its own
    count of the full collection, the count of the opinions in docs/ serves, scaled up to its thresholds"""
    if opinion_cleanup.V():
        return
    v = collections.Counter()
    for w, n in build_opinions_slip.vocab().items():
        v[w.lower()] += 5 * n
    for w, n in build_opinions_slip.hyphens().items():
        v[w] += 5 * n
    opinion_cleanup._V['v'] = v


def main():
    words_known()
    page, day = site()
    lk, why = b.Linker(), collections.Counter()
    rows, shards = [], collections.defaultdict(dict)
    n = collections.Counter()
    daily = '--daily' in sys.argv
    if daily:
        rows = read_js(OUT + '/index.js')['rows']
        known = {(r[4], min(DOCK(r[5]), default='')) for r in rows}
        found = [x for x in from_court(page, day, lk, why, 'slip-*.json') if (x[4], min(DOCK(x[5]), default='')) not in known]
        if not found:
            print('no new opinions on orders')
            return
        for x in found:
            h = shard(x[0])
            shards[h] = shards[h] or read_js(f'{OUT}/t/{h}.js')
    else:
        found = list(from_cl(page, day, lk, why)) + list(from_court(page, day, lk, why))
    for i, k, name, cite, date, docket, doc, src, more in found:
        year = int(date[:4])
        first = int(re.search(r'(\d+)$', cite).group(1)) if re.search(r'(\d+)$', cite) else 0
        d = {'v': 1, 'cite': cite, 'first': first, 'src': src, 'ops': doc, **(more or {})}
        opinion_cleanup.clean_doc(d, 'scotus')
        page_marks.fix(d)
        justice_names.fix(d, year)
        t = ' '.join(p[0] for o in d['ops'] for p in o['p'])
        js = last_names([o for o in d['ops'] if k == 'c' or o['k'] != 'ruling'] or [], year) if k != 's' else []
        if k == 'c' and not js:
            js = last_names([{'a': p[0][:200]} for p in d['ops'][0]['p'][:3]], year)[:1]
        res = result_of(t) if k == 's' else ''
        rows.append([i, k, name, cite, date, docket.replace('–', '-'), js, res])
        shards[shard(i)][i] = d
        n[k] += 1
        n[k, res] += 1
    ids = [r[0] for r in rows]
    dup = [i for i, c in collections.Counter(ids).items() if c > 1]
    print(dict(n), '\nleft out:', dict(why), '\nrepeated ids:', dup[:9], flush=True)
    if '--check' in sys.argv:
        random.seed(int(os.environ.get('SEED', 1)))
        for k in 'cds':
            for r in random.sample([r for r in rows if r[1] == k], 12):
                d = shards[shard(r[0])][r[0]]
                print(r, [(o['k'], o.get('who') or o['a'][:60], len(o['p']), o['p'][0][0][:90]) for o in d['ops']])
    rows.sort(key=lambda r: (r[4], r[3]), reverse=True)
    os.makedirs(OUT + '/t', exist_ok=True)
    for f in glob.glob(OUT + '/t/*.js') if not daily else []:
        os.remove(f)
    for h, x in shards.items():
        with open(f'{OUT}/t/{h}.js', 'w', encoding='utf-8', newline='') as f:
            f.write(f'(window.RULING_TEXT=window.RULING_TEXT||{{}})["{h}"]=' + json.dumps(x, ensure_ascii=False, separators=(',', ':')) + ';')
    with open(OUT + '/index.js', 'w', encoding='utf-8', newline='') as f:
        f.write('window.RULINGS=' + json.dumps({'rows': rows}, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(rows), 'rulings,', sum(os.path.getsize(p) for p in glob.glob(OUT + '/t/*.js')) // 1000000, 'MB of text,', os.path.getsize(OUT + '/index.js') // 1000, 'KB index')


if __name__ == '__main__':
    main()
