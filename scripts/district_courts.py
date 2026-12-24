"""Federal district courts (#/district-courts), pilot: the constitutional decisions of the U.S. District Court for the District of
Columbia, from CourtListener's public bulk files (Free Law Project; data CC0, opinions public domain). PLANS/district-courts.md.

    python scripts/build_state_cases.py --extract dcd,cadc --stream     every decision of the court and of the D.C. Circuit
                                                      -> data/raw/statecourts/cl/<court>/cases-<decade>.jsonl.gz (about an hour)
    python scripts/district_courts.py --flag          constitutional filter (build_circuits.py's, as for the courts of appeals)
    python scripts/district_courts.py --sample 40     flagged and near-miss decisions to read by hand -> flag_sample.md
    python scripts/district_courts.py --appeals       D.C. Circuit decisions matched to the cases below -> appeals.json
    python scripts/district_courts.py --build         reader files, index and citing lists
    python scripts/district_courts.py --scan          passages that may give private details; stops when one has not been read
    python scripts/district_courts.py --upload        reader files to R2, opinions/district/op/dcd/ (GitHub Actions)

.github/workflows/district-courts.yml runs all of it without the PC. Files written:
    data/raw/district/shards/dcd/<year>/<id>.js   one opinion, in the site's reader format (R2 only)
    site-data/district/dcd-<decade>.js            one entry per constitutional decision (served from R2)
    site-data/district-cite/dcd-<decade>.js       the court's own decisions that cite it, and those it cites
    docs/data/district-courts.js                  counts for the landing page
Ids are CourtListener cluster ids. Decisions CourtListener keeps from search engines are left out.
"""
import argparse, collections, glob, gzip, html, json, os, random, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402

KEY = 'dcd'
UP = 'cadc'
ROOT = 'data/raw/district'
SHARDS = os.path.join(ROOT, 'shards')
INDEX, CITE = 'site-data/district', 'site-data/district-cite'
NAME = 'U.S. District Court for the District of Columbia'
S.STATES.update(S.FEDERAL)
log, atomic_write = S.log, S.atomic_write
dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))  # noqa: E731


def raw(name):
    return os.path.join(ROOT, KEY + '-' + name)


RX_TRIAL = re.compile(r'\d F\. Supp\.|\d F\.R\.D\.')


# the numbers of the District of Massachusetts ("Civil Action No. 17-11842-PBS"): five digits that start with the division, where D.C.'s never pass 04999.
# CourtListener files some 130 of its decisions of 2017-2019 under the District of Columbia, since the two share volumes of the Federal Supplement
RX_MASS = re.compile(r'(?<![\d:–-])(?:\d:)?\d\d ?[–-] ?(?:(?:cv|cr|mc|mj|md|pt) ?[–-] ?)?[134]\d{4}(?!\d)', re.I)


def massachusetts(docket, date):
    rest = RX_MASS.sub(' ', docket or '')
    return rest != (docket or '') and date > '1990' and not re.search(r'\d\d ?[–-] ?(?:(?:cv|cr|mc|mj) ?[–-] ?)?0*\d{1,4}\b', rest)


def files(court=KEY):
    """Both courts' files: CourtListener keeps some 1,450 of the district court's decisions, mostly of 2017-2019, under the D.C. Circuit"""
    return S.case_files(KEY) + S.case_files(UP) if court == KEY else S.case_files(UP)


def read(path, court=KEY):
    under_up = os.path.basename(os.path.dirname(path)) == UP
    for r in S.read_cases(path):
        if r.get('hide'):
            continue
        if under_up:
            trial = any(RX_TRIAL.search(c) for c in r['cites']) and not any(re.search(r"\d F\.(?:2d|3d|4th)? \d|App'x|App\. D\.C\.", c) for c in r['cites'])
            if trial != (court == KEY):
                continue
        if court == KEY and massachusetts(r.get('docket'), r['date']):
            continue
        if not under_up and court == KEY and any(re.search(r'\d F\.(?:3d|4th) \d', c) for c in r['cites']):       # five appeals decisions filed under the district court
            continue
        r['name'] = tidy_name(r['name'])
        yield r


def tidy_name(n):
    n = re.sub(r"^\[['\"](.*)['\"]\]$", r'\1', (n or '').strip())
    n = re.sub(r'(?:, (?:et al\.)?)?,? (?:Plaintiffs?|Defendants?),?(?= v\.|$)', '', re.sub(r'^([A-Z][a-z]+ )([A-Z])([A-Z]{4,})(?= et al)', lambda m: m[1] + m[2] + m[3].lower(), n))
    return re.sub(r'\bU\.?s\.?a?\.? (?=v\. )', 'United States ', re.sub(r'\bUSA\b|\bUsa\b', 'United States', n))


def cases(court=KEY):
    for path in files(court):
        yield from read(path, court)


# ---------------------------------------------------------------- the constitutional filter

ART3 = {'a3', 'a3s1', 'a3s2', 'a3s2c1'}
RX_GROUP = re.compile(r'\b(First|Second|Fourth) Amendment (?=Found|Coalition|Project|Law)')      # parties and litigants, not the amendment
RX_REACH = re.compile(r'personal jurisdiction|minimum contacts|long[- ]arm|nonresident defendant', re.I)


def analyze(t, snip=False):
    """build_circuits' tally. In the District of Columbia an unnamed "due process" is the Fifth Amendment's: the Fourteenth binds states."""
    a = S.bc().analyze(RX_GROUP.sub(r'\1 Amendmt ', t), snip)
    if a['dp']:
        a['k']['am5'] += a['dp']
        a['dp'] = 0
    return a


