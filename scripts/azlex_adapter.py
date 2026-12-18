"""Arizona Revised Statutes from AZLex (github.com/justinrainbow/azlex-data), replacing the volunteer-mirror text.

AZLex is an SQLite index of the A.R.S. whose 2026 compilation is azleg.gov's own section pages, read October 17 to
November 28, 2026 at the rate azleg.gov's robots.txt asks (25,151 of the 25,158 sections the site lists). The data release
is dedicated to the public domain (CC0 1.0); the statute text itself is a government edict. Not the official edition: the
official A.R.S. is published commercially, so the site keeps its "check the Legislature's page" note and links each
section to its azleg.gov page.

  python scripts/azlex_adapter.py --fetch     download the release (about 1.9 GB) to ../Statutes Data/AZLex and check its sha256
  python scripts/azlex_adapter.py --check     counts, versions and title list, without building
  python scripts/build_state_codes.py az      build (tocqueville_adapter.build('az') reads this module's tree())
  python scripts/state_constitutions.py az    then put the constitution back into states.js

Shape: rows in the Tocqueville Tree format (title, chapter, article, section), so tocqueville_adapter.build_statutes makes the
outline and shards exactly as for the other states. A section printed in two versions (a delayed effective date: azleg.gov's
"(L25, Ch. 60, sec. 1. Eff. 1/1/28)" line) keeps the current one as the text and the other under "Also printed under this
number". Version numbers above 2 are a second azleg.gov URL for the same section: dropped when the text is the same.
"""
import hashlib
import json
import re
import sqlite3
import sys
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT.parent / 'Statutes Data' / 'AZLex'
DB = DATA / 'azlex.sqlite'
RELEASE = 'v2026.12.10'
URL = 'https://github.com/justinrainbow/azlex-data/releases/download/{tag}/{name}'
YEAR = 2026
UA = 'LexConstitutio-research/1.0 (+https://lexconstitutio.com)'


