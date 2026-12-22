"""Text for the older Supreme Court opinions the site has none for (about 14,600), from CourtListener's public bulk files (Free Law
Project; opinions public domain). The site's other older opinions come from the Caselaw Access Project (build_opinions_r2.py).

  python scripts/build_opinions_cl.py --extract [--stream]   dockets, clusters, citations and opinions dumps -> every Supreme Court
                                      decision with a U.S. Reports cite, data/raw/scotus_cl/cases.jsonl.gz (one pass over each dump;
                                      --stream reads them as they download and keeps no copy)

Only the opinions are used: CourtListener's syllabus, headnote and summary fields are not read.
"""
import collections, gzip, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit_bulk as cb  # noqa: E402

RAW = 'data/raw/scotus_cl'
US = re.compile(r'^\d{1,3} U\.S\. \d{1,4}$')
TEXTS = ('xml_harvard', 'html_lawbox', 'html', 'html_columbia', 'html_anon_2020')   # each kept: one often has pages, another cleaner words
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


if __name__ == '__main__':
    if '--extract' in sys.argv:
        do_extract('--stream' in sys.argv)
    else:
        print(__doc__)