def keep(f, t):
    """Trial courts recite standing, due process limits on their own reach and Bivens in cases that turn on something else, so the appeals
    courts' rule alone let in too many (read by hand Dec 24, 2026: about 1 in 4). f: finalize()'s record; score = weighted mentions."""
    yes, score, cl = f[0], f[1], set(f[2])
    per = score / max(len(t), 3000) * 10000              # mentions per ten thousand characters
    if not yes or score < 5 and per < 1.2:
        return 0
    if not cl:
        return int(score >= 2 and len(re.findall(r'\bBivens\b', t)) < 2)
    if cl <= ART3:
        return int(score >= 8 or per >= 2)
    if cl <= {'am5', 'am14s1'} | ART3 and len(RX_REACH.findall(t)) >= 3:
        return 0
    return 1


def flag_file(path):
    B, out = S.bc(), {}
    for r in read(path):
        t = S.op_text(r)
        f = B.finalize(analyze(t))
        out[str(r['id'])] = [keep(f, t)] + f[1:] + [len(t), f[0]]
    return out


def do_flag(workers=4):
    from multiprocessing import Pool
    S.bc().load_sc()
    flags = {}
    with Pool(workers) as p:
        for d in p.imap_unordered(flag_file, sorted(files(), key=os.path.getsize, reverse=True)):
            flags.update(d)
    atomic_write(raw('flags.json'), dumps(flags))
    log(f"flag: {sum(v[0] for v in flags.values())} constitutional of {len(flags)}")


