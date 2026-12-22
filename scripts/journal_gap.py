"""Journal gap list for the more-journals Major Project (PLANS/more-journals.md, appendix "Gap list").

Compares the journals in Westlaw's title list (ops/westlaw-free-sources.csv) with every journal already on the site
(site-data/articles/articles.js, scripts/sources.tsv, scripts/sources_new.tsv) and writes ops/journal-gap.csv: one row per missing
American law review or constitutional-law journal, with its harvest route, licence, a citation-impact measure and a wave.

Kept: general law reviews of American law schools, and specialist journals on constitutional law, public law and policy,
civil rights and liberties, legislation, elections, religion, race and gender equality, criminal procedure and federal
courts. Left out: foreign and international journals, other specialist fields (tax, IP, health, business, environment ...),
online companions of a law review (Forum, Sidebar, En Banc ...), bar journals and Westlaw's combined databases.

Impact: `court_cites`, the number of distinct articles from the journal that the Supreme Court cites (the Court-cited stubs,
`ct-` records with an `x-` journal, which build_court_articles.py makes; the stub's journal key is the Bluebook abbreviation
with spaces and periods removed). `--openalex` adds the OpenAlex source id, works count, h-index and 2-year mean citedness
(`score` averages the Court-citation and h-index percentiles, for reference). Order: Court citations, then h-index.
Waves of about 30 (`WAVE`): wave 1 the most cited, wave 2 the core specialist journals, then the rest in order.

Harvest route: a journal OpenAlex holds well (at least OA_MIN works) is harvested from OpenAlex (`route` openalex), which
both the PC and the cloud sessions can reach; its own repository or site stays in `site_route` for full texts and as the
fallback. Below OA_MIN, the own-site route is the harvest route, and a journal with neither gets `none` until one is found.

Routes, in the order build.ps1 prefers them: `oai` (Digital Commons / bepress OAI-PMH: host and publication set),
`wp` (the journal's WordPress REST API), `openalex` (metadata and abstracts from OpenAlex, CC0; source id). The routes in
ROUTES were checked one by one (Dec 18, 2026); `--openalex` also proposes routes for the rest from where OpenAlex finds
copies (a Digital Commons landing page /<set>/volN/issN/M gives host and set), which need the same check before use.
`--apply N` appends wave N's checked rows to scripts/sources_new.tsv (the chain in README "Additional journals" then
harvests and merges them) and prints the ids to pass to harvest.sh / openalex.sh.

Licence: article metadata (titles, authors, abstracts) is indexed and linked, never re-hosted, as for every other journal;
the journal's own repository or site is the free copy. `licence` records what the journal's site or Westlaw's list says.

Usage (repo root):  python scripts/journal_gap.py [--openalex] [--apply N]
"""
import collections, csv, json, os, re, sys, time, urllib.parse, urllib.request

CSV_IN = 'ops/westlaw-free-sources.csv'
OUT = 'ops/journal-gap.csv'
WAVE = 30
OA_MIN = 100      # OpenAlex works needed to harvest a journal from OpenAlex rather than its own site
# OpenAlex sources the name search misses (checked by hand: the journal's ISSN and works)
OPENALEX_IDS = {'Boston College. Law School. Boston College Law Review': 'S48599909',
                'University of Kansas law review': 'S4210222763',
                'Tulsa law review': 'S2764891088', "Saint Mary's Law Journal": 'S4306530911',
                'Pierce law review': 'S2764862096', 'New York City Law Review': 'S2764546946',
                'Washington and Lee race and ethnic ancestry law journal': 'S2764689073',
                'New York Law School law review': 'S4306521265',
                'Seton Hall legislative journal': 'S5407042570'}    # renamed Seton Hall J. Legis. & Pub. Pol'y (wave 2)
# OpenAlex sources the name search matches wrongly (another journal of the same name): no OpenAlex route
NOT_OPENALEX = {'Administrative law journal'}   # S4210218795 is the Korea Administrative Law and Practice Association's

FOREIGN = re.compile(r"canad|europe|british|\benglish|\bu\.?k\.?\b|cambridge|oxford|melbourne|sydney|austral|zealand|irish|ireland|"
                     r"dublin|edinburgh|scot|india|asia|china|chinese|hong kong|korea|taiwan|japan|osgoode|mcgill|ottawa|queen's|"
                     r"saskatchewan|new brunswick|alberta|manitoba|dalhousie|coventry|law quarterly review|modern law review|german|"
                     r"international|transnational|comparative|global|\bucl\b|warsaw|inter-american|mexico|pacific basin|"
                     r"new europe|statute law review|industrial law journal|ecclesiastical|nordic|african|latin american law|"
                     r"israel|singapore|malaysia|philippine|nigeria|south africa|caribbean|quebec|ontario|victoria|"
                     r"denning|anglo|commonwealth|journal of law and jurisprudence|national journal of constitutional", re.I)
OTHER_FIELD = re.compile(r"\btax|intellectual|patent|copyright|trademark|environment|ecology|climate|carbon|energy|natural resource|"
                         r"\boil\b|mineral|\bwater|land use|ocean|coastal|health|medic|pharma|\bfood|\bdrug|business|corporat|"
                         r"commercial|bankrupt|banking|financ|securities|insurance|real property|property law|\bestate|probate|"
                         r"trusts?\b|family|elder|employment|\blabor|workers|franchise|construction|products liability|\btort|"
                         r"procurement|public contract|\bucc\b|fidelity|entertainment|sports|\bart\b|\barts\b|technology|telecom|"
                         r"communications|computer|cyber|privacy|data security|science|maritime|admiralty|aviation|\bair\b|space|"
                         r"transportation|naval|air force|agricultur|animal|education|negotiation|dispute|arbitration|mediation|"
                         r"clinical|legal writing|legal education|library|accounting|economics|journal of law and|"
                         r"law and medicine|gaming|cannabis|disaster|housing|urban|local government|municipal|animal|"
                         r"veteran|military|journal of legal medicine|law & psychology|psychology|social work|"
                         r"trial|advocacy|litigation|evidence|appellate practice|sustainab|development|dui|"
                         r"journals? and law reviews|newsletter|reporter|digest|bulletin\b", re.I)
