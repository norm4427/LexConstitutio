"""Fetch the Pennsylvania Consolidated Statutes (one HTML file per chapter) and the Pennsylvania Constitution
(title '00': one file per article) from the General Assembly's site (www.palegis.us).

Source facts (checked Dec 2026): robots.txt has no rule for '*' (only a UserWay scanner block), no crawl-delay; /legal
has only a DMCA agent notice, no terms against automated use. The statute viewer page is a shell; its text lives in an
iframe URL that serves plain HTML: /statutes/consolidated/view-statute?49&iFrame=true&txtType=HTM&ttl=18&div=0&chpt=25
(chapter) and the same with only ttl=18 (title table of contents, links every chapter and section). The title list is
the ttl=NN links on /statutes/consolidated; ttl=00 is the Constitution (chapters = articles).

One request a second, resumable, timeouts retried, DONE when everything is cached.

  python scripts/fetch_pennsylvania_code.py
"""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statefetch_common import Fetcher, ROOT

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'pa')
HOST = 'https://www.palegis.us'
IF = HOST + '/statutes/consolidated/view-statute?49&iFrame=true&txtType=HTM'


def main():
    os.makedirs(RAW, exist_ok=True)
    f = Fetcher()
    idx = f.get(HOST + '/statutes/consolidated', os.path.join(RAW, 'consolidated_index.html')).decode('utf-8', 'replace')
    titles = sorted(set(m.zfill(2) for m in re.findall(r'ttl=([0-9]+)', idx)))
    print(len(titles), 'titles (00 = Constitution)', flush=True)
    jobs = []  # (title, chapter query string, filename)
    for t in titles:
        d = f.get('%s&ttl=%s' % (IF, t), os.path.join(RAW, 'toc', 'ttl%s.html' % t)).decode('utf-8', 'replace')
        qs = set()
        for h in re.findall(r'href="([^"]*chpt=[^"]*)"', d):
            h = html.unescape(h)
            if 'sctn=' in h:
                continue
            q = h.split('?', 1)[1]
            q = re.sub(r'^txtType=HTM&', '', q)
            qs.add(q)
        for q in sorted(qs):
            name = re.sub(r'[^0-9A-Za-z]+', '_', q.replace('ttl=', 't').replace('div=', 'd').replace('chpt=', 'c').replace('subchpt=', 's')).strip('_')
            jobs.append((t, q, name))
    print(len(jobs), 'chapter files', flush=True)
    json.dump(jobs, open(os.path.join(RAW, 'chapters.json'), 'w'))
    for n, (t, q, name) in enumerate(jobs, 1):
        f.get('%s&%s' % (IF, q), os.path.join(RAW, 'chapters', 'ttl' + t, name + '.html'))
        if n % 50 == 0:
            print(n, 'of', len(jobs), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d chapter files, %d titles\n' % (len(jobs), len(titles)))
    print('done', flush=True)


if __name__ == '__main__':
    main()
