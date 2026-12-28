"""Shared helpers for the Supreme Court Database (SCDB) build scripts:
build_ratings.py, build_stats.py, build_models.py and add_scdb_cases.py.

Source: Harold J. Spaeth et al., Supreme Court Database, Version 2026 Release 01 (terms 1946-2025) and
Legacy Release 07 (terms 1791-1945), justice-centered data organized by citation (data/raw/scdb/csv/).
Value labels come from the SCDB online codebook, cached by scdb_codebook.py in data/raw/scdb/codebook/.
"""
import json, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = ['data/raw/scdb/csv/SCDB_Legacy_07_justiceCentered_Citation.csv',
       'data/raw/scdb/csv/SCDB_2026_01_justiceCentered_Citation.csv']
SRC = 'Supreme Court Database, Version 2026 Release 01 and Legacy Release 07 (Spaeth et al.)'
NUM = ['term', 'decisionType', 'petitioner', 'respondent', 'jurisdiction', 'adminAction', 'threeJudgeFdc', 'caseOrigin',
       'caseSource', 'lcDisagreement', 'certReason', 'lcDisposition', 'lcDispositionDirection', 'declarationUncon',
       'caseDisposition', 'caseDispositionUnusual', 'partyWinning', 'precedentAlteration', 'issue', 'issueArea',
       'decisionDirection', 'lawType', 'lawSupp', 'majOpinWriter', 'majVotes', 'minVotes', 'justice', 'vote', 'opinion',
       'direction', 'majority', 'firstAgreement', 'secondAgreement', 'caseSourceState', 'petitionerState', 'respondentState']
# Orally argued decisions with an opinion: signed opinion of the Court (1), orally argued per curiam (6),
# judgment of the Court (7). The usual SCDB selection for "full opinion" cases.
FULL = {1, 6, 7}


def path(p):
    return os.path.join(ROOT, p)


def load_votes():
    """One row per (case, justice). The citation-organized files repeat a justice's vote for each legal issue
    and provision; only the first row is kept."""
    frames = [pd.read_csv(path(f), encoding='latin-1', low_memory=False) for f in CSV]
    d = pd.concat(frames, ignore_index=True)
    for c in NUM:
        d[c] = pd.to_numeric(d[c], errors='coerce')
    d = d.dropna(subset=['justiceName'])
    d = d.drop_duplicates(['caseId', 'justiceName'], keep='first').reset_index(drop=True)
    return d