def do_sample(n, seed=1):
    B, flags, rnd = S.bc(), json.load(open(raw('flags.json'), encoding='utf-8')), random.Random(seed)
    yes = [i for i, v in flags.items() if v[0]]
    near = [i for i, v in flags.items() if not v[0] and v[6]]
    pick = [('flagged', i) for i in rnd.sample(yes, min(n, len(yes)))] + [('not flagged', i) for i in rnd.sample(near, min(n // 2, len(near)))]
    want, got = {i for _, i in pick}, {}
    for r in cases():
        if str(r['id']) in want:
            got[str(r['id'])] = r
    lines = []
    for lab, i in pick:
        r, v = got[i], flags[i]
        lines += [f"## [{lab}] {r['name']}, {r['cite'] or r['docket']} ({r['date']}, {r.get('st')}) score {v[1]} {v[2][:4]} id {i}", '']
        lines += ['> ' + s.replace('\n', ' ') for s in analyze(S.op_text(r), True).get('snips', [])[:4]] + ['']
    atomic_write(raw('sample.md'), '\n'.join(lines))
    log('sample:', len(pick))


# ---------------------------------------------------------------- appeals

RX_NO = re.compile(r"(?<![\d-])(?:\d ?: ?)?((?:19|20)?\d\d) ?-? ?(cv|cr|mc|ms|misc|crim|civ|ca|mj)\.? ?-? ?0*(\d{1,5})(?![\d/])", re.I)
RX_NO2 = re.compile(r"\b(Civil(?: Action| Case)?|Civ\.?(?: A(?:ction)?\.?)?|C\.? ?A\.?|Criminal(?: Action| Case)?|Crim\.?(?: Case)?|Cr\.?|Misc(?:ellaneous)?\.?(?: Action)?)[ .]*(?:Nos?\.?|Numbers?|#)?:? ?((?:19|20)?\d\d) ?[-–] ?0*(\d{1,5})(?![\d/])", re.I)
RX_MORE = re.compile(r"[,;&]? ?(?:and |& )?((?:19|20)?\d\d) ?[-–] ?0*(\d{1,5})(?![\d/-])")


def kind(k):
    k = k.lower()
    return 'cr' if k.startswith('cr') else 'mc' if k.startswith('m') else 'cv'


def numbers(s):
    """Case numbers in a caption or docket field, one way of writing them: '1:17-cv-02770', 'Civil Action No. 2017-2770', '17cv2770' -> 17cv2770"""
    s, out = re.sub(r'[‐‑–—]', '-', html.unescape(s or '')), set()
    for m in RX_NO.finditer(s):
        out.add(f'{m[1][-2:]}{kind(m[2])}{int(m[3])}')
    for m in RX_NO2.finditer(s):
        k, at = kind(m[1]), m.end()
        out.add(f'{m[2][-2:]}{k}{int(m[3])}')
        while (n := RX_MORE.match(s, at)):          # "Civil Action Nos. 78-1234, 78-1250"
            out.add(f'{n[1][-2:]}{k}{int(n[2])}')
            at = n.end()
    return out


def year_ok(no, date):
    y = int(no[:2])
    y += 1900 if y > 30 else 2000
    return y <= int(date[:4]) <= y + 25


OFFICES = set('nixon reagan clinton obama trump biden administrator director commissioner attorney general services warden chairman'.split())   # in many unrelated captions
STOP = set('united states america inc llc corp company co the of and in re ex rel et al v vs district columbia department dep dept secretary national '
           'american federal commission administration agency board association ass n committee international office us center for'.split())


def words(n):
    return {w for w in re.findall(r"[a-z]{3,}", (n or '').lower()) if w not in STOP}


VERB = {'affirm': 'affirmed', 'reverse': 'reversed', 'vacate': 'vacated'}
RX_END = re.compile(r"(?:So ordered|It is so ordered)\b|\bFor (?:all )?(?:the|these) (?:foregoing |above |stated |preceding )?reasons\b", re.I)
RX_WE = re.compile(r"(?<!if )(?<!whether )(?<!should )(?<!may )(?<!when )(?<!must )\b[Ww]e (?:therefore |accordingly |hereby |thus |now |also |must (?:therefore )?|agree and |consequently )?(affirm|reverse|vacate)\b")
RX_VERB = re.compile(r"(?<!would )(?<!to )(?<!could )(?<!not )(?<!may )(?<!might )(?<!should )(?<!can )(?<!generally )(?<!if we )(?<!whether we )\b(affirm|reverse|vacate)\b(?= (?:in part|the|its|that|this|and|on|his|her|their)\b|[,.])")
RX_DONE = re.compile(r"(?:^|[.”\"] ?)\s*(Affirmed|Reversed|Vacated)( and remanded|, and remanded)?\.", re.I)
RX_IS = re.compile(r"\b(?:judgments?|orders?|decisions?|rulings?|convictions?|dismissals?|injunctions?|sentences?)\b[^.;]{0,90}\b(?:is|are|be|is hereby|are hereby|is therefore|is accordingly) (?:hereby |therefore |accordingly |in all respects )?(affirmed|reversed|vacated)( and (?:the case (?:is )?)?remanded)?", re.I)


def outcome(r):
    """What the appeals court did, only where its own disposing words are plain: 'affirmed', 'reversed', 'vacated', 'affirmed in part,
    reversed in part'. '' for anything else. Read from the closing lines ("For the foregoing reasons ...", "So ordered") and the court's "we affirm"."""
    lead = next((o for o in r['ops'] if o.get('type') in S.bc().LEAD), None)
    if not lead or not lead.get('text'):
        return ''
    t = re.sub(r'\s+', ' ', S.bc().clean_text(lead['text']))
    near = [t[-500:]]
    for m in RX_END.finditer(t, len(t) // 4):
        near.append(t[max(0, m.start() - 450):m.start()] if 'rdered' in m[0] else t[m.start():m.end() + 350])
    got, part = set(), set()
    for w in near:
        for rx in (RX_DONE, RX_IS, RX_WE):
            for m in rx.finditer(w):
                v = re.sub('d$', '', m[1].lower())
                v = {'affirme': 'affirm'}.get(v, v)
                (part if re.match(r'[^.;]{0,60} in part|, in part', w[m.end():]) else got).add(v)
    # every "affirm the ..." and "reverse the ..." of the court's own in the whole opinion must say the same, or the label would hide half a ruling
    said = {}
    for m in RX_VERB.finditer(t):
        said.setdefault(m[1].lower(), []).append(t[m.start():m.end() + 160])
    after = ' '.join(x for L in said.values() for x in L)
    if re.search(r'\bin part\b', after) or part:
        both = {v for v, L in said.items() if any(re.match(r'\w+[^.;]{0,60}\bin part\b', x) for x in L)} | part
        return ', '.join(f'{VERB[v]} in part' for v in ('affirm', 'reverse', 'vacate') if v in both) if len(both) == 2 and 'affirm' in both and set(said) <= both else ''
    got = got or set(said)
    if len(got) != 1 or set(said) - got or re.search(r'\b(?:on|as to|with respect to|regarding) (?:those|that|these|this|the \w+|his|her|their|one|two|count)\b[^.]{0,20}\b(?:counts?|claims?|issues?|charges?|surcharges)\b', after):
        return ''
    return VERB[got.pop()]


def site_circuit():
    """{CourtListener id: [court, year, name, cite]} of the D.C. Circuit decisions this site has"""
    out = {}
    for f in glob.glob('docs/data/circuit-index/cadc-*.js'):
        s = open(f, encoding='utf-8').read()
        for e in json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';')):
            out[str(e['i'])] = e
    return out


def slim_down(path):
    return [(str(r['id']), r['date'], r['name'], r.get('full') or '', r.get('docket') or '') for r in read(path)]


def slim_up(path):
    out = []
    for a in read(path, UP):
        head = ' '.join([a['dk'].get('below') or '', a.get('hm') or ''] + [(o.get('text') or '')[:9000] for o in a['ops'][:1]])
        nos = numbers(re.sub(r'<[^>]+>', ' ', head)[:16000])
        fed = [c for c in a['cites'] if re.search(r"\d F\.(?:2d|3d|4th)? \d|F\. App'x", c)]
        out.append((str(a['id']), a['date'], a['name'], a.get('full') or '', nos, list(a.get('to') or {}),
                    fed[0] if fed else '', outcome(a) if nos or a.get('to') else '', a.get('st') or ''))
    return out


def do_appeals():
    """D.C. Circuit decision <- the case below. By the case number the appeals opinion prints ("No. 1:17-cv-02770"), with a party in common;
    or because the opinion cites the district court's decision (CourtListener's link), followed within four years, and shares a party whose
    name is not in many cases ("Obama", "Holder"), unless both print case numbers and none agrees.
    appeals.json: {district decision: [[appeal id, date, name, cite, outcome, how 'n' number / 'c' cites it, on this site 0/1, year, status], ...]}"""
    from multiprocessing import Pool
    big = lambda L: sorted(L, key=os.path.getsize, reverse=True)  # noqa: E731
    with Pool(4) as p:
        down = [x for L in p.imap_unordered(slim_down, big(files())) for x in L]
        up = [x for L in p.imap_unordered(slim_up, big(files(UP))) for x in L]
    by_no, meta, often, own = collections.defaultdict(set), {}, collections.defaultdict(set), {}
    for i, date, name, full, docket in down:
        meta[i] = (date, words(name), words(name) | words(full))
        own[i] = numbers(docket)
        for n in own[i]:
            if year_ok(n, date):
                by_no[n].add(i)
        for w in words(name):
            often[w].add(docket)
    rare = {w for w, d in often.items() if len(d) <= 25}
    here, out, how = site_circuit(), collections.defaultdict(dict), collections.Counter()
    for i, date, name, full, nos, to, cite, did, st in up:
        party, hit = words(name) | words(full), {}
        for n in nos:
            for d in by_no.get(n, ()) if year_ok(n, date) else ():
                if meta[d][0] < date and party & meta[d][2]:
                    hit[d] = 'n'
        for d in to:
            if d in meta and meta[d][0] < date and int(date[:4]) - int(meta[d][0][:4]) <= 4 and (d in hit or words(name) & meta[d][1] & rare - OFFICES and not (nos and own[d] and not nos & own[d])):
                hit[d] = 'c'
        e = here.get(i)
        for d, h in hit.items():
            out[d][i] = [i, date, S.short_name(e['n'] if e else full if full and re.match(r'Nos?\. ', name) else name), cite or (e or {}).get('c') or '', did, h, 1 if e else 0, date[:4], st]
            how[h] += 1
    # one appeal can be in CourtListener twice, and a short unpublished judgment can come with the opinion: one entry a day
    res = {}
    for d, m in out.items():
        best = {}
        for x in sorted(m.values(), key=lambda x: (not x[3], -x[6], not x[4], x[0])):
            b = best.setdefault(x[1], x)
            if b is not x:
                b[4] = b[4] or (x[4] if x[2][:12] == b[2][:12] else '')
                b[5] = min(b[5], x[5])
        res[d] = sorted(best.values(), key=lambda x: x[1])
    atomic_write(raw('appeals.json'), dumps(res))
    log(f'appeals: {len(res)} district decisions with an appeal, links {dict(how)}')


# ---------------------------------------------------------------- judge, weight, private details

RX_SIGN = re.compile(r"([A-Z][A-Za-z.'’\- ]{4,45}?),?\s+(?:Chief |Senior )?(?:United States|U\.? ?S\.?) (?:(Magistrate)|District) (?:Court )?Judge", re.I)
RX_LEAD = re.compile(r"^\W*([A-Z][A-Za-z.'’\- ]{2,40}?), (?:Chief |Senior )?(?:United States )?(?:District|(Magistrate)|Circuit) Judges?\b", re.M)


def judge_of(r):
    """The judge's name as printed: CourtListener's fields, the author line, the signature, else the judge the docket names."""
    t = re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[:4000] for o in r['ops'][:1]))
    end = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[-900:] for o in r['ops'][:1])))
    for a in [o.get('author') for o in r['ops']] + [r.get('judges')]:
        a = re.sub(r'\s+', ' ', a or '').strip(' ,.')
        if a and len(a) < 80 and not re.search(r'per curiam|\d', a, re.I):
            return a.title() if a.isupper() or a.islower() else a
    m = RX_LEAD.search(t)
    s = RX_SIGN.findall(end)
    n = m[1] if m else s[-1][0] if s else (r.get('dk') or {}).get('assigned_to_str', '')
    n = re.sub(r'^(?:.*(?:SO ORDERED|/s/|Signed|Date[d:]*|Judge|The Honorable|Honorable)\W+)', '', n.strip(), flags=re.I).strip(' _.,/')
    if not re.match(r"^[A-Z][\w.'’-]*(?: [A-Z][\w.'’-]*){0,4}$", n) or re.search(r'\d', n):
        n = (r.get('dk') or {}).get('assigned_to_str', '')
    return n.title() if n.isupper() else n


