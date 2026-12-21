"""Fetch recent SSRN constitutional-law working papers from OpenAlex (CC0 metadata) into
docs/data/working-papers.js (#/working-papers, docs/app-working-papers.js).

Metadata and links only (title, authors, date, DOI/SSRN URL, OpenAlex topic tags); does NOT store
abstract text or PDFs. Reuses the articles' exact relevance regex ($conlawRx), junk filter ($junkRx),
and 31 leaf topic rules parsed directly from scripts/build.ps1.

Daily refresh recommendation: run from scripts/media_daily.ps1 (the 7 AM Windows Task Scheduler job
"Lex Constitutio daily media").

    python scripts/fetch_working_papers.py
"""
import datetime, json, os, re, time, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BUILD_PS1 = os.path.join(ROOT, 'scripts', 'build.ps1')
OUT = os.path.join(ROOT, 'docs', 'data', 'working-papers.js')
SSRN_SOURCE_ID = 'S4210172589'
MAX_PAPERS = 150
UA = {'User-Agent': 'LexConstitutio/1.0 (https://lexconstitutio.com; academic research index)'}


def py_rx(pattern):
    # Python `re` requires fixed-width lookbehinds; convert build.ps1's variable-width one.
    p = pattern.replace('(?<!(twenty|fifty)-)', '(?<!twenty-)(?<!fifty-)')
    return re.compile(p, re.I)


def load_build_ps1_rules():
    src = open(BUILD_PS1, encoding='utf-8', errors='replace').read()
    topics = []
    for m in re.finditer(
        r"@\{\s*id='([^']+)';\s*name='([^']+)';\s*parent='([^']+)';\s*re='((?:''|[^'])*)'\s*\}",
        src,
    ):
        tid, tname, parent, pat = m.group(1), m.group(2), m.group(3), m.group(4).replace("''", "'")
        topics.append({'id': tid, 'name': tname, 'parent': parent, 'rx': py_rx(pat)})
    mc = re.search(r"\$conlawRx\s*=\s*New-Rx\s*\('([^']+)'\)", src)
    mj = re.search(r"\$junkRx\s*=\s*New-Rx\s*'([^']+)'", src)
    if not topics or not mc or not mj:
        raise RuntimeError(f'Could not parse rules from {BUILD_PS1} (topics={len(topics)})')
    return topics, py_rx(mc.group(1)), py_rx(mj.group(1))


def rebuild_abstract(inv):
    if not inv:
        return ''
    pos = {}
    for w, idxs in inv.items():
        for i in idxs:
            pos[i] = w
    if not pos:
        return ''
    return ' '.join(pos[i] for i in sorted(pos))


def fetch_page(from_date, search_q, page=1, per_page=100):
    params = {
        'filter': f'primary_location.source.id:{SSRN_SOURCE_ID},from_publication_date:{from_date}',
        'search': search_q,
        'sort': 'publication_date:desc',
        'per-page': str(per_page),
        'page': str(page),
        'select': 'id,title,publication_date,doi,authorships,concepts,abstract_inverted_index,primary_location,cited_by_count',
    }
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return json.loads(r.read().decode('utf-8'))


def main():
    leaves, conlaw_rx, junk_rx = load_build_ps1_rules()
    print(f'Parsed {len(leaves)} leaf topic rules from scripts/build.ps1')

    from_date = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    queries = [
        '"constitutional law"',
        '"first amendment" OR "fourteenth amendment" OR "separation of powers" OR "supreme court"',
        'originalism OR "due process" OR "equal protection" OR federalism OR "second amendment"',
    ]
    raw = {}
    for q in queries:
        for pg in (1, 2):
            try:
                d = fetch_page(from_date, q, page=pg, per_page=100)
            except Exception as e:
                print(f'  OpenAlex err ({q[:25]} p{pg}): {e}')
                break
            res = d.get('results') or []
            for w in res:
                wid = w.get('id')
                if wid and wid not in raw:
                    raw[wid] = w
            if len(res) < 100:
                break
            time.sleep(0.2)
    print(f'Fetched {len(raw)} unique recent SSRN works since {from_date}')

    kept = []
    seen_titles = set()
    for w in raw.values():
        title = re.sub(r'\s+', ' ', str(w.get('title') or '')).strip()
        if len(title) < 8 or junk_rx.search(title):
            continue
        tkey = re.sub(r'[^a-z0-9]', '', title.lower())
        if tkey in seen_titles:
            continue
        ab = rebuild_abstract(w.get('abstract_inverted_index'))
        concepts = [c.get('display_name') or '' for c in (w.get('concepts') or [])[:8]]
        subj_text = ' | '.join(concepts)

        hits = {m.group(0).lower() for m in conlaw_rx.finditer(ab)}
        is_rel = bool(
            conlaw_rx.search(title)
            or re.search(r'Constitutional Law|First Amendment|Fourteenth Amendment|Supreme Court', subj_text, re.I)
            or len(hits) >= 2
        )
        if not is_rel:
            continue

        scores = {}
        for t in leaves:
            sc = 3 * len(t['rx'].findall(title)) + 2 * len(t['rx'].findall(subj_text)) + min(3, len(t['rx'].findall(ab)))
            if sc > 0:
                scores[t['id']] = sc
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        tps = [k for k, v in ranked if v >= 2][:4]
        if not tps and ranked:
            tps = [ranked[0][0]]
        if not tps:
            tps = ['general']
        if len(tps) > 1 and 'general' in tps:
            tps = [x for x in tps if x != 'general']

        doi = w.get('doi') or ''
        pl = (w.get('primary_location') or {}).get('landing_page_url') or ''
        url = doi or pl
        if not url:
            continue
        authors = [((au.get('author') or {}).get('display_name') or '').strip() for au in (w.get('authorships') or [])[:6]]
        authors = [a for a in authors if a]

        seen_titles.add(tkey)
        kept.append({
            't': title,
            'a': authors,
            'd': w.get('publication_date') or '',
            'u': url,
            'tp': tps,
            'c': int(w.get('cited_by_count') or 0),
        })

    kept.sort(key=lambda x: (x['d'], x['c'], x['t']), reverse=True)
    kept = kept[:MAX_PAPERS]

    # Topic counts for the kept papers
    topic_meta = [{'id': t['id'], 'name': t['name'], 'parent': t['parent']} for t in leaves]
    payload = {
        'built': time.strftime('%Y-%m-%d'),
        'from': from_date,
        'src': 'OpenAlex (CC0 metadata) · SSRN Working Paper Series',
        'topics': topic_meta,
        'papers': kept,
    }
    js = 'window.WORKING_PAPERS=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8', newline='\n').write(js)
    print(f'working-papers.js: {len(kept)} papers kept; size: {len(js.encode("utf-8"))/1024:.1f} KB')


if __name__ == '__main__':
    main()
