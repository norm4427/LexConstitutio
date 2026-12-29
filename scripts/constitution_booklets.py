"""Reads New Mexico's and North Dakota's constitutions from the states' own PDFs into data/state-const/nm-1911.json and
nd-1889.json, which tocqueville_adapter.build_cons uses in place of the dataset's copies (Kansas: kansas_constitution.py).

New Mexico: the dataset was cut from the Secretary of State's booklet and lost everything after a page break, so 109 of 260
sections stopped in mid-sentence, and article I and four sections were missing. North Dakota: its constitution has no section
headings, and the dataset took the first line of the text for one; the Preamble and the Transition Schedule were missing.

    python scripts/constitution_booklets.py nm NM_Constitution.pdf     # https://www.sos.nm.gov/wp-content/uploads/2025/01/NM_Constitution_-2025-for-SOS.pdf
    python scripts/constitution_booklets.py nd DIR                     # https://ndlegis.gov/constit/ : preamble.pdf, a01.pdf ... a16.pdf, ts.pdf (transition_schedule.pdf)

Needs pdftotext. Test: tests/test_state_constitutions_junk.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'data' / 'state-const'
SOURCE = {'nm': 'New Mexico Secretary of State, Constitution (sos.nm.gov, as amended through 2024, issued 2025), saved December 29, 2026',
          'nd': 'North Dakota Legislative Council, North Dakota Constitution (ndlegis.gov/constitution), saved December 29, 2026'}
FILES = {'nm': 'nm-1911.json', 'nd': 'nd-1889.json'}
FURNITURE = re.compile(r'^\s*(?:\d+|Page No\. \d+|© \d{4} State of New Mexico\..*|All rights reserved\.|NM_Constitution_.*|Article [IVX]+ – .*)\s*$')
LABEL = re.compile(r'\s*(?:\(?(?:\d{1,2}|[a-zA-Z])[.)])\s')
TENS = re.compile(r'(?i)(?:twen|thir|for|fif|six|seven|eigh|nine)ty')
SMALL = {'of', 'the', 'and', 'to', 'with', 'than', 'on', 'for', 'in', 'other'}


def paragraphs(raw, hang=False):
    """The booklet's paragraphs. A line set in from the page's margin opens one; "\\x00" marks a centered line (titles).
    hang: the lines under a numbered item are set in too (North Dakota), so there a blank line or the item's number opens one."""
    out = []
    for page in raw.replace('\u00a0', ' ').split('\f'):
        ls = [l.rstrip() for l in page.split('\n')]
        ls = ['' if FURNITURE.match(l) else l for l in ls]
        ins = [len(l) - len(l.lstrip()) for l in ls if l.strip()]
        if not ins:
            continue
        margin = min(ins)
        blank = top = True
        for l in ls:
            if not l.strip():
                blank = True
                continue
            d = len(l) - len(l.lstrip()) - margin
            if d > 9 and not out[-1:] == [] and not blank and not out[-1].startswith('\0') and len(out[-1].split('\n')[-1]) > 60:
                d = 1      # the hanging lines of a numbered item
            if hang and top and d > 9 and out and not out[-1].startswith('\0') and out[-1][-1] not in '.:;"”':
                d = 1      # such an item, going on on the next page
            if d > 9 and (blank or out[-1].startswith('\0') or l.strip().isupper()):
                out.append('\0' + l.strip())
            elif hang and out and not out[-1].startswith('\0'):
                ended = re.search(r'[.:;]["”]?$|(?:; and|; or)$|^(?:Sec\.|Section) [\d.]+$', out[-1])
                item = LABEL.match(l + ' ') or re.match(r'\s*Sections? \d', l)
                ended = ended or item and out[-1].endswith(', and')
                new = ended and (item or blank and (d >= 2 or not top))
                out[-1:] = [out[-1], l.strip()] if new else [f'{out[-1]}\n{l.strip()}']
            elif not out or out[-1].startswith('\0') or d >= 2 and (blank or LABEL.match(l) or d < 6) or re.match(r'\s*(?:Sec\.|Section) \d+(?:\.\d+)?\.(?: ?[\[A-Z]|$)', l) and blank:
                out.append(l.strip())
            else:
                out[-1] += '\n' + l.strip()
            blank = top = False
    return out