MISREAD = {'Hennedy': 'Kennedy', 'Oasberg': 'Boasberg', 'Rollar-Rotelly': 'Kollar-Kotelly', 'Sporrin': 'Sporkin', 'Lamberto': 'Lamberth', 'Ge-Sell': 'Gesell', 'Mc-Laughlin': 'McLaughlin',
           'Chutean': 'Chutkan', 'Leoni': 'Leon', 'León': 'Leon', 'Earris': 'Harris', "Hogan'": 'Hogan', 'Lamberte': 'Lamberth', 'Howelltablecontents': 'Howell', 'Rosemary': 'Rosemary M. Collyer', 'Richard': '', 'Tanya': '', 'James': '', 'Contents': '', 'Table': ''}
GLUED = {'Goldsbor, Ough': 'Goldsborough', 'Leven, Thal': 'Leventhal', 'Kollar, Kotelly': 'Kollar-Kotelly', 'Holt-Zoff': 'Holtzoff'}


def judges(n):
    """"Judge Colleen Kollar-Kotelly" -> ["Colleen Kollar-Kotelly"]; "Leven, McGowan, Parker, Thal" -> ["Leventhal", "McGowan", "Parker"]: names
    CourtListener split at a line's end are joined, titles and capitals dropped."""
    n = re.sub(r'\b(?:Before|Contra|Chief|Senior|United States|U\.S\.|The Honorable|Honorable|Hon\.|Magistrate|Circuit|District|Judges?|JJ?)\b[:.]?|\bBackground\b|(?<=[a-z])(?:background|introduction|state)$|^Proceedings(?=[a-z])', ' ', n or '')
    n = re.sub(r'(?<=[a-z])iii\b', ' III', re.sub(r'\bParkerbarrington\b', 'Barrington D. Parker', n))
    n = re.sub(r', (?:II|III|IV)(?=,)', '', n)
    parts = [re.sub(r'\s+', ' ', x).strip(' .,') for x in re.split(r',(?! ?(?:Jr|Sr|II|III|IV)\b)| and |;|&', n)]
    parts = [x + '.' if re.search(r'\b[JS]r$', x) else x for x in parts if re.search('[A-Za-z]{2}', x) and x not in ('III', 'II', 'Jr', 'Sr')]
    for k, whole in GLUED.items():
        a = k.split(', ')
        if set(a) <= set(parts):
            parts = [whole if x == a[0] else x for x in parts if x == a[0] or x not in a]
    up = lambda m: m[1] + m[2][0] + m[2][1:].lower()  # noqa: E731
    parts = [re.sub(r"\b(Mc|Mac|O['’]|)([A-Z]{3,})\b", lambda m: m[0] if m[2] == 'III' else up(m), x) for x in parts]
    parts = [y for y in (MISREAD.get(x, x) for x in (x[:1].upper() + x[1:] for x in parts)) if y]
    out = []
    for x in parts:
        if x not in out and not any(y.endswith(x) for y in parts if y != x):
            out.append(x)
    return out


