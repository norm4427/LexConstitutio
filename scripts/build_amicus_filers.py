"""Build docs/data/amici-index.js and sharded docs/data/amici/<xx>.js from docs/data/parties/*.js.

Normalizes organization names carefully (strips leading "The ", trailing ", et al.", corporate suffixes
when forming slugs, and collapses whitespace/case; keeps "State of X, et al." distinct from private groups).
Deduplicates per (organization, caseId) so multiple lawyers on one brief count once.
Keeps organizations with >= 2 appearances to keep the sharded index compact.

    python scripts/build_amicus_filers.py
"""
import collections, glob, json, os, re, time, unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'docs', 'data')
OUT_INDEX = os.path.join(D, 'amici-index.js')
OUT_DIR = os.path.join(D, 'amici')
SHARDS = 32
MIN_CASES = 2


US_STATES = {
    'alabama', 'alaska', 'arizona', 'arkansas', 'california', 'colorado', 'connecticut',
    'delaware', 'florida', 'georgia', 'hawaii', 'idaho', 'illinois', 'indiana', 'iowa',
    'kansas', 'kentucky', 'louisiana', 'maine', 'maryland', 'massachusetts', 'michigan',
    'minnesota', 'mississippi', 'missouri', 'montana', 'nebraska', 'nevada', 'new hampshire',
    'new jersey', 'new mexico', 'new york', 'north carolina', 'north dakota', 'ohio',
    'oklahoma', 'oregon', 'pennsylvania', 'rhode island', 'south carolina', 'south dakota',
    'tennessee', 'texas', 'utah', 'vermont', 'virginia', 'washington', 'west virginia',
    'wisconsin', 'wyoming',
}

ALIASES = {
    'aclu': ('american-civil-liberties-union', 'American Civil Liberties Union'),
    'chamber-of-commerce-of-the-united-states': ('chamber-of-commerce-of-the-united-states-of-america', 'Chamber of Commerce of the United States of America'),
    'u-s-chamber-of-commerce': ('chamber-of-commerce-of-the-united-states-of-america', 'Chamber of Commerce of the United States of America'),
    'united-states-chamber-of-commerce': ('chamber-of-commerce-of-the-united-states-of-america', 'Chamber of Commerce of the United States of America'),
    'united-states-of-america': ('united-states', 'United States'),
    'cato-institue': ('cato-institute', 'Cato Institute'),
    'afl-cio': ('american-federation-of-labor-and-congress-of-industrial-organizations', 'American Federation of Labor and Congress of Industrial Organizations'),
    'aba': ('american-bar-association', 'American Bar Association'),
    'nacdl': ('national-association-of-criminal-defense-lawyers', 'National Association of Criminal Defense Lawyers'),
}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def extract_support(raw):
    s = re.sub(r'\s+', ' ', str(raw or '')).strip()
    sup = ''
    m = re.search(r',?\s+(?:in\s+support\s+of|supporting)\s+(.+?)\s*$', s, re.I)
    if m:
        tail = m.group(1).lower()
        if 'neither' in tail or 'either' in tail:
            sup = 'n'
        elif re.search(r'\b(petitioner|appellant|plaintiff)s?\b', tail):
            sup = 'p'
        elif re.search(r'\b(respondent|appellee|defendant)s?\b', tail):
            sup = 'r'
        s = s[:m.start()].strip()
    return s, sup


def normalize_party(raw):
    s, sup = extract_support(raw)
    if not s:
        return '', '', ''
    # Strip trailing ", et al." repeatedly (and trailing punctuation without eating "Inc." dot)
    s = re.sub(r'(?:,?\s+et\s+al\.?|\s+and\s+others)+\s*[.,;]*$', '', s, flags=re.I)
    s = re.sub(r'^The\s+', '', s, flags=re.I)
    s = s.strip(' ,;')
    # Strip a single trailing period only if it is not a known abbreviation
    if s.endswith('.') and not re.search(r'\b(Inc|Corp|Co|Ltd|No|St|Jr|Sr|Dr|Prof|U\.S|D\.C)\.$', s, re.I):
        s = s[:-1].strip()
    # Handle state coalitions: "States of Texas, ..." or "State of X and 19 Other States"
    m_st = re.match(r'^(States?|Commonwealths?)\s+of\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b(.*)$', s)
    if m_st and m_st.group(2).lower() in US_STATES:
        kind, st, rest = m_st.group(1).lower(), m_st.group(2), m_st.group(3)
        if kind.startswith('states') or 'other state' in rest.lower() or rest.count(',') >= 2 or re.search(r'\band\s+[A-Z]', rest):
            return slugify(f'{st}-state-coalition'), f'State of {st} (state coalition)', sup
        if not rest.strip(' ,;.'):
            return slugify(f'state-of-{st}'), f'State of {st}', sup
    if s.lower() in US_STATES:
        st = s.title()
        return slugify(f'state-of-{st}'), f'State of {st}', sup
    # Strip corporate suffix only for slug matching; preserve clean display
    display = s
    key = re.sub(r',?\s+(?:Inc\.?|LLC|LLP|Corp\.?|Corporation|Co\.?|Ltd\.?)\s*$', '', s, flags=re.I)
    key = re.sub(r',?\s+et\s+al\.?$', '', key, flags=re.I).strip(' ,;.')
    slug = slugify(key)
    if slug in ALIASES:
        slug, display = ALIASES[slug]
    if len(slug) < 3 or len(slug) > 90:
        return '', '', ''
    # Skip bare lists of 5+ individual people joined by commas/and
    if s.count(',') >= 4 and not re.search(r'\b(Association|Institute|Center|Foundation|Society|Chamber|Alliance|Coalition|League|Union|Board|State|Commonwealth|Council|Federation|Project|Committee|Legal|Defense|Fund)\b', s, re.I):
        return '', '', ''
    return slug, display, sup


