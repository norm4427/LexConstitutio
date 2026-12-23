"""Agency guidance for the site (#/code/guidance): documents in which federal agencies say how they read or enforce the law,
each with what it says about its own force.

Source: the Federal Register API (www.federalregister.gov/api/v1, Office of the Federal Register; public domain, no key).
Only the API is used: the Federal Register's page and full-text addresses turn scripts away, so they are never fetched.
  1. Lists: notices and rules since 1994 whose title or action names a guidance document, policy statement, interpretive
     rule, ruling, bulletin, circular and so on (WANT), without meetings, paperwork notices, grants, trade cases,
     stock-exchange filings and ordinary rules that only mention guidance (DROP).
  2. Force: the API's phrase search is asked for the sentences agencies use about force (PHRASES), and its excerpt supplies
     the sentence, which is stored word for word. A sentence counts only if it is whole and the document is speaking of
     itself, not quoting someone else (own_words).

Labels (FORCE): n "not binding" in its own words; p some parts binding; s binds the agency's own staff
(in its own words, or a Social Security ruling: 20 CFR 402.35(b)); t nothing quoted, but
an interpretive rule or policy statement, which by law lacks the force of a rule (Perez v. Mortgage Bankers Ass'n, 2015);
u the notice doesn't say;
x a notice that withdraws a document. Stage (STAGE): d draft or proposed, f issued, w withdrawn or rescinded.

API answers are cached in data/raw/guidance/ (past years are kept; this year and the last are fetched again). Output:
    docs/data/guidance/index.js      window.GD_INDEX = {built, first, agencies: [[name, count]], kinds, force, stages,
                                     rows: [[doc, title, agency, date, kind, stage, force, citation, later]]}
    docs/data/guidance/<year>.js     window.GD_TEXT[year] = {doc: [summary, sentence about force, [[kind, title, section]]]}
    docs/data/guidance/refs.js       window.GD_REFS = {"c:21:10": [row, ...], "u:42:1395": [...]}: rows by CFR part and Code section
    docs/data/guidance/top.js        window.GD_TOP = {row: its entry}: the newest six rows of each, for the list on a regulation's or statute's page
`later` is the row of the final version, when an issued document has the same agency and title as an earlier draft.

    python scripts/build_guidance.py             # fetch what is new, build
    python scripts/build_guidance.py --offline   # build from the cache only
Tests: python -m unittest tests.test_guidance
"""
import argparse, collections, concurrent.futures, datetime as dt, html, json, os, re, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'guidance')
OUT = os.path.join(ROOT, 'docs', 'data', 'guidance')
API = 'https://www.federalregister.gov/api/v1/documents.json'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
FIRST = 1994
CAP = 2000            # the API pages no further than this
FIELDS = ['document_number', 'title', 'type', 'action', 'publication_date', 'citation', 'abstract', 'agencies', 'cfr_references']

TERMS = ['guidance', '"policy statement"', '"statement of policy"', '"interpretive rule" | "interpretative rule"', 'interpretation',
         '"social security ruling" | "acquiescence ruling"', '"advisory bulletin" | "safety advisory"', '"regulatory guide"',
         'guidelines', 'circular | bulletin', '"compliance policy"']
PHRASES = ['"not binding on"', '"not legally binding"', '"force and effect of law"', '"force of law"', '"non-binding"', 'nonbinding',
           '"legally binding requirements"', '"legally binding"', '"not intended to bind"', '"do not bind"', '"does not bind"',
           '"operate to bind"', '"legally enforceable"', '"binding on all components"', '"binding and nonbinding"',
           '"compliance with them is not required"', '"not mandatory"', '"does not constitute a regulation"',
           '"not a substitute for"', '"does not substitute for"', '"does not impose any new"']

KINDS = {'g': 'Guidance document', 'p': 'Policy statement', 'i': 'Interpretive rule or interpretation', 'r': 'Ruling',
         'b': 'Bulletin or advisory', 'l': 'Guidelines', 'c': 'Circular', 'o': 'Regulatory guide'}
FORCE = {'n': 'Not binding, it says', 'p': 'Partly binding, it says', 's': 'Binds agency staff', 't': 'Not binding, by type', 'u': 'Notice doesn’t say', 'x': 'Withdrawal'}
STAGE = {'f': 'Issued', 'd': 'Draft or proposed', 'w': 'Withdrawn'}

