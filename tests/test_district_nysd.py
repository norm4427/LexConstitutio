"""What is particular to the Southern District of New York in scripts/district_courts.py: New York street names, numbers and odd spellings of
personal details, judges' names read from signatures, and the form orders left out. The addresses and numbers are made up.
Run: python tests/test_district_nysd.py"""
import collections
import os
import sys

sys.argv = [sys.argv[0], '--court', 'nysd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import district_courts as D  # noqa: E402

assert D.KEY == 'nysd' and D.UP == 'ca2'


def left(t, named=()):
    p = [t, [], [], [], [], 0]
    D.CUTS = None
    D.cut(p, collections.Counter(), (), named)
    return p[0]


A, N, B = '[address left out]', '[number left out]', '[date left out]'
for t, want in (
        ('entered Apartment 2-E at 941 West 916 Street, New York', f'entered Apartment 2-E at {A}, New York'), ('Apartment 5B at 9526 Bronx Park East and', f'Apartment 5B at {A} and'),
        ('lives at 9234 Grand Concourse, Apt. 5B, Bronx', f'lives at {A}, Bronx'), ('residing at 900 United Nations Plaza in', f'residing at {A} in'), ('(919 west 945 Street, Apt 6, NY', f'({A}, NY'),
        ('search of my premises located at 9150 Crestón Ave. # 4H Bronx', f'search of my premises located at {A} Bronx'), ('she resided at 980', f'she resided at {A}'),
        ('Example Avenue, Apartment 2A, Yonkers', f'{A}, Yonkers'), ('her home located at 94 Sample Bend, Poughkeepsie', f'her home located at {A}, Poughkeepsie'),
        ('first floor apartment at 9351 Sample Avenue, Bronx', f'first floor apartment at {A}, Bronx'),
        ('John Roe B&C No. 1234567890 North Infirmary Command', f'John Roe B&C No. {N} North Infirmary Command'), ('Richard Roe, B&C: 1234567, Coxsackie', f'Richard Roe, B&C: {N}, Coxsackie'),
        ('123-45 1678 Street', A),
        # someone's home stays out though the landlord company carries its address
        ('She lives at 9035 Sample Avenue, Apt. 4S. Her landlord is 9035 Sample Avenue Associates', f'She lives at {A}. Her landlord is 9035 Sample Avenue Associates'),
        ('DIN 12-A-3456', f'DIN {N}'), ('NYSID No. 01234567L', f'NYSID No. {N}'), ('bank account number 0140000000-65 (the', f'bank account number {N} (the'),
        ('01/02/1968 Date of Birth', f'{B} Date of Birth'), ('born on June 1, 1990 and turned eighteen years old on June 1, 2008.', f'born on {B} and turned eighteen years old on {B}.'),
        ('Date of Birth | Social Security Number Mary A Roe, November 5, 2006 -', f'Date of Birth | Social Security Number Mary A Roe, {B} -'),
        ('had called 555-0194 over two hundred times', f'had called {N} over two hundred times'), ('telephone numbers (212) 555-0134 and 555-0173, located', f'telephone numbers {N} and {N}, located'),
        ('347/555-0133', N), ('voicemail at (212) 555- 0190.', f'voicemail at {N}.')):
    assert left(t) == want, (left(t), want)
for t in ('Clerk of Court, 500 Pearl Street, New York', '500 PEARL STREET | NEW YORK, NY 10007', '300 QUARROPAS STREET', 'offices at 120 Broadway, New York', 'DOB on May 25, 1999 issued', 'the DOB approved the permit on May 25, 1999',
          'A conference will be held on October 21, 2019', 'the heat was turned off on 4/27/17', 'Letter to Brooksley Born (Oct. 9, 1984)', 'telex on October 9. Brooksley Born, the League', 'birthday on July 1 of the year in which',
          'Contents of Account Nos. 208-00000 and 208-06068-1-2, 847 F.Supp. 329', 'Id. at 999-1000, 112 S.Ct.', '20 C.F.R. § 416.1420', 'PX 1718 (Feb. 5, 2010 Deposit Slip)'):
    assert left(t) == t, left(t)
# a case named for an address keeps it
assert left('the warrant to search the residence at 9029 Sample Street', {'9029 sample street'}) == 'the warrant to search the residence at 9029 Sample Street'

for a, b in (('Aaodphe Paul G. Gardephe', 'Paul G. Gardephe'), ('Shira Scheindlin', 'Shira A. Scheindlin'), ('Duffy', 'Duffy'), ('Learned Hand, Augustus Hand and Woolsey', 'Learned Hand, Augustus Hand and Woolsey')):
    assert D.known(a) == b, (a, D.known(a))

# a letter or a motion the judge wrote on is no decision; an opinion that quotes one is
f = [1, 9, ['am4']]
for t, want in (('BY ECF Re: Roe v. City Your Honor: I am an attorney in the office of', True), ('OPINION AND ORDER The letter said Your Honor: please', False), ('ECF No. 4. ' + 'x ' * 900 + 'Respectfully submitted, Mary Roe Counsel for Plaintiff', True),
                ('ECF No. 4. ' + 'x ' * 900 + 'Respectfully submitted, Mary Roe United States Magistrate Judge', False)):
    assert D.form_order(f, t) == want, t[:60]
assert not D.form_order(f, 'BY ECF Your Honor: ' + 'x ' * 900, printed=True)      # nothing in a printed reporter is a lawyer's letter
assert not D.private('Gary v. Smith, No. 96-C-7294, 1999 WL 281347') and D.private('inmate 94-B-2445 wrote')
print('ok')
