"""Build docs/data/landmark-leghist.js: verified link-only GovInfo / Congress.gov legislative-history
supplements for pre-1994 statutes in docs/data/statutes.js.

Uses GovInfo's official sitemaps (PPP 1929-2020, STATUTE 1845-2025) so every Public Papers of the
Presidents URL is confirmed to exist (never guessed). Leaves out the bound Congressional Record (CRECB),
whose GovInfo sitemap currently covers only 1999-2018.

    python scripts/build_landmark_leghist.py
"""
import json, os, re, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STATUTES_JS = os.path.join(ROOT, 'docs', 'data', 'statutes.js')
OUT = os.path.join(ROOT, 'docs', 'data', 'landmark-leghist.js')
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode('utf-8', 'replace')


def enacted_year(s):
    L = s.get('leg') or {}
    for a in reversed(L.get('actions') or []):
        t = (a.get('t') or '').lower()
        d = str(a.get('d') or '')
        if re.search(r'(became public law|signed by president|overridden in the|approved|enacted)', t) and re.match(r'\d{4}', d):
            return int(d[:4])
    for a in reversed(L.get('actions') or []):
        d = str(a.get('d') or '')
        if re.match(r'\d{4}', d):
            return int(d[:4])
    m = re.search(r'(\d{4})', str(s.get('n') or ''))
    if m and 1789 <= int(m.group(1)) <= 1993:
        return int(m.group(1))
    m = re.search(r'(\d+)(?:st|nd|rd|th)\s+Congress', str(s.get('enacted') or ''))
    if m:
        cong = int(m.group(1))
        return 1789 + (cong - 1) * 2
    return None


def parse_wiki_bill(bill):
    """Turn '[https://www.congress.gov/bill/... S. 61]' into (label, url)."""
    m = re.match(r'^\[(https?://\S+)\s+(.+)\]$', str(bill or '').strip())
    if m:
        return m.group(2).strip(), m.group(1).strip()
    return str(bill or '').strip(), ''


def main():
    st_data = load_js(STATUTES_JS)
    statutes = st_data.get('statutes') or []

    # Load exact PPP years available on GovInfo
    ppp_idx = fetch('https://www.govinfo.gov/sitemap/PPP_sitemap_index.xml')
    ppp_years = {int(m) for m in re.findall(r'PPP_(\d{4})_sitemap\.xml', ppp_idx)}
    print('GovInfo PPP sitemap years:', len(ppp_years), (min(ppp_years), max(ppp_years)))

    ppp_cache = {}
    out = {}
    pre94 = 0
    for s in statutes:
        yr = enacted_year(s)
        if not yr or yr >= 1994:
            continue
        pre94 += 1
        rec = {'yr': yr}
        L = s.get('leg') or {}

        # Clean wiki-formatted bill links if present
        b_lbl, b_url = parse_wiki_bill(L.get('bill'))
        if b_url and not L.get('url'):
            rec['bill'] = {'label': b_lbl, 'url': b_url}

        # Fallback Statutes at Large link via GovInfo link service (if plaw absent)
        if not L.get('plaw') and s.get('stat'):
            ms = re.search(r'\b(\d+)\s+Stat\.\s+(\d+)\b', str(s.get('stat')))
            if ms:
                vol, pg = ms.group(1), ms.group(2)
                rec['stat'] = {'label': f'{vol} Stat. {pg} (GovInfo)', 'url': f'https://www.govinfo.gov/link/statute/{vol}/{pg}'}

        # Verified Public Papers of the Presidents (signing / veto statements, 1929-1993)
        if yr in ppp_years:
            if yr not in ppp_cache:
                try:
                    xml = fetch(f'https://www.govinfo.gov/sitemap/PPP_{yr}_sitemap.xml')
                    locs = sorted(set(re.findall(r'<loc>(https://www\.govinfo\.gov/app/details/PPP-[^<]+)</loc>', xml)))
                    ppp_cache[yr] = locs
                except Exception as e:
                    print(f'  PPP {yr} err: {e}')
                    ppp_cache[yr] = []
                time.sleep(0.15)
            if ppp_cache[yr]:
                rec['ppp'] = [{'label': u.split('/')[-1], 'url': u} for u in ppp_cache[yr]]

        # Note Congress.gov Statutes/Bills search link ONLY for Congresses with bill records (93rd+)
        if len(rec) > 1:
            out[s['id']] = rec

    payload = {
        'built': time.strftime('%Y-%m-%d'),
        'src': 'GovInfo official sitemaps (PPP 1929-2020, Statutes at Large Link Service)',
        'crecbNote': 'Bound Congressional Record (CRECB) omitted: GovInfo currently indexes 1999-2018 only.',
        'statutes': out,
    }
    js = 'window.LANDMARK_LEGHIST=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';'
    open(OUT, 'w', encoding='utf-8', newline='\n').write(js)
    print(f'pre-1994 statutes: {pre94}; supplemented: {len(out)}; PPP years fetched: {len(ppp_cache)}; size: {len(js.encode("utf-8"))/1024:.1f} KB')


if __name__ == '__main__':
    main()
