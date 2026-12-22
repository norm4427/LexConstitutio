"""How later courts describe a decision, in the parentheticals of their own citations ("holding that ...").

  python scripts/build_parentheticals.py --extract   (GitHub Actions, parentheticals.yml) one pass over CourtListener's public bulk files
                                      (Free Law Project; opinions public domain): the parentheticals, and for every opinion they
                                      come from or describe its decision, court, date, name and cites -> data/raw/paren/

The dumps are read as they download; no copy is kept. The text of the opinions is not kept either.
"""
import gzip, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit_bulk as cb  # noqa: E402

RAW = 'data/raw/paren'


def out(name, rows):
    """Rows as a gzipped tab-separated file, under its own name only once complete."""
    p, n = f'{RAW}/{name}.tsv.gz', 0
    with gzip.open(p + '.part', 'wt', compresslevel=6, encoding='utf-8') as f:
        for r in rows:
            f.write('\t'.join(' '.join(str(x or '').split()) for x in r) + '\n')
            n += 1
    os.replace(p + '.part', p)
    cb.log(name, n)


def do_extract():
    os.makedirs(RAW, exist_ok=True)
    want, clusters, dockets, court = set(), {}, set(), {}

    def paren():
        for r in cb.records('parentheticals', ('text', 'score', 'described_opinion_id', 'describing_opinion_id'), True):
            want.update((int(r['described_opinion_id']), int(r['describing_opinion_id'])))
            yield r['described_opinion_id'], r['describing_opinion_id'], r['score'][:5], r['text']
    out('paren', paren())

    def ops():
        n = 0
        for r in cb.records('opinions', ('id', 'cluster_id', 'type'), True):
            n += 1
            if n % 1000000 == 0:
                cb.log(n, 'opinions read')
            if int(r['id']) in want:
                clusters[int(r['cluster_id'])] = None
                yield r['id'], r['cluster_id'], r['type']
    out('opinions', ops())
    want.clear()
    for r in cb.records('opinion-clusters', ('id', 'docket_id', 'precedential_status', 'date_filed', 'case_name'), True):
        if int(r['id']) in clusters:
            clusters[int(r['id'])] = (int(r['docket_id']), r['date_filed'], r['precedential_status'], r['case_name'])
            dockets.add(int(r['docket_id']))
    cb.log('clusters', len(clusters))
    for r in cb.records('dockets', ('id', 'court_id'), True):
        if int(r['id']) in dockets:
            court[int(r['id'])] = r['court_id']
    out('clusters', ((k, court.get(v[0], '')) + v[1:] for k, v in clusters.items() if v))
    out('cites', ((r['cluster_id'], r['volume'], r['reporter'], r['page']) for r in
                  cb.records('citations', ('cluster_id', 'volume', 'reporter', 'page'), True) if int(r['cluster_id']) in clusters))


if __name__ == '__main__':
    if '--extract' in sys.argv:
        do_extract()
    else:
        sys.exit(__doc__)
