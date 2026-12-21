"""Which doctrines each Supreme Court case shaped, for the "Doctrines" panel on case pages.

Turns the doctrine pages' full case lists (docs/data/doctrine-lists/<id>.js, scripts/build_doctrines.py; no caps, so a
case past a doctrine page's first 400 still names the doctrine) around: for every case listed on a research doctrine page
(#/doctrines/<id>), the doctrines that list it, how the case got on each list, and the side (camp) the case took where the
doctrine page already names one. No new matching and no new text: every row is copied from those lists and doctrines.js.

Sides come from two places, both already shown on the doctrine pages:
  - the taxonomy's leading opinions for each camp (scripts/doctrine_taxonomy.py), with the opinion meant when it is not
    the Court's (e.g. "Thomas, J., concurring");
  - the camp labels Claude assigned to the most cited cases (data/doctrine_labels.json), marked AI-assigned on the page.

Output: docs/data/case-doctrines/<x>.js, 16 one-line files, window.CASE_DOC_<x> = {"<case id>": [[doctrine id, source
bits, [[camp id, camp name, opinion note, "lead" | "ai"], ...]], ...]}. Source bits as in doctrines.js: 1 Guide or leading
opinion, 2 topic tag (AI), 4 Supreme Court Database issue, 8 named in the summary, 32 assigned at grant from the question
presented (AI), 64 the question presented names the doctrine, 128 reviewed citations; plus 16, set here in place of 1 when
the case's only claim to "Guide or leading opinion" is being a key case in an Advanced doctrine section that several doctrine
pages share (e.g. "C. Other fundamental-rights domains" lists Heller, Saenz and Reynolds v. Sims, so every page using the
section lists all three). The case page shows those rows, like topic tags and SCDB issues, under "Also listed on". A case goes to the file named by the
first hex digit of the FNV-1a hash of its id (the same hash as docs/data/case/, scripts/build_case_shards.py), so the
case page knows which file to ask for. Doctrine names come from docs/data/doctrines-index.js at run time.

Run from the repo root after build_doctrines.py:  python scripts/build_case_doctrines.py
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_case_shards import bucket, load_js   # noqa: E402

SRC, OUT = 'docs/data/doctrines.js', 'docs/data/case-doctrines'
LISTS = 'docs/data/doctrine-lists'


def full_cases(d, lists=LISTS):
    """A doctrine's every case [[id, bits], ...] from its full-list file; the capped list in doctrines.js if there is none."""
    p = os.path.join(lists, d['id'] + '.js')
    return load_js(p)['c'] if os.path.exists(p) else d['cases']
GUIDE, ADVANCED = 'docs/data/guide.js', 'docs/data/advanced.js'


def build(src=SRC, out=OUT, lists=LISTS):
    D = load_js(src)
    G = {t['id']: {c.get('id') for c in t.get('cases', [])} for t in load_js(GUIDE)['topics']}
    ADV = {p['id'] + '/' + x['id']: {c.get('id') for c in x.get('cases', [])} for p in load_js(ADVANCED)['parts'] for x in p['sections']}
    shared = collections.Counter(a[0] for d in D['d'] for a in d.get('adv') or [])
    per = {}
    for d in D['d']:
        guide = set().union(*[G.get(g[0], set()) for g in d.get('guide') or []])
        own_ops = {cid for camp in d.get('camps') or [] for cid, _ in camp.get('ops') or []}
        sides = {}
        for camp in d.get('camps') or []:
            for cid, note in camp.get('ops') or []:
                sides.setdefault(cid, []).append([camp['id'], camp['name'], note or '', 'lead'])
        names = {camp['id']: camp['name'] for camp in d.get('camps') or []}
        for cid, cid_camp in ((d.get('lab') or {}).get('c') or {}).items():
            have = [s[0] for s in sides.get(cid, [])]
            if cid_camp in names and cid_camp not in have:
                sides.setdefault(cid, []).append([cid_camp, names[cid_camp], '', 'ai'])
        for cid, bits in full_cases(d, lists):
            if bits & 1 and not d.get('minor') and cid not in guide and cid not in own_ops:
                secs = [a[0] for a in d.get('adv') or [] if cid in ADV.get(a[0], set())]
                if secs and all(shared[x] > 1 for x in secs):
                    bits = (bits & ~1) | 16
            row = [d['id'], bits]
            if cid in sides:
                row.append(sides[cid])
            per.setdefault(cid, []).append(row)
    shards = {format(i, 'x'): {} for i in range(16)}
    for cid, rows in per.items():
        # the leading-case and named-in-summary rows first, then those with a side, then topic tags and SCDB issues
        rows.sort(key=lambda r: (0 if r[1] & 1 else 1 if len(r) > 2 else 2 if r[1] & (8 | 32 | 64 | 128) else 3 if r[1] & 16 else 4))
        shards[bucket(cid)[0]][cid] = rows
    os.makedirs(out, exist_ok=True)
    total = 0
    for k, recs in shards.items():
        text = f'window.CASE_DOC_{k}=' + json.dumps(dict(sorted(recs.items())), ensure_ascii=False, separators=(',', ':')) + ';\n'
        with open(os.path.join(out, k + '.js'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        total += len(text.encode('utf-8'))
    print(f'{len(per)} cases in {len(D["d"])} doctrines; {sum(len(r) for r in per.values())} rows; '
          f'{sum(1 for r in per.values() for x in r if len(x) > 2)} with a side; '
          f'{sum(1 for r in per.values() for x in r if x[1] & 16)} only via a shared Advanced section; {total // 1024} KB in 16 files')
    return per


if __name__ == '__main__':
    build()