def fetch(tag=RELEASE):
    DATA.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL.format(tag=tag, name='MANIFEST.json'), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        man = r.read()
    (DATA / 'MANIFEST.json').write_bytes(man)
    want = json.loads(man)['sha256']
    if DB.exists() and sha256(DB) == want:
        print('already current:', tag)
        return
    part = DB.with_suffix('.part')
    req = urllib.request.Request(URL.format(tag=tag, name='azlex.sqlite'), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=600) as r, open(part, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    got = sha256(part)
    if got != want:
        part.unlink()
        sys.exit(f'sha256 mismatch: {got} != {want}')
    part.replace(DB)
    print('saved', tag, DB)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def numkey(s):
    """'1.2' -> (1, 2); '9A' -> (9, 'A'); '120.21' -> (120, 21): azleg.gov's order"""
    return tuple(int(p) if p.isdigit() else p for p in re.findall(r'\d+|[A-Za-z]+', s or ''))


def clean(md, key):
    """AZLex markdown -> plain lines: drop the '# 12-101. Heading' line, italics marks and escapes."""
    lines = md.split('\n')
    if lines and lines[0].startswith('# '):
        lines = lines[1:]
    out = []
    for ln in lines:
        ln = re.sub(r'(?<![\w*])_([^_\n]+)_(?![\w*])', r'\1', ln)
        ln = re.sub(r'\\([\\`*_{}\[\]()#+\-.!|>])', r'\1', ln)
        ln = re.sub(r'^\|+\s*', '', ln)          # azleg.gov's indent marks in fee schedules (3-3452)
        if ln.strip():
            out.append(ln.rstrip())
    return '\n'.join(out)


def source_line(url, fetched):
    page = url.replace('http://', 'https://')
    import datetime
    d = datetime.date.fromisoformat(fetched[:10])
    return f'<a href="{page}" target="_blank" rel="noopener">azleg.gov</a>, read {d:%B} {d.day}, {d.year}'


def connect():
    if not DB.exists():
        sys.exit(f'{DB} missing: run python scripts/azlex_adapter.py --fetch')
    return sqlite3.connect(f'file:{DB.as_posix()}?mode=ro', uri=True)


def tree():
    """-> (Tocqueville Tree of the 2026 compilation, {(section, version): azleg url line}, summary)"""
    from tocqueville_adapter import Tree, AZ_TITLES
    db = connect()
    heads = {(t, c, a): n for t, c, a, n in db.execute('select title,chapter,article,name from headings where compilation_year=?', (YEAR,))}
    rows = db.execute('select section,version,title,chapter,article,heading,source_url,fetched_at,body_z from section_versions '
                      'where compilation_year=? order by title, section, version', (YEAR,)).fetchall()
    first = {}
    secs = []
    dropped = 0
    for sec, ver, t, ch, art, head, url, fetched, bz in rows:
        text = clean(zlib.decompress(bz).decode('utf-8'), sec)
        if ver > 2 and first.get(sec) == text:
            dropped += 1
            continue
        first.setdefault(sec, text)
        secs.append((sec, ver, t, ch or '', art or '', head, url, fetched, text))
    secs.sort(key=lambda r: (r[2], numkey(r[3]), numkey(r[4]), numkey(r[0].split('-', 1)[1]), r[1]))
    root = 'us-az/ars'
    nodes, made, links = [], set(), {}
    o = 0

    def add(i, par, level, num, heading, **kw):
        nonlocal o
        o += 1
        nodes.append((i, par, level, num, kw.get('cite'), heading, kw.get('text'), 'in force', o, o))
        made.add(i)

    for sec, ver, t, ch, art, head, url, fetched, text in secs:
        ti = f'{root}/title-{t}'
        if ti not in made:
            add(ti, root, 'title', str(t), AZ_TITLES.get(str(t), ''))
        par = ti
        if ch:
            ci = f'{ti}/chapter-{ch}'
            if ci not in made:
                add(ci, ti, 'chapter', ch, (heads.get((t, ch, '')) or '').strip())
            par = ci
            if art:
                ai = f'{ci}/article-{art}'
                if ai not in made:
                    add(ai, ci, 'article', art, (heads.get((t, ch, art)) or '').strip())
                par = ai
        sid = f'{par}/{sec}/v{ver}'
        add(sid, par, 'section', sec, head, cite=f'A.R.S. § {sec}', text=text)
        links[sid] = source_line(url, fetched)
    summary = dict(sections=len({r[0] for r in secs}), versions=len(secs), dropped_dupes=dropped,
                   titles=len({r[2] for r in secs}), read_from=min(r[7] for r in secs)[:10], read_to=max(r[7] for r in secs)[:10])
    return Tree(None, root, rows=nodes), links, summary


def note_line(text):
    """'(L25, Ch. 60, sec. 1. Eff. 1/1/28)' at the top of a section, or ''"""
    m = re.match(r'\((L\d\d,[^)\n]*Eff\.[^)\n]*)\)', text)
    return m.group(1) if m else ''


def section_extra(node, sec, links):
    """Per-section azleg.gov link and, for a delayed-effect version, its effective-date line as the version's note."""
    link = links.get(node['id'])
    if link:
        sec['src'] = (sec['src'] + ' ' if sec.get('src') else '') + link
    eff = note_line(node['text'] or '')
    if eff:
        eff = re.sub(r'^L(\d\d),', lambda m: f'Laws 20{m.group(1)},', eff)
        sec['editionNote'] = eff.replace(' Eff. until ', ' In force until ').replace(' Eff. ', ' Takes effect ')
        if sec['b'] and len(sec['b']) > 1 and re.fullmatch(r'\(L\d\d,[^)]*\)', sec['b'][0][2].strip()):
            sec['b'] = sec['b'][1:]          # shown as the note above the text
    return sec


def check():
    t, links, summary = tree()
    print(json.dumps(summary))
    tops = t.kids[t.root]
    print(len(tops), 'titles:', ' '.join(n['number'] for n in tops))


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch(*[a for a in sys.argv[1:] if a.startswith('v20')][:1])
    elif '--check' in sys.argv:
        check()
    else:
        print(__doc__)