# title or action -> kind, first match wins
KIND = [
    ('r', r'social security (acquiescence )?ruling|acquiescence ruling|\bSSR\b|customs ruling|interpretive ruling'),
    ('o', r'regulatory guide'),
    ('i', r'interpret(ive|ative) (rule|release|guidance|bulletin|statement|letter|memorandum)|^interpretation|; interpretation|statement of interpretation|legal interpretation|notice of (final |proposed )?interpretation|interpretation of|general counsel opinion'),
    ('p', r'polic(y|ies) statement|statements? of (\w+ ){0,2}polic|policy (letter|memorandum|notice|guidance)|enforcement (policy|discretion)|compliance policy|notice of (final |proposed |interim )?policy'),
    ('b', r'advisory bulletin|safety advisor|bulletin|fraud alert|advisory opinion'),
    ('c', r'circular'),
    ('g', r'guidance|staff position|questions and answers|frequently asked|guides? for industry'),
    ('l', r'guidelines?'),
]
KIND = [(k, re.compile(p, re.I)) for k, p in KIND]
WANT = re.compile('|'.join(p.pattern for _, p in KIND), re.I)

DROP = re.compile('|'.join([
    r'information collection', r'paperwork', r'comment request', r'\bOMB (approval|review)', r'proposed collection', r'forms? (under|submitted)',
    r'\bmeetings?\b', r'\bworkshop', r'\bhearing', r'webinar', r'conference', r'symposium', r'\bsession\b', r'listening', r'roundtable',
    r'committee', r'advisory (board|council|panel|group)', r'working group', r'task force', r'nominations?', r'membership', r'science advisory',
    r'\bgrants?\b(?!ees)', r'fund(ing|s)\b', r'request for (applications|proposals|information|nominations)', r'solicitation', r'cooperative agreements?', r'application(s)? for', r'fiscal year',
    r'self-regulatory organi', r'antidumping|countervailing|welded|steel|\bpipe and tube|circular knit|sales at less than',
    r'small entity compliance', r'federal acquisition (circular|regulation)', r'summary presentation',
    r'effluent (limitations? )?guideline', r'emission guidelines?', r'effluent limitations', r'implementation plan', r'control techniques guid',
    r'sentencing guidelines?', r'poverty guidelines?', r'income eligibility guidelines?', r'dietary guidelines', r'exposure guideline', r'guideline levels',
    r'environmental (impact|assessment)', r'record of decision', r'privacy act', r'system of records', r'petition (for|from|to)', r'patent (and|term)|exclusive license',
    r'guidance (counsel|system|unit|computer)', r'missile', r'delegation of authority', r'airworthiness', r'special conditions', r'test guideline',
    r'reference guide', r'training', r'extension of (the )?(public )?comment|extension of time|comment period extension|reopening', r'renewal', r'charter\b',
    r'review and issuance of agency guidance', r'guidance document procedures', r'administrative rulemaking, guidance', r'promoting the rule of law', r'on guidance procedures|guidance procedures',
    r'\bwaivers?\b.*request', r'notice of (filing|application)', r'\bproclamation\b', r'national practitioner', r'survey', r'\bstudy\b', r'data bank', r'proposed rule change',
    r'per diem', r'amicus', r'submission for (office|omb)', r'notice of intent',
]), re.I)
RULE_OK = re.compile(r'interpret(ive|ative) (rule|release|guidance|bulletin|statement)|interpretation|polic(y|ies) statement|statements? of (\w+ ){0,2}polic|guidance|bulletin|advisory opinion|enforcement (policy|discretion)|ruling', re.I)
RULE_NO = re.compile(r'final rule|direct final|interim (final )?rule|final regulation|correcting|correction|temporary|official (staff )?(interpretation|commentary)', re.I)
DRAFT = re.compile(r'\bdrafts?\b|proposed|\binterim draft|request for comments? on|for public comment', re.I)
GONE = re.compile(r'withdraw(al|n|ing)|rescission|rescinded|rescinding|revocation|cancellation|\bremoval\b', re.I)


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


def kind_of(title, action):
    for text in (title, action or ''):
        for k, rx in KIND:
            if rx.search(text):
                return k
    return None


