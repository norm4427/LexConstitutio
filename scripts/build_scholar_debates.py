"""Where scholars disagree (#/debates, docs/app-debates.js): constitutional questions with the answers named articles give.

    python scripts/build_scholar_debates.py            # checks data/scholar_debates.json, writes docs/data/scholar-debates.js
                                                       # and scholar-debate-links.js (doctrine and article pages)
    python scripts/build_scholar_debates.py --check    # checks only

data/scholar_debates.json is written by hand (Claude; PLANS/duet-scholars-disagree.md). An article may only be used if
its licence is in data/article_licences.tsv, so its full text is in site-data/article-text/t/. The build stops when
  - a quotation is not in the paragraph it names, word for word (only runs of spaces and curly quotation marks may differ);
  - a statement that one article answers another has no sentence in the article to show it;
  - an article, case or doctrine is not on the site;
  - a debate has fewer than two positions, or a position has no quotation.
Titles, authors and years come from the article index, never from the hand-written file.
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT, LINKS = 'data/scholar_debates.json', 'docs/data/scholar-debates.js', 'docs/data/scholar-debate-links.js'


def path(*p):
    return os.path.join(ROOT, *p)


def js(name):
    with open(path(name), encoding='utf-8') as f:
        s = f.read()
    return json.JSONDecoder().raw_decode(s, re.search(r'=\s*(?=[\[{])', s).end())[0]


def norm(t):
    for a, b in (('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"')):
        t = t.replace(a, b)
    return re.sub(r'\s+', ' ', t).strip()


def paragraphs(aid):
    with open(path('site-data/article-text/t', aid + '.js'), encoding='utf-8') as f:
        s = f.read()
    return json.JSONDecoder().raw_decode(s, s.index(']=') + 2)[0]


def build(src=None):
    """(data for the page, list of errors)"""
    if src is None:
        with open(path(SRC), encoding='utf-8') as f:
            src = json.load(f)
    with open(path('data/article_licences.tsv'), encoding='utf-8') as f:
        lic = {r['id']: r for r in csv.DictReader(f, delimiter='\t')}
    index = {a['id']: a for a in js('site-data/articles/articles.js')['articles']}
    cases = {c['id']: c for c in js('docs/data/scotus.js')['cases']}
    doctrines = {d['id']: d['name'] for d in js('docs/data/doctrines.js')['d']}
    errs, arts, usedc, out, texts = [], {}, {}, [], {}

    def art(aid, where):
        a = index.get(aid)
        if not a:
            errs.append(f'{where}: no article {aid} in the index')
            return
        arts[aid] = [a['t'], a['a'], a['y'], a['j'], a.get('v'), a.get('fp'), a.get('u') or '']

    def case(cid, where):
        c = cases.get(cid)
        if not c:
            errs.append(f'{where}: no case {cid}')
            return
        # what the case held, in the words of the source the site shows for it (never written here)
        usedc[cid] = [c['n'], c['citUS'] if re.fullmatch(r'\d+ U\.S\. \d+', c.get('citUS') or '') else c.get('cit') or '', int(c['dec'][:4]), c.get('h') or c.get('ds') or '', 'supremecourt.gov' if c.get('h') else 'Oyez' if c.get('ds') else '']

    def verbatim(aid, p, t, where):
        if aid not in texts:
            texts[aid] = [norm(x) for x in paragraphs(aid)]
        ps = texts[aid]
        if not (0 <= p < len(ps)) or norm(t) not in ps[p]:
            errs.append(f'{where}: not word for word in {aid} paragraph {p}: {t[:80]}')

    seen = set()
    for d in src['debates']:
        w0 = d['id']
        if not re.fullmatch(r'[a-z0-9-]+', w0) or w0 in seen:
            errs.append(f'{w0}: bad or repeated id')
        seen.add(w0)
        for x in d['doctrines']:
            if x not in doctrines:
                errs.append(f'{w0}: no doctrine {x}')
        for x in d['cases'] + d['since']:
            case(x, w0)
        for x in d['since']:
            if not (cases.get(x) or {}).get('h') and not (cases.get(x) or {}).get('ds'):
                errs.append(f'{w0}: {x} has no sourced summary to show')
        for x in d['related']:
            art(x, w0)
        if len(d['pos']) < 2:
            errs.append(f'{w0}: a disagreement needs two positions')
        inside = {w['a'] for p in d['pos'] for w in p['works']}
        pos = []
        for p in d['pos']:
            works = []
            if not p['works']:
                errs.append(f"{w0}: position with no article: {p['t']}")
            for w in p['works']:
                aid, where = w['a'], f"{w0}/{w['a']}"
                art(aid, where)
                if aid not in lic:
                    errs.append(f'{where}: no licence on record, so its text may not be used')
                    continue
                if not w['q']:
                    errs.append(f'{where}: no quotation')
                for q in w['q']:
                    verbatim(aid, q['p'], q['t'], where)
                    if len(q['t'].split()) > 75:
                        errs.append(f'{where}: quotation over 75 words')
                n = len(paragraphs(aid))
                if not w.get('ev') or any(not 0 <= e < n for e in w['ev']):
                    errs.append(f'{where}: list the paragraphs the summary rests on')
                ans = []
                for x in w.get('ans', []):
                    verbatim(aid, x['p'], x['t'], where + ' answers')
                    if x['a'] not in inside:
                        art(x['a'], where)
                    ans.append(x['a'])
                works.append([aid, w['s'], [[q['t'], q.get('lead', '')] for q in w['q']], w.get('grants', ''), w.get('note', ''), w.get('read', ''), ans])
            pos.append({'t': p['t'], 's': p['s'], 'w': works})
        out.append({k: d[k] for k in ('id', 'q', 'doctrines', 'cases', 'since', 'intro', 'crux', 'chosen', 'related')} | {'pos': pos} | ({'caution': d['caution']} if d.get('caution') else {}))
        rel = set(d['related']) & inside
        if rel:
            errs.append(f'{w0}: listed both as read and as not read: {rel}')
    by = {}
    for d in out:
        for x in d['doctrines']:
            by.setdefault(x, []).append(d['id'])
    return {'updated': src['updated'], 'd': out, 'a': arts, 'c': usedc, 'by': by, 'dn': {k: doctrines[k] for k in by if k in doctrines}}, errs


def main():
    data, errs = build()
    for e in errs:
        print('ERROR', e, file=sys.stderr)
    if errs:
        sys.exit(1)
    n = sum(len(w[2]) for d in data['d'] for p in d['pos'] for w in p['w'])
    if '--check' not in sys.argv:
        with open(path(OUT), 'w', encoding='utf-8', newline='\n') as f:
            f.write('window.SCHOLAR_DEBATES=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
        q = {d['id']: d['q'] for d in data['d']}
        arts = {}
        for d in data['d']:
            for p in d['pos']:
                for w in p['w']:
                    arts.setdefault(w[0], []).append(d['id'])
        with open(path(LINKS), 'w', encoding='utf-8', newline='\n') as f:
            f.write('window.SCHOLAR_DEBATE_LINKS=' + json.dumps({'q': q, 'd': data['by'], 'a': arts}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f"{len(data['d'])} questions, {sum(len(p['w']) for d in data['d'] for p in d['pos'])} articles, {n} quotations checked")


if __name__ == '__main__':
    main()
