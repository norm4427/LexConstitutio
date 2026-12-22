"""Build docs/data/author-info.js (window.AUTHOR_INFO): affiliation, OpenAlex topics and amicus briefs for the author pages.

Inputs (all cached locally): site-data/articles/articles.js (canonical author names, see merge_authors.py), data/raw/authors/oa_works.json and
oa_authors.json (author_openalex.py), docs/data/parties/*.js and docs/data/scotus.js (amicus counsel on Supreme Court dockets).
Keyed by the site's author key (lower case, no . or ,): { s: institution, sy: year, sc: country code, o: OpenAlex author ID,
  ot: [OpenAlex topics], am: [[case id, case name, term, kind, amicus party], ...] }.

1. OpenAlex author ID: a site author gets one only when (a) one of their site articles was matched to an OpenAlex work (DOI or title,
   author_openalex.py), (b) exactly one author on that work has a name compatible with theirs (same surname, first name equal or
   an initial, middle names compatible - the merge_authors.py rule), and (c) the articles agree on the ID (a clear majority of at least 3 to 1 is
   accepted, since OpenAlex splits some authors into duplicate profiles; otherwise the author gets none).
2. Affiliation: the most recent institution OpenAlex records for that ID, confirmed by the site's own articles: it must appear
   on an OpenAlex work of theirs on the site (the author's own affiliation string on an article that year), else the profile's
   latest education/research institution is used if its year is within the author's site publication years +/- 3, or (failing that)
   the latest education institution dated 2015 or later.
   Shown as "per OpenAlex" with the year, only when that year is 2012 or later (older institutions are unreliable).
3. Amicus briefs (Parties & advocates data: counsel of record for amici on argued and pending cases since OT2004). An author is linked
   to a brief when the name of the amicus counsel of record matches theirs strictly (same surname, given names equal or one
   initial, no conflicting middle name) AND the entry is academic: the counsel's firm/office is a university or law school or clinic,
   or the amicus party is a group of professors/scholars/historians. Also "named" when the amicus party text spells out their full
   name (e.g. "Professors Arthur R. Miller, et al.").
4. Photo: [thumbnail url, licence, artist, Commons file page, Wikipedia title] from author_photos.py (free-licensed Commons images only),
   for authors with an OpenAlex ID or 4+ articles.
Run from the repo root (after merge_authors.py --apply and author_openalex.py):  python scripts/build_authors.py
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge_authors as M

OUT = 'docs/data/author-info.js'
MIN_YEAR = 2012
ACAD_ORG = re.compile(r'universit|law school|school of law|college|clinic|institute of technology|professor|faculty|center for|centre|academy', re.I)
ACAD_PARTY = re.compile(r'professor|scholar|historian|law teachers|academics|faculty|economists|political scientists|philosophers', re.I)
LAW_FIRM = re.compile(r'\b(LLP|LLC|P\.?C\.?|PLLC|& )|\bLLP\b|Jones Day|Gibson|Kirkland', re.I)


def normkey(s):
    return re.sub(r'\s+', ' ', s.lower().replace('.', '').replace(',', '')).strip()


def prof(n):
    p = M.parse(n)
    return {'given': p[0], 'sur': p[1], 'suffix': p[2]} if p else None


def compat(a, b):
    return a and b and a['sur'] == b['sur'] and M.compat(a, b)


def load(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def main():
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    D = json.loads(s[s.index('{'):s.rindex('}') + 1])
    arts = D['articles']
    works = load('data/raw/authors/oa_works.json')
    oa = load('data/raw/authors/oa_authors.json')

    # ---- site authors
    sa = {}                                    # key -> {name, prof, arts}
    for a in arts:
        for n in a.get('a') or []:
            e = sa.setdefault(normkey(n), {'name': n, 'prof': prof(n), 'arts': []})
            e['arts'].append(a)

    # ---- 1. OpenAlex IDs by name match on matched works
    votes = collections.defaultdict(collections.Counter)   # key -> id -> n
    insts = collections.defaultdict(lambda: collections.defaultdict(int))      # key -> institution -> latest year
    for k, e in sa.items():
        if not e['prof']:
            continue
        for a in e['arts']:
            w = works.get(a['id'])
            if not w or not w.get('w'):
                continue
            ok = [au for au in w['au'] if au[0] and compat(e['prof'], prof(au[1]))]
            if len(ok) != 1:
                continue
            votes[k][ok[0][0]] += 1
            for i in ok[0][2]:
                if i:
                    insts[k][i] = max(insts[k][i], a.get('y') or 0)
    info = {}
    conflicts = 0
    for k, v in votes.items():
        (oid, top), rest = v.most_common(1)[0], sum(v.values()) - v.most_common(1)[0][1]
        if rest and not (top >= 2 and rest * 3 <= top):     # OpenAlex splits some authors into duplicate profiles: take a clear majority only
            conflicts += 1
            continue
        r = oa.get(oid)
        if not r or r.get('missing'):
            continue
        e = info.setdefault(k, {})
        e['o'] = oid
        if r.get('orcid'):
            e['orcid'] = r['orcid'].rsplit('/', 1)[-1]
        e['ot'] = [t['n'] for t in r.get('topics', [])[:4]]
        # ---- 2. affiliation
        years = [a['y'] for a in sa[k]['arts'] if a.get('y')]
        lo, hi = (min(years) - 3, max(years) + 3) if years else (0, 9999)
        aff = {}
        for x in r.get('affiliations', []):
            if x['n'] and x['y']:
                aff[x['n']] = (max(x['y']), x['ty'], x['cc'])
        best = None
        for n, y in insts[k].items():                       # confirmed by the author's own articles on the site
            yy = max(y, aff.get(n, (0,))[0]) if n in aff else y
            if best is None or yy > best[1]:
                best = (n, yy, (aff.get(n) or (0, None, None))[2])
        if best is None:                                    # profile only: latest education institution within the publication window
            cand = [(y[0], n, y[2]) for n, y in aff.items() if y[1] in ('education', 'facility', 'nonprofit', 'government') and lo <= y[0] <= hi]
            if not cand:                                    # else the latest education institution of a recent profile (2015 or later)
                cand = [(y[0], n, y[2]) for n, y in aff.items() if y[1] == 'education' and y[0] >= 2015]
            if cand:
                y, n, cc = max(cand)
                best = (n, y, cc)
        if best and aff.get(best[0], (0, 'education'))[1] != 'education':    # a think tank or company over a university only when nothing academic is as recent
            alt = [(y[0], n, y[2]) for n, y in aff.items() if y[1] == 'education' and y[0] >= best[1] - 5]
            if alt:
                y, n, cc = max(alt)
                best = (n, y, cc)
        if best and best[1] >= MIN_YEAR:                    # OpenAlex's institutions for older work are unreliable
            e['s'], e['sy'] = best[0], best[1]
            if best[2]:
                e['sc'] = best[2]

    # ---- 3. amicus briefs
    cases = {c['id']: c for c in json.loads((lambda t: t[t.index('{'):t.rindex('}') + 1])(open('docs/data/scotus.js', encoding='utf-8').read()))['cases']}
    P = {}
    for f in glob.glob('docs/data/parties/*.js'):
        t = open(f, encoding='utf-8').read()
        i = t.index('Object.assign(window.PARTIES,') + len('Object.assign(window.PARTIES,')
        P.update(json.loads(t[i:t.rindex(')')]))
    bysur = collections.defaultdict(list)
    for k, e in sa.items():
        if e['prof'] and len(e['prof']['given'][0]) > 1:
            bysur[e['prof']['sur']].append(k)
    am = collections.defaultdict(dict)                      # key -> case id -> entry
    for cid, v in P.items():
        c = cases.get(cid)
        if not c:
            continue
        for ct in v.get('counsel', []):
            if ct.get('side') != 'other' or not ct.get('cor'):
                continue
            pc = prof(ct['name'])
            if not pc or len(pc['given'][0]) < 2:
                continue
            acad = bool(ACAD_ORG.search(ct.get('org') or '')) or bool(ACAD_PARTY.search(ct.get('party') or ''))
            if not acad:
                continue
            for k in bysur.get(pc['sur'], []):
                r = compat(sa[k]['prof'], pc)
                if r in ('same', 'strong') and (cid not in am[k] or am[k][cid][3] != 'counsel'):
                    am[k][cid] = [cid, c['n'], c.get('t') or cid.split('/')[0], 'counsel', (ct.get('party') or '')[:160]]
        # professors named in the amicus party text
        for ct in v.get('counsel', []):
            if ct.get('side') == 'other' and ACAD_PARTY.search(ct.get('party') or ''):
                party = M.fold(ct['party']).lower()
                for sur in re.findall(r'[a-z\'-]{3,}', party):
                    for k in bysur.get(re.sub(r"[-'\s]", '', sur), []):
                        p = sa[k]['prof']
                        full = ' '.join(p['given'])
                        if len(p['given']) >= 2 and len(p['given'][0]) > 1 and re.search(r'\b' + re.escape(full) + r'\b', re.sub(r'[.,]', ' ', party).replace('  ', ' ')):
                            am[k].setdefault(cid, [cid, c['n'], c.get('t') or cid.split('/')[0], 'named', ct['party'][:160]])
    for k, d in am.items():
        info.setdefault(k, {})['am'] = sorted(d.values(), key=lambda x: x[2], reverse=True)

    # ---- 4. photos (author_photos.py: Wikipedia lead images on Wikimedia Commons under free licences); only for authors we are surest of
    photos = load('data/raw/authors/photos.json')
    npho = 0
    for k, ph in photos.items():
        if ph and k in sa and ('o' in info.get(k, {}) or len(sa[k]['arts']) >= 4):
            info.setdefault(k, {})['p'] = [ph['u'], ph['l'], ph['a'], ph['f'], ph['wp']]
            npho += 1
    info = {k: v for k, v in info.items() if v}
    open(OUT, 'w', encoding='utf-8').write('window.AUTHOR_INFO=' + json.dumps(info, ensure_ascii=False, separators=(',', ':')) + ';')
    nau = len(sa)
    ids = sum(1 for v in info.values() if 'o' in v)
    print(f'{nau} site authors; OpenAlex ID for {ids}; affiliation for {sum(1 for v in info.values() if "s" in v)}; '
          f'{conflicts} left out because their articles pointed to different IDs; amicus links for {sum(1 for v in info.values() if "am" in v)} authors '
          f'({sum(len(v["am"]) for v in info.values() if "am" in v)} briefs); photos for {npho}')


if __name__ == '__main__':
    main()