def keep(r):
    """Is this document itself guidance (or its notice)?"""
    title, action = clean(r['title']), clean(r['action'])
    if not kind_of(title, action) or DROP.search(title) or re.search(r'\bmeeting|request for (applications|information|nominations)|correction|extension|reopening|comment request', action, re.I):
        return False
    if re.search(r'; corrections?\b|^corrections?\b', title, re.I):
        return False
    if r['type'] == 'Rule':
        text = title if RULE_NO.search(action) else title + ' | ' + action
        if RULE_NO.search(action):       # an ordinary rule that carries the word; an interpretive rule says so outright
            return bool(re.search(r'interpret(ive|ative) rule|policy statement|statement of policy', title + ' | ' + action, re.I)) and not re.search(r'official', action, re.I)
        return bool(RULE_OK.search(text))
    return True


def stage_of(title, action):
    both = f'{title} | {action or ""}'
    if GONE.search(both):
        return 'w'
    return 'd' if DRAFT.search(both) else 'f'


# --------------------------------------------------------------- what a document says about its own force
SPLIT = re.compile(r'(?<=[a-z0-9)\]”"’]{2}[.?!])["”’)]*\s+(?=[A-Z“"‘(\[])')
OTHERS = re.compile(r'comment(er|or|ator|s)\b|\bargue|\bcourts?\b|\bCir\.|\bv\.\s|supreme|petitioner|plaintiff|respondent|stakeholder|arbitrat|treaty|\bstate(s)? law|contract|\bpreviously\b|\bopined|unless and until|settlement|consent decree|mediat', re.I)
NOT = r'(?:\bnot\b|\bnor\b|\bno\b|non-?binding|neither|without)'
SELF = re.compile(r'guidance|guideline|guide\b|guides\b|polic(y|ies)|statement|bulletin|advisory|circular|interpret|ruling|\bSSRs?\b|document|notice|memorandum|recommendation|contents|it\b|they\b|manual|handbook|principles|standards?|framework|methods|\bARs?\b', re.I)
NEG = re.compile('|'.join([
    r'non-?binding', NOT + r'[^.;]{0,60}\bbind(ing)?\b', NOT + r'[^.;]{0,60}force (and effect )?of (a )?(law|regulation|rule)', NOT + r'[^.;]{0,60}legally[- ](binding|enforceable)',
    r'\bnot mandatory', r'compliance with them is not required', r'not (constitute )?a regulation', r'(not|nor)( a)? substitute for']), re.I)
STAFF = re.compile(r'binding on all (SSA )?components|binding on (all )?(agency|department|our|SSA|HUD|DHS|USCIS|its) (staff|employees|personnel|adjudicators|components|offices)', re.I)
MIXED = re.compile(r'both binding and non-?binding', re.I)
HALF = re.compile(r'^[a-z,;)]')


def sentences(excerpt):
    """Whole sentences of an API excerpt that hold a match. An excerpt starts and ends mid-sentence, so its first and last
    pieces are used only when they look whole."""
    out = []
    # line breaks around citations are the Register's markup; the matched words are kept as they are
    t = clean(re.sub(r'<span class="match">(.*?)</span>', '\x01\\1\x02', excerpt or '', flags=re.S))
    parts = SPLIT.split(t)
    for i, p in enumerate(parts):
        if '\x01' not in p:
            continue
        s = p.replace('\x01', '').replace('\x02', '').strip()
        whole = not (i == 0 and not re.match(r'[A-Z“"]', s)) and re.search(r'[.?!]["”’)]*$', s)
        if whole and 30 <= len(s) <= 700 and not HALF.match(s):
            out.append(re.sub(r'\s+([,.;:)])', r'\1', s))
    return out


def own_words(s):
    """The label a sentence supports when the document is speaking of itself, or None."""
    if MIXED.search(s) and SELF.search(s):
        return 'p'
    if STAFF.search(s) and SELF.search(s) and not re.search(r'\bnot binding on', s):
        return 's'
    if OTHERS.search(s) or not NEG.search(s) or not SELF.search(s):
        return None
    if re.match(r'(“|")', s) or re.search(r'\b(if|whether|should|could|would)\b[^.]{0,40}\b(binding|force)', s, re.I):
        return None
    return 'n'


RANK = {'p': 3, 's': 2, 'n': 1}