def slugify(name):
    s = unicodedata.normalize('NFD', str(name or '').lower())
    s = re.sub(r'[\u0300-\u036f]', '', s)
    s = s.replace('&', ' and ')
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s


def fnv_shard(slug):
    h = 0x811c9dc5
    for b in slug.encode('utf-8'):
        h ^= b
        h = (h * 0x01000193) & 0xffffffff
    return '%02x' % (h % SHARDS)


def main():
    sc = load_js(os.path.join(D, 'scotus.js'))
    cases = {c['id']: c for c in sc.get('cases') or []}
    votes = {}
    vp = os.path.join(D, 'votes.js')
    if os.path.exists(vp):
        votes = load_js(vp).get('c') or {}

    names = collections.defaultdict(collections.Counter)
    by_org = collections.defaultdict(dict)   # slug -> { cid: [cid, name, cit, yr, vote, counsel] }

    for fp in sorted(glob.glob(os.path.join(D, 'parties', '*.js'))):
        raw = open(fp, encoding='utf-8').read()
        i = raw.index('(window.PARTIES,') + len('(window.PARTIES,') if '(window.PARTIES,' in raw else raw.index('=') + 1
        data = json.loads(raw[i:].rstrip().rstrip(';').rstrip(')'))
        for cid, p in data.items():
            c = cases.get(cid) or {}
            v = votes.get(cid)
            vote_str = ('%d–%d' % (v[0], v[1])) if v and len(v) >= 2 and (v[0] or v[1]) else ''
            yr = str(c.get('y') or (c.get('dec') or '')[:4] or cid.split('/')[0])
            for x in p.get('counsel') or []:
                if x.get('side') != 'other':
                    continue
                party = x.get('party') or ''
                slug, disp, sup = normalize_party(party)
                if not slug:
                    continue
                names[slug][disp] += 1
                if cid not in by_org[slug]:
                    by_org[slug][cid] = [cid, c.get('n') or cid, c.get('citUS') or c.get('cit') or '', yr, vote_str, x.get('name') or '', sup]
                elif sup and not by_org[slug][cid][6]:
                    by_org[slug][cid][6] = sup

    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if re.match(r'^[0-9a-f]{2}\.js$', f):
            os.remove(os.path.join(OUT_DIR, f))

    shards = collections.defaultdict(dict)
    index = []
    for slug, cmap in by_org.items():
        if len(cmap) < MIN_CASES:
            continue
        disp = names[slug].most_common(1)[0][0]
        rows = sorted(cmap.values(), key=lambda r: (r[3], r[1]), reverse=True)
        yrs = [int(r[3]) for r in rows if str(r[3]).isdigit()]
        sh = fnv_shard(slug)
        shards[sh][slug] = {'name': disp, 'n': len(rows), 'y0': min(yrs) if yrs else 0, 'y1': max(yrs) if yrs else 0, 'cases': rows}
        index.append([slug, disp, len(rows), min(yrs) if yrs else 0, max(yrs) if yrs else 0, sh])

    index.sort(key=lambda x: (-x[2], x[1].lower()))
    idx_str = 'window.AMICI_INDEX=' + json.dumps(
        {'built': time.strftime('%Y-%m-%d'), 'n': len(index), 'shards': SHARDS, 'list': index},
        ensure_ascii=False, separators=(',', ':'),
    ) + ';'
    open(OUT_INDEX, 'w', encoding='utf-8').write(idx_str)

    tot_sh = 0
    for sh, data in sorted(shards.items()):
        s = 'window.AMICI_S=window.AMICI_S||{};window.AMICI_S["%s"]=%s;' % (
            sh, json.dumps(data, ensure_ascii=False, separators=(',', ':')),
        )
        open(os.path.join(OUT_DIR, sh + '.js'), 'w', encoding='utf-8').write(s)
        tot_sh += len(s.encode('utf-8'))

    print('amici (>=%d cases): %d; index: %.1f KB; %d shards: %.1f KB total' % (
        MIN_CASES, len(index), len(idx_str.encode('utf-8')) / 1024, len(shards), tot_sh / 1024,
    ))
    print('top 10:', [(x[1], x[2]) for x in index[:10]])


if __name__ == '__main__':
    main()
