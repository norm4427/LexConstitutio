"""Fetch the Revised Statutes of Missouri (RSMo: one HTML file per section, current version) and the Missouri
Constitution (one HTML file per section) from the Revisor of Statutes (revisor.mo.gov).

Source facts (checked Dec 2026): no robots.txt (the URL redirects to the home page); no terms page against automated
use; page footer says 'Missouri Legislature, all rights reserved' and the site says its statutes are 'uncertified and
unofficial'. No bulk download of the statutes exists (only PDFs of appendices/indexes), so the job is one request per
section: chapter lists (OneChapter.aspx?chapter=N, ~470 chapters from Home.aspx) give each section number; the section
page is /main/OneSection.aspx?section=565.020. The Constitution list is Home.aspx?constit=y, sections as
OneSection.aspx?section=I%20%20%20%201&constit=y (section ids keep their internal spaces).

One request a second, resumable, timeouts retried, DONE when everything is cached. About 5 hours.

  python scripts/fetch_missouri_code.py
"""
import html, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statefetch_common import Fetcher, ROOT

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'mo')
HOST = 'https://revisor.mo.gov'


def safe(s):
    return re.sub(r'[^0-9A-Za-z.]+', '_', s).strip('_')


def main():
    os.makedirs(RAW, exist_ok=True)
    f = Fetcher()
    home = f.get(HOST + '/main/Home.aspx', os.path.join(RAW, 'home.html')).decode('utf-8', 'replace')
    chapters = sorted(set(re.findall(r'OneChapter\.aspx\?chapter=([0-9A-Za-z]+)', home)),
                      key=lambda c: (int(re.match(r'\d+', c).group()), c))
    print(len(chapters), 'chapters', flush=True)
    secs = []  # (chapter, section)
    for c in chapters:
        d = f.get('%s/main/OneChapter.aspx?chapter=%s' % (HOST, c), os.path.join(RAW, 'chapters', c + '.html'))
        d = d.decode('utf-8', 'replace')
        seen = []
        for s in re.findall(r'PageSelect\.aspx\?section=([0-9A-Za-z.\-]+)&amp;bid=', d):
            if s not in seen:
                seen.append(s)
        secs += [(c, s) for s in seen]
    print(len(secs), 'sections', flush=True)
    chome = f.get(HOST + '/main/Home.aspx?constit=y', os.path.join(RAW, 'constitution_index.html')).decode('utf-8', 'replace')
    csecs = []
    for s in re.findall(r'PageSelect\.aspx\?section=([^&"]+)&amp;bid=\d+&amp;constit=y', chome):
        s = html.unescape(s)
        if s not in csecs:
            csecs.append(s)
    print(len(csecs), 'constitution sections', flush=True)
    json.dump({'chapters': chapters, 'sections': secs, 'constitution': csecs}, open(os.path.join(RAW, 'lists.json'), 'w'))
    for n, s in enumerate(csecs, 1):
        f.get('%s/main/OneSection.aspx?section=%s&constit=y' % (HOST, urllib.parse.quote(s)),
              os.path.join(RAW, 'constitution', safe(s) + '.html'))
    for n, (c, s) in enumerate(secs, 1):
        f.get('%s/main/OneSection.aspx?section=%s' % (HOST, s), os.path.join(RAW, 'sections', c, s + '.html'))
        if n % 500 == 0:
            print(n, 'of', len(secs), flush=True)
    open(os.path.join(RAW, 'DONE'), 'w').write('%d sections, %d constitution sections\n' % (len(secs), len(csecs)))
    print('done', flush=True)


if __name__ == '__main__':
    main()