def names(L):
    return L[0] if len(L) == 1 else ', '.join(L[:-1]) + ' and ' + L[-1] if L else ''


def weight(r):
    """'m' a magistrate judge's, '3' a three-judge district court (28 U.S.C. § 2284), '' one district judge's"""
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[:5000] for o in r['ops'][:1])))
    if len(judges(r.get('judges'))) >= 3:
        return '3'
    end = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[-700:] for o in r['ops'][:1])))
    if re.search(r'\bBefore:? [^.]{5,160}Circuit Judge[^.]{3,120}District Judge', t) or re.search(r'\(?[Tt]hree-[Jj]udge (?:[Dd]istrict )?[Cc]ourt\)', t[:2500]):
        return '3'
    if re.search(r'Magistrate Judge\W*$', end.strip()) or re.search(r'Magistrate Judge\W{0,6}(?:Dated?|SO ORDERED|\d)', end) or re.search(r'^\W*[A-Z][\w. ]{3,40}, (?:United States )?Magistrate Judge\b', t):
        return 'm'
    return ''


NOT_NAME = r"(?!(?:The|This|These|Those|That|A|An|In|On|As|At|If|It|Its|Is|For|To|Of|By|And|But|Or|No|Nor|Not|So|See|Id|Tr|Cir|Ct|Our|Each|Supreme|Superior|District|Circuit|Federal|Trial|Municipal|Juvenile|County|State|Compl|Although|Because|While|When|Whether|Since|Under|With|However|Moreover|Here|There|Plaintiff|Plaintiffs|Defendant|Defendants|U|Judge|Justice|Chief|Even|After|Before|First|Second|January|February|March|April|May|June|July|August|September|October|November|December)\b(?! (?:Street|Avenue|St|Ave|Place)\b))"
QUAD = r"(?:,? (?:N\. ?W|N\. ?E|S\. ?E|S\. ?W|NW|NE|SE|SW|Northwest|Northeast|Southeast|Southwest)\b\.?)"
STREET = (r"(?<![\w.§$:-])(?<!Nos\. )(?<!No\. )\d{1,5}(?:-\d+)? (?:[NSEW]\.? )?(?:(?:" + NOT_NAME + r"[A-Z][a-z'’]+|[A-Z]|\d{1,2}(?:st|nd|rd|th|d))(?: [A-Z][a-z'’]+){0,2} "
          r"(?:Street|St|Avenue|Ave|Road|Rd|Drive|Lane|Ln|Terrace|Boulevard|Blvd|Parkway|Pkwy|Highway|Hwy)\b\.?|" + NOT_NAME + r"[A-Z][a-z'’]+(?: [A-Z][a-z'’]+)? (?:Court|Ct|Place|Pl|Circle|Way|Dr|Ter)\b\.?(?=" + QUAD + r"|,? (?:in )?[A-Z][a-z]+(?: [A-Z][a-z]+)?, |,? (?:Apt|Apartment|Unit|#)))"
          + QUAD + r"?(?:,? (?:Apt|Apartment|Unit|#)\.? ?#?\w{1,5})?")
RX_STREET = re.compile(STREET)
RX_HOME = re.compile(r"\b(?:resid(?:e[ds]?|ing|ent|ence|ences)|liv(?:es|ed|ing)|homes?|homeowners?|house|household|apartment|dwelling|domicil\w+|mailing address|(?:his|her|their|plaintiff['’]s|defendant['’]s|petitioner['’]s) address|address (?:of|for)"
                     r"|mother|father|grandmother|parents?|sister|brother|girlfriend|boyfriend|wife|husband|tenants?|families|family|children|AFDC|(?:his|her|their) (?:real )?property|owns?|search(?:ed|es)? warrants?|warrants? (?:for|to search)|bedroom|basement|porch|front door)\b", re.I)
# a business, an office or a public place keeps its address when no word of someone's home is near
RX_OFFICE = re.compile(r"\b(?:Suite|Ste|Floor|Room|offices?|Inc|LLC|L\.L\.C|Corp\w*|Company|Co\.|Bank|restaurant|McDonald|store|shop|market|station|hotel|club|bar|nightclub|clinic|hospital|school|church|embassy|chancery|headquarters|Department|Bureau|Commission|Agency|Administration|"
                       r"permit|license[ds]?|lease[ds]?|landlord|vacant|developer|commercial|business|building|project|museum|jail|courthouse|library|theater|theatre|manager|mailroom|center|section|restaurant|lounge)\b", re.I)
