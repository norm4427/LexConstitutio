"""Extract a book passage from an archive.org djvu text: body paragraphs only.
usage: bookx.py SRC.txt START_PHRASE END_PHRASE OUT.json [--fnlen N] [--head REGEX]
Pages are split on 3+ newlines; the first line of a page that looks like a running head is dropped; footnote blocks are
blocks whose lines run longer than the body measure (small type) or that start with a footnote mark after the body.
Writes a list of pages: {page, head, body:[block lines...], notes:[...]} for review; nothing is corrected here."""
import sys, re, json, statistics
src, a, b, out = sys.argv[1:5]
args = sys.argv[5:]
fnlen = int(args[args.index('--fnlen') + 1]) if '--fnlen' in args else 74
t = open(src, encoding='utf-8').read()
def norm_find(ph, start=0):
    pat = re.compile(r'\s+'.join(re.escape(w) for w in ph.split()), re.I)
    m = pat.search(t, start); return m
ma = norm_find(a, int(args[args.index('--from') + 1]) if '--from' in args else 0); mb = norm_find(b, ma.start())
seg = t[ma.start():mb.end()]
# back up to the start of the page holding START so the page number is known
pre = t.rfind('\n\n\n', 0, ma.start()); seg_full = t[pre:mb.end()]
pages = re.split(r'\n{3,}', seg_full)
res = []
for pg in pages:
    blocks = [bl for bl in re.split(r'\n\s*\n', pg) if bl.strip()]
    if not blocks: continue
    head = ''
    first = blocks[0].strip().split('\n')
    if len(first[0]) < 110 and re.search(r'\d{2,3}\s*$|^\s*\S{0,4}\d{2,3}\b|LIMITATIONS|CONSTITUTION|LAW OF THE LAND|AMENDMENT|^[A-Z\W\d ]{12,}$', re.sub(r'\s+', ' ', first[0])):
        head = first[0]; first = first[1:]
        blocks[0] = '\n'.join(first)
    body, notes = [], []
    infn = False
    for bl in blocks:
        lines = [re.sub(r'\s+', ' ', l).strip() for l in bl.split('\n') if l.strip()]
        if not lines: continue
        ml = statistics.median(len(l) for l in lines)
        mark = re.match(r"^[\d*'■•«a§†‡]{1,2}\s+[A-Z(\d]", lines[0])
        if infn or (ml > fnlen and len(lines) >= 1) or (body and mark and (ml > fnlen - 8 or len(lines) < 4)):
            infn = True; notes.append(lines)
        else:
            body.append(lines)
    res.append({'head': head, 'body': body, 'notes': notes})
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
for i, p in enumerate(res):
    print(f'--- page {i} head={p["head"]!r} body blocks={len(p["body"])} notes={len(p["notes"])}')
    for bl in p['body']: print('   B', len(bl), statistics.median(len(l) for l in bl), bl[0][:70])
    for bl in p['notes']: print('   N', len(bl), statistics.median(len(l) for l in bl), bl[0][:70])
