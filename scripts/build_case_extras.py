"""What one Supreme Court case page needs from five site-wide files, in small files by case.

A case page used to download the whole of each list to show one row of it (about 1.3 MB gzipped). This writes, for every
case, its row of each into 256 files, docs/data/casex/<xx>.js, named by the same hash of the id as docs/data/case/:

    window.CASEX_<xx> = {"<case id>": {"v": votes.js, "t": case-tags.js, "w": sc-lower.js, "i": issues.js,
                                       "s": official syllabus beside an Oyez summary (data/syllabi/, syllabi_both.py),
                                       "n": the issues it is filed under, [[Code section, place, issue, law]] (issue-index.js),
                                       "d": the words its opinions define (build_defined_words.py)}}

and docs/data/casex/t.js (window.CASEX_T), the name tables the rows point into. app.js casePart(name, id) puts the two
together in the shape of the full file. Values are copied unchanged. Writes only files whose content changed.
scripts/stamp.sh runs it (not with "code"):
    python scripts/build_case_extras.py
"""
import glob, json, os

from build_case_shards import N, bucket, load_js

DATA, OUT = 'docs/data', 'docs/data/casex'
FILES = {'votes': 'v', 'sc-lower': 'w', 'issues': 'i'}


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def write(path, text):
    try:
        if open(path, encoding='utf-8').read() == text:
            return 0
    except FileNotFoundError:
        pass
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    return 1


def syllabi():
    out = {}
    for f in sorted(glob.glob('data/syllabi/*.js')):
        s = open(f, encoding='utf-8').read()
        s = s[s.index('Object.assign(') + len('Object.assign('):]
        out.update(json.JSONDecoder().raw_decode(s[s.index(',') + 1:])[0])
    return out


def main():
    rows, tables = {}, {}
    for name, key in FILES.items():
        d = load_js(f'{DATA}/{name}.js')
        tables[name] = {k: v for k, v in d.items() if k != 'c'}
        for cid, r in d['c'].items():
            rows.setdefault(cid, {})[key] = r
    for key, d in (('t', load_js(f'{DATA}/case-tags.js')), ('s', {k: {'h': v['h'], 'cite': v.get('cite')} for k, v in syllabi().items()})):
        for cid, r in d.items():
            rows.setdefault(cid, {})[key] = r
    X = load_js(f'{DATA}/issue-index.js')
    for cid, places in json.load(open('data/issue_cases.json', encoding='utf-8')).items():
        rows.setdefault(cid, {})['n'] = [[t['k'], t['i'], t['t'], X['s'][t['k']]] for t in (X['t'][p] for p in places)]
    for cid, words in json.load(open('data/defined_cases.json', encoding='utf-8')).items():
        rows.setdefault(cid, {})['d'] = words
    shards = {format(i, '02x'): {} for i in range(N)}
    for cid in sorted(rows):
        shards[bucket(cid)][cid] = rows[cid]
    os.makedirs(OUT, exist_ok=True)
    changed = write(f'{OUT}/t.js', f'window.CASEX_T={dumps(tables)};\n')
    for k, recs in shards.items():
        changed += write(f'{OUT}/{k}.js', f'window.CASEX_{k}={dumps(recs)};\n')
    print(f'case extras: {len(rows)} cases, {sum(os.path.getsize(p) for p in glob.glob(OUT + "/*.js")) / 1e6:.1f} MB; {changed} files changed')


if __name__ == '__main__':
    main()
