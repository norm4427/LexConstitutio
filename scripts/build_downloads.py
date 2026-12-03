"""Build the open data downloads in docs/downloads/ (the Data page, #/data, lists them).

  articles.csv         metadata of every article: id, title, authors, journal, volume, issue, year, link, topics, citation count.
                       No abstracts or full text (they belong to the journals). Citation counts: OpenAlex (CC0).
  cases.csv            every Supreme Court case: id, name, citation, term, decision date, docket, issue-area tags, overruled by.
  overruled.csv/.json  every overruled/overruling pair with the overruling Term, Court and whether the opinion text confirms it.
  trends.csv/.json     per-Term series from the Supreme Court Database: cases, unanimity %, 5-4 decisions, liberal %, reversal %,
                       precedents altered, state/local laws struck down.
  citation-graph.csv   not published (derived from CAP + CourtListener; see the Precedents panel on each case page).
Run from the repo root after the data files are rebuilt:  python scripts/build_downloads.py
Sizes are written to docs/data/downloads.js (window.DOWNLOADS) for the Data page.
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'downloads')


def load_js(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8-sig', newline='') as f:   # BOM: opens correctly in Excel
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    D = load_js('articles.js')
    jn = {j['id']: j['name'] for j in D['journals']}
    tn = {t['id']: t['name'] for t in D['topics']}
    info = {}
    info['articles.csv'] = write_csv('articles.csv', ['id', 'title', 'authors', 'journal', 'volume', 'issue', 'year', 'url', 'topics', 'openalex_citations'],
        [[a['id'], a['t'], '; '.join(a.get('a') or []), jn.get(a['j'], a['j']), a.get('v', ''), a.get('i', ''), a.get('y', ''), a.get('u', ''),
          '; '.join(tn.get(t, t) for t in a.get('tp') or []), '' if (a.get('c') is None or a.get('rv') or a.get('cx')) else a['c']] for a in D['articles']])
    S = load_js('scotus.js')
    O = load_js('overruled.js')
    ob = {}
    for p in O['pairs']:
        if p['o'][0]:
            ob.setdefault(p['o'][0], []).append(p['g'][1] + (' (in part)' if p.get('p') else ''))
    info['cases.csv'] = write_csv('cases.csv', ['id', 'name', 'citation', 'term', 'decision_year', 'decision_date', 'docket', 'issue_tags', 'overruled_by'],
        [[c['id'], c['n'], c.get('cit') or '', c.get('t', ''), c.get('y', ''), c.get('dec') or '', c.get('d', ''), '; '.join(c.get('tg') or []), '; '.join(ob.get(c['id'], []))]
         for c in sorted(S['cases'], key=lambda c: (c.get('dec') or '', c['id']))])
    hdr = ['overruled_case', 'overruled_citation', 'overruled_year', 'overruling_case', 'overruling_term', 'court', 'in_part', 'checked_in_opinion', 'issue_area']
    rows = [[p['o'][1], p['o'][2], p['o'][3] or '', p['g'][1], p.get('y', ''), p.get('c') or '', 1 if p.get('p') else 0, 1 if p.get('v') == 2 else 0, O['areas'].get(str(p.get('a')), '')] for p in O['pairs']]
    info['overruled.csv'] = write_csv('overruled.csv', hdr, rows)
    json.dump([dict(zip(hdr, r)) for r in rows], open(os.path.join(OUT, 'overruled.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    ST = load_js('stats.js')
    th = ['term', 'cases', 'unanimous_pct', 'five_four_decisions', 'liberal_pct', 'reversed_or_vacated_pct', 'precedents_altered', 'state_local_laws_struck']
    info['trends.csv'] = write_csv('trends.csv', th, ST['series'])
    json.dump({'source': ST['src'], 'columns': th, 'rows': ST['series']}, open(os.path.join(OUT, 'trends.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    files = {f: {'rows': info.get(f), 'bytes': os.path.getsize(os.path.join(OUT, f))} for f in sorted(os.listdir(OUT))}
    open(os.path.join(ROOT, 'docs', 'data', 'downloads.js'), 'w', encoding='utf-8', newline='\n').write('window.DOWNLOADS=' + json.dumps(files, separators=(',', ':')) + ';\n')
    for f, v in files.items():
        print(f, v)


if __name__ == '__main__':
    sys.exit(main())
