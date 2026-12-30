"""Private details in the Western and Northern Districts of New York's opinions (scripts/district_courts.py --court nywd, nynd). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'nynd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['JANE ROE 99 Example Street Troy, New York 12180 Plaintiff, pro se', 'JOHN ROE 99999-999 Petitioner, pro se', 'JOHN ROE 999999 Plaintiff, pro se', 'JOHN ROE, III 09999999 Example County Justice Center',
       'John Roe 9999 Example County Correctional Facility', 'Petitioner, pro se 99-C-9999 Example C.F.', 'to contact Roe using 555-0100 to arrange', 'the residence at 99 Exampledale certain items',
       'dates of birth: [date left out], and March 3, 1980.', 'DIN # 99R9999. 2, No. 2', 'JANE ROE 81 ½ Example Street Johnstown, New York 12095 Plaintiff pro se',
       'JANE ROE 1737 U.S. Route 9 Lot #99 Selkirk, New York 12158 Plaintiff pro se', 'JANE ROE 99 Example Avenue – Suite 9 Albany, New York 12205 Plaintiff, pro se',
       'JOHN ROE 099-999-999 Example Federal Detention Facility', 'JOHN ROE 99999 Plaintiff, pro se', 'JOHN ROE X99999 Post Office Box 300']
KEEP = ['by the 1789 Treaty. See St. exh. 5', '8 Realtime Court Reporter', 'The Section 1983 claims against Officer Roe', 'In 2004 Example County Jail had', 'Case No. 99-C-9999, at 85',
        'United States Courthouse, 100 State Street, Rochester, New York 14614', 'Real Property Transfer Report (RP-9999)', 'ROE CIV. 98-12345 Plaintiff moves', '2019 U.S. Dist. LEXIS 199999, Plaintiff replies', 'U.S. DIST. CT., 445 Broadway, Albany, New York 12207']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
t = 'Example, New York 12821 Plaintiff pro se Jane Roe 99 Example Street Troy, New York 12180 Plaintiff pro se'
assert 'Jane Roe' not in ' '.join(t[a:b] for a, b, k in D.private(t)), 'a name was cut with the address'
t = 'Plaintiff, Pro Se, 29999 Route 99, Apt. 9, Example, New York 12180'
assert any(t[a:b].startswith('29999 Route 99, Apt') for a, b, k in D.private(t)), D.private(t)
print('ok')