def score(s):
    """Among sentences with the same label prefer the plainest: about the public, not too long."""
    return (bool(re.search(r'this (draft |final |interim )?(guidance|document|policy|bulletin|circular|notice|statement|advisory)|\bSSRs?\b|\bit\b', s, re.I)),
            bool(re.search(r'public|person|force (and effect )?of law|FDA', s)), -abs(len(s) - 170))


# --------------------------------------------------------------- the API
def get(params, tries=8):
    url = API + '?' + urllib.parse.urlencode(params)
    for i in range(tries):
        wait = 3 * (i + 1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
            if e.code == 429:       # asked to slow down: wait as long as it says, at least a minute
                after = e.headers.get('Retry-After') or ''
                wait = max(60, min(600, int(after) if after.isdigit() else 0))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(wait)


def query(term, start, end, fields):
    """Every document that matches, halving the dates when there are more than the API will page through."""
    base = [('per_page', 1000), ('order', 'oldest'), ('conditions[term]', term), ('conditions[publication_date][gte]', start.isoformat()),
            ('conditions[publication_date][lte]', end.isoformat()), ('conditions[type][]', 'NOTICE'), ('conditions[type][]', 'RULE')] + [('fields[]', f) for f in fields]
    d = get(base)
    if d.get('count', 0) >= CAP and end > start:
        mid = start + (end - start) // 2
        return query(term, start, mid, fields) + query(term, mid + dt.timedelta(1), end, fields)
    rows = d.get('results', [])
    for p in range(2, (d.get('total_pages') or 1) + 1):
        rows += get(base + [('page', p)]).get('results', [])
    return rows


def year_data(y, offline, fresh):
    path = os.path.join(RAW, f'{y}.json')
    if os.path.exists(path) and (offline or not fresh):
        return json.load(open(path, encoding='utf-8'))
    if offline:
        return {'docs': {}, 'force': {}}
    a, b = dt.date(y, 1, 1), min(dt.date(y, 12, 31), dt.date.today())
    docs, force = {}, collections.defaultdict(list)
    for t in TERMS:
        for r in query(t, a, b, FIELDS):
            if WANT.search(f"{r['title'] or ''} | {r['action'] or ''}"):
                docs[r['document_number']] = r
    for p in PHRASES:
        for r in query(p, a, b, ['document_number', 'excerpts']):
            if r['document_number'] in docs and r.get('excerpts'):
                force[r['document_number']].append(r['excerpts'])
    out = {'docs': docs, 'force': force}
    os.makedirs(RAW, exist_ok=True)
    json.dump(out, open(path + '.tmp', 'w', encoding='utf-8'))
    os.replace(path + '.tmp', path)
    return out


# --------------------------------------------------------------- build
def refs(text, cfr):
    out = []
    for c in cfr or []:
        if c.get('title') and c.get('part'):
            out.append(('c', str(c['title']), str(c['part'])))
    for m in re.finditer(r'\b(\d{1,2}) CFR (?:parts? |§+ ?)?(\d{1,4})\b', text):
        out.append(('c', m[1], m[2]))
    for m in re.finditer(r'\b(\d{1,2}) U\.? ?S\.? ?C\.? (?:§+ ?|sections? )?(\d+[a-z]{0,3}(?:-\d+[a-z]?)?)\b', text):
        out.append(('u', m[1], m[2]))
    return list(dict.fromkeys(out))[:12]


def base_title(t):
    """The document's own name, without the notice's wrapping: used to pair a draft with its final version."""
    t = re.sub(r'\b(notice of |the )?(availability|withdrawal|issuance|publication)( of)?\b', ' ', t, flags=re.I)
    t = re.sub(r'\b(draft|proposed|final|revised|guidance( document)?s?( for)?( industry)?( and)?( food and drug administration)?( staff)?|request for comments?|notice|for comment)\b', ' ', t, flags=re.I)
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', t.lower()).split())


def show_title(t):
    return re.sub(r'(?:[;,]| -)? *(?:Notice of )?Availability\.?$', '', t).strip() or t


AGENCY = {'Management and Budget Office': 'Office of Management and Budget', 'Research and Special Programs Administration': 'Pipeline and Hazardous Materials Safety Administration'}


def agency(r):
    """The office that issued it: the last listed agency whose parent is also listed, else the first."""
    A = [a for a in r['agencies'] or [] if a.get('name')]
    if not A:
        raw = next((a.get('raw_name') for a in r['agencies'] or [] if a.get('raw_name')), '') or 'Other'
        return raw.title() if raw.isupper() else raw
    ids = {a['id'] for a in A}
    kids = [a for a in A if a.get('parent_id') in ids]
    return AGENCY.get((kids or A)[0]['name'], (kids or A)[0]['name'])


SSA_RULING = re.compile(r'social security (acquiescence )?ruling|acquiescence ruling|\bSSR\b|\bAR\b', re.I)


def label(kind, excerpts, ssa_ruling=False):
    best = None
    for e in excerpts:
        for s in sentences(e):
            f = own_words(s)
            if f and (best is None or (RANK[f], score(s)) > (RANK[best[0]], score(best[1]))):
                best = (f, s)
    if best and not (ssa_ruling and best[0] == 'n'):
        return best
    if ssa_ruling:       # every published ruling, by regulation: 20 CFR 402.35(b)
        return 's', ''
    return ('t', '') if kind in 'pi' else ('u', '')


def build(offline=False, workers=2):
    today = dt.date.today()
    years = range(FIRST, today.year + 1)
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        data = dict(zip(years, ex.map(lambda y: year_data(y, offline, y >= today.year - 1), years)))
    rows, text = [], collections.defaultdict(dict)
    for y in years:
        D = data[y]
        for doc, r in D['docs'].items():
            if not keep(r):
                continue
            title, action = clean(r['title']), clean(r['action'])
            kind, who = kind_of(title, action), agency(r)
            f, quote = label(kind, D['force'].get(doc, []), who == 'Social Security Administration' and bool(SSA_RULING.search(f'{title} {action}')))
            stage = stage_of(title, action)
            if stage == 'w':      # the notice takes a document back: its force is no longer the question
                f, quote = 'x', ''
            ab = clean(r['abstract'])
            if len(ab) > 520:
                ab = ab[:ab.rfind(' ', 0, 500)] + '…'
            rows.append([doc, show_title(title), who, r['publication_date'], kind, stage, f, r['citation'] or '', None])
            text[y][doc] = [ab, quote, refs(f'{title} {clean(r["abstract"])}', r['cfr_references'])]
    rows.sort(key=lambda r: (r[3], r[0]), reverse=True)
    # a draft whose own title comes back, issued, from the same agency
    final = {}
    for i, r in enumerate(rows):
        b = base_title(r[1])
        if r[5] == 'f' and len(b) > 18:
            final[(r[2], b)] = i          # rows run newest first, so the earliest issued version wins
    for r in rows:
        if r[5] == 'd':
            i = final.get((r[2], base_title(r[1])))
            if i is not None and rows[i][3] > r[3]:
                r[8] = i
    names = [n for n, _ in collections.Counter(r[2] for r in rows).most_common()]
    count = collections.Counter(r[2] for r in rows)
    at = {n: i for i, n in enumerate(names)}
    by = collections.defaultdict(list)
    for i, r in enumerate(rows):
        r[2] = at[r[2]]
        for k, t, s in text[int(r[3][:4])][r[0]][2]:
            by[f'{k}:{t}:{s}'].append(i)
    os.makedirs(OUT, exist_ok=True)

    def write(name, head, obj):
        with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(head + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';')
    built = max((r[3] for r in rows), default='')
    write('index.js', 'window.GD_INDEX = ', {'built': today.isoformat() if not offline else built, 'first': FIRST, 'agencies': [[n, count[n]] for n in names],
                                             'kinds': KINDS, 'force': FORCE, 'stages': STAGE, 'rows': rows})
    for y, D in text.items():
        write(f'{y}.js', f'(window.GD_TEXT = window.GD_TEXT || {{}})[{y}] = ', D)
    write('refs.js', 'window.GD_REFS = ', by)
    write('top.js', 'window.GD_TOP = ', {i: rows[i] for i in sorted({i for v in by.values() for i in v[:6]})})
    return rows, text


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--offline', action='store_true')
    rows, text = build(ap.parse_args().offline)
    for i, names in ((4, KINDS), (5, STAGE), (6, FORCE)):
        print({names[k]: n for k, n in collections.Counter(r[i] for r in rows).most_common()})
    print(len(rows), 'documents;', sum(1 for r in rows if r[8] is not None), 'drafts later issued')
