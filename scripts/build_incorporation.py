"""Incorporation chart: which Bill of Rights guarantees the Supreme Court has applied to the states through the
Fourteenth Amendment, when, and in which case. Writes docs/data/incorporation.js (window.INCORPORATION).

The list is hand-kept below, following the Constitution Annotated (Congress.gov, "Overview of Incorporation of the Bill of
Rights", Amdt14.S1.4.1) and the cases themselves. Each case is looked up in the site's own case index by its U.S. Reports
citation (the S. Ct. cite where the index has no U.S. page yet); the build stops if one is missing or its year differs, so the chart only links to cases the site has.

    python scripts/build_incorporation.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'data', 'incorporation.js')

# (amendment, guarantee, status, case name, U.S. cite, year, note)
# status: 'yes' incorporated; 'no' held not to apply to the states; 'assumed' assumed but not squarely held; 'open' never decided
ROWS = [
    ('1', 'Freedom of speech', 'yes', 'Gitlow v. New York', '268 U.S. 652', 1925, 'Assumed in Gitlow; applied to strike down a state law in Stromberg v. California (1931).'),
    ('1', 'Freedom of the press', 'yes', 'Near v. Minnesota', '283 U.S. 697', 1931, ''),
    ('1', 'Freedom of assembly', 'yes', 'De Jonge v. Oregon', '299 U.S. 353', 1937, ''),
    ('1', 'Right to petition', 'yes', 'Edwards v. South Carolina', '372 U.S. 229', 1963, ''),
    ('1', 'Free exercise of religion', 'yes', 'Cantwell v. Connecticut', '310 U.S. 296', 1940, ''),
    ('1', 'No establishment of religion', 'yes', 'Everson v. Board of Education', '330 U.S. 1', 1947, ''),
    ('2', 'Right to keep and bear arms', 'yes', 'McDonald v. City of Chicago', '561 U.S. 742', 2010, ''),
    ('3', 'No quartering of soldiers', 'open', '', '', 0, 'The Supreme Court has never decided whether it applies to the states.'),
    ('4', 'Unreasonable searches and seizures', 'yes', 'Wolf v. Colorado', '338 U.S. 25', 1949, ''),
    ('4', 'Exclusionary rule', 'yes', 'Mapp v. Ohio', '367 U.S. 643', 1961, 'Overruled the part of Wolf that let states admit illegally seized evidence.'),
    ('5', 'Grand jury indictment', 'no', 'Hurtado v. California', '110 U.S. 516', 1884, 'States may charge felonies by information instead.'),
    ('5', 'Double jeopardy', 'yes', 'Benton v. Maryland', '395 U.S. 784', 1969, 'Overruled Palko v. Connecticut (1937).'),
    ('5', 'Privilege against self-incrimination', 'yes', 'Malloy v. Hogan', '378 U.S. 1', 1964, ''),
    ('5', 'Just compensation for takings', 'yes', 'Chicago, Burlington & Quincy Railroad Co. v. Chicago', '166 U.S. 226', 1897, 'The first guarantee applied to the states.'),
    ('6', 'Speedy trial', 'yes', 'Klopfer v. North Carolina', '386 U.S. 213', 1967, ''),
    ('6', 'Public trial', 'yes', 'In re Oliver', '333 U.S. 257', 1948, ''),
    ('6', 'Jury trial in serious criminal cases', 'yes', 'Duncan v. Louisiana', '391 U.S. 145', 1968, ''),
    ('6', 'Unanimous jury verdict', 'yes', 'Ramos v. Louisiana', '140 S. Ct. 1390', 2020, ''),
    ('6', 'Impartial jury', 'yes', 'Parker v. Gladden', '385 U.S. 363', 1966, ''),
    ('6', 'Confronting adverse witnesses', 'yes', 'Pointer v. Texas', '380 U.S. 400', 1965, ''),
    ('6', 'Compulsory process for witnesses', 'yes', 'Washington v. Texas', '388 U.S. 14', 1967, ''),
    ('6', 'Assistance of counsel', 'yes', 'Gideon v. Wainwright', '372 U.S. 335', 1963, 'Overruled Betts v. Brady (1942).'),
    ('7', 'Jury trial in civil cases', 'no', 'Minneapolis & St. Louis Railroad Co. v. Bombolis', '241 U.S. 211', 1916, ''),
    ('8', 'No cruel and unusual punishment', 'yes', 'Robinson v. California', '370 U.S. 660', 1962, ''),
    ('8', 'No excessive fines', 'yes', 'Timbs v. Indiana', '139 S. Ct. 682', 2019, ''),
    ('8', 'No excessive bail', 'assumed', 'Schilb v. Kuebel', '404 U.S. 357', 1971, 'Assumed to apply, not squarely held.'),
]


def main():
    src = open(os.path.join(ROOT, 'docs', 'data', 'caseindex.js'), encoding='utf-8').read()
    ix = json.loads(src[src.index('=') + 1:].rstrip().rstrip(';'))
    by_cite = {}
    for e in ix['n']:
        if e[2] and len(e) < 8:
            by_cite.setdefault(e[2], []).append(e)
    rows, bad = [], []
    for amd, g, st, name, cite, year, note in ROWS:
        cid = ''
        if cite:
            hits = by_cite.get(cite, [])
            if len(hits) != 1:
                bad.append(f'{cite} {name}: {len(hits)} matches in the case index')
                continue
            e = hits[0]
            if abs(int(e[3]) - year) > 1:
                bad.append(f'{cite} {name}: index year {e[3]}, expected {year}')
                continue
            first = re.sub(r'[^a-z]', '', name.lower().split(' v. ')[0])[:6]
            if first and first not in re.sub(r'[^a-z]', '', e[1].lower()):
                bad.append(f'{cite} {name}: index name "{e[1]}"')
                continue
            cid = e[0]
        rows.append({'a': amd, 'g': g, 's': st, 'n': name, 'c': cite, 'y': year, 'id': cid, 'note': note})
    if bad:
        print('Not built; fix these first:\n  ' + '\n  '.join(bad))
        sys.exit(1)
    import datetime
    data = {'u': datetime.date.today().strftime('%B %-d, %Y') if os.name != 'nt' else datetime.date.today().strftime('%B %#d, %Y'), 'rows': rows, 'src': 'Constitution Annotated (Congress.gov), Amdt14.S1.4.1, and the cases'}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.INCORPORATION = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(rows)} guarantees -> {OUT}')


if __name__ == '__main__':
    main()
