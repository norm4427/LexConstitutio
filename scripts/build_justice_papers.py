"""Build docs/data/justice-papers.js: link-only matches from Supreme Court case pages to
Justice Lewis F. Powell Jr.'s case files at Washington and Lee University Law School
(https://scholarlycommons.law.wlu.edu/casefiles/, October Terms 1971-1987).

Links only — never copies PDFs or text. Also records the verified Blackmun Papers landing page
(https://epstein.wustl.edu/blackmun) metadata for OT1986-1993; note that Epstein's legacy per-case
HTML subpages (/research/BlackmunCert.html and /research/BlackmunMerits.html) currently return 404.

    python scripts/build_justice_papers.py
"""
import html, json, os, re, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SCOTUS_JS = os.path.join(ROOT, 'docs', 'data', 'scotus.js')
OUT = os.path.join(ROOT, 'docs', 'data', 'justice-papers.js')
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])


def norm_name(s):
    s = html.unescape(str(s or '')).lower()
    s = re.sub(r'\s*\([^)]*\)', '', s)
    s = s.replace(' v. ', ' v ').replace(' vs. ', ' v ').replace(' vs ', ' v ')
    s = re.sub(r'\b(inc|corp|corporation|co|ltd|llc|et al|the|united states of america)\b\.?', '', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def sides(s):
    n = norm_name(s)
    parts = n.split(' v ', 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return n, ''


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode('utf-8', 'replace')


def scrape_powell():
    entries = []
    seen = set()
    for p in range(1, 15):
        u = 'https://scholarlycommons.law.wlu.edu/casefiles/' + ('index.html' if p == 1 else f'index.{p}.html')
        try:
            h = fetch(u)
        except Exception as e:
            if p > 8:
                break
            raise
        # Split on October Term headings
        cur_term = None
        for m in re.finditer(r'October Term\s+(\d{4})|<p class="article-listing">\s*<a href="(https://scholarlycommons\.law\.wlu\.edu/casefiles/\d+)"[^>]*>(.*?)</a>', h, re.S | re.I):
            if m.group(1):
                cur_term = int(m.group(1))
            else:
                url = m.group(2)
                title = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', m.group(3)))).strip()
                if url not in seen and title:
                    seen.add(url)
                    entries.append((cur_term, title, url))
        print(f'  page {p}: cumulative {len(entries)} case files')
        if f'casefiles/index.{p + 1}.html' not in h:
            break
        time.sleep(0.5)
    return entries


def main():
    sc = load_js(SCOTUS_JS)['cases']
    # Index SCOTUS cases by term (and allow term +/- 1 for edge decisions)
    by_term = {}
    for c in sc:
        t = c.get('t')
        try:
            ti = int(str(t)[:4])
        except Exception:
            continue
        if 1969 <= ti <= 1990:
            by_term.setdefault(ti, []).append((c['id'], c.get('n') or '', norm_name(c.get('n') or ''), sides(c.get('n') or '')))

    print('Fetching W&L Powell casefiles index...')
    powell = scrape_powell()
    matched = {}
    unmatched = 0
    for term, title, url in powell:
        tn = norm_name(title)
        p1, p2 = sides(title)
        cands = []
        for dt in (0, -1, 1):
            if term and (term + dt) in by_term:
                cands.extend(by_term[term + dt])
        best = None
        # 1) Exact normalized name match
        for cid, cname, cn, (c1, c2) in cands:
            if tn and cn == tn:
                best = cid
                break
        # 2) Strong side match (exact first word of both sides and >= 75% token overlap)
        if not best and p1 and p2:
            t_toks = set(tn.split())
            p1_w, p2_w = p1.split()[0], p2.split()[0]
            for cid, cname, cn, (c1, c2) in cands:
                if not c1 or not c2:
                    continue
                if c1.split()[0] == p1_w and c2.split()[0] == p2_w:
                    c_toks = set(cn.split())
                    if t_toks and c_toks and len(t_toks & c_toks) / max(len(t_toks), len(c_toks)) >= 0.7:
                        best = cid
                        break
        # 3) Substring match on normalized names when both have >= 12 chars
        if not best and len(tn) >= 12:
            for cid, cname, cn, _ in cands:
                if len(cn) >= 12 and (tn in cn or cn in tn):
                    best = cid
                    break
        if best:
            matched.setdefault(best, {})['powell'] = [url, title]
        else:
            unmatched += 1

    payload = {
        'built': time.strftime('%Y-%m-%d'),
        'powellCount': len(matched),
        'powellTotal': len(powell),
        'powellUnmatched': unmatched,
        'powellSrc': 'https://scholarlycommons.law.wlu.edu/casefiles/',
        'blackmun': {
            'terms': [1986, 1993],
            'url': 'https://epstein.wustl.edu/blackmun',
            'note': 'Archive landing page only; legacy per-case PDF index subpages (/research/BlackmunCert.html and /research/BlackmunMerits.html) currently return 404.',
        },
        'cases': matched,
    }
    js = 'window.JUSTICE_PAPERS=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';'
    open(OUT, 'w', encoding='utf-8', newline='\n').write(js)
    print(f'Powell: matched {len(matched)} / {len(powell)} ({unmatched} unmatched); size: {len(js.encode("utf-8"))/1024:.1f} KB')


if __name__ == '__main__':
    main()
