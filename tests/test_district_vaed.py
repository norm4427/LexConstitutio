"""Private details in the Eastern District of Virginia's opinions (scripts/district_courts.py --court vaed). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'vaed']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['JOHN ROE, #7654321', 'RICHARD ROE, (#7654321)', 'offender Roe #7654321 entered a cell', 'mailed to: John Roe Jr. 7654321 VDOC Centralized Mail', 'John Roe, No. 7654321, VA DOC', 'JOHN ROE (#54321-098)', 'John Roe 54321-098 FCC Petersburg-Low', 'A# 98765432 ICA-Farmville', 'account numbers 01X234567 & 01X234568 at a bank', '[Handwritten] # 54321', '54321-098', 'R. Roe, No. 7654321, DMCC-2018-0999', 'a house located at 12 Exampel [sic] Drive',
       'he lives at 4100 Example Court', 'a search of 4100 Example Run', 'moved from 7100 Examples Chase, Norfolk, Virginia', 'She was born on March 3, 1980 in Norfolk']
KEEP = ['Roe v. Warden, No. 962477 (Va. May 1, 1997)', 'grievance #8600120 was appealed', 'Bates # 000014', 'land records as Parcel #1003662', 'the domain name @verizon.net', '22 Okla. St. § 721', 'on June 24, 2004 Officer Roe said', '600 Granby Street, Norfolk, Virginia 23510',
        'contact the Courtroom Deputy at (757) 222-7200', 'Supreme Court of the United States, 1 First Street, NE, Washington', 'In 2010 Supreme Court review was sought', 'crimes since the birth of the agency on September 11, 2001']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
assert D.signed('', 'Date: 5/1/24 Richmond, Virginia United States District Judge') == ''
assert D.signed('v. ) 1:18cv958 (CMH/JFA)', 'Alexandria, Virginia United States District Judge') == 'Claude M. Hilton'
assert D.signed('', 'It is SO ORDERED. Alexandria, Virginia Rossie D. Alston, Jy United States District Judge') == 'Rossie D. Alston, Jr.'
print('ok')
