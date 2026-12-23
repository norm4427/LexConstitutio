"""Merge the additional journals' constitutional-law articles (scripts/sources_new.tsv) into site-data/articles/articles.js.

Input: data/raw/new_articles.js (build.ps1 -SourcesFile scripts/sources_new.tsv -OutFile data/raw/new_articles.js)
       data/raw/lrc/cites2.json     (cite_lookup.py: OpenAlex citation counts by title)
       data/raw/lrc/relevance.json  (local_llm_relevance.py: local-model check of the articles that matched weakly)
Owner's rule (Dec 14, 2026; PLANS/more-journals.md): every constitutional-law article, as for the journals already indexed.
An article is added when local_llm_relevance.strong() holds (specialist journal, repository subject, constitutional term in
the title) or the local model answered "yes". Articles still unchecked wait for a later run. Book reviews get no count.
Records already on the site keep every field added since (free copies, abstracts, fixes); only a missing count is filled.
WordPress excerpts that share no distinctive word with the title are dropped (some sites' excerpts belong to another post).
Re-runnable. Run from the repo root:  python scripts/merge_new.py   (then build_court_articles.py, retopic.py, ...)
"""
import collections, json, os, re, sys, urllib.parse, datetime

sys.path.insert(0, 'scripts')
from titlecase import titlecase
from title_clean import clean_title
from local_llm_relevance import strong, load_store
from first_page_backfill import is_sequence
import bc_links
import pdf_links

STOP = set('the and for with from that this into upon what when after over under about between against their there which '
           'its are was were has have does should would could why how law laws legal note comment case court courts'.split())


def load(path):
    s = open(path, encoding='utf-8').read()
    return s[:s.index('=') + 1], json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def demojibake(s):
    if not s or not re.search('[âÃ][\u0080-¿‚-›€™]', s):
        return s
    try:
        return s.encode('cp1252').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s.replace('â€¦', '…').replace('â€™', '’').replace('â€œ', '“').replace('â€\u009d', '”')


def excerpt_ok(a):
    words = {w for w in re.findall(r'[a-z]{5,}', a['t'].lower()) if w not in STOP}
    ab = (a.get('ab') or '').lower()
    return not words or any(w[:6] in ab for w in words)


