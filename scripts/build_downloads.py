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
import csv, datetime, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'downloads')


def load_js(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8-sig', newline='') as f:   # BOM: opens correctly in Excel
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    D = load_js('../../site-data/articles/articles.js')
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
    data_files = [f for f in sorted(os.listdir(OUT)) if f not in META]
    files = {f: {'rows': info.get(f), 'bytes': os.path.getsize(os.path.join(OUT, f)), 'sha': sha(os.path.join(OUT, f))} for f in data_files}
    rel = versions(files)
    write_citation(rel)
    out = {'version': rel['v'], 'date': rel['date'], 'files': {f: dict(files[f], v=rel['fv'][f]) for f in files},
           'history': [{k: h[k] for k in ('v', 'date', 'notes')} for h in reversed(rel['all'][-12:])]}
    open(os.path.join(ROOT, 'docs', 'data', 'downloads.js'), 'w', encoding='utf-8', newline='\n').write('window.DOWNLOADS=' + json.dumps(out, separators=(',', ':')) + ';\n')
    print('dataset version', rel['v'], rel['date'], '|', '; '.join(rel['notes']) or 'no change')
    for f, v in files.items():
        print(f, v['rows'], v['bytes'])


# ------------------------------------------------------------------ versions and citation file
# versions.json keeps one entry per release: a release is made only when some file's contents change. Version numbers are the
# release date (2026.12.12; a second release the same day is 2026.12.12.2). Each file also keeps its own version: the release
# in which its contents last changed. Notes are written from row counts (rows added or removed, or values updated).
META = {'versions.json', 'CITATION.cff', 'README.txt'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()[:16]


def versions(files):
    vp = os.path.join(OUT, 'versions.json')
    hist = json.load(open(vp, encoding='utf-8')) if os.path.exists(vp) else []
    last = hist[-1] if hist else None
    prev = last['files'] if last else {}
    notes = []
    for f, x in files.items():
        p = prev.get(f)
        if not p:
            notes.append(f'{f}: new file' + (f' ({x["rows"]:,} rows)' if x['rows'] is not None else ''))
        elif p['sha'] != x['sha']:
            if x['rows'] is not None and p.get('rows') is not None and x['rows'] != p['rows']:
                d = x['rows'] - p['rows']
                notes.append(f'{f}: {abs(d):,} row{"s" if abs(d) != 1 else ""} {"added" if d > 0 else "removed"} ({x["rows"]:,} in all)')
            else:
                notes.append(f'{f}: values updated')
    for f in prev:
        if f not in files:
            notes.append(f'{f}: removed')
    if last and not notes:
        return dict(last, notes=last['notes'], all=hist)
    today = datetime.date.today().strftime('%Y.%m.%d').replace('.0', '.')
    v = today
    n = sum(1 for h in hist if h['v'] == today or h['v'].startswith(today + '.'))
    if n:
        v = f'{today}.{n + 1}'
    fv = {f: (v if (f not in prev or prev[f]['sha'] != x['sha']) else last['fv'][f]) for f, x in files.items()}
    rel = {'v': v, 'date': datetime.date.today().isoformat(), 'notes': notes if last else ['First versioned release'], 'fv': fv,
           'files': {f: {'sha': x['sha'], 'rows': x['rows']} for f, x in files.items()}}
    hist.append(rel)
    json.dump(hist, open(vp, 'w', encoding='utf-8', newline='\n'), indent=1)
    return dict(rel, all=hist)


def write_citation(rel):
    """CITATION.cff (Citation File Format 1.2.0) for the whole download set, plus a plain README.txt with the same citation."""
    title = 'Lex Constitutio open data: Supreme Court cases, overruled precedents, Term trends and constitutional law article metadata'
    cff = f"""cff-version: 1.2.0
message: "If you use these files, please cite them as below, and cite the Supreme Court Database for the case and trends files."
type: dataset
title: "{title}"
authors:
  - name: "Lex Constitutio"
version: "{rel['v']}"
date-released: "{rel['date']}"
url: "https://lexconstitutio.com/#/data"
repository-artifact: "https://lexconstitutio.com/downloads/"
references:
  - type: database
    title: "The Supreme Court Database"
    authors:
      - family-names: Spaeth
        given-names: Harold J.
      - name: "et al."
    url: "http://scdb.wustl.edu/"
  - type: database
    title: "Constitution of the United States of America: Analysis and Interpretation (Table of Supreme Court Decisions Overruled by Subsequent Decisions)"
    authors:
      - name: "Congressional Research Service, Library of Congress"
    url: "https://constitution.congress.gov/resources/decisions-overruled/"
  - type: database
    title: "OpenAlex"
    authors:
      - name: "OurResearch"
    url: "https://openalex.org/"
"""
    open(os.path.join(OUT, 'CITATION.cff'), 'w', encoding='utf-8', newline='\n').write(cff)
    lines = [f'Lex Constitutio open data, version {rel["v"]} ({rel["date"]})', '',
             f'Cite as: Lex Constitutio, {title} (version {rel["v"]}, {rel["date"]}), https://lexconstitutio.com/#/data', '',
             'Files and the version in which each last changed:']
    lines += [f'  {f}  version {v}' for f, v in sorted(rel['fv'].items())]
    lines += ['', 'Changes in this version:'] + ['  ' + n for n in rel['notes']]
    lines += ['', 'versions.json lists every release with its change notes and a SHA-256 prefix for each file.',
              'The case and trends files draw on the Supreme Court Database (Spaeth et al.); cite it too.']
    open(os.path.join(OUT, 'README.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    sys.exit(main())