COMPANION = re.compile(r"law review\s*(forum|sidebar|en banc|postscript|circuit|bulletin|online|pennumbra|discourse|de novo|"
                       r"headnotes|first impressions|colloquy|e-supplement|supplement|in brief|arguendo|dialogue|"
                       r"third world|blackletter)|forum$|online$|sidebar$|en banc$|colloquy$|headnotes$|"
                       r"first impressions$|postscript$|pennumbra$|discourse$|de novo$|circuit$", re.I)
GENERAL = re.compile(r"law review|law journal|law quarterly|law forum|\bl\.? ?rev", re.I)
SPECIAL = re.compile(r"constitution|civil rights|civil liberties|public law|public policy|politics|legislation|legislative|"
                     r"first amendment|election|supreme court|federal courts|religion|liberty|free speech|bill of rights|"
                     r"separation of powers|federalism|\brace\b|racial|equality|gender|women|black law|latin|la raza|chicano|"
                     r"criminal|crim\b|jurisprudence|public interest|human rights|poverty|disabilit|sexual|lgbt|immigration|"
                     r"administrative law", re.I)

# Checked routes (Dec 18, 2026). id: (route, host, set, licence note, checked from)
ROUTES = {}  # filled below, after the list of checks (see PLANS/duet-journal-gap.md)


def norm(name):
    s = name.lower().replace('&', ' and ').replace('’', "'")
    s = re.sub(r'^.*law school\.\s*', '', s)                       # "Boston College. Law School. Boston College Law Review"
    s = re.sub(r'\b(the|of|and|at)\b', ' ', s)
    s = re.sub(r'\buniversity\b', 'u', s)
    s = re.sub(r"[^a-z0-9]", '', s)
    return s


def bluebook_keys(name):
    """Likely keys of the journal's Bluebook abbreviation, in the form build_court_articles.py uses (lower case, no
    spaces, periods or ampersands)."""
    w = re.sub(r"[.,:]", ' ', name.replace('&', ' & ')).split()
    w = [x for x in w if x.lower() not in ('the', 'of', 'at', '&', 'and')]
    T = {'law': 'l', 'review': 'rev', 'journal': 'j', 'university': 'u', 'quarterly': 'q', 'state': 'st', 'college': 'coll',
         'saint': 'st', 'st': 'st', 'school': 'sch', 'public': 'pub', 'policy': 'poly', 'constitutional': 'const',
         'civil': 'civ', 'rights': 'rts', 'liberties': 'lib', 'legislation': 'legis', 'politics': 'pol', 'criminal': 'crim',
         'american': 'am', 'national': 'natl', 'international': 'intl', 'human': 'hum', 'interdisciplinary': 'interdisc',
         'western': 'w', 'southern': 's', 'northern': 'n', 'eastern': 'e', 'north': 'n', 'south': 's', 'west': 'w',
         'virginia': 'va', 'california': 'cal', 'pennsylvania': 'pa', 'washington': 'wash', 'georgetown': 'geo',
         'george': 'geo', 'tennessee': 'tenn', 'oregon': 'or', 'arizona': 'ariz', 'arkansas': 'ark', 'alabama': 'ala',
         'oklahoma': 'okla', 'nebraska': 'neb', 'kansas': 'kan', 'connecticut': 'conn', 'wisconsin': 'wis',
         'villanova': 'vill', 'temple': 'temp', 'houston': 'hous', 'cincinnati': 'cin', 'pittsburgh': 'pitt',
         'richmond': 'rich', 'baltimore': 'balt', 'mississippi': 'miss', 'montana': 'mont', 'wyoming': 'wyo',
         'dakota': 'd', 'carolina': 'c', 'maine': 'me', 'hawaii': 'haw', 'idaho': 'idaho', 'iowa': 'iowa', 'ohio': 'ohio',
         'tulane': 'tul', 'rutgers': 'rutgers', 'buffalo': 'buff', 'syracuse': 'syracuse', 'hastings': 'hastings',
         'boston': 'b', 'harvard': 'harv', 'stanford': 'stan', 'yale': 'yale', 'columbia': 'colum', 'chicago': 'chi',
         'loyola': 'loy', 'denver': 'denv', 'dayton': 'dayton', 'toledo': 'tol', 'memphis': 'mem', 'detroit': 'det',
         'mercy': 'mercy', 'wake': 'wake', 'forest': 'forest', 'santa': 'santa', 'clara': 'clara', 'diego': 'diego',
         'san': 'san', 'new': 'new', 'york': 'york', 'mexico': 'mex', 'jersey': 'jersey', 'hampshire': 'hampshire',
         'missouri': 'mo', 'kentucky': 'ky', 'louisiana': 'la', 'florida': 'fla', 'georgia': 'ga', 'texas': 'tex',
         'utah': 'utah', 'nevada': 'nev', 'colorado': 'colo', 'minnesota': 'minn', 'michigan': 'mich', 'illinois': 'ill',
         'indiana': 'ind', 'maryland': 'md', 'massachusetts': 'mass', 'delaware': 'del', 'vermont': 'vt',
         'brooklyn': 'brook', 'fordham': 'fordham', 'howard': 'how', 'drake': 'drake', 'creighton': 'creighton',
         'mercer': 'mercer', 'stetson': 'stetson', 'gonzaga': 'gonz', 'seattle': 'seattle', 'pace': 'pace',
         'albany': 'alb', 'akron': 'akron', 'depaul': 'depaul', 'duquesne': 'duq', 'emory': 'emory', 'baylor': 'baylor',
         'catholic': 'cath', 'southwestern': 'sw', 'northwestern': 'nw', 'mason': 'mason', 'cleveland': 'clev',
         'marshall': 'marshall', 'john': 'john', 'thomas': 'thomas', 'jefferson': 'jefferson', 'touro': 'touro',
         'hofstra': 'hofstra', 'suffolk': 'suffolk', 'campbell': 'campbell', 'tulsa': 'tulsa', 'washburn': 'washburn'}
    full = ''.join(x.lower() for x in w)
    abbr = ''.join(T.get(x.lower(), x.lower()) for x in w)
    keys = {full, abbr, re.sub(r'^u', '', abbr)}
    # common spellings: "Geo. Wash. L. Rev.", "B.U. L. Rev.", "Ohio St. L.J.", "U. Pitt. L. Rev."
    keys.add(abbr.replace('universityof', 'u'))
    keys.add(re.sub(r'^u(.*?)lrev$', r'\1lrev', abbr))
    return {k for k in keys if k}


