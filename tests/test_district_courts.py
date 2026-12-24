"""District court decisions (scripts/district_courts.py): case numbers, judges' names and the personal details taken out of opinions.
Run: python tests/test_district_courts.py"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import district_courts as D  # noqa: E402

# one way of writing a case number
for a in ('1:17-cv-02770', 'Civil Action No. 2017-2770', '17cv2770', 'No. 17-cv-2770 (KBJ)'):
    assert D.numbers(a) == {'17cv2770'}, a
assert D.numbers('Civil Action Nos. 78-1234, 78-1250') == {'78cv1234', '78cv1250'}
assert D.year_ok('78cv1234', '1981-01-01') and not D.year_ok('78cv1234', '1977-01-01')

# decisions of the District of Massachusetts filed under D.C. by mistake
for a, b in (('Civil Action No. 17–11842–PBS', True), ('C.A. No. 3:16–cv–30008–MAP', True), ('CIVIL ACTION NO. 4:17-CV-40118-TSH', True), ('C.A. No. 18–10225–MLW; C.A. No. 18–10307–MLW', True),
             ('Misc. Case No. 11-00073 (BAH); Civil Action No. 09-10606-JGD', False), ('Civil Action No. 13-01963-NMG', False), ('Civil Action 2017-2770', False), ('1:17-cv-02770', False)):
    assert D.massachusetts(a, '2018-01-01') == b, a

# judges
for a, b in (('Judge Colleen Kollar-Kotelly', 'Colleen Kollar-Kotelly'), ('Before McGOWAN', 'McGowan'), ('Leven, McGowan, Parker, Thal', 'Leventhal, McGowan and Parker'),
             ('MacKinnon, Circuit Judge, and Gasch and Smith, District Judges', 'MacKinnon, Gasch and Smith'), ('Aubrey E. Robinson, Jr', 'Aubrey E. Robinson, Jr.'), ('', ''), ('Contents, Howell, Table', 'Howell'), ('Casperintroduction', 'Casper')):
    assert D.names(D.judges(a)) == b, a


# personal details: what goes and what stays
def gone(t):
    return [t[s:e] for s, e, _ in D.private(t)]


for t, want in (
        ("Plaintiff's date of birth as December 6, 1947, which", ['December 6, 1947']), ('date of birth is October 16,1971;', ['October 16,1971']),
        ('Plaintiff resides at 10 Example Street, N.W., Washington', ['10 Example Street, N.W.']), ('a homeowner whose property is located at 10 Example Street N.W., Washington', ['10 Example Street N.W.']),
        ('Mr. Roe of 22 Sample Road, Bethesda', ['22 Sample Road']), ('call (202) 555-0100 or write roe@example. com today', ['(202) 555-0100', 'roe@example. com']),
        ('social security number 000-12-3456 was', ['000-12-3456'])):
    assert gone(t) == want, (t, gone(t))
for t in ('born on or after January 1, 1950', 'Jack was born on March 22, 1876', 'email=RW@dc.uscourt.gov, c=US', 'the restaurant located at 10 Example Street, NE',
          '2910 Georgia Avenue LLC filed suit', 'Search Warrants of Property at 104 East Tenth St., Kansas City, Mo., 367 U.S. 717, 81', 'the Department of Justice at 950 Pennsylvania Avenue, NW',
          'id. at 7. The Court finds', '3 Decision on the Motion'):
    assert not gone(t), (t, gone(t))
# what follows a cut keeps its place: a link after the address still covers the same words
t = 'Roe lives at 10 Example Street, N.W., and cites Baker v. Carr here.'
i = t.index('Baker')
p = [t, [], [], [[i, i + 14]], [[i, i + 14, 'c', 'x', '']], 0]
D.cut(p, collections.Counter())
assert 'Example' not in p[0] and p[0][p[3][0][0]:p[3][0][1]] == 'Baker v. Carr h'[:14] and p[0][p[4][0][0]:p[4][0][1]] == p[0][p[3][0][0]:p[3][0][1]]
print('ok')
