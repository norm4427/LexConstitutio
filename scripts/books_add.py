"""Merges the classified Open Library candidates (books_harvest.py + books_classify.py) into docs/data/books.js as non-essential
"All books" entries: title, authors, year, publisher, section, Open Library link, cover, ISBN and page count (from Open Library),
plus search links (Amazon, JSTOR, Google Scholar) built the same way as for the curated books. No descriptions are written:
nothing is shown that the catalog record does not say. Skips books the site already has and obscure or non-book records.
   python scripts/books_add.py [--dry]"""
import json, re, sys, time, urllib.parse, urllib.request
OUT = 'data/raw/books_cands'
UA = {'User-Agent': 'LexConstitutio/1.0 (book catalog; contact via GitHub norm4427)'}
nt = lambda s: re.sub(r'[^a-z0-9]+', '', (s or '').lower())
JUNK = re.compile(r"practice series|casenote|price index|bar exam|outline|study guide|nutshell|black letter|cliffs|examples? (?:&|and) explanations|constitutions of the world|workbook|^constitution$", re.I)
GOV = re.compile(r'^(?:united states|great britain|u\.?s\.?|india|canada|australia|philippines|ireland)\.?$|congress|department|commission|committee|^anonymous$', re.I)

STRONG = re.compile(r'constitution|supreme court|civil rights|civil liberties|judicial review|bill of rights|first amendment|freedom of (?:speech|religion|the press)|due process|equal protection|separation of powers|federalism|election|voting|executive power|war powers|right of privacy|church and state|criminal procedure|capital punishment|judicial power|abortion|discrimination', re.I)

def ol_extra(key):
    u = 'https://openlibrary.org/search.json?' + urllib.parse.urlencode({'q': 'key:' + key, 'fields': 'cover_i,isbn,number_of_pages_median'})
    for att in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))['docs']
            return d[0] if d else {}
        except Exception: time.sleep(4)
    return {}

def main():
    cands = json.load(open(f'{OUT}/ol_cands.json', encoding='utf-8')); cl = json.load(open(f'{OUT}/classified.json', encoding='utf-8'))
    p = 'docs/data/books.js'; s = open(p, encoding='utf-8', newline='').read(); i = s.index('{'); j = s.rindex('}') + 1
    D = json.loads(s[i:j]); have = {nt(b['title']) for b in D['books']}; ids = {b['id'] for b in D['books']}
    extras = json.load(open(f'{OUT}/extras.json', encoding='utf-8')) if __import__('os').path.exists(f'{OUT}/extras.json') else {}
    add = []
    for k, v in cl.items():
        if v['cat'] == 'not constitutional law': continue
        c = cands[k]; t = c['title'].strip().rstrip('.')
        if not STRONG.search(' '.join(c['subjects']) + ' ' + t): continue   # only books whose catalog subjects or title name a constitutional topic
        if nt(t) in have or JUNK.search(t) or any(GOV.search(a.strip()) for a in c['authors']) or c['editions'] < 3 or len(t) < 6: continue
        have.add(nt(t)); add.append((k, v['cat'], c, t))
    add.sort(key=lambda a: -a[2]['editions'])   # best-known books first
    if '--limit' in sys.argv: add = add[:int(sys.argv[sys.argv.index('--limit') + 1])]
    print(len(add), 'books to add')
    if '--dry' in sys.argv: return
    for n, (k, cat, c, t) in enumerate(add):
        if k not in extras:
            extras[k] = ol_extra(k); time.sleep(1)
            if n % 25 == 0: json.dump(extras, open(f'{OUT}/extras.json', 'w', encoding='utf-8')); print(n, flush=True)
        e = extras[k]
        au = [re.sub(r'^([^,]+), (.+)$', r'\2 \1', a).strip() for a in c['authors']]
        slug = re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:40]; bid = slug; q = 2
        while bid in ids: bid = f'{slug}-{q}'; q += 1
        ids.add(bid)
        b = {'amazon': 'https://www.amazon.com/s?k=' + urllib.parse.quote_plus(f'{t} {au[0]}') + '&i=stripbooks', 'authors': au, 'cat': cat, 'essential': False, 'id': bid,
             'jstor': 'https://www.jstor.org/action/doBasicSearch?Query=' + urllib.parse.quote_plus(f'"{t}" {au[0]}') + '&so=rel', 'note': '', 'ol': 'https://openlibrary.org' + k,
             'publisher': c['publisher'], 'reviews': [], 'scholar': 'https://scholar.google.com/scholar?q=' + urllib.parse.quote_plus(f'"{t}" {au[0]} review'), 'title': t, 'year': c['year']}
        if e.get('cover_i'): b['cover'] = f"https://covers.openlibrary.org/b/id/{e['cover_i']}-M.jpg"
        if e.get('isbn'): b['isbn'] = e['isbn'][0]
        if e.get('number_of_pages_median'): b['pages'] = e['number_of_pages_median']
        D['books'].append(b)
    json.dump(extras, open(f'{OUT}/extras.json', 'w', encoding='utf-8'))
    if 'Comparative & International' not in D['categories'] and any(b['cat'] == 'Comparative & International' for b in D['books']): D['categories'].append('Comparative & International')
    open(p, 'w', encoding='utf-8', newline='').write(s[:i] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + s[j:])
    print('now', len(D['books']), 'books')
if __name__ == '__main__': main()
