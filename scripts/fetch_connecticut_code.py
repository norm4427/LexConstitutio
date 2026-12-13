"""Fetch the Connecticut General Statutes (one HTML file per chapter) from the General Assembly (www.cga.ct.gov) and the
Connecticut Constitution (PDF).

Source facts (checked Dec 2026): robots.txt for '*' disallows /cgi-bin/, /asp/cgabillstatus/, /asp/menu/, /audio/,
/html/, /images/, /js/, /legpics/, /Misc/, /spincludes/; no crawl-delay. Paths used here (/current/pub/..., and
/asp/Content/constitutions/...) are allowed. /current/pub/titles.htm lists title_<NN>.htm pages, each listing
chap_<NNN>.htm chapters (a few title or chapter names carry letters, e.g. title_02c.htm, chap_949a.htm). The chapter
pages are the edition 'revised to January 1, 2025'; the annual Supplement (/2026/sup/titles.htm) is NOT fetched here.

One request a second, resumable, timeouts retried, DONE when everything is cached.

  python scripts/fetch_connecticut_code.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statefetch_common import Fetcher, ROOT

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'ct')
HOST = 'https://www.cga.ct.gov'


def main():
    os.makedirs(RAW, exist_ok=True)
    f = Fetcher()
    idx = f.get(HOST + '/current/pub/titles.htm', os.path.join(RAW, 'titles.html')).decode('utf-8', 'replace')
    titles = sorted(set(re.findall(r'href="(title_[0-9a-z]+\.htm)"', idx)))
    print(len(titles), 'titles', flush=True)
    chapters = []
    for t in titles:
        d = f.get('%s/current/pub/%s' % (HOST, t), os.path.join(RAW, 'titles', t)).decode('utf-8', 'replace')
        for c in re.findall(r'href="(chap_[0-9a-z]+\.htm)"', d):
            if c not in chapters:
                chapters.append(c)
    print(len(chapters), 'chapters', flush=True)
    json.dump(chapters, open(os.path.join(RAW, 'chapters.json'), 'w'))
    f.get(HOST + '/asp/Content/constitutions/Constitution_State_CT.pdf', os.path.join(RAW, 'Constitution_State_CT.pdf'))
    for n, c in enumerate(chapters, 1):
        f.get('%s/current/pub/%s' % (HOST, c), os.path.join(RAW, 'chapters', c))
        if n % 25 == 0:
            print(n, 'of', len(chapters), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d chapters\n' % len(chapters))
    print('done', flush=True)


if __name__ == '__main__':
    main()
