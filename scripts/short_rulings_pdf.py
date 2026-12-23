"""Opinions the Justices wrote on the Court's orders (dissents from a denial of review, statements respecting one, concurrences in a
stay), read from the order pages of the U.S. Reports PDFs on supremecourt.gov: bound volumes 502 on and the preliminary prints.

  python scripts/short_rulings_pdf.py --fetch            the PDFs not yet in data/raw/orders/ (one at a time, pausing between)
  python scripts/short_rulings_pdf.py --new              the opinions on orders of this Term and the last that are still slip opinions,
                                      from the Court's list of them -> data/raw/orders/items/slip-<Term>.json
  python scripts/short_rulings_pdf.py --read [VOL ...]   data/raw/orders/items/<file>.json for each PDF without one (all, or these volumes)

An item is an order ("No. 05-10671. Caldwell v. Quarterman ... Certiorari denied.") with the opinions printed under it, in the
opinion reader's format but without links; build_short_rulings.py adds those. Pages are read by layout (pdf_layout.py).
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdf_layout as pl  # noqa: E402
from build_opinions_slip import join_break, spell_ligatures  # noqa: E402

RAW = 'data/raw/orders'
SITE = 'https://www.supremecourt.gov/opinions/'
MONTH = 'January|February|March|April|May|June|July|August|September|October|November|December'
DATE = re.compile(r'^(%s) (\d{1,2}), (\d{4})$' % MONTH)
ENTRY = re.compile(r'^(?:Nos?\. ?[\dA-Z]|In re |Ex parte |[A-Z]-?\d+\b)')
LEAD = pl.LEAD_ORDERS
AUTH = re.compile(r'^Statement of (?:The )?(?:Chief )?Justice [A-Z][\w’\']+\.$|^(?:(?:Statement|Opinion|Memorandum) of )?(?:The )?(?:Chief Justice|Justice) [A-Z]?.{0,300}?\b(?:dissenting|concurring|respecting)\b[^.]{0,220}\.[*†‡]*$')
HEADING = re.compile(r'^(?:Certiorari|Rehearings?|Miscellaneous|Affirmed|Appeals?|Probable|Habeas|Mandamus|Assignment|Dismissals?|Orders?|Vacated|'
                     r'Reversed|Attorneys?|Statement of Jurisdiction|Jurisdiction)\b[^.]{0,90}$')
SPLIT = re.compile(r'(?<!\bv)\. (?!v\. )(?=(?:C\. A\.|Sup\. ?Ct|Ct\. |App\. |D\. C\.|Dist\. |Super\. |Crim\. |Appeals? from|Application|Motion|Certiorari|On petition|'
                   r'Petition|Reported|Cir\. Ct|Super\. Ct|C\. M\. A|Commw|Int\. |Affirmed|Judgment|\[|Commonwealth Ct|Court of|Ct\.|Treatment|Commonw)|[\w.’\' ]{3,40}Ct\.)')
STOP_PAGE = re.compile(r'^(?:AMENDMENTS TO|INDEX$)')


def name_of(entry):
    """'No. 00-949 (00A504). Bush et al. v. Gore et al. Sup. Ct. Fla. Application ...' -> 'Bush et al. v. Gore et al'"""
    m = re.match(r'^Nos?\. ?(?:[\dA-Z][^.]*?(?:, Orig|, Misc)?)\. (.*)$', entry)
    return SPLIT.split(m.group(1) if m else entry)[0].strip(' .')


def text(L):
    return L.text().replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('ﬀ', 'ff').replace('ﬃ', 'ffi').replace('ﬄ', 'ffl')


def join(lines):
    s = ''
    for L in lines:
        t = text(L)
        m, w = re.search(r'([A-Za-z]+)-$', s), re.match(r'[a-z]+', t)
        s = s[:-1] + t if s.endswith('\xad') or m and w and join_break(m[1], w[0]) else s + t if m else s + ' ' + t if s else t
    return s.replace('\xad', '')


def do_fetch():
    r = subprocess.run(['curl', '-sf', SITE + 'USReports.aspx'], capture_output=True, text=True).stdout
    have = {f.lower() for f in os.listdir(RAW)} if os.path.isdir(RAW) else set()
    os.makedirs(RAW, exist_ok=True)
    for u in sorted(set(re.findall(r"href='((?:boundvolumes|preliminaryprint)/[^'#]+\.pdf)", r))):
        n = u.split('/')[1]
        if n.lower() in have:
            continue
        time.sleep(1.5)
        p = f'{RAW}/{n}'
        if subprocess.run(['curl', '-sf', '-m', '600', '-o', p + '.part', SITE + u]).returncode == 0:
            os.replace(p + '.part', p)
        else:
            print('not fetched', u, flush=True)


def order_pages(doc):
    """[(PDF page number, its lines)] of the order pages: the running head is "ORDERS" or "OCTOBER TERM", the second line has the date"""
    out = []
    for i, p in enumerate(doc):
        t = p.get_text()[:260]
        if not re.search(r'ORDERS|OCTOBER TERM|dissenting|concurring|Statement of|Opinion of', t) or re.search(r'\bCases? Report|INDEX', t[:60]):
            continue
        out.append(i)
    return out


def read(path):
    doc = pl.pymupdf.open(path)
    name = os.path.basename(path)
    vol = int(re.match(r'\d+', name).group(0))
    items, date, entry, item = [], None, [], None
    in_entry = False
    started = False
    blanks = 0

    def close():
        nonlocal item
        if item:
            items.append(item)
        item = None
    for i in order_pages(doc):
        ls = pl.page_lines(doc[i], spell_ligatures)
        if not ls:
            continue
        for L in ls:
            for c in L.ch:
                if c[0][0] in 'ﬀﬁﬂﬃﬄ':
                    c[0] = {'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi', 'ﬄ': 'ffl'}[c[0][0]] + c[0][1:]
        k = 0
        while k < len(ls) and k < 3 and ls[k].size < 9.6 and ls[k].y < ls[0].y + 32:
            k += 1
        head = text(ls[0])
        if head.startswith('ORDERS FOR'):                        # the first page of the orders has a title and no running head
            k = next((n for n, L in enumerate(ls) if DATE.match(text(L))), 0)
        if not k:
            continue
        m = re.match(r'^(\d{2,4}) \S', head) or re.search(r'\b(\d{2,4})$', head)
        page = int(m.group(1)) if m else None
        if head.startswith('ORDERS FOR'):
            nx = [text(L) for L in pl.page_lines(doc[i + 1], spell_ligatures)[:1]] if i + 1 < len(doc) else []
            m = re.match(r'^(\d{2,4}) \S', nx[0]) or re.search(r'\b(\d{2,4})$', nx[0]) if nx else None
            page = int(m.group(1)) - 1 if m else None
        elif len(ls) > 1 and k > 1 and not item:
            m = re.search(r'\b(%s) (\d{1,2}), (\d{4})' % MONTH, text(ls[1]))
            if m:
                date = '%s-%02d-%02d' % (m[3], MONTH.split('|').index(m[1]) + 1, int(m[2]))
        if head.startswith('ORDERS') or 'ORDERS' in head:
            started = True
        elif not started:
            continue
        if page and 1300 < page < 1400 and re.search(r'Circuit Justice|in Chambers|Opinion in Chambers', ' '.join(text(x) for x in ls[:6]), re.I):
            close()
            break
        body = [L for L in ls[k:] if L.size > 9.2]
        foot = [L for L in ls[k:] if L.size <= 9.2]
        if not body:
            continue
        base = min(L.x for L in body)
        j = 0
        if item:
            item['pages'].append(ls[:k])
        while j < len(body):
            L, t = body[j], text(body[j])
            ind = base + 5 < L.x < base + 16
            if L.x > base + 30 and DATE.match(t):
                close()
                d = DATE.match(t)
                date = '%s-%02d-%02d' % (d[3], MONTH.split('|').index(d[1]) + 1, int(d[2]))
                entry, in_entry = [], False
                j += 1
                continue
            if abs(L.x - base) < 3 and HEADING.match(t) and (j == 0 or L.y - body[j - 1].y > 14) and (j + 1 == len(body) or body[j + 1].x > base + 5):
                close()
                entry, in_entry = [], False
                j += 1
                continue
            if ind and in_entry and t.startswith('No') and re.search(r'(?:; and|;)$', text(entry[-1])):
                entry.append(L)
                j += 1
                continue
            if ind and ENTRY.match(t) and (t.startswith('No') or not item):
                close()
                entry, in_entry = [L], True
                at = (i, page)
                j += 1
                continue
            if ind and LEAD.match(t) and entry:
                n = 1
                while n < 7 and j + n < len(body) and body[j + n].x < base + 5 and not text(body[j + n - 1]).endswith('.'):
                    n += 1
                lab = join(body[j:j + n])
                if AUTH.match(lab) and 'took no part' not in lab and not re.search(r'\bwould\b|\bdissents?\b', lab):
                    if not item:
                        item = {'date': date, 'at': i, 'page': page, 'entry': join(entry), 'pages': [ls[:k]]}
                    in_entry = False
                    item['pages'][-1].extend(body[j:j + n])
                    j += n
                    continue
            if item:
                item['pages'][-1].append(L)
            elif in_entry:
                if ind and not text(entry[-1]).endswith('\xad') and len(entry) > 1 and text(entry[-1]).endswith('.'):
                    in_entry = False
                else:
                    entry.append(L)
            j += 1
        for it in ([item] if item else []) + [x for x in items[-3:] if x.get('last') is None or x['last'] == i]:
            if it.get('last') is None or it is item:
                it['pages'][-1].extend(foot)
            it['last'] = i
    close()
    out = []
    for it in items:
        r = pl.parse(None, spell_ligatures, join_break, cite=(vol, it['page']), pages=it['pages'], auth=AUTH)
        if not r:
            print('no opinion read:', name, it['page'], it['entry'][:60], flush=True)
            continue
        e = re.sub(r' ?\(O\. ?T\. ?\d{4}\)', '', re.sub(r'\s+', ' ', it['entry']))
        m = re.match(r'^Nos?\. ?([\dA-Z][^.]*?(?:, Orig|, Misc)?)\. (.*)$', e)
        out.append({'vol': vol, 'page': it['page'], 'date': it['date'], 'docket': (m.group(1) if m else '').replace('–', '-').replace('- ', '-'), 'name': name_of(e),
                    'entry': e, 'pdf': name, 'at': it['at'] + 1, 'ops': [{k: v for k, v in o.items() if k != 'unplaced'} for o in r[2] if o['p']]})
    return out


def caps(ls):
    """a slip opinion prints "JUSTICE THOMAS, dissenting." in small capitals: as "Justice Thomas, dissenting." """
    for i, L in enumerate(ls):
        if not re.match(r'^(?:(?:Statement|Opinion) of )?(?:THE )?(?:CHIEF )?JUSTICE ', text(L)):
            continue
        for M in ls[i:i + 4]:
            run = []
            for c in M.ch + [[' ', False, False]]:
                if c[0].isalpha() and c[0].isupper():
                    run.append(c)
                    continue
                for x in run[1:] if len(run) > 2 else []:
                    x[0] = x[0].lower()
                run = []
            if text(M).endswith('.'):
                break
    return ls


def listed(yy):
    """the Court's list of opinions on orders for one Term"""
    import html
    time.sleep(1)
    t = subprocess.run(['curl', '-sf', SITE + f'relatingtoorders/{yy}'], capture_output=True, text=True).stdout
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        td = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        a, d = re.search(r"href='(/opinions/[^'#]+\.pdf)", tr), re.match(r'(\d+)/(\d+)/(\d{2,4})$', td[0]) if td else None
        if a and d and len(td) > 2:
            out.append({'date': '20%s-%02d-%02d' % (d[3][-2:], int(d[1]), int(d[2])), 'docket': td[1], 'name': td[2].split(' Revisions:')[0], 'url': a.group(1)})
    return out


