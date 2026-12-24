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
        ('social security number 000-12-3456 was', ['000-12-3456']),
        # an address goes unless something says that it is an office, a business or a public place
        ('officers went to 10 Example Street, N.W. and knocked', ['10 Example Street, N.W.']), ('identified 1054 Sample Place as his residence', ['1054 Sample Place']),
        ('stated that he was at 1801 28th Place, S.E., Apt. 1, that night', ['1801 28th Place, S.E., Apt. 1']), ('property at 28437 N. 112th Way, Scottsdale', ['28437 N. 112th Way']),
        ('She lives in a house near the store at 10 Example Street, NE', ['10 Example Street, NE']),
        ('D.Q., a minor, was born in Washington, D.C., on August 13, 1994', ['August 13, 1994']), ('celebrated his birthday on October 10', ['October 10']), ('(DOB 1/2/1980)', ['1/2/1980']),
        ('a warrant from the court to search 1101 Sample Terrace, N.W.', ['1101 Sample Terrace, N.W.']), ('at 625-B Example Street, S.E., that day', ['625-B Example Street, S.E.']), ('the search of her home at 1016 17 Place N. E., Apt. #4.', ['1016 17 Place N. E., Apt. #4']),
        ('The Metropolitan Police Department responded to a call at 3107 Sample Road, S.E., Washington', ['3107 Sample Road, S.E.']), ('told the Department that the occupants of 1655 34th Street, N. W. had plants', ['1655 34th Street, N. W.']),
        ('VIN: SALTR19434A829815, registered', ['SALTR19434A829815']), ('account number 41610 in', ['41610']), ('Telephone Nos. Day ( 202 ) 555-0757 Evening 555-0757', ['( 202 ) 555-0757', '555-0757']),
        ('phone number 555-0100 was', ['555-0100']), ('his passport (# 012345678) was', ['012345678']), ('Account Number 5078 7717 3717', ['5078 7717 3717']), ('D.C. tag 889-429', ['889-429']), ('VIN 1G8CS18R5H8100000', ['1G8CS18R5H8100000']),
        ('vehicle identification number 1G8CS18R5H8100000 and', ['1G8CS18R5H8100000']), ('account numbers 41610 and 41950', ['41610', '41950']), ('Ms. Roe was born in St. Louis on June 20, 1970.', ['June 20, 1970'])):
    assert gone(t) == want, (t, gone(t))
for t in ('born on or after January 1, 1950', 'Jack was born on March 22, 1876', 'email=RW@dc.uscourt.gov, c=US', 'the restaurant located at 10 Example Street, NE',
          '2910 Georgia Avenue LLC filed suit', 'Search Warrants of Property at 104 East Tenth St., Kansas City, Mo., 367 U.S. 717, 81', 'the Department of Justice at 950 Pennsylvania Avenue, NW',
          '3900 Watson Place, Inc. says that 3900 Watson Place must show', 'Search, 21 Ohio St. L.J. 467', 'In 2009, Z Street filed', 'their birthdays all falling on dates between March 1, 2006 and December 11, 2007', 'on the 1700 block of U Street, N.W.', 'who are born on or before May 4, 1950', 'a license. Section 2-3305.6(e)',
          'id. at 7. The Court finds', 'see id. 1111 9-12, 14', 'Id. 501-502, 109 S.Ct.', 'EDIS Doc. ID 699436 at 2', 'issuing a license. (AR-000153-54) Such',
          'he was born in Hawaii. See Pl. Pet., Ex. F (Jan. 31, 2012)', 'a birthdate, and an address. Id. ¶ 50. On about November 9, 2019, he', '42 U.S.C. §§ 405.900–405.1140', 'from Account 20X6133', 'call 202-224-3121', '3 Decision on the Motion'):
    assert not gone(t), (t, gone(t))
assert [x[2] for x in D.private('the loan (his property at 10 Example Court) closed', {'10 example court'})] == ['home']
# what follows a cut keeps its place: a link after the address still covers the same words
t = 'Roe lives at 10 Example Street, N.W., and cites Baker v. Carr here.'
i = t.index('Baker')
p = [t, [], [], [[i, i + 14]], [[i, i + 14, 'c', 'x', '']], 0]
D.cut(p, collections.Counter())
assert 'Example' not in p[0] and p[0][p[3][0][0]:p[3][0][1]] == 'Baker v. Carr h'[:14] and p[0][p[4][0][0]:p[4][0][1]] == p[0][p[3][0][0]:p[3][0][1]]
for t in ("King, Jr.'s Birthday, which occurred on Monday, January 16, 2006, is", 'the 75th Birthday Campaign before its launch in 1988. In an August 21, 1987 memorandum', '485 F.2d 986 999-1000 (1973)'):
    assert not D.private(t), t
P = [['Roe turned eighteen on May 4, 2010.', [], [], [], [], 0], ['Conduct before May 4, 2010, is covered.', [], [], [], [], 0]]
for q in P:
    D.cut(q, __import__('collections').Counter(), days=D.birthdays(P[:1]) if q is P[0] else D.re.compile('May 4, 2010'))
assert not any('2010' in q[0] for q in P), P
print('ok')