def whole(p, raw):
    """A paragraph on one line, with the words divided at line ends put back together. A soft hyphen after the hyphen means the
    word is spelled with one ("thirty-" / "seventh")."""
    def one(m):
        joined, hyphened = m[1] + m[2], f'{m[1]}-{m[2]}'
        spelled = lambda w: re.search(r'(?i)(?<![\w-])' + re.escape(w) + r'(?![\w-])', raw)
        return hyphened if spelled(hyphened) and not spelled(joined) or TENS.fullmatch(m[1]) else joined
    p = re.sub(r'-\u00ad\s*', '-', p)
    p = re.sub(r'(\w+)-\n(\w+)', one, p.replace('\u00ad', ''))
    return ' '.join(p.split())


def title(t):
    ws = t.split()
    return ' '.join(w.lower() if i and w.lower() in SMALL else w[:1].upper() + w[1:].lower() for i, w in enumerate(ws)) if t.isupper() else t


def parse(raw, hang=False):
    """{'preamble': text, 'articles': [{'a', 't', 'secs': [{'n', 'h', 'text', 'st'}]}]}"""
    flat = re.sub(r'-\u00ad\s*', '-', raw)
    out, art, sec, pre, titles = {'preamble': '', 'articles': []}, None, None, False, False
    for p in paragraphs(raw, hang):
        center = p.startswith('\0')
        t = whole(p.lstrip('\0'), flat)
        m = re.fullmatch(r'ARTICLE ([IVXL]+)|(TRANSITION SCHEDULE)', t)
        if m:
            art = {'a': m[1] or 'SCH', 't': '' if m[1] else 'Transition Schedule', 'secs': []}
            out['articles'].append(art)
            sec, pre, titles = None, False, bool(m[1])
            continue
        if t == 'PREAMBLE':
            pre = True
            continue
        if pre:
            out['preamble'] = (out['preamble'] + '\n' + t).strip()
            continue
        if art is None:
            continue
        if titles and not art['t'] and not center:      # a long title, set in less than the short ones, with the list of sections after it
            art['t'] = title(re.split(r'\s*\bSec\.', t)[0])
            titles = False
            continue
        if titles and center and t != 'Sec.':
            art['t'] = f'{art["t"]} {title(t)}'.strip()
            continue
        titles = False
        m = re.match(r'(?:Sec\.|Section) (\d+(?:\.\d+)?)\. ?(.*)$', t, re.S)
        if m:
            sec = {'n': m[1], 'h': '', 'text': m[2]}
            h = re.match(r'\[(.*?)\]\s*(.*)$', m[2], re.S)
            if h:
                sec.update(h=h[1].rstrip('.'), text=h[2])
            if re.fullmatch(r'Repealed\.|Renumbered\.', sec['text']):
                sec.update(h=sec['text'].rstrip('.'), text='', st=sec['text'].rstrip('.').lower())
            art['secs'].append(sec)
        elif re.match(r'Sections? \d+ (?:to|and|through) \d+\. (?:Repealed|Renumbered)', t):
            sec = None
        elif sec is not None:
            sec['text'] += ('\n' if sec['text'] else '') + t
        elif not center and t != 'Sec.' and not re.match(r'\d+\.\s', t):
            art['intro'] = (art.get('intro', '') + '\n' + t).strip()
    return out


def read(pdf):
    return subprocess.run(['pdftotext', '-layout', str(pdf), '-'], capture_output=True, check=True).stdout.decode('utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in FILES:
        sys.exit(__doc__)
    st, src = sys.argv[1], Path(sys.argv[2])
    raw = '\f'.join(read(src / f'{f}.pdf') for f in ['preamble'] + [f'a{i:02}' for i in range(1, 17)] + ['ts']) if src.is_dir() else read(src)
    d = parse(raw, st == 'nd')
    (HERE / FILES[st]).write_text(json.dumps({'source': SOURCE[st], **d}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for a in d['articles']:
        print(a['a'], a['t'], len(a['secs']), a.get('intro', '')[:80])