def do_new():
    """The Court lists these opinions by Term; one still in its own PDF (no U.S. page yet) is read here, the rest by --read."""
    import datetime
    t = datetime.date.today()
    yy = (t.year if t.month >= 10 else t.year - 1) % 100
    os.makedirs(RAW + '/items', exist_ok=True)
    for term in (yy - 1, yy):
        out = {}
        for r in listed(term):
            m = re.match(r'/opinions/(\d\dpdf/([\w.-]+\.pdf))', r['url'])
            if not m:
                continue
            p = f'{RAW}/{m.group(2)}'
            if not os.path.exists(p):
                time.sleep(1.5)
                if subprocess.run(['curl', '-sf', '-m', '300', '-o', p + '.part', SITE + m.group(1)]).returncode:
                    print('not fetched', r['url'], flush=True)
                    continue
                os.replace(p + '.part', p)
            pages = [caps(pl.page_lines(x, spell_ligatures)) for x in pl.pymupdf.open(p)]
            q = pl.parse(None, spell_ligatures, join_break, cite=(None, None), pages=pages, auth=AUTH)
            if not q:
                print('no opinion read:', r['name'], r['url'], flush=True)
                continue
            k = (r['docket'], r['date'])
            if k not in out:
                out[k] = {'vol': None, 'page': None, 'date': r['date'], 'docket': r['docket'].replace('–', '-'), 'name': r['name'], 'entry': '', 'pdf': m.group(1), 'at': 1, 'ops': []}
            have = {o['label'] for o in out[k]['ops']}
            out[k]['ops'] += [{a: b for a, b in o.items() if a != 'unplaced'} for o in q[2] if o['p'] and o['label'] not in have]
        with open(f'{RAW}/items/slip-{term}.json', 'w', encoding='utf-8') as h:
            json.dump(list(out.values()), h, ensure_ascii=False)
        print('Term 20%d:' % term, len(out), 'slip opinions on orders', flush=True)


def do_read(vols):
    from concurrent.futures import ProcessPoolExecutor
    os.makedirs(RAW + '/items', exist_ok=True)
    fs = sorted(f for f in os.listdir(RAW) if re.match(r'^\d{3}(BV|bv|US\dPP)', f) and f.endswith('.pdf'))
    fs = [f for f in fs if f[:3] in vols] if vols else [f for f in fs if not os.path.exists(f'{RAW}/items/{f[:-4]}.json')]
    with ProcessPoolExecutor(3) as ex:
        for f, r in zip(fs, ex.map(read, [f'{RAW}/{f}' for f in fs])):
            with open(f'{RAW}/items/{f[:-4]}.json', 'w', encoding='utf-8') as h:
                json.dump(r, h, ensure_ascii=False)
            print(f, len(r), 'orders with opinions', flush=True)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        do_fetch()
    if '--new' in sys.argv:
        do_new()
    if '--read' in sys.argv:
        do_read([a for a in sys.argv[1:] if a.isdigit()])
