"""Fetch the Kentucky Revised Statutes (KRS) and the Kentucky Constitution from the Legislative Research Commission.

Source facts (checked Dec 2026): apps.legislature.ky.gov has no robots.txt (404); legislature.ky.gov's robots.txt
disallows only /_Layouts/, /SiteAssets/, /Lists/, /_catalogs/, /WorkflowTasks/; no crawl-delay. The disclaimer page
(legislature.ky.gov/policies-security/Pages/Disclaimers.aspx) disclaims liability/accuracy and does not restrict
automated use; page footers say 'Copyright 2026 Kentucky Legislative Research Commission, All rights reserved'.
There is no bulk or per-chapter file: /law/statutes/ lists ~750 chapters (chapter.aspx?id=N, an HTML list of section
numbers, titles and statute.aspx?id=M links), and statute.aspx?id=M returns one small PDF per section
(content-disposition KRS<ch>_<sec>(K).pdf). The Constitution is an HTML table of contents (/law/constitution) whose links
(/Law/Constitution/Constitution/ViewConstitution?rsn=N) each return one small PDF (preamble, sections 1-263, schedule).

One request a second, resumable, timeouts retried, DONE when everything is cached. About 5 hours.

  python scripts/fetch_kentucky_code.py
  python scripts/fetch_kentucky_code.py --constitution     # only the constitution PDFs (constitution/<rsn>.pdf)
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statefetch_common import Fetcher, ROOT

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'ky')
HOST = 'https://apps.legislature.ky.gov'


def fetch_constitution(f):
    toc = f.get(HOST + '/law/constitution', os.path.join(RAW, 'constitution.html')).decode('utf-8', 'replace')
    rsns = []
    for r in re.findall(r'ViewConstitution\?rsn=(\d+)', toc):
        if r not in rsns:
            rsns.append(r)
    for r in rsns:
        f.get('%s/Law/Constitution/Constitution/ViewConstitution?rsn=%s' % (HOST, r), os.path.join(RAW, 'constitution', r + '.pdf'))
    print(len(rsns), 'constitution pages', flush=True)


def main():
    os.makedirs(RAW, exist_ok=True)
    f = Fetcher()
    if '--constitution' in sys.argv:
        fetch_constitution(f)
        return
    home = f.get(HOST + '/law/statutes/', os.path.join(RAW, 'statutes_index.html')).decode('utf-8', 'replace')
    chapters = []
    for m in re.finditer(r'href="chapter\.aspx\?id=(\d+)">([^<]*)<', home):
        if m.group(1) not in [c[0] for c in chapters]:
            chapters.append((m.group(1), m.group(2).strip()))
    print(len(chapters), 'chapters', flush=True)
    fetch_constitution(f)
    secs = []  # (chapter id, statute id, label)
    for cid, name in chapters:
        d = f.get('%s/law/statutes/chapter.aspx?id=%s' % (HOST, cid), os.path.join(RAW, 'chapters', cid + '.html'))
        d = d.decode('utf-8', 'replace')
        for sid, label in re.findall(r'href="statute\.aspx\?id=(\d+)">([^<]*)<', d):
            if (cid, sid) not in [(a, b) for a, b, _ in secs[-400:]]:
                secs.append((cid, sid, label.strip()))
    print(len(secs), 'sections', flush=True)
    json.dump({'chapters': chapters, 'sections': secs}, open(os.path.join(RAW, 'lists.json'), 'w'))
    for n, (cid, sid, label) in enumerate(secs, 1):
        f.get('%s/law/statutes/statute.aspx?id=%s' % (HOST, sid), os.path.join(RAW, 'sections', cid, sid + '.pdf'))
        if n % 500 == 0:
            print(n, 'of', len(secs), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d sections\n' % len(secs))
    print('done', flush=True)


if __name__ == '__main__':
    main()