def load_site():
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    names = {j['name'] for j in d['journals'] if not j.get('ext')}
    for f in ('scripts/sources.tsv', 'scripts/sources_new.tsv'):
        for line in open(f, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 5:
                names.add(p[4])
    stubs = collections.Counter(a['j'][2:] for a in d['articles'] if a['id'].startswith('ct-'))
    return names, stubs


SITE_ALIASES = {  # Westlaw title -> site name, where the normalized names differ
    'byu journal public law': 'BYU Journal of Public Law', 'brigham young u law review': 'BYU Law Review',
    'u chicago law review': 'University of Chicago Law Review', 'new york u law review': 'NYU Law Review',
    'u illinois law review': 'University of Illinois Law Review',
    'duke j constitutional law public policy': 'Duke Journal of Constitutional Law & Public Policy',
    'law inequality': 'Minnesota Journal of Law & Inequality',
}


def candidates():
    rows = [r for r in csv.DictReader(open(CSV_IN, encoding='utf-8')) if 'journal' in r['free_source_or_reason'].lower()]
    out, seen = [], set()
    for r in rows:
        t = r['title'].strip()
        if FOREIGN.search(t) or COMPANION.search(t):
            continue
        special = bool(SPECIAL.search(t)) or r['likely_constitutional'] == '1'
        general = bool(GENERAL.search(t))
        if OTHER_FIELD.search(t) and not (special and re.search(r'constitution|civil rights|civil liberties|public law', t, re.I)):
            continue
        if not (special or general):
            continue
        if re.search(r'guide|procedure in federal court|preview of united states|civil rights journal$|^human rights$', t, re.I):
            continue                                                   # books, newsletters and the like in Westlaw's list
        k = norm(t)
        if k in seen:
            continue
        seen.add(k)
        out.append(dict(title=t, kind='specialist' if special else 'general', westlaw=r['verdict'],
                        coverage=r['westlaw_coverage']))
    return out


def openalex(name):
    q = urllib.parse.urlencode({'search': name, 'per_page': 5, 'select': 'id,display_name,summary_stats,works_count,'
                                'cited_by_count,homepage_url,type,country_code'})
    key = os.environ.get('OPENALEX_KEY', '')
    url = f'https://api.openalex.org/sources?{q}' + (f'&api_key={key}' if key else '')
    for n in range(3):
        try:
            r = json.load(urllib.request.urlopen(url, timeout=60))['results']
            break
        except Exception:
            time.sleep(3 + 5 * n)
    else:
        return None
    want = norm(name)
    for s in r:
        if norm(s['display_name']) == want or norm(re.sub(r'^the ', '', s['display_name'], flags=re.I)) == want:
            return s
    return None


def display_name(title):
    """Westlaw's title as the site shows journal names: "Boston College. Law School. Boston College Law Review" ->
    "Boston College Law Review", "The George Washington law review" -> "George Washington Law Review"."""
    if title in NAMES:
        return NAMES[title]
    t = re.sub(r'^The\s+', '', re.sub(r'^.*Law School\.\s*', '', title))
    small = {'of', 'and', 'on', 'for', 'the', 'in', 'at', '&'}
    words = [w if (i and w.lower() in small) or w[:1].isupper() else w[:1].upper() + w[1:] for i, w in enumerate(t.split())]
    return ' '.join(words).replace('Depaul', 'DePaul')


# Names for journals whose Westlaw title is an old or partial one, or covers successive titles in the repository
NAMES = {
    'McGeorge law review': 'McGeorge Law Review / University of the Pacific Law Review',
    'The John Marshall law review': 'John Marshall Law Review / UIC Law Review',
    'Denver University law review': 'Denver Law Review', 'UMKC law review': 'UMKC Law Review',
    'Widener law journal': 'Widener Commonwealth Law Review',
    'William & Mary journal of women and the law': 'William & Mary Journal of Race, Gender, and Social Justice',
    "Hastings women's law journal": "Hastings Women's Law Journal", "UCLA women's law journal": "UCLA Women's Law Journal",
    'William Mitchell law review': 'William Mitchell Law Review / Mitchell Hamline Law Review',
    'Loyola University of Chicago law journal': 'Loyola University Chicago Law Journal',
    'New York Law School journal of human rights': 'NYLS Journal of Human Rights',
    'North Carolina Central law journal': 'North Carolina Central Law Review',
    "Cardozo women's law journal": 'Cardozo Journal of Equal Rights & Social Justice',
    "The Buffalo women's law journal": 'Buffalo Journal of Gender, Law & Social Policy',
    'Washington and Lee race and ethnic ancestry law journal': 'Washington and Lee Journal of Civil Rights and Social Justice',
    'New York City Law Review': 'CUNY Law Review', 'New York Law School law review': 'New York Law School Law Review',
    'Pierce law review': 'University of New Hampshire Law Review', "Saint Mary's Law Journal": "St. Mary's Law Journal",
    'Texas Wesleyan law review': 'Texas Wesleyan Law Review',
    'The University of the District of Columbia law review': 'University of the District of Columbia Law Review',
    'Constitutional law journal': 'Seton Hall Constitutional Law Journal',
    'Florida A & M University law review': 'Florida A&M University Law Review',
}


def openalex_id(sid):
    key = os.environ.get('OPENALEX_KEY', '')
    try:
        return json.load(urllib.request.urlopen(f'https://api.openalex.org/sources/{sid}' + (f'?api_key={key}' if key else ''),
                                                timeout=60))
    except Exception:
        return None


def dc_route(src_id):
    """Propose (host, set) from where OpenAlex finds copies of the journal's works: a Digital Commons landing page
    https://<host>/<set>/volN/issN/M. Needs the usual check (OAI ListRecords for publication:<set>) before use."""
    url = (f'https://api.openalex.org/works?filter=primary_location.source.id:{src_id}&per_page=50&select=locations'
           + (f'&api_key={os.environ["OPENALEX_KEY"]}' if os.environ.get('OPENALEX_KEY') else ''))
    try:
        res = json.load(urllib.request.urlopen(url, timeout=60))['results']
    except Exception:
        return None
    c = collections.Counter()
    for w in res:
        for loc in w.get('locations') or []:
            m = re.match(r'https?://([^/]+)/([a-z_0-9]+)/vol\d+/iss\d+/\d+', loc.get('landing_page_url') or '')
            if m:
                c[(m.group(1), m.group(2))] += 1
    return c.most_common(1)[0][0] if c else None


def main():
    names, stubs = load_site()
    site = {norm(n) for n in names}
    site |= {norm(v) for v in SITE_ALIASES.values()}
    alias = {re.sub(r'[^a-z0-9]', '', k): v for k, v in SITE_ALIASES.items()}
    old = {r['title']: r for r in csv.DictReader(open(OUT, encoding='utf-8'))} if os.path.exists(OUT) else {}
    rows = []
    for c in candidates():
        k = norm(c['title'])
        if (k in site or k in alias or norm(re.sub(r'^the ', '', c['title'], flags=re.I)) in site) and c['title'] not in old:
            continue      # already indexed; journals listed in an earlier run stay, so the waves keep their members
        keys = bluebook_keys(c['title']) | set(EXTRA_KEYS.get(c['title'], []))
        c['court_cites'] = sum(stubs[x] for x in keys if x in stubs)
        c['court_keys'] = ' '.join(sorted(x for x in keys if stubs.get(x)))
        prev = old.get(c['title'], {})
        c['old_rank'] = int(prev['rank']) if prev.get('rank') else None
        for f in ('openalex_id', 'openalex_works', 'h_index', 'mean_citedness', 'proposed_route'):
            c[f] = '' if c['title'] in NOT_OPENALEX else prev.get(f, '')
        c['old_wave'] = prev.get('wave', '')
        rows.append(c)
    rows = [r for r in rows if r['title'] not in DROP]

    if '--openalex' in sys.argv:
        # --wave N: look up only the journals of wave N in the last list (keeps the other rows' figures, so waves already
        # applied do not move when OpenAlex's h-index changes)
        only = sys.argv[sys.argv.index('--wave') + 1] if '--wave' in sys.argv else None
        for r in rows:
            if only and str(r['old_wave']) != only:
                continue
            if r['title'] in NOT_OPENALEX:
                continue
            s = openalex_id(OPENALEX_IDS[r['title']]) if r['title'] in OPENALEX_IDS else openalex(r['title'])
            if s:
                r['openalex_id'] = s['id'].rsplit('/', 1)[-1]
                r['openalex_works'] = s.get('works_count', '')
                r['h_index'] = (s.get('summary_stats') or {}).get('h_index', '')
                r['mean_citedness'] = round((s.get('summary_stats') or {}).get('2yr_mean_citedness') or 0, 3)
                if r['title'] not in ROUTES:
                    p = dc_route(r['openalex_id'])
                    r['proposed_route'] = f'oai {p[0]} {p[1]}' if p else ''
            time.sleep(0.3)

    def pct(vals):
        order = sorted(vals)
        return lambda v: (order.index(v) + order.count(v) / 2) / len(order)
    cc = pct([r['court_cites'] for r in rows])
    hs = [float(r['h_index']) for r in rows if str(r['h_index']).strip()]
    hp = pct(hs) if hs else None
    for r in rows:
        r['score'] = cc(r['court_cites'])
        if hp and str(r['h_index']).strip():
            r['score'] = (r['score'] + hp(float(r['h_index']))) / 2
    # Court citations decide the order (they are the measure the owner asked for: high impact on constitutional law);
    # OpenAlex h-index breaks ties, which matters most among the many journals the Court has never cited.
    hf = lambda r: float(r['h_index']) if str(r['h_index']).strip() else -1
    rows.sort(key=lambda r: (-r['court_cites'], -hf(r), r['kind'] != 'specialist', r['title'].lower()))
    first = rows[:WAVE]                                              # wave 1: the most cited, of any kind
    core = [r for r in rows[WAVE:] if r['kind'] == 'specialist' and CORE.search(r['title'])][:WAVE]
    rest = [r for r in rows[WAVE:] if r not in core]
    rows = first + core + rest
    for i, r in enumerate(rows):
        r['wave'] = 1 if i < len(first) else 2 if i < len(first) + len(core) else (i - len(first) - len(core)) // WAVE + 3
    # Stable waves: once a list exists, every journal keeps its rank and wave (a wave may already be harvested, and the
    # journals it added to sources_new.tsv would otherwise drop out and shift every later wave). Journals new to the list
    # go after the last wave, in the order above.
    if any(r['old_rank'] for r in rows):
        kept = sorted((r for r in rows if r['old_rank']), key=lambda r: r['old_rank'])
        for r in kept:
            r['wave'] = int(old[r['title']]['wave'])
        fresh = [r for r in rows if not r['old_rank']]
        last = max(r['wave'] for r in kept)
        for i, r in enumerate(fresh):
            r['wave'] = last + 1 + i // WAVE
        rows = kept + fresh
    for i, r in enumerate(rows):
        r['rank'] = i + 1
        rt = ROUTES.get(r['title'])
        if rt:
            r.update(id=rt[0], route=rt[1], host=rt[2], set=rt[3], licence=rt[4], checked=rt[5])
            site = f'{rt[1]} {rt[2]} {rt[3]}'.strip() if rt[1] in ('oai', 'wp') else f'own site {rt[2]} (no OAI or WordPress)'
            works = int(r.get('openalex_works') or 0)
            if works >= OA_MIN and r['openalex_id'] and r['title'] not in OWN_SITE:
                r.update(route='openalex', set=r['openalex_id'], site_route=site)
            elif rt[1] == 'openalex':      # OpenAlex holds too little and the own site has no route the scripts can harvest
                r.update(route='none', site_route=site)
            else:
                r['site_route'] = site
        else:
            r.update(id='', route='', host='', set='', checked='', site_route='',
                     licence='index and link only (in-copyright journal; free copy on the journal\'s own site)')
        r['score'] = round(r['score'], 3)
    fields = ['rank', 'wave', 'title', 'kind', 'court_cites', 'h_index', 'mean_citedness', 'score', 'id', 'route', 'host',
              'set', 'site_route', 'licence', 'checked', 'openalex_id', 'openalex_works', 'proposed_route', 'court_keys',
              'westlaw', 'coverage']
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    by = collections.Counter(r['wave'] for r in rows)
    print(f'{len(rows)} missing journals ({sum(r["kind"] == "specialist" for r in rows)} specialist); waves: '
          + ', '.join(f'{k}: {v}' for k, v in sorted(by.items())))
    print(f'routes checked: {sum(1 for r in rows if r["route"] in ("oai", "wp", "openalex"))}; '
          f'no harvestable route: {sum(1 for r in rows if r["route"] == "none")}')

    if '--apply' in sys.argv:
        n = int(sys.argv[sys.argv.index('--apply') + 1])
        have = {l.split('\t')[0] for l in open('scripts/sources_new.tsv', encoding='utf-8') if l.strip()}
        add = [r for r in rows if r['wave'] == n and r['route'] in ('oai', 'wp', 'openalex') and r['id'] not in have]
        wait = [r for r in add if r['route'] == 'openalex' and not r['set'].startswith('S')]
        add = [r for r in add if r not in wait]                 # an OpenAlex route needs its S-id: run with --openalex
        with open('scripts/sources_new.tsv', 'a', encoding='utf-8', newline='\n') as f:
            for r in add:
                host, sid = r['host'], r['set']
                f.write('\t'.join([r['id'], r['route'], host, sid, display_name(r['title'])]) + '\n')
        print(f'appended {len(add)} journals to scripts/sources_new.tsv')
        if wait:
            print(f'{len(wait)} OpenAlex-route journals wait for their S-id (rerun with --openalex --apply {n}):',
                  ' '.join(r['id'] for r in wait))
        print('harvest.sh ids:', ' '.join(r['id'] for r in add if r['route'] != 'openalex'))
        print('openalex ids:  ', ' '.join(r['id'] for r in add if r['route'] == 'openalex'))


# Court-cited stub keys that bluebook_keys() does not produce (older titles and other spellings)
EXTRA_KEYS = {
    'U.C. Davis law review': ['ucdlrev'], 'Temple law review': ['templq', 'templelq', 'templrev'],
    'Buffalo law review': ['buffalolrev', 'bufflrev'], 'Houston law review': ['houstonlrev', 'houslrev'],
    'Oregon law review': ['orelrev'], 'Boston College. Law School. Boston College Law Review': ['bostoncollegelrev', 'bclrev'],
    'Tulane law review': ['tulanelrev', 'tullrev'], 'Cleveland State law review': ['clevstlrev', 'clevestlrev'],
    'University of Pittsburgh law review': ['upittlrev', 'uofpittlrev'], 'University of Cincinnati law review': ['ucinlrev', 'uofcinlrev'],
    'Albany Law Review': ['albanylrev'], 'Denver University law review': ['denverulrev'], 'Loyola Law Review': ['loyolalrev'],
    'Loyola University of Chicago law journal': ['loyolauchilj'], 'Tulsa law review': ['tulsalrev', 'tulsalj'],
    'Penn State law review': ['dicklrev', 'pennstlrev'], 'Wyoming law review': ['wyolj', 'wyolrev'],
    'Ohio State law journal': ['ohiostlj', 'ohiostatelj'], 'Administrative Law Review': ['adminlrev', 'adlrev'],
    'American Criminal Law Review': ['amcrimlrev', 'amcrimlq'], 'Washington University law review': ['washulrev', 'washulq'],
    'Columbia human rights law review': ['columhumrtslrev', 'columhumanrightslrev'],
    'Saint Louis University law journal': ['stlouisulj'], 'University of Detroit Mercy law review': ['udetmercylrev', 'udetlj'],
    'Rutgers law journal': ['rutgerslj'], 'The John Marshall law review': ['johnmarshalllrev'],
    'Loyola University of Chicago law journal ': ['loyolauchilj'], 'Arizona law review': ['arizlrev'],
}
# Westlaw titles that are not American law journals, are newsletters or reporters, duplicate another row, or are online
# companions the filters above miss
DROP = {
    'University of Toronto Law Journal', 'University of Toronto Faculty of Law Review', 'University of Queensland Law Journal',
    'Indigenous law journal at the University of Toronto, Faculty of Law', 'Yonsei Law Journal', 'Criminal law review',
    'The Journal of Criminal Law', "Tottel's journal of immigration asylum and nationality law", 'Criminal justice and behavior',
    'Journal of criminal justice', 'THE CRIMINAL LAWYER', 'Annual review of criminal law', 'Corrections caselaw quarterly',
    'Disability law report', 'American Bar Association Disability Law Texts, Combined', 'In the public interest',
    'Human Rights Quarterly', 'Harvard human rights journal', 'Buffalo human rights law review',
    'Intercultural human rights law review', 'Interdisciplinary journal of human rights law', 'Law & ethics of human rights',
    'Criminology & Public Policy', 'Loyola consumer law review', 'Public land & resources law review', 'Wisconsin Law Journal',
    'Utah Law Review OnLaw', 'Maryland Law Review Endnotes', 'Southern Region Black Law Students Association Law Journal',
    'Harvard blackletter law journal', 'Massachusetts law review', 'Midwest Law Journal', 'Lincoln law review',
    'The Public interest law review', 'Detroit College of Law at Michigan State University law review',
}
# The core constitutional-law specialist journals: their whole output is in scope, while a general law review's is about a
# third, and the Court's citations undercount young specialist journals. They make up the wave after the most-cited one.
CORE = re.compile(r"constitution|public law|public policy|legislation|legislative|law (and|&) politics|first amendment|"
                  r"federal courts|supreme court|civil rights|civil liberties|jurisprudence|administrative law", re.I)

# Wave 1 routes, each checked by a web search on 2026-12-18 (the cloud session could not open the hosts themselves, so the
# PC confirms each one on its first harvest; a 403, login or bot check there means drop the journal and say so).
# oai = Digital Commons OAI at host, set; wp = WordPress REST at host; openalex = metadata from OpenAlex (the S-id comes
# from --openalex), used where the journal's own archive is not Digital Commons or WordPress (DSpace, OJS, Janeway,
# Scholastica, PubPub or a hand-made site).
_C = '2026-12-18 web search'
_LIC = 'index and link only; free copy on '
for _t, _id, _route, _host, _set in [
    ('The George Washington law review', 'gwlr', 'wp', 'www.gwlr.org', 'posts'),
    ('Iowa Law Review', 'iowalr', 'openalex', 'ilr.law.uiowa.edu', ''),
    ('Boston University Law Review', 'bulr', 'oai', 'scholarship.law.bu.edu', 'bulawreview'),
    ('Arizona law review', 'arizlr', 'openalex', 'journals.librarypublishing.arizona.edu/arizlrev', ''),
    ('American Criminal Law Review', 'amcrimlr', 'openalex', 'www.law.georgetown.edu/american-criminal-law-review', ''),
    ('Ohio State law journal', 'oslj', 'openalex', 'kb.osu.edu', ''),
    ('Hastings law journal', 'hastlj', 'oai', 'repository.uclawsf.edu', 'hastings_law_journal'),
    ('Tulane law review', 'tulr', 'openalex', 'www.tulanelawreview.org', ''),
    ('Administrative Law Review', 'adminlr', 'oai', 'digitalcommons.wcl.american.edu', 'alr'),
    ('University of Cincinnati law review', 'cinlr', 'oai', 'scholarship.law.uc.edu', 'uclr'),
    ('U.C. Davis law review', 'ucdlr', 'openalex', 'lawreview.law.ucdavis.edu', ''),
    ('University of Pittsburgh law review', 'pittlr', 'openalex', 'lawreview.law.pitt.edu', ''),
    ('Buffalo law review', 'buflr', 'oai', 'digitalcommons.law.buffalo.edu', 'buffalolawreview'),
    ('Depaul law review', 'depaullr', 'oai', 'via.library.depaul.edu', 'law-review'),
    ('Oregon law review', 'orlr', 'openalex', 'scholarsbank.uoregon.edu', ''),
    ('Temple law review', 'templr', 'wp', 'www.templelawreview.org', 'posts'),
    ('Rutgers law review', 'rutgerslr', 'openalex', 'rutgerslawreview.com', ''),
    ('Nebraska law review', 'neblr', 'oai', 'digitalcommons.unl.edu', 'nlr'),
    ('Boston College. Law School. Boston College Law Review', 'bclr', 'oai', 'lawdigitalcommons.bc.edu', 'bclr'),
    ('Villanova law review', 'villlr', 'oai', 'digitalcommons.law.villanova.edu', 'vlr'),
    ('Houston law review', 'houslr', 'openalex', 'houstonlawreview.org', ''),
    ('Wake Forest law review', 'wflr', 'openalex', 'www.wakeforestlawreview.com', ''),
    ('Wayne law review', 'waynelr', 'wp', 'waynelawreview.org', 'posts'),
    ('Alabama law review', 'alalr', 'oai', 'scholarship.law.ua.edu', 'ualaw_alr'),
    ('Arkansas law review', 'arklr', 'oai', 'scholarworks.uark.edu', 'alr'),
    ('University of Kansas law review', 'kanlr', 'wp', 'kansaslawreview.ku.edu', 'posts'),
    ('West Virginia law review', 'wvlr', 'oai', 'researchrepository.wvu.edu', 'wvlr'),
    ('Albany Law Review', 'alblr', 'openalex', 'albanylawreview.org', ''),
    ('Connecticut law review', 'connlr', 'oai', 'digitalcommons.lib.uconn.edu', 'law_review'),
    ('Howard law journal', 'howlj', 'openalex', 'library.law.howard.edu', ''),
    ('Tennessee law review', 'tennlr', 'openalex', 'tennesseelawreview.org', ''),
]:
    ROUTES[_t] = (_id, _route, _host, _set, _LIC + _host, _C)

# Wave 2 routes (the core specialist journals), checked 2026-12-19: Digital Commons sets from OpenAlex's landing pages
# (journal_gap.py --openalex) or a web search showing the repository's /<set>/volN pages; WordPress sites from a web search
# showing ?p= or /YYYY/MM/DD/ post addresses. The cloud could not open these hosts (nor web.archive.org), so the PC confirms
# each on its first harvest; a 403, login or bot check there means drop the journal and say so. Journals with neither,
# and fewer than OA_MIN OpenAlex works, get no route (own site only, listed for a site scraper later).
_C2 = '2026-12-19 OpenAlex landing pages / web search'
for _t, _id, _route, _host, _set in [
    ('Constitutional law journal', 'conlj', 'openalex', 'unknown (Seton Hall Constitutional Law Journal, 1990-2001?)', ''),
    ('The American journal of jurisprudence', 'ajj', 'oai', 'scholarship.law.nd.edu', 'ajj'),
    ('Supreme Court Economic Review', 'scer', 'openalex', 'www.journals.uchicago.edu/toc/scer', ''),
    ('University of Pennsylvania journal of constitutional law', 'pajcl', 'oai', 'scholarship.law.upenn.edu', 'jcl'),
    ('Saint Louis University public law review', 'slupl', 'oai', 'scholarship.law.slu.edu', 'plr'),
    ('Texas Journal on Civil Liberties & Civil Rights', 'txjclcr', 'openalex', 'www.utexas.edu/law/journals/tjclcr', ''),
    ('Washington University jurisprudence review', 'wujur', 'oai', 'openscholarship.wustl.edu', 'law_jurisprudence'),
    ('Texas Review of Law & Politics', 'trolp', 'openalex', 'trolp.org', ''),
    ('University of St. Thomas Journal of Law & Public Policy', 'stjlpp', 'oai', 'ir.stthomas.edu', 'ustjlpp'),
    ('First Amendment Law Review', 'falr', 'oai', 'scholarship.law.unc.edu', 'falr'),
    ('Harvard journal on legislation', 'hjl', 'wp', 'journals.law.harvard.edu/jol', 'posts'),
    ('Stanford Journal of Civil Rights & Civil Liberties', 'sjcrcl', 'openalex', 'unknown (Stanford Law School)', ''),
    ('Administrative law journal', 'adlj', 'openalex', 'unknown (Administrative Law Journal of the American University)', ''),
    ('The Journal of law & politics', 'jlpol', 'openalex', 'www.lawandpolitics.org', ''),
    ('Journal of the National Association of Administrative Law Judges', 'naalj', 'oai', 'digitalcommons.pepperdine.edu', 'naalj'),
    ('George Mason University civil rights law journal', 'gmucrlj', 'openalex', 'www.law.gmu.edu/gmucrlj', ''),
    ('Seton Hall legislative journal', 'shlj', 'oai', 'scholarship.shu.edu', 'shlj'),
    ('New York University journal of legislation and public policy', 'nyujlpp', 'wp', 'nyujlpp.org', 'posts'),
    ('Alabama civil rights & civil liberties law review', 'acrcl', 'oai', 'scholarship.law.ua.edu', 'ualaw_acrcl'),
    ('Cardozo public law, policy, and ethics journal', 'cplpej', 'oai', 'larc.cardozo.yu.edu', 'cplpej'),
    ('Cato Supreme Court review', 'catoscr', 'openalex', 'www.cato.org/supreme-court-review', ''),
    ('Hamline journal of public law', 'hamjpl', 'oai', 'digitalcommons.hamline.edu', 'jplp'),
    ('Mid-Atlantic Journal on Law and Public Policy', 'majlpp', 'openalex', 'unknown', ''),
    ('Syracuse Journal of Legislation and Policy', 'syrjlp', 'openalex', 'unknown (Syracuse University College of Law)', ''),
    ('Temple political & civil rights law review', 'tpcrlr', 'openalex', 'unknown (Temple University Beasley School of Law)', ''),
    ('Texas administrative law journal', 'txadlj', 'openalex', 'unknown', ''),
    ('The federal courts law review', 'fclr', 'wp', 'www.fclr.org', 'posts'),
    ('The Georgetown journal of law & public policy', 'gjlpp', 'wp', 'www.law.georgetown.edu/public-policy-journal', 'posts'),
    ('The Kansas journal of law & public policy', 'kjlpp', 'wp', 'lawjournal.ku.edu', 'posts'),
]:
    ROUTES[_t] = (_id, _route, _host, _set, _LIC + _host, _C2)

# Waves 3 to 8 (checked 2026-12-22 from a cloud session that can open the repositories): every `oai` row answered
# ListRecords for its set, so the journal's own repository is the harvest route whatever OpenAlex holds (it covers the
# whole run, with subjects and PDFs; OpenAlex then only supplies citation counts, scripts/journal_harvest.py). Several sets
# joined by commas are one journal under successive titles whose volume numbers run on (merge_new.py's year check needs
# that); a predecessor with its own numbering is a journal of its own (dicklr, lwlr, wyolj, tamulr, antiochlj in sources_new.tsv). `openalex` rows have no repository that answers scripts.
_C3 = '2026-12-22 OAI ListRecords'
OWN_SITE = set()          # titles whose own repository beats OpenAlex
for _t, _id, _route, _host, _set in [
    # wave 3
    ('San Diego law review', 'sdlr', 'oai', 'digital.sandiego.edu', 'sdlr'),
    ('University of Richmond law review', 'urichlr', 'oai', 'scholarship.richmond.edu', 'lawreview'),
    ('Oklahoma law review', 'oklr', 'oai', 'digitalcommons.law.ou.edu', 'olr'),
    ('Penn State law review', 'pslr', 'oai', 'insight.dickinsonlaw.psu.edu', 'pslr'),
    ('Tulsa law review', 'tulsalr', 'oai', 'digitalcommons.law.utulsa.edu', 'tlr'),
    ('Cleveland State law review', 'clevlr', 'oai', 'engagedscholarship.csuohio.edu', 'clevstlrev'),
    ('South Carolina law review', 'sclr', 'oai', 'scholarcommons.sc.edu', 'sclr'),
    ('Saint Louis University law journal', 'slulj', 'oai', 'scholarship.law.slu.edu', 'lj'),
    ('Mercer law review', 'mercerlr', 'oai', 'digitalcommons.law.mercer.edu', 'jour_mlr'),
    ('Wyoming law review', 'wyolr', 'oai', 'scholarship.law.uwyo.edu', 'wlr'),
    ('South Dakota Law Review', 'sdaklr', 'oai', 'red.library.usd.edu', 'sdlrev'),
    ('Denver University law review', 'denvlr', 'oai', 'digitalcommons.du.edu', 'dlr'),
    ('Campbell law review', 'camplr', 'oai', 'scholarship.law.campbell.edu', 'clr'),
    ('UMKC law review', 'umkclr', 'oai', 'irlaw.umkc.edu', 'lawreview'),
    ('Lewis & Clark law review', 'lclr', 'oai', 'lawcommons.lclark.edu', 'lclr'),
    ('Loyola University of Chicago law journal', 'luclj', 'oai', 'lawecommons.luc.edu', 'luclj'),
    ('University of St. Thomas law journal', 'ustlj', 'openalex', 'researchonline.stthomas.edu', ''),
    # wave 4
    ('Akron law review', 'akronlr', 'oai', 'ideaexchange.uakron.edu', 'akronlawreview'),
    ('McGeorge law review', 'mcgeorgelr', 'oai', 'scholarlycommons.pacific.edu', 'mlr,uoplawreview'),
    ('The John Marshall law review', 'jmarlr', 'oai', 'repository.law.uic.edu', 'lawreview'),
    ('Montana law review', 'montlr', 'oai', 'scholarworks.umt.edu', 'mlr'),
    ('Seattle University law review', 'seattlelr', 'oai', 'digitalcommons.law.seattleu.edu', 'sulr'),
    ('Santa Clara law review', 'sclaralr', 'oai', 'digitalcommons.law.scu.edu', 'lawreview'),
    ('Maine law review', 'mainelr', 'oai', 'digitalcommons.mainelaw.maine.edu', 'mlr'),
    ('Idaho law review', 'idaholr', 'oai', 'digitalcommons.law.uidaho.edu', 'idaho-law-review'),
    ('University of Baltimore law review', 'baltlr', 'oai', 'scholarworks.law.ubalt.edu', 'ublr'),
    ('Pace law review', 'pacelr', 'oai', 'digitalcommons.pace.edu', 'plr'),
    ('Nevada law journal', 'nevlj', 'oai', 'scholars.law.unlv.edu', 'nlj'),
    ('Georgia State University law review', 'gastlr', 'oai', 'readingroom.law.gsu.edu', 'gsulr'),
    ('Chapman Law Review', 'chaplr', 'oai', 'digitalcommons.chapman.edu', 'chapman-law-review'),
    ('University of Arkansas at Little Rock law review', 'ualrlr', 'oai', 'research.ualr.edu', 'bowen_lawreview'),
    ('Wisconsin law review', 'wislr', 'openalex', 'wlr.law.wisc.edu', ''),
    ('Nova law review', 'novalr', 'oai', 'nsuworks.nova.edu', 'nlr'),
    # wave 5
    ('Southern Illinois University law journal', 'siulj', 'oai', 'opensiuc.lib.siu.edu', 'siulj'),
    ('Widener law journal', 'widlj', 'oai', 'cwldc.widener.edu', 'wclr'),
    ('Chicago-Kent law review', 'cklr', 'oai', 'scholarship.kentlaw.iit.edu', 'cklawreview'),
    ('Washington University law review', 'washulr', 'oai', 'repository.library.washu.edu', 'law_lawreview'),
    ('FIU Law Review', 'fiulr', 'oai', 'ecollections.law.fiu.edu', 'lawreview'),
    ('Duke Journal of Gender Law and Policy', 'djglp', 'oai', 'scholarship.law.duke.edu', 'djglp'),
    ('Michigan Journal of Gender & Law', 'mjgl', 'oai', 'repository.law.umich.edu', 'mjgl'),
    ('The American University Journal of Gender, Social Policy & the Law', 'jgspl', 'oai', 'digitalcommons.wcl.american.edu', 'jgspl'),
    ('William & Mary journal of women and the law', 'wmjowl', 'oai', 'scholarship.law.wm.edu', 'wmjowl'),
    ('Boston College Third World law journal', 'bctwlj', 'openalex', 'lira.bc.edu', ''),
    ("Hastings women's law journal", 'hwlj', 'oai', 'repository.uclawsf.edu', 'hwlj'),
    ("UCLA women's law journal", 'uclawlj', 'openalex', 'escholarship.org', ''),
    ('Valparaiso University law review', 'valpolr', 'oai', 'scholar.valpo.edu', 'vulr'),
    ('Columbia Journal of Gender and Law', 'cjgl', 'openalex', 'journals.library.columbia.edu', ''),
    ("St. John's Law Review", 'stjohnlr', 'oai', 'scholarship.law.stjohns.edu', 'lawreview'),
    ('University of San Francisco law review', 'usflr', 'oai', 'repository.usfca.edu', 'usflawreview'),
    ('William Mitchell law review', 'wmitlr', 'oai', 'open.mitchellhamline.edu', 'wmlr,mhlr'),
    ('Golden Gate University Law Review', 'ggulr', 'openalex', 'digitalcommons.law.ggu.edu', ''),
    ('North Dakota law review', 'ndaklr', 'oai', 'commons.und.edu', 'ndlr'),
    ('California western law review', 'calwlr', 'oai', 'scholarlycommons.law.cwsl.edu', 'cwlr'),
    ('Duquesne law review', 'duqlr', 'oai', 'dsc.duq.edu', 'dlr'),
    ('University of Maryland law journal of race, religion, gender, and class', 'rrgc', 'oai', 'digitalcommons.law.umaryland.edu', 'rrgc'),
    ('Touro law review', 'tourolr', 'oai', 'digitalcommons.tourolaw.edu', 'lawreview'),
    # wave 6
    ('Columbia journal of race and law', 'cjrl', 'openalex', 'journals.library.columbia.edu', ''),
    ('Roger Williams University law review', 'rwulr', 'oai', 'docs.rwu.edu', 'rwu_LR'),
    ('Hastings race and poverty law journal', 'hrplj', 'oai', 'repository.uclawsf.edu', 'hastings_race_poverty_law_journal'),
    ('Berkeley Journal of Criminal Law', 'bjcl', 'openalex', 'lawcat.berkeley.edu', ''),
    ('Western New England law review', 'wnelr', 'oai', 'digitalcommons.wne.edu', 'lawreview'),
    ('Alaska Law Review', 'aklr', 'oai', 'scholarship.law.duke.edu', 'alr'),
    ('National Black Law Journal', 'nblj', 'openalex', 'escholarship.org', ''),
    ('Florida A & M University law review', 'famulr', 'oai', 'commons.law.famu.edu', 'famulawreview'),
    ('UMass Law Review', 'umasslr', 'openalex', 'scholarship.law.umassd.edu', ''),
    ('St. Thomas Law Review', 'stthlr', 'oai', 'scholarship.stu.edu', 'stlr'),
    ('The University of Memphis Law Review', 'memlr', 'oai', 'digitalcommons.memphis.edu', 'um-law-review'),
    ('Barry Law Review', 'barrylr', 'oai', 'lawpublications.barry.edu', 'barrylrev'),
    ('Hamline law review', 'hamlr', 'oai', 'digitalcommons.hamline.edu', 'hlr'),
    ('Liberty University law review', 'liblr', 'oai', 'digitalcommons.liberty.edu', 'lu_law_review'),
    ('Mississippi College law review', 'mclr', 'oai', 'dc.law.mc.edu', 'lawreview'),
    ('Ohio Northern University law review', 'onulr', 'oai', 'digitalcommons.onu.edu', 'onu_law_review'),
    ('Northern Illinois University law review', 'niulr', 'oai', 'huskiecommons.lib.niu.edu', 'niulr'),
    # wave 7
    ('New York Law School journal of human rights', 'nylsjhr', 'oai', 'digitalcommons.nyls.edu', 'journal_of_human_rights'),
    ('North Carolina Central law journal', 'nccelr', 'oai', 'archives.law.nccu.edu', 'ncclr'),
    ('University of Dayton law review', 'daylr', 'oai', 'ecommons.udayton.edu', 'udlr'),
    ("Cardozo women's law journal", 'cardwlj', 'oai', 'larc.cardozo.yu.edu', 'cardozoersj'),
    ("The Buffalo women's law journal", 'bufwlj', 'oai', 'digitalcommons.law.buffalo.edu', 'bwlj,circles,bjglsp'),
    ('Washington and Lee race and ethnic ancestry law journal', 'wlcrsj', 'oai', 'scholarlycommons.law.wlu.edu', 'crsj'),
    ('New York City Law Review', 'cunylr', 'oai', 'academicworks.cuny.edu', 'clr'),
    ('New York Law School law review', 'nylslr', 'oai', 'digitalcommons.nyls.edu', 'nyls_law_review'),
    # wave 8
    ('Pierce law review', 'unhlr', 'oai', 'scholars.unh.edu', 'unh_lr'),
    ("Saint Mary's Law Journal", 'stmarylj', 'oai', 'commons.stmarytx.edu', 'thestmaryslawjournal'),
    ('Texas Wesleyan law review', 'txweslr', 'oai', 'scholarship.law.tamu.edu', 'txwes-lr'),
    ('The University of the District of Columbia law review', 'udclr', 'oai', 'digitalcommons.law.udc.edu', 'udclr'),
    # earlier waves' journals that had no route until the repositories could be opened
    ('Constitutional law journal', 'conlj', 'oai', 'scholarship.shu.edu', 'con_law'),
    ('Tennessee law review', 'tennlr', 'oai', 'ir.law.utk.edu', 'tennesseelawreview'),
]:
    ROUTES[_t] = (_id, _route, _host, _set, _LIC + _host, _C3)
    if _route == 'oai':
        OWN_SITE.add(_t)

if __name__ == '__main__':
    main()
