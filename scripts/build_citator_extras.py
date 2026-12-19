"""Build two small files from the citator (docs/data/citator/*.js) and the verified overruled list (docs/data/overruled.js):

docs/data/citator-flags.js   window.CITATOR_FLAGS = {r: [ids], p: [ids], d: [ids], o: [ids], y: [ids], a: [ids]}
    The cases whose citator status is negative, so any page can put a flag beside a cited case without loading the
    citator's year files: r overruled (verified list), p overruled in part only (every verified pair for it is "in part"),
    d repudiated or abandoned without being expressly overruled (the list's rep entries: the Constitution Annotated's
    words or a later opinion's, e.g. Lochner v. New York; entries the source says were overruled in the text are left out),
    o limited (possible overruling or limiting language), y questioned, a relies on a later-overruled precedent (below).
    Green (followed) is left out on purpose: a flag beside every positive cite is noise, as in Westlaw's inline flags.

docs/data/at-risk.js   window.AT_RISK = {caseId: [[precedentId, overrulingId, overruleYear, inPart, depth, label, snippet|0], ...]}
    "Relies on overruled precedent", the public-data analogue of Westlaw's Overruling Risk and Shepard's At Risk:
    a case is listed when its opinions discussed a precedent in three or more sentences (depth, from the citator), the
    precedent was overruled in full (not only in part), the case and the precedent share a Supreme Court Database issue
    area, the
    majority's words did not distinguish, question or limit that precedent (label f or c), the case was decided before the
    Court overruled the precedent, and the case has not itself been overruled. It is a lead to check, not a verdict: the
    case may rest on other grounds, and the depth counts sentences in every opinion of the case, dissents included.
    The citator lists the 40 deepest discussions of each precedent, so every case that discusses an overruled
    precedent at length is covered; a case that mentions it once is not listed.

Pure Python, no downloads. Run from the repo root after build_citator.py and build_overruled.py:
    python scripts/build_citator_extras.py
"""
import glob, json, os, re

MIN_DEPTH = 3          # sentences: below this, a case only mentions the precedent (2 let in passing mentions)
RELY = {'f', 'c'}      # treatment labels that leave the reliance standing


def load_js(path):
    """Read a window.X data file of the site (plain assignment or Object.assign form) into a dict of globals."""
    s = open(path, encoding='utf-8').read()
    out, dec = {}, json.JSONDecoder()
    for m in re.finditer(r'Object\.assign\(window\.(\w+),', s):
        obj, _ = dec.raw_decode(s[m.end():])
        out.setdefault(m.group(1), {}).update(obj)
    if not out:
        for m in re.finditer(r'window\.(\w+)=(?!window)', s):
            obj, _ = dec.raw_decode(s[m.end():])
            out[m.group(1)] = obj
    return out


def build(citator, overruled, area=None):
    area = area or {}
    pairs = overruled.get('pairs', [])
    by_over = {}
    for p in pairs:
        if p['o'][0]:
            by_over.setdefault(p['o'][0], []).append(p)
    overruled_ids = set(by_over)
    flags = {'r': [], 'p': [], 'd': [], 'o': [], 'y': [], 'a': []}
    for cid, rec in citator.items():
        s = rec.get('s')
        if s == 'r' or cid in overruled_ids:
            ps = by_over.get(cid, [])
            (flags['p'] if ps and all(x.get('p') for x in ps) else flags['r']).append(cid)
        elif s in ('o', 'y'):
            flags[s].append(cid)
    for cid in overruled_ids - set(citator):           # overruled cases the citator has no record for
        ps = by_over[cid]
        (flags['p'] if all(x.get('p') for x in ps) else flags['r']).append(cid)

    flags['d'] = [r['c'][0] for r in overruled.get('rep', []) if r['c'][0] and r['c'][0] not in overruled_ids and not r['k'].startswith('Overruled')]

    risk = {}
    for oid, ps in by_over.items():
        rec = citator.get(oid)
        if not rec:
            continue
        # the earliest overruling: a case decided after it cannot have relied on the precedent in good standing
        # decision year of the overruling (g[3]); y is the term, a year earlier for decisions after New Year
        # only precedents overruled in full: a partial overruling (Yates v. United States, by Burks, on retrial after an
        # acquittal) often reaches a point the relying case never used, and the data can't tell which point it was
        ps = [x for x in ps if not x.get('p')]
        if not ps:
            continue
        first = min(ps, key=lambda x: (x['g'][3] or x.get('y') or 9999))
        year = first['g'][3] or first.get('y')
        if not year:
            continue
        for row in rec.get('l', []):
            cid, cy, depth, lab, snip = (row + [0] * 5)[:5]
            if not cid or cid in overruled_ids or cid == first['g'][0]:
                continue
            if depth < MIN_DEPTH or lab not in RELY or not cy or cy >= year:
                continue
            # same kind of question: the relying case and the precedent share a Supreme Court Database issue area
            if not area.get(cid) or area.get(cid) != area.get(oid):
                continue
            risk.setdefault(cid, []).append([oid, first['g'][0] or '', year, 1 if all(x.get('p') for x in ps) else 0, depth, lab, snip or 0])
    for cid in risk:
        risk[cid].sort(key=lambda r: (-r[4], r[2]))
    flags['a'] = sorted(c for c in risk if c not in overruled_ids)
    for k in flags:
        flags[k] = sorted(set(flags[k]))
    return flags, risk


def main():
    citator = {}
    for f in sorted(glob.glob('docs/data/citator/*.js')):
        citator.update(load_js(f).get('CITATOR', {}))
    overruled = load_js('docs/data/overruled.js')['OVERRULED']
    iss = load_js('docs/data/issues.js')['ISSUES']['c']
    flags, risk = build(citator, overruled, {k: v[0] for k, v in iss.items() if v})
    dump = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)
    open('docs/data/citator-flags.js', 'w', encoding='utf-8').write('window.CITATOR_FLAGS=' + dump(flags) + ';\n')
    open('docs/data/at-risk.js', 'w', encoding='utf-8').write('window.AT_RISK=' + dump(risk) + ';\n')
    print('flags:', {k: len(v) for k, v in flags.items()}, '| at risk:', len(risk), 'cases,',
          sum(len(v) for v in risk.values()), 'reliances')


if __name__ == '__main__':
    main()
