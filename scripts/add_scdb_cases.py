"""Add to docs/data/scotus.js every Supreme Court Database case (1791-2025) that the site does not list yet and that has a
name, a U.S. Reports citation (or, for recent Terms, an S. Ct. one), a decision date and a recorded vote (or a tie). Most are pre-1955
decisions that Oyez does not cover; SCDB's Legacy Release 07 covers 1791-1945.

Each added case gets: id "scdb/<SCDB caseId>", name (SCDB caseName, in title case), citation (usCite), decision date,
term, docket number, `arg` if SCDB records an argument date, `con` if SCDB's law type is the Constitution
(lawType 1), `eq: 1` if the Court divided equally, and `s: 1` (Oyez has no record). The site builds the Library of Congress U.S. Reports PDF link (volumes 1-576) and
the Justia link from the citation. Votes come from build_votes.py.

Two decisions can begin on the same page (149 U.S. 368 is both Minneapolis & St. Louis Railway v. Nelson and Baltimore & Ohio
Railroad v. Baugh). Both are listed; `sp: 1` marks the one that a bare "149 U.S. 368" does not mean, and every table that looks a
case up by its citation leaves the marked one out. data/same_page.json says which one later opinions mean.

Re-runnable: cases on the site stay as they are, and only missing ones are added. Run after build_extras.pl / fix_citations.py
and before build_votes.py:  python scripts/add_scdb_cases.py
"""
import json, re
from scdb_lib import load_votes, load_js, path, match
from titlecase import titlecase


def case_name(s):
    s = re.sub(r'\s+', ' ', s or '').strip()
    s = re.sub(r'(?i)et al\.\s*v\.', 'et al. v.', s).replace('..', '.')
    t = titlecase(s.upper())
    t = re.sub(r'\bEt Al\.', 'et al.', t)
    t = re.sub(r'\bet al\.v\.', 'et al. v.', t)
    t = re.sub(r'\bVersus\b', 'versus', t)
    t = re.sub(r'\bEx Parte\b', 'Ex parte', t)
    t = re.sub(r'\bIn Re\b', 'In re', t)
    t = re.sub(r"\bM'([a-z])", lambda m: "M'" + m.group(1).upper(), t)
    t = re.sub(r"(?<=[ .])[a-uw-z](?=\.)", lambda m: m.group().upper(), t)      # initials: "Chicago & a. R. Co."
    t = re.sub(r"(?<=[a-z]{4})\.$", '', t)                                  # a full stop after the last word
    return t


def iso(mdY):
    m = re.match(r'(\d+)/(\d+)/(\d{4})', str(mdY))
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}' if m else None


def mark_shared(cases, shared):
    """Set `sp` on every case that shares its first page with another and is not the one its citation usually means."""
    loc = 'https://tile.loc.gov/storage-services/service/ll/usrep/'
    by = {}
    for c in cases:
        if c['id'] in shared['pdf']:
            k = shared['pdf'][c['id']]
            c['pdf'] = f'{loc}{k[:8]}/{k}/{k}.pdf'
        elif c['id'] in shared['link']:
            c['pdf'] = shared['link'][c['id']]
        if re.fullmatch(r'\d+ U\.S\. [0-9a-z]+', c.get('cit') or ''):
            by.setdefault(c['cit'], []).append(c)
    n = 0
    for cit, L in by.items():
        lead = shared['primary'].get(cit)
        for c in L:
            if len(L) > 1 and lead and c['id'] != lead:
                c['sp'] = 1
            elif lead == c['id'] or len(L) == 1:
                c.pop('sp', None)
            n += c.get('sp', 0)
    return n


def main():
    S = load_js('scotus')
    cases = S['cases']
    shared = json.load(open(path('data/same_page.json'), encoding='utf-8'))
    d = load_votes()
    first = d.drop_duplicates('caseId')
    voted = set(d[d.majority.isin([1, 2]) | (d.vote == 8)].caseId)
    have = match(first, cases)
    on_page = {c['cit'] for c in cases if c.get('cit')}
    added, skipped = [], {'on the site': len(have), 'not a separate decision': 0, 'no citation': 0, 'no date': 0, 'no vote': 0, 'no name': 0}
    for r in first.itertuples():
        if r.caseId in have:
            continue
        if r.caseId in shared['skip']:
            skipped['not a separate decision'] += 1; continue
        cit = next((x.strip() for x in (r.usCite, r.sctCite) if isinstance(x, str) and x.strip()), '')
        if not cit:
            skipped['no citation'] += 1; continue
        dec = shared['dec'].get(r.caseId) or iso(r.dateDecision)
        if not dec:
            skipped['no date'] += 1; continue
        tied = r.decisionType == 5      # affirmed by an equally divided Court: no majority, and the database may record no votes
        if not tied and (r.caseId not in voted or r.majVotes != r.majVotes):
            skipped['no vote'] += 1; continue
        name = shared['names'].get(r.caseId) or (case_name(r.caseName) if isinstance(r.caseName, str) else '')
        if not name:
            skipped['no name'] += 1; continue
        o = {'id': f'scdb/{r.caseId}', 'n': name, 't': str(int(r.term)), 'y': int(dec[:4]), 'dec': dec, 'cit': cit,
             'd': str(r.docket) if r.docket == r.docket else '', 's': 1}
        if isinstance(r.dateArgument, str) and r.dateArgument.strip():
            o['arg'] = 1
        if tied:
            o['eq'] = 1
        if r.lawType == 1:
            o['con'] = 1
        if cit in on_page:
            o['sp'] = 1     # until data/same_page.json says otherwise, the case listed first keeps the citation
        on_page.add(cit)
        added.append(o)
    cases += added
    cases.sort(key=lambda c: c.get('dec') or '', reverse=True)
    marked = mark_shared(cases, shared)
    open(path('docs/data/scotus.js'), 'w', encoding='utf-8', newline='\n').write('window.SCOTUS=' + json.dumps(S, separators=(',', ':'), ensure_ascii=False) + ';')
    by_era = {}
    for o in added:
        by_era[o['y'] // 50 * 50] = by_era.get(o['y'] // 50 * 50, 0) + 1
    print(f'added {len(added)} SCDB cases (site now {len(cases)}); skipped {skipped}; {marked} share a page with the case their citation means')
    print('added by half-century:', dict(sorted(by_era.items())))
    print('samples:', [o['n'] for o in added[:: max(1, len(added) // 8)]])


if __name__ == '__main__':
    main()
