"""Step 1 of the case citations pipeline: every law review citation in the Supreme Court's opinions, indexed journal or not.
Reads the CAP opinion texts cached by cap_text_fetch.py (data/raw/cap/text/*.json.gz; U.S. vols 150-572, S. Ct. 134-140) and,
for cases CAP does not cover (decided after 2020), the opinion PDF text cached in data/raw/aibriefs/op/ (fetched here).
Writes data/raw/casecites/cites.jsonl, one line per citation: {case, k (opinion kind), vol, j (journal as printed), p (first
page), y (year in the parenthesis, if any), pre (up to 220 chars before the volume: author and title, for finding the article)}.
Resumable: volumes already done are listed in data/raw/casecites/done.txt.   python scripts/case_cites.py [cap|pdf]
"""
import collections, glob, gzip, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosslinks as bc  # noqa: E402
import build_case_impact as bci  # noqa: E402
OUT = 'data/raw/casecites'; os.makedirs(OUT, exist_ok=True)
JR = r"(?:L\. ?Rev\.?|L\. ?J\.?|Law Rev(?:iew)?\.?|Law J(?:ournal)?\.?|L\. ?Q\.?|Legal Stud\.|Legal Hist\.|Pol\. ?Rev\.|Const\. ?Comment\.?|Rev\.)"
RX = re.compile(r"\b(\d{1,3}) ((?:[A-Z][A-Za-z'&]*\.?|&)(?:\s?(?:[A-Z][A-Za-z'&]*\.?|&|of|and|the|on|in)){0,8}?\s?" + JR + r"(?:\s?[A-Z][A-Za-z.&']*){0,3}) (\d{1,4})\b(?:[^()\n]{0,25})?(?:\((?:[A-Za-z. ]*?)((?:1[89]|20)\d\d)\))?")
BAD_J = re.compile(r'^(?:U\. ?S\.|S\. ?Ct|L\. ?Ed|F\.|Stat|Fed|Cal|N\.|Wash|Mass|Pa\.|Ill)|Rev(?:ised|\.)? ?St|Supp', re.I)

def extract(text, case, kind, out):
    for m in RX.finditer(text):
        j = m.group(2).strip()
        if BAD_J.match(j) or not re.search(r'L(?:aw|\.)|Rev|Legal|Comment', j):
            continue
        pre = re.sub(r'\s+', ' ', text[max(0, m.start() - 220):m.start()])
        pre = re.split(r'[;§]| See | see | Cf\. | cf\. |\. (?=[A-Z])', pre)[-1] if re.search(r'[;§]| See | see ', pre) else pre
        out.append({'case': case, 'k': kind, 'vol': int(m.group(1)), 'j': j, 'p': int(m.group(3)), 'y': int(m.group(4)) if m.group(4) else None, 'pre': pre.strip()[-220:]})

def run_cap():
    cases = bc.load_js('docs/data/scotus.js', 'cases')
    by_cit = {c['cit']: c for c in cases if c.get('cit') and not c.get('sp')}
    capm = bci.match(cases, bci.load_cap())
    site_of = {}
    for cid, r in capm.items():
        site_of.setdefault(r['id'], cid)
    done = set(open(f'{OUT}/done.txt').read().split()) if os.path.exists(f'{OUT}/done.txt') else set()
    for f in sorted(glob.glob('data/raw/cap/text/*.json.gz')):
        name = os.path.basename(f)
        if name in done: continue
        try: vol = json.load(gzip.open(f, 'rt', encoding='utf-8'))
        except Exception: continue   # still being written
        rows = []
        for x in vol:
            cid = site_of.get(x['id']) or (by_cit.get(re.sub(r'\s+', ' ', x.get('cite') or '').replace('U. S.', 'U.S.')) or {}).get('id')
            if not cid: continue
            open(f'{OUT}/covered.txt', 'a').write(cid + chr(10))
            for o in x['ops']:
                kind = {'majority': 'majority', 'concurrence': 'concurrence', 'dissent': 'dissent'}.get(o['type'], 'separate')
                if o['type'] == 'majority' and len(x['ops']) == 1: kind = 'opinion'
                extract(o['text'], cid, kind, rows)
        with open(f'{OUT}/cites.jsonl', 'a', encoding='utf-8') as g:
            for r in rows: g.write(json.dumps(r) + '\n')
        open(f'{OUT}/done.txt', 'a').write(name + '\n')
        print(name, len(rows), flush=True)

def run_pdf():
    import build_ai_briefs as B
    cases = bc.load_js('docs/data/scotus.js', 'cases')
    cov = set(open(f'{OUT}/covered.txt').read().split()) if os.path.exists(f'{OUT}/covered.txt') else set()
    done = set(open(f'{OUT}/done_pdf.txt').read().split()) if os.path.exists(f'{OUT}/done_pdf.txt') else set()
    todo = [c for c in cases if c.get('pdf') and c['id'] not in cov and c['id'] not in done and bc.year(c) >= 1950]
    print('pdf cases to read', len(todo), flush=True)
    for i, c in enumerate(todo):
        t = B.opinion_text(c)
        rows = []
        if t: extract(t, c['id'], 'opinion', rows)
        with open(f'{OUT}/cites.jsonl', 'a', encoding='utf-8') as g:
            for r in rows: g.write(json.dumps(r) + chr(10))
        open(f'{OUT}/done_pdf.txt', 'a').write(c['id'] + chr(10))
        if i % 50 == 0: print(i, c['id'], len(rows), flush=True)

if __name__ == '__main__':
    run_pdf() if sys.argv[1:] == ['pdf'] else run_cap()