RX_PERSON = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr)\. (?:[A-Z][\w.'’-]* ?){1,4}|[Pp]ro [Ss]e|[Pp]laintiffs?|[Dd]efendants?|[Pp]etitioners?),? ?(?:(?:of|at),? )?$")
RX_PRIVATE = [
    ('ssn', re.compile(r'(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])')),
    ('dob', re.compile(r"\b(?:date of birth|d\.?o\.?b\.?|born on)\b[ :,(]{0,4}(?:(?:is|was|as|of|on|listed as)[ :]{1,2})?((?:\d{1,2}[/-]\d{1,2}[/-](?:19|20)?\d\d)|(?:(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, ?\d{4}))", re.I)),
    ('phone', re.compile(r'(?<![\d-])(?:\(\d{3}\) ?|\d{3}[-.])\d{3}[-.]\d{4}(?![\d-])')),
    ('mail', re.compile(r'\b[\w.+-]+ ?@ ?(?:[\w-]+(?:\. ?[\w-]+)*\. ?(?:com|net|org|edu|gov|mil|us|info|biz)\b|[\w-]+(?:\.[\w-]+)+|(?=…|\.\.\.))')),
    ('account', re.compile(r'\b(?:account|passport|license|alien|card) (?:number|no\.?|#)[ :]{0,2}(?:is |was )?((?=[\w-]*\d{4})A?[\d-]{7,})', re.I)),
]
LEFT = {'ssn': '[number left out]', 'dob': '[date left out]', 'phone': '[number left out]', 'mail': '[e-mail address left out]', 'account': '[number left out]', 'home': '[address left out]'}


def core(a):
    """An address cut down to its number and first word: "721 Yuma Street, S.E." -> "721 yuma\""""
    return ' '.join(a.lower().split()[:2]).strip(' .,')


def private(t, also=()):
    """[start, end, kind] of the private details in a passage: a person's home address, Social Security, account and telephone numbers,
    birth dates and e-mail addresses. A government e-mail address stays. also: addresses (core) found to be homes elsewhere in the decision."""
    out = []
    for k, rx in RX_PRIVATE:
        for m in rx.finditer(t):
            g = 1 if rx.groups else 0
            if k == 'mail' and re.search(r'\. ?(?:gov|mil)$|uscourts?\.', m[0]):
                continue
            if k == 'dob' and (re.search(r'1[78]\d\d$|19[01]\d$', m[g]) or re.search(r'President \w+ was born on $', t[:m.start(g)])):      # history
                continue
            out.append((m.start(g), m.end(g), k))
    for m in RX_STREET.finditer(t):
        a, b = t[max(0, m.start() - 130):m.start()], t[m.end():m.end() + 70]
        if re.search(r"(?:\bv\. |\b[Ii]n re |\bmatter of |\bat |\d, )$", a) and re.search(r"^.{0,60}?(?:\bLLC|\bLtd|\bAssocs?|\bCorp|\bInc|\bP['’]ship|, \d+ (?:F\.|B\.R\.|A\.|U\. ?S\.)|, No\. )", b) or re.search(r'\bv\. $|\b[Ii]n re $', a) or re.match(r",? (?:LLC|L\.L\.C|Tenants?['’]? ?['’]?s? Ass|Assoc|Corp|Ltd)", b):
            continue                                      # part of a case or company name: "2910 Georgia Ave. LLC v. District of Columbia"
        home = RX_HOME.search(a) or RX_HOME.search(b) or re.search(r'\b(?:Apt|Apartment|Unit)\b|#', m[0])
        if RX_PERSON.search(a) or home and not (RX_OFFICE.search(a[-70:]) or RX_OFFICE.search(b[:45])) or re.search(r"\b(?:resid(?:e[ds]?|ing)|liv(?:es|ed|ing)|(?:his|her|their) (?:home|house|apartment|residence|address|property)|foreclosure|mother|grandmother|homeowner|owns? (?:a |real )?(?:[\w-]+ )?property|(?:[Pp]laintiff|[Dd]efendant)['’]?s?['’]? (?:apart ?ment|house|home)\w*|apart ment building)\b[^.;]{0,60}$", a):
            out.append((m.start(), m.end(), 'home'))
    if also:
        out += [(m.start(), m.end(), 'home') for m in RX_STREET.finditer(t) if core(m[0]) in also]
    out = sorted(set(out))
    return [x for n, x in enumerate(out) if not n or x[0] >= out[n - 1][1]]


CUTS = []          # what was taken out, for a person to read (kept on this computer, never printed)


def cut(p, tally, also=()):
    """Takes private details out of one reader paragraph [text, stars, notes, italics, links, flag], keeping every offset right"""
    for s, e, k in reversed(private(p[0], also)):
        new = LEFT[k]
        if CUTS is not None:
            CUTS.append((k, p[0][max(0, s - 90):s] + '<<' + p[0][s:e] + '>>' + p[0][e:e + 50]))
        d = len(new) - (e - s)
        mv = lambda x: x if x <= s else x + d if x >= e else s  # noqa: E731,B023
        p[0] = p[0][:s] + new + p[0][e:]
        for L in (p[1], p[2]):
            for x in L:
                x[0] = mv(x[0])
        p[3] = [[mv(a), mv(b)] for a, b in p[3] if mv(a) < mv(b)]
        p[4] = [[mv(c[0]), mv(c[1])] + c[2:5] + [mv(c[5]) if isinstance(c[5], int) else c[5]] + c[6:] if len(c) > 5 else [mv(c[0]), mv(c[1])] + c[2:] for c in p[4] if not (c[0] < e and s < c[1])]
        tally[k] += 1


# ---------------------------------------------------------------- reader files and index

def fifth(paras):
    """The linker sends a bare "Due Process Clause" to the Fourteenth Amendment; here it is the Fifth's unless the passage names the Fourteenth"""
    for p in paras:
        for c in p[4]:
            if c[2] == 'k' and c[3] == 'am14s1' and re.search(r'due process', p[0][c[0]:c[1]], re.I) and not re.search(r'Fourteenth|XIV', p[0]):
                c[3] = 'am5'


def write_file(job):
    """The reader files of one extract file's constitutional decisions -> {id: [judge, weight]}, details taken out, too short, decisions touched"""
    path, want, kept = job
    B, lk = S.bc(), S.bc().get_linker()
    info, tally, short, hits = {}, collections.Counter(), 0, 0
    for r in read(path):
        cid = want.get(str(r['id']))
        if not cid:
            continue
        date, cite = kept[cid]
        year, parsed = date[:4], []
        for o in r['ops']:
            try:
                x = B.parse_opinion(o, lk, int(year) or None)
            except Exception as e:                  # one malformed opinion must not stop the run
                log('parse error', cid, repr(e)[:120])
                continue
            if x and x['p']:
                parsed.append(x)
        if sum(len(q[0]) for x in parsed for q in x['p']) < 600:
            short += 1
            continue
        parsed[0] = dict(parsed[0], p=B.compact_caption(parsed[0]['p']))
        d = {'v': 1, 'cite': cite, 'first': (re.findall(r' (\d+)$', cite) or [None])[0], 'src': S.SRC, 'ops': parsed}
        __import__('opinion_cleanup').clean_doc(d, 'circuit')
        before = sum(tally.values())
        also = {core(p[0][s:e]) for x in d['ops'] for ps in [x['p']] + [f[1] for f in x.get('fn') or []] for p in ps for s, e, k in private(p[0]) if k == 'home'}
        for x in d['ops']:
            for ps in [x['p']] + [f[1] for f in x.get('fn') or []]:
                fifth(ps)
                for q in ps:
                    cut(q, tally, also)
        hits += sum(tally.values()) > before
        atomic_write(os.path.join(SHARDS, KEY, year, cid + '.js'),
                     'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(f'd/{KEY}/{cid}') + ']=' + dumps(d) + ';')
        w = weight(r)
        info[cid] = [names(judges(r['judges'] if w == '3' and len(judges(r.get('judges'))) > 1 else judge_of(r))), w]
        if CUTS:
            os.makedirs(ROOT, exist_ok=True)
            with open(raw('cuts.tsv'), 'a', encoding='utf-8') as f:
                f.writelines(f'{k}\t{cid}\t{x}\n'.replace('\r', ' ') for k, x in ((k, x.replace('\n', ' ')) for k, x in CUTS))
            CUTS.clear()
    return info, tally, short, hits


def do_build():
    import shutil
    shutil.rmtree(os.path.join(SHARDS, KEY), ignore_errors=True)
    if os.path.exists(raw('cuts.tsv')):
        os.remove(raw('cuts.tsv'))
    S.bc().get_linker()                             # loaded once, shared by the workers
    flags = json.load(open(raw('flags.json'), encoding='utf-8'))
    ap = json.load(open(raw('appeals.json'), encoding='utf-8'))
    S.ROOT = 'data/raw/statecourts'
    recs = [dict(r, ops=[{k: v for k, v in o.items() if k != 'text'} for o in r['ops']]) for r in cases()]
    n0 = len(recs)
    os.makedirs(os.path.join(S.ROOT, KEY), exist_ok=True)
    recs, flags, twins = S.merge_twins(recs, flags, KEY)
    for t, k in twins.items():              # an appeal found for either copy belongs to the decision
        if t in ap:
            have = {x[0] for x in ap.get(k, [])}
            ap[k] = sorted(ap.get(k, []) + [x for x in ap[t] if x[0] not in have], key=lambda x: x[1])
    meta = {str(r['id']): r for r in recs}
    want = {str(r.get('text_from') or i): i for i, r in meta.items() if flags[i][0]}
    jobs = [(p, want, {i: (meta[i]['date'], meta[i].get('cite') or '') for i in want.values()}) for p in sorted(files(), key=os.path.getsize, reverse=True)]
    info, tally, short, hits = {}, collections.Counter(), 0, 0
    from multiprocessing import Pool
    with Pool(4) as p:
        for a, b, c, h in p.imap_unordered(write_file, jobs):
            info.update(a)
            tally.update(b)
            short += c
            hits += h
    log(f'build: {len(info)} reader files, {short} too short to show; private details taken out: {dict(tally)} in {hits} decisions')
    by = collections.defaultdict(collections.Counter)
    for i, r in meta.items():
        for k, c in (r.get('to') or {}).items():
            if k in meta and k != i and k in info:
                by[k][i] += c
    ix, ct, years = collections.defaultdict(list), collections.defaultdict(dict), collections.defaultdict(lambda: [0, 0])
    from case_names import Names
    nm = Names([r['name'] for r in meta.values()] + [e['n'] for e in site_circuit().values()])
    for r in meta.values():
        r['name'] = nm.fix(r['name'])
    for L in ap.values():
        for x in L:
            x[2] = nm.fix(re.sub(r'^(?:An opinion was released in case )?[\d, -]{7,}(?=[A-Z])', '', x[2]).replace('USA v.', 'United States v.'))
    lab = lambda k: [(meta[k].get('date') or '')[:4], S.short_name(meta[k]['name']), meta[k].get('cite') or '', 1 if k in info else 0]  # noqa: E731
    for i, r in meta.items():
        dec = S.decade(r['date'])
        years[dec][0] += 1
        if i not in info:
            continue
        years[dec][1] += 1
        f, (j, w) = flags[i], info[i]
        e = {'i': i, 'n': S.short_name(r['name']), 'c': r.get('cite') or '', 'd': r['date'], 'no': S.docket_label(r.get('docket')), 'j': j, 'k': f[2][:6], 'sc': f[3][:25]}
        if w:
            e['w'] = w
        if ap.get(i):
            e['ap'] = ap[i]
        if r.get('dk', {}).get('id'):
            e['dk'] = r['dk']['id']
        if by.get(i):
            e['cb'] = len(by[i])
        ix[dec].append(e)
        later = sorted(by.get(i, {}).items(), key=lambda kv: (kv[0] not in info, -kv[1], meta[kv[0]]['date']))
        out = [k for k, _ in sorted((r.get('to') or {}).items(), key=lambda kv: -kv[1]) if k in meta and k != i]
        if later or out:
            g = ct[dec].setdefault('_g', {})
            ct[dec][i] = {'n': len(later), 'l': [[k, c] for k, c in later[:40]], 'o': out[:40], 'on': len(out)}
            g.update({k: lab(k) for k in [x[0] for x in later[:40]] + out[:40]})
    for folder, glb, data in ((INDEX, 'DISTRICT_IX', ix), (CITE, 'DISTRICT_CITE', ct)):
        for old in glob.glob(f'{folder}/{KEY}-*.js'):
            os.remove(old)
        for dec, v in data.items():
            if isinstance(v, list):
                v.sort(key=lambda e: (e['d'], e['i']), reverse=True)
            atomic_write(f'{folder}/{KEY}-{dec}.js', f'window.{glb}=window.{glb}||{{}};window.{glb}["{KEY}-{dec}"]={dumps(v)};')
    moved = {i: f"{meta[k]['date'][:4]}/{k}" for i, k in twins.items() if k in info}
    atomic_write(f'{INDEX}/moved-{KEY}.js', f'window.DISTRICT_MOVED=window.DISTRICT_MOVED||{{}};window.DISTRICT_MOVED["{KEY}"]={dumps(moved)};')
    out = {'updated': time.strftime('%Y-%m-%d'), 'courts': {KEY: {
        'name': NAME, 'short': 'District of Columbia', 'bb': 'D.D.C.', 'n': len(meta), 'nc': len(info), 'nap': sum(1 for i in info if ap.get(i)),
        'from': min(meta[i]['date'] for i in info)[:4], 'to': max(meta[i]['date'] for i in info)[:4], 'last': max(meta[i]['date'] for i in info),
        'dec': {k: v for k, v in sorted(years.items())}}}}
    atomic_write('docs/data/district-courts.js', 'window.DISTRICT_COURTS=' + dumps(out) + ';')
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(SHARDS) for f in fs)
    log(f'index: {len(info)} constitutional decisions of {len(meta)} ({n0 - len(meta)} second copies joined), {out["courts"][KEY]["nap"]} with an appeal; reader files {size / 1e6:.0f} MB before compression')


def shard_docs():
    for f in sorted(glob.glob(f'{SHARDS}/{KEY}/*/*.js')):
        s = open(f, encoding='utf-8').read()
        yield os.path.basename(f)[:-3], json.loads(s[s.index(']={') + 2:].rstrip(';'))


# looser than private(): what a person should look at before anything is uploaded
RX_LOOK = [('address', RX_STREET), ('ssn', re.compile(r'\b(?:SSN|[Ss]ocial [Ss]ecurity [Nn]umber)\b[^.]{0,40}\d{3}')), ('digits', re.compile(r'(?<!\d)\d{3}[- ]\d{2}[- ]\d{4}(?!\d)')),
           ('dob', re.compile(r'\b(?:DOB|[Dd]ate of [Bb]irth|born on)\b[^.]{0,20}\d')), ('mail', re.compile(r'[\w.+-]+@[\w-]+\.(?!gov|mil)\w+'))]


def do_scan(show):
    """Lists what is left to read. The Actions log is public, so it prints decision ids and counts only; --show writes the passages to a local file."""
    n, rows = collections.Counter(), []
    for i, d in shard_docs():
        for x in d['ops']:
            for q in x['p'] + [q for f in x.get('fn') or [] for q in f[1]]:
                for k, rx in RX_LOOK:
                    for m in rx.finditer(q[0]):
                        n[k] += 1
                        rows.append(f'{k}\t{i}\t{q[0][max(0, m.start() - 110):m.end() + 60]}'.replace('\n', ' '))
                if private(q[0]):
                    n['STILL PRIVATE'] += 1
                    rows.append(f'PRIVATE\t{i}\t{q[0][:300]}')
    log('scan:', dict(n))
    if show:
        atomic_write(raw('scan.tsv'), '\n'.join(rows))
    if n['STILL PRIVATE']:
        sys.exit('private details are left in the reader files')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for x in ('flag', 'appeals', 'build', 'scan', 'show', 'upload'):
        ap.add_argument('--' + x, action='store_true')
    ap.add_argument('--sample', type=int)
    a = ap.parse_args()
    if a.flag:
        do_flag()
    if a.sample:
        do_sample(a.sample)
    if a.appeals:
        do_appeals()
    if a.build:
        do_build()
    if a.scan:
        do_scan(a.show)
    if a.upload:
        import r2_opinions_sync
        r2_opinions_sync.main(['district'])


if __name__ == '__main__':
    main()
