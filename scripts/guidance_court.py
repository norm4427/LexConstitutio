#!/usr/bin/env python3
"""Court decisions that set agency guidance aside: checks the hand-read list and writes the site's file.

    python scripts/guidance_court.py [--host https://...]     # --host: another address of the opinions store

data/guidance_court.json is the list. Each entry was read in full before it went in (PLANS/duet-guidance-court.md) and names:
    doc, agency, issued (year, year-month or day)      the guidance, in the agency's or the court's words
    fr                                                 its Federal Register document number, when it is on the guidance page
    refs                                               'u:21:829' a Code section or 'c:21:1306' a CFR part it is about
    outcome                                            v set aside or vacated; p in part; b held unlawful, without an order setting it aside for everyone
    why                                                letters of WHY below
    court, case, date, name, cite, quote               the opinion, and the sentence that decided it
    at                                                 the court whose folder holds the opinion, when that is not `court`
    cited_as                                           {ref: how the opinion names that section}, when it uses the act's own numbering
    text                                               for an older decision the site has only a page of descriptions for (at = that page,
                                                       appeals/<cite>): its public-domain copy at law.resource.org, which the sentence is checked against
    note, later                                        AI-written notes: what the ruling covered, and what happened since

It refuses an entry whose sentence is not in the opinion word for word, whose Federal Register document is not on the guidance
page, or whose Code section or CFR part the opinion never names. Writes docs/data/guidance-court.js:
    GD_COURT = {built, rows: [[doc, agency, issued, fr, [refs], outcome, why, court, address, date, name, cite, quote, note, later]]}, newest first
It is outside docs/data/guidance/, which the weekly guidance workflow rewrites. Tests: python -m unittest tests.test_guidance_court
"""
import argparse, collections, concurrent.futures, gzip, html, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from reg_treatment import plain                                               # noqa: E402
LIST = os.path.join(ROOT, 'data', 'guidance_court.json')
SITE = os.path.join(ROOT, 'docs', 'data', 'guidance-court.js')
HOST = 'https://opinions.lexconstitutio.com/'
WHY = {'p': 'no public comment', 's': 'the statute', 'r': "the agency's own regulation", 'a': 'arbitrary and capricious'}
TRIAL = {'dcd', 'nysd'}


def address(e):
    """the opinion's page on the site, after #/"""
    c = e.get('at') or e['court']
    if e.get('text'):
        return e['at']
    if c == 'sc':
        return 'case/' + e['case']
    return f"{'district-court' if c in TRIAL else 'circuit'}/{c}/{e['date'][:4]}/{e['case']}"


def store(e):
    """the opinion's file in the opinions store"""
    c = e.get('at') or e['court']
    if c == 'sc':
        return f"scotus/op/{e['case'].replace('/', '_')}.js"
    return f"{'district' if c in TRIAL else 'circuit'}/op/{c}/{e['date'][:4]}/{e['case']}.js"


def opinion(e, host=HOST):
    if e.get('text'):
        s = urllib.request.urlopen(urllib.request.Request(e['text'], headers={'User-Agent': 'LexConstitutio-build/1.0'}), timeout=60).read().decode('utf-8', 'replace')
        return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<p class="num"[^>]*>.*?</p>|<title>.*?</title>', ' ', s, flags=re.S))))
    b = urllib.request.urlopen(urllib.request.Request(host + store(e), headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
    s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
    from build_cfr_links import opinion_texts
    return '\n'.join(t for _, t in opinion_texts(json.loads(s[s.index('"]=') + 3:].rstrip().rstrip(';'))))


def listed():
    """the Federal Register document numbers on the guidance page"""
    with open(os.path.join(ROOT, 'docs', 'data', 'guidance', 'index.js'), encoding='utf-8') as f:
        s = f.read()
    return {r[0] for r in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['rows']}


def problems(e, text, docs):
    """why an entry can't be published, or []"""
    bad = []
    if e['outcome'] not in 'vpb':
        bad.append('outcome')
    if not e['why'] or set(e['why']) - set(WHY):
        bad.append('why')
    if not re.fullmatch(r'(\d{4}(-\d\d){0,2})?', e.get('issued', '')) or not re.fullmatch(r'\d{4}-\d\d-\d\d', e['date']) or e.get('issued', '') > e['date']:
        bad.append('date')
    if e.get('fr') and e['fr'] not in docs:
        bad.append(f"document {e['fr']} is not on the guidance page")
    at, words = 0, plain(text)
    for piece in e['quote'].split(' … '):          # an ellipsis stands for words left out, in order
        i = words.find(plain(piece), at)
        if i < 0 or len(piece) < 12:
            bad.append('not in the opinion: ' + piece[:60])
            break
        at = i
    for r in e['refs']:
        if not re.fullmatch(r'[uc]:\d+a?:\w[\w.-]*', r):
            bad.append('reference ' + r)
        elif not re.search(r'(?<![\w-])' + re.escape(e.get('cited_as', {}).get(r, r.split(':')[2])) + r'(?!\d)', text, re.I):
            bad.append(f'the opinion does not name {r}')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default=HOST)
    host = ap.parse_args().host.rstrip('/') + '/'
    with open(LIST, encoding='utf-8') as f:
        rows = json.load(f)
    docs = listed()
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        texts = list(pool.map(lambda e: opinion(e, host), rows))
    out, wrong = [], 0
    for e, text in zip(rows, texts):
        bad = problems(e, text, docs)
        if bad:
            wrong += 1
            print(e['name'], bad)
        out.append([e['doc'], e['agency'], e.get('issued', ''), e.get('fr', ''), e['refs'], e['outcome'], e['why'], e['court'], address(e), e['date'], e['name'],
                    e['cite'], e['quote'], e.get('note', ''), e.get('later', '')])
    if wrong:
        sys.exit(f'{wrong} entries need another look; nothing written')
    out.sort(key=lambda r: r[9], reverse=True)
    with open(SITE, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.GD_COURT = ' + json.dumps({'built': time.strftime('%Y-%m-%d'), 'rows': out}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(len(out), 'rulings', dict(collections.Counter(r[5] for r in out)))


if __name__ == '__main__':
    main()
