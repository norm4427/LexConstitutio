"""Fetch Minnesota Statutes (one HTML page per chapter) and the Minnesota Constitution from the Revisor of Statutes
(www.revisor.mn.gov). robots.txt for '*' disallows only /alpha/, /beta/, /search/doc_result.php, status pages; no
crawl-delay. Chapter list: /statutes/ lists the ~100 'parts' (/statutes/part/<NAME>), each linking /statutes/cite/<ch>.
Each chapter's whole text is one page, /statutes/cite/<ch>/full (the plain /cite/<ch> page is only a table of sections).
Constitution: /constitution/ (one page). One request a second, resumable, DONE file when complete.

  python scripts/fetch_minnesota_code.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statefetch_common import Fetcher, ROOT

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'mn')
HOST = 'https://www.revisor.mn.gov'


def main():
    os.makedirs(RAW, exist_ok=True)
    f = Fetcher()
    idx = f.get(HOST + '/statutes/', os.path.join(RAW, 'statutes_index.html')).decode('utf-8', 'replace')
    parts = sorted(set(re.findall(r'href="(https://www\.revisor\.mn\.gov/statutes/part/[^"]+)"', idx)))
    print(len(parts), 'parts', flush=True)
    chapters = set()
    for n, u in enumerate(parts, 1):
        d = f.get(u, os.path.join(RAW, 'parts', '%03d.html' % n)).decode('utf-8', 'replace')
        chapters |= set(re.findall(r'/statutes/cite/([0-9]+[A-Z]?)"', d))
    chapters = sorted(chapters, key=lambda c: (int(re.match(r'\d+', c).group()), c))
    print(len(chapters), 'chapters', flush=True)
    json.dump(chapters, open(os.path.join(RAW, 'chapters.json'), 'w'))
    f.get(HOST + '/constitution/', os.path.join(RAW, 'constitution.html'))
    for n, c in enumerate(chapters, 1):
        f.get('%s/statutes/cite/%s/full' % (HOST, c), os.path.join(RAW, 'chapters', c + '.html'))
        if n % 25 == 0:
            print(n, 'of', len(chapters), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d chapters\n' % len(chapters))
    print('done', flush=True)


if __name__ == '__main__':
    main()
