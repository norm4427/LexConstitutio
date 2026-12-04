"""Link every argued case to the Court's official argument-transcript PDF on supremecourt.gov (links only; no text is copied).

The Court states no reuse terms for the transcripts (Heritage Reporting Corporation prepares them and sells bound copies),
so the site links out and never republishes the text (see DECISIONS.md, "Oral-argument transcripts").
Sources: the per-term listing pages, https://www.supremecourt.gov/oral_arguments/argument_transcript/<year> (2000-2025) and
.../archived_transcripts/<year> (1968-1999; scanned copies). Terms 2004 on are already linked by fix_citations.py; this fills
c['tr'] in docs/data/scotus.js for cases that have none, matching by term + docket number.
Listing pages are cached in data/raw/trlists/ (resumable); 3 s between requests; any 403/429 stops the run.
Run from the repo root:  python scripts/argument_transcript_links.py [--refetch]
Then: sh scripts/stamp.sh; python scripts/fix_text.py
"""
import json, os, re, sys, time, urllib.request, urllib.error

D = 'data/raw/trlists'
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}
BASE = 'https://www.supremecourt.gov'


def listing_url(y):
    return f'{BASE}/oral_arguments/' + (f'argument_transcript/{y}' if y >= 2000 else f'archived_transcripts/{y}')


def fetch_listings(years):
    os.makedirs(D, exist_ok=True)
    for y in years:
        f = f'{D}/{y}.html'
        if os.path.exists(f) and '--refetch' not in sys.argv:
            continue
        try:
            body = urllib.request.urlopen(urllib.request.Request(listing_url(y), headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                sys.exit(f'stopped: HTTP {e.code} for {y}')
            print('  skip', y, e, flush=True)
            continue
        except Exception as e:
            print('  failed', y, e, flush=True)
            continue
        open(f, 'wb').write(body)
        print('fetched', y, len(body), flush=True)
        time.sleep(3)


def key(d):
    d = re.sub(r'\s+', ' ', d.strip().lower().replace('–', '-').replace('no. ', ''))
    m = re.match(r'^(\d+),?\s*-?\s*orig\.?$', d) or re.match(r'^\d{2}o(\d+)$', d)
    return f'{m.group(1)}-orig' if m else re.sub(r'-question-\d+$', '', d)


def bare(k):
    return k.split('-', 1)[1] if re.match(r'^\d\d-\d', k) else k


def main():
    years = list(range(1968, 2004))
    fetch_listings(years)
    links = {}   # (term, key) -> url
    for y in years:
        f = f'{D}/{y}.html'
        if not os.path.exists(f):
            continue
        h = open(f, encoding='utf-8', errors='replace').read()
        for href, text in re.findall(r"href='([^']*(?:argument_transcripts|/pdfs/transcripts)/%d/[^']+\.pdf)'[^>]*>\s*([^<]+?)\s*<" % y, h):
            url = (BASE + href) if href.startswith('/') else BASE + '/oral_arguments/' + href.replace('../', '')
            url = url.replace(' ', '%20')
            links.setdefault((y, key(text)), url)
    print(len(links), 'listing entries')
    p = 'docs/data/scotus.js'
    t = open(p, encoding='utf-8').read()
    pre = t[:t.index('=') + 1]
    S = json.loads(t[len(pre):].rstrip().rstrip(';'))
    n = {}
    for c in S['cases']:
        if c.get('tr'):
            continue
        try:
            y = int(str(c['t'])[:4])
        except Exception:
            continue
        if y > 2003 or y < 1968:
            continue
        for d in re.split(r'[,;]\s*|\s+(?=\d)', c.get('d') or ''):
            if not d:
                continue
            k = key(d)
            u = links.get((y, k)) or links.get((y, bare(k))) or links.get((y, f'{str(y)[2:]}-{k}'))
            if u:
                c['tr'] = u
                n[y] = n.get(y, 0) + 1
                break
    print('linked', sum(n.values()), dict(sorted(n.items())))
    if n:
        out = pre + json.dumps(S, ensure_ascii=False, separators=(',', ':')) + ';'
        open(p, 'w', encoding='utf-8', newline='').write(out)


main()
