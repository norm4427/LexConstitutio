"""Cache full Vermont chapters, one request per 30 seconds. Run with --fetch.

Checked Dec 14, 2026: legislature.vermont.gov/robots.txt asks for a 30s
delay and disallows four bill paths, not statutes. The site's disclaimers
(/home/site-resources/disclaimers) don't restrict reading or bulk access.
State website copyright applies to site materials. Use only statutory text,
never annotations. The legislature marks the online edition unofficial.
"""
import html
import json
from pathlib import Path
import re
import sys
from statefetch_common import Fetcher

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/vt'
HOST = 'https://legislature.vermont.gov'


def fetch():
    ROOT.mkdir(exist_ok=True, parents=True)
    f = Fetcher(delay=30.25)
    f.last = max((p.stat().st_mtime for p in ROOT.rglob('*') if p.suffix in ('.html', '.txt', '.404')), default=0)

    def get(url, name):
        path = ROOT / name
        if (ROOT / 'PAUSED').exists():
            raise SystemExit('Paused')
        data = f.get(HOST + url, str(path))
        if not data:
            raise ValueError(f'No content at {url}')
        text = data.decode('utf-8')
        if 'The Vermont Statutes Online' not in text or '</html>' not in text:
            raise ValueError(f'Unexpected page at {url}')
        return text

    home = get('/statutes/', 'index.html')
    titles = list(dict.fromkeys(re.findall(r'href="/statutes/title/(\d+[A-Z]?)"', home)))
    if len(titles) < 33:
        raise ValueError('Check title list')
    chapters = []
    for t in titles:
        title = get(f'/statutes/title/{t}', f'titles/{t}.html')
        chs = list(dict.fromkeys(re.findall(fr'href="/statutes/chapter/{t}/([\w.-]+)"', title)))
        if not chs:
            raise ValueError(f'No chapters: {t}')
        print(f'Title {t}: {len(chs)} chapters', flush=True)
        for c in chs:
            get(f'/statutes/fullchapter/{t}/{c}', f'chapters/{t}/{c}.html')
            chapters.append((t, c))
            print(f'{len(chapters)} chapters cached, latest {t}/{c}', flush=True)
    (ROOT / 'lists.json').write_text(json.dumps(chapters))
    (ROOT / 'DONE').write_text(f'{len(chapters)} chapters')


def plain(fragment):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', fragment)).split())


def sections(page):
    """Review candidate text without reproducing catchlines (see 1 V.S.A. 51).

    Return section numbers and body paragraphs; flag all unusual blocks for
    review before publication, including ranges, tables and editorial notes.
    """
    blocks = re.findall(r'<li>\s*<p></p>\s*<div>(.*?)</div>\s*</li>', page, re.S)
    if not blocks or len(blocks) != len(re.findall(r'<b>\s*\xa7', page)):
        raise ValueError('Unexpected section markup')
    for block in blocks:
        paras = [plain(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>', block, re.S)]
        if not paras or ' '.join(paras) != plain(re.sub(r'</p>', ' ', block)):
            raise ValueError('Unparsed text')
        first = paras.pop(0)
        m = re.fullmatch(r'\xa7\s*([\w.-]+)\.\s+(.+)', first)
        key = m[1] if m else first.split('. ')[0]
        if not m or re.search(r'<table|<img|\[|editor.s note|annotation', block, re.I):
            yield key, 'review', []
        elif not paras:
            yield key, 'repealed' if m[2].startswith('Repealed.') else 'review', []
        else:
            paras[-1] = re.sub(r'\s*\((?:Added|Amended|Redesignated|Renumbered) \d{4},.*\)\s*$', '', paras[-1])
            yield key, 'text', [p for p in paras if p]


def check():
    from collections import Counter
    counts = Counter()
    for path in sorted((ROOT / 'chapters').glob('*/*.html')):
        try:
            for key, status, paragraphs in sections(path.read_text(encoding='utf-8')):
                counts[status] += 1
        except ValueError as exc:
            print(path.name, exc)
            counts['unparsed chapters'] += 1
    print(dict(counts))


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    if '--check' in sys.argv:
        check()
