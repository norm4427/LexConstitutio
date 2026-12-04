"""Phase-4 free copies for articles with no free route, Supreme-Court-cited articles first, then by citation count.

Reuses more_copies.py's OpenAlex lookups (DOI batches of 50 and batched title searches, cached under data/raw/more_copies/openalex/)
and its strict matching (title equal or a long common prefix, year within one, an author surname agreeing, institutional or
repository host only, landing page fetched and showing the title; never SSRN, CORE, JSTOR, HeinOnline, ResearchGate ...), then
adds the CORE hits already harvested under data/raw/core/ (their bepress/OAI identifier turned into the repository's landing
page, accepted only when that page shows our title and year).
OpenAlex budget: a title search costs $0.001 of the key's $1 daily allowance, a DOI batch $0.0001. `--reserve` (default $0.15)
is left for the daily media job; the run stops quietly when the allowance is down to it (the lookups so far are cached, rerun
after the reset at 00:00 UTC). Nothing is sent but titles and a generic User-Agent.

    python scripts/court_copies.py lookup [--limit N] [--reserve 0.15]   # N = most important candidates (default: all)
    python scripts/court_copies.py run [--reserve 0.3]                  # detached: lookup (waits for the daily reset) + match
    python scripts/court_copies.py match                                # writes data/raw/court_copies/found.json
    python scripts/court_copies.py apply                                # sets `oa`/`oav`, merges into data/raw/free_copies.json
Run after free_copies.py / more_copies.py; apply is idempotent and only touches articles with no oa, pdf or pub.
"""
import glob, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import more_copies as mm

OUT_DIR = 'data/raw/court_copies'
FOUND = OUT_DIR + '/found.json'
RESERVE = 0.15


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def prioritised(d):
    court = json.load(open('data/raw/casecites/court_articles.json', encoding='utf-8'))
    cands = mm.candidates(d)
    cands.sort(key=lambda a: (-(len(court.get(a['id'], [])) > 0 or bool(a.get('ct'))), -(a.get('c') or 0)))
    return cands, court


def left_usd():
    import urllib.request
    import local_keys  # noqa: F401
    try:
        r = json.load(urllib.request.urlopen('https://api.openalex.org/rate-limit?api_key=' + os.environ.get('OPENALEX_KEY', ''), timeout=30))
        return r['rate_limit']['daily_remaining_usd']
    except Exception:
        return 0.0


class Stop(Exception):
    pass


def guarded_openalex():
    orig, state = mm.openalex, {'n': 0}

    def f(params):
        if state['n'] % 25 == 0 and left_usd() <= RESERVE:
            print('OpenAlex allowance down to the reserve; stopping (rerun after 00:00 UTC)', flush=True)
            raise Stop
        state['n'] += 1
        return orig(params)
    mm.openalex = f
    return state


def lookup(d):
    cands, _ = prioritised(d)
    n = arg('--limit', len(cands))
    cands = cands[:n]
    st = guarded_openalex()
    mm.ALL_TITLES = True
    done = True
    try:
        mm.lookup_openalex(cands)
    except Stop:
        done = False
    print('openalex calls this run:', st['n'])
    return done


def run(d):
    """Detached mode: lookups until every candidate is cached (waiting out the daily allowance), then match; writes
    data/raw/court_copies/RUN_DONE when finished. Resumable: all lookups and fetched pages are cached."""
    import time
    while not lookup(d):
        time.sleep(3600)
    match(d)
    open(OUT_DIR + '/RUN_DONE', 'w').write('done')


def core_matches(cands):
    """CORE hits harvested earlier: article id -> landing page derived from the OAI identifier (bepress/Digital Commons style)."""
    byid = {a['id']: a for a in cands}
    found = {}
    for l in open('data/raw/core/repo_urls.jsonl', encoding='utf-8'):
        m = json.loads(l)
        a = byid.get(m['id'])
        if not a or not m.get('oai'):
            continue
        g = re.match(r'oai:([^:]+):([a-z_]+)-(\d+)$', m['oai'])
        if not g or not re.match(r'(scholarship|scholarlycommons|digitalcommons|repository|ir|scholars|lawcommons|researchrepository|chicagounbound|scholarworks)\b', g.group(1)):
            continue
        host = g.group(1)
        url = f'https://{host}/{g.group(2)}/{g.group(3)}'
        if mm.host_kind(url) is None:
            continue
        ok = mm.page_shows(url, a['t'])
        if ok is True:
            found[a['id']] = {'url': url, 'source': 'core-oai', 'host': host, 'version': 'publishedVersion',
                              'check': 'page shows title', 'title': a['t'], 'j': a['j'], 'y': a['y']}
    return found


def match(d):
    cands, court = prioritised(d)
    found = mm.doi_matches(cands)
    for k, v in core_matches(cands).items():
        found.setdefault(k, v)
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(found, open(FOUND, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ct = sum(1 for k in found if k in court)
    print(len(found), 'matches;', ct, 'Court-cited,', len(found) - ct, 'other')
    print(mm.Counter(v['source'] for v in found.values()), mm.Counter(v['host'] for v in found.values()).most_common(15))


def apply():
    raw = open(mm.ART, encoding='utf-8').read()
    data = json.loads(raw.split('=', 1)[1].rstrip().rstrip(';'))
    found = json.load(open(FOUND, encoding='utf-8'))
    court = json.load(open('data/raw/casecites/court_articles.json', encoding='utf-8'))
    n = c = 0
    for a in data['articles']:
        f = found.get(a['id'])
        if f and not (a.get('oa') or a.get('pdf') or a.get('pub')) and not a.get('rv'):
            a['oa'] = f['url']
            a['oav'] = f['version']
            n += 1
            c += a['id'] in court
    open(mm.ART, 'w', encoding='utf-8').write(raw.split('=', 1)[0] + '=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    # free_copies.py reapplies this file after open_copies.py clears `oa`
    p = 'data/raw/free_copies.json'
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for k, f in found.items():
        old.setdefault(k, {'url': f['url'], 'host': f['host'], 'version': f['version'], 'via': 'court_copies ' + f['source']})
    json.dump(old, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(n, 'articles set;', c, 'Court-cited')


if __name__ == '__main__':
    RESERVE = arg('--reserve', RESERVE)
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'match'
    if cmd == 'apply':
        apply()
    else:
        d = mm.load()
        {'lookup': lookup, 'match': match, 'run': run}[cmd](d)