def fix_years(arts):
    """Some repositories date back-file uploads by the upload year (a 1960s note dated 2022). Per journal, the usual
    offset between year and volume number is the one that the most volumes (each volume's median year) sit within a year of;
    with at least 5 such volumes, a volume dated 2005 or later and more than 3 years after volume + offset takes volume +
    offset (only late dates move, so a journal that once printed two volumes a year is not pushed back). Then a year more
    than 2 off its volume's median (3+ articles) takes the median. Volumes numbered by year (1800+) are left alone."""
    vol = collections.defaultdict(list)
    for a in arts:
        if isinstance(a.get('v'), int) and 0 < a['v'] < 1800 and a.get('y'):
            vol[(a['j'], a['v'])].append(a)
    med = {k: sorted(x['y'] for x in v)[len(v) // 2] for k, v in vol.items()}
    offs = collections.defaultdict(list)
    for (j, v), m in med.items():
        offs[j].append(m - v)
    fixed = 0
    for (j, v), xs in vol.items():
        os_ = offs[j]
        mode = max(set(os_), key=lambda o: sum(abs(o - p) <= 1 for p in os_))
        if sum(abs(mode - p) <= 1 for p in os_) >= 5 and med[(j, v)] >= 2005 and med[(j, v)] - v - mode > 3:
            for a in xs:
                a['y'] = v + mode; fixed += 1
            med[(j, v)] = v + mode
        elif len(xs) >= 3:
            for a in xs:
                if abs(a['y'] - med[(j, v)]) > 2:
                    a['y'] = med[(j, v)]; fixed += 1
    return fixed


def unlink_questia(arts):
    """Questia closed in December 2020, so its links are dead: such an article keeps its record but links to a Google Scholar
    search for its title (the page then hides the "View at" button), or to its PDF when it has one."""
    n = 0
    for a in arts:
        if 'questia.com' in (a.get('u') or ''):
            last = (a.get('a') or [''])[0].split()
            a['u'] = 'https://scholar.google.com/scholar?q=' + urllib.parse.quote(f'"{a["t"]}" ' + (last[-1] if last else ''))
            n += 1
    return n


def main():
    head, d = load('site-data/articles/articles.js')
    _, n = load('data/raw/new_articles.js')
    cites = json.load(open('data/raw/lrc/cites2.json', encoding='utf-8')) if os.path.exists('data/raw/lrc/cites2.json') else {}
    rel = load_store()
    wp = {line.split('\t')[0] for line in open('scripts/sources_new.tsv', encoding='utf-8') if '\twp\t' in line}
    new_ids = {j['id'] for j in n['journals']}
    base = [a for a in d['articles'] if a['j'] not in new_ids]
    # An article already on the site keeps its record and its id (links, citation lists and readers' saved lists use it). It is
    # found by journal and title, never by the build's own id, which a rebuild can give to a different article.
    prev, by_title = {}, {}
    for a in d['articles']:
        if a['j'] in new_ids:
            prev[a['id']] = a
            for x in (a['t'], a.get('tf')):
                if x:
                    by_title.setdefault((a['j'], x.lower()), a['id'])
    before = {a['id'] for a in d['articles']}
    used = set(before)
    seen = {(a['j'], x.lower()) for a in base for x in (a['t'], a.get('tf')) if x}
    kept, waiting, dropped, nocount, badex = [], 0, 0, 0, 0
    for a in n['articles']:
        if not strong(a):
            v = (rel.get(a['id']) or {}).get('v')
            if v is None:
                waiting += 1; continue
            if v != 'yes':
                dropped += 1; continue
        c = a.get('c')
        if c is None:
            c = cites.get(a['id'])
        if a.get('fp') and is_sequence(a, a['fp']):   # an article number, not a page
            a = {k: v for k, v in a.items() if k != 'fp'}
        a = dict(a, t=titlecase(demojibake(a['t'])), ab=demojibake(a.get('ab') or ''))
        ct = clean_title(a['t'])          # drop digest headings and case citations (title_clean.py); tf keeps the title as published
        if ct:
            a['tf'], a['t'] = a['t'], ct
        oid = next((by_title[k] for k in ((a['j'], x.lower()) for x in (a['t'], a.get('tf')) if x) if k in by_title), None)
        if oid:
            if oid in prev:
                old = prev.pop(oid)
                if old.get('c') is None and c is not None and not old.get('rv') and not old.get('cx'):
                    old = dict(old, c=c)
                kept.append(old)
                seen.update((old['j'], x.lower()) for x in (old['t'], old.get('tf')) if x)
            continue
        if a['j'] in wp and a['ab'] and not excerpt_ok(a):
            a['ab'] = ''; badex += 1
        if a.get('rv') or a.get('cx'):
            a.pop('c', None)
        elif c is not None:
            a['c'] = c
        else:
            a.pop('c', None); nocount += 1
        key = (a['j'], a['t'].lower())
        if key in seen:
            continue
        seen.add(key)
        n_, base_id = 1, a['id']
        while a['id'] in used:            # the id belongs to another article already on the site
            n_ += 1
            a['id'] = f'{base_id}-{n_}'
        used.add(a['id'])
        kept.append(a)
    kept += prev.values()                 # anything merged earlier that this build no longer has stays
    print(f'years corrected from the volume: {fix_years(kept)}')
    print(f'dead Questia links replaced: {unlink_questia(base + kept)}')
    print(f'old Boston College links now to the article, to a title search: {bc_links.fix_articles(base + kept)}')
    print(f'links that opened a different article fixed: {pdf_links.fix_articles(base + kept)}')
    counts = collections.Counter(a['j'] for a in kept)
    journals = [j for j in d['journals'] if j['id'] not in new_ids]
    for j in n['journals']:
        if counts[j['id']]:
            journals.append(dict(j, count=counts[j['id']], added=1))
    d['journals'] = journals
    d['articles'] = sorted(base + kept, key=lambda a: -(a.get('y') or 0))
    after = [a['id'] for a in d['articles']]
    lost = before - set(after)
    if lost or len(after) != len(set(after)):
        sys.exit(f'STOPPED, nothing written: {len(lost)} articles would lose their id, {len(after) - len(set(after))} ids repeat')
    if 'generated' in d:
        d['generated'] = datetime.date.today().isoformat()   # the "Data as of" date on the article pages
    print(f'all {len(before)} earlier articles keep their id; {len(after) - len(before)} added')
    open('site-data/articles/articles.js', 'w', encoding='utf-8').write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(kept)} articles from {len(counts)} additional journals ({nocount} without a citation count yet); '
          f'{waiting} wait for the relevance check; {dropped} judged not constitutional law; {badex} mismatched excerpts dropped')
    print('  ' + '; '.join(f'{j["name"]} {counts[j["id"]]}' for j in n['journals'] if counts[j['id']]))


if __name__ == '__main__':
    main()