def codebook(var):
    p = path(f'data/raw/scdb/codebook/{var}.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def load_js(name):
    s = open(path(f'docs/data/{name}.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def write_js(name, glob, data):
    out = f'window.{glob}=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';'
    open(path(f'docs/data/{name}.js'), 'w', encoding='utf-8').write(out)
    return len(out)


def justice_ids():
    """SCDB justice code (e.g. 'JGRoberts') -> justice page id, from justices.js (build_justices.py)."""
    J = load_js('justices')
    return J['byCode'], {j['id']: j for j in J['justices']}


ISSUE_AREA = {1: 'Criminal Procedure', 2: 'Civil Rights', 3: 'First Amendment', 4: 'Due Process', 5: 'Privacy',
              6: 'Attorneys', 7: 'Unions', 8: 'Economic Activity', 9: 'Judicial Power', 10: 'Federalism',
              11: 'Interstate Relations', 12: 'Federal Taxation', 13: 'Miscellaneous', 14: 'Private Action'}


def dk_norm(d):
    """Docket numbers as one key (same rule as build_votes.py)."""
    import re
    d = (str(d) if d == d else '').replace('â', '-').replace('–', '-').replace('—', '-').strip().lower()
    m = re.match(r'^(?:no\.\s*)?(\d+),?\s*orig\.?$', d) or re.match(r'^\d{2}o(\d+)$', d) or re.match(r'^(\d+)-orig$', d)
    return f'{m.group(1)}-orig' if m else re.sub(r'^no\.\s*', '', d)


def match(first, cases):
    """SCDB caseId -> case id on the site, each case once. Several decisions can begin on one page of the U.S. Reports, and one
    docket number can carry several decisions in a Term (Reid v. Covert, 351 U.S. 487 and 354 U.S. 1), so neither the cite nor
    the docket is enough alone: the surest match goes first (own id, cite and party name, S. Ct. cite, cite and docket or date,
    docket and date), and a case already matched is not used again. first: one row per caseId."""
    import re
    generic = set('the of and vs in re ex parte united states state co company inc corp corporation et al board commission commissioner city county'.split())
    full = re.compile(r'^\d+ (?:U\.S\.|S\. Ct\.) \S+$')

    def words(s):
        return {w for w in re.findall(r'[a-z]{3,}', str(s).lower()) if w not in generic}

    def iso(s):
        m = re.match(r'(\d+)/(\d+)/(\d{4})', str(s))
        return f'{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}' if m else None
    by_id, by_cite, by_dk = {c['id']: c for c in cases}, {}, {}
    for c in cases:
        if c.get('cit') and '___' not in c['cit']:
            by_cite.setdefault(c['cit'], []).append(c)
        if c.get('d') and c.get('t'):
            by_dk.setdefault((str(c['t']), dk_norm(c['d'])), []).append(c)
    R = []
    for r in first.itertuples():
        us, sct = (x.strip() if isinstance(x, str) else '' for x in (r.usCite, r.sctCite))
        dk = (str(int(r.term)), dk_norm(r.docket))
        R.append((r.caseId, words(r.caseName), iso(r.dateDecision), by_cite.get(us, []) if us else [], by_cite.get(sct, []) if sct else [], by_dk.get(dk, []) if dk[1] else []))
    steps = [lambda i, w, d, u, s, k: [by_id['scdb/' + i]] if 'scdb/' + i in by_id else [],
             lambda i, w, d, u, s, k: [c for c in u if w & words(c['n'])],
             lambda i, w, d, u, s, k: s,
             lambda i, w, d, u, s, k: [c for c in u if c in k or (d and c.get('dec') == d and not str(c['id']).startswith('scdb/'))],
             lambda i, w, d, u, s, k: [c for c in k if d and c.get('dec') == d],
             lambda i, w, d, u, s, k: [c for c in k if not full.match(c.get('cit') or '') and (not c.get('dec') or c['dec'][:4] == (d or '')[:4])]]
    same = json.load(open(path('data/same_page.json'), encoding='utf-8'))['same']
    out = {k: v for k, v in same.items() if v in by_id}
    used = set(out.values())
    for f in steps:
        for r in R:
            if r[0] in out:
                continue
            c = next((c for c in f(*r) if c['id'] not in used), None)
            if c:
                out[r[0]] = c['id']
                used.add(c['id'])
    return out


def site_ids(d):
    """SCDB caseId -> case id on the site (docs/data/scotus.js); see match()."""
    return match(d.drop_duplicates('caseId'), load_js('scotus')['cases'])


def with_vote_fixes(d, sid):
    """The database's rows with the corrections in data/vote_fixes.json (see vote_fixes.py), so that figures counted from them agree
    with the votes on the case pages. sid: site_ids(). A correction to a companion case the database counts with another is left out."""
    fixes = json.load(open(path('data/vote_fixes.json'), encoding='utf-8'))['cases']
    codes, J = justice_ids()
    page = {name: jid for name, jid in load_js('votes')['j']}
    d, at = d.copy(), {s: cid for cid, s in sid.items()}
    rows, drop, used = d[d.caseId.isin([at[i] for i in fixes if i in at])], [], 0
    for i, f in fixes.items():
        T = rows[rows.caseId == at.get(i)]
        if T.empty:
            continue
        used += 1
        who = {codes[c]: k for k, c in T.justiceName.items()}   # justice page id -> row
        for name, wrote in f.get('dissent', {}).items():
            d.loc[who[page[name]], ['majority', 'vote', 'opinion']] = [1, 2, 2 if wrote else 1]
        for name, wrote in f.get('majority', {}).items():
            d.loc[who[page[name]], ['majority', 'vote', 'opinion']] = [2, 4 if name in f.get('judgment', []) else 3 if wrote else 1, 2 if wrote else 1]
        drop += [who[page[name]] for name in f.get('absent', [])]
        if f.get('author'):
            k, was = who[page[f['author']]], T.index[T.justice == T.majOpinWriter]
            d.loc[was, 'opinion'] = 1
            d.loc[k, ['vote', 'opinion']] = [1, 2]
            d.loc[T.index, 'majOpinWriter'] = d.justice[k]
        d.loc[T.index, ['majVotes', 'minVotes']] = [int(x) for x in f['now'].split('-')]
    print(f'vote fixes: {used} of {len(fixes)} applied to the database rows')
    return d.drop(index=drop)


def source_group(code):
    """caseSource -> the rows of the Harvard Law Review's Table II(E) (circuits by name, district, state, other)."""
    if code != code:
        return 'Other or none'
    c = int(code)
    circ = {21: 'First', 22: 'Second', 23: 'Third', 24: 'Fourth', 25: 'Fifth', 26: 'Sixth', 27: 'Seventh', 28: 'Eighth',
            29: 'Ninth', 30: 'Tenth', 31: 'Eleventh', 32: 'D.C.', 8: 'Federal'}
    if c in circ:
        return circ[c] + ' Circuit'
    if 41 <= c <= 187 or c == 20:
        return 'District courts'
    if 300 <= c <= 302:
        return 'State courts'
    if 400 <= c <= 449:
        return 'Old circuit courts'
    if c in (4, 5):
        return 'Armed Forces'
    return 'Other federal or territorial'
