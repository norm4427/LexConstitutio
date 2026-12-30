"""Private details in the District of Maryland's opinions (scripts/district_courts.py --court mdd). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'mdd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['JOHN ROE, SR. * #123-456, #234-5678', 'JOHN ROE, #123-456, 7654321, *', 'SID No. 123- 4567', 'ROE, #1234-567/123-4567, *', 'a license plate of H99999', 'a call from number 555-0100', 'and 555-0100.', 'a call to 21 Examplewood, Owings Mills, Maryland 21117', 'Roe lives at 2501 Exam-ple',
       'JOHN ROE, #123-456', 'JOHN ROE, #1234567', 'inmate Roe (#123456)', 'DOC # 123-456', 'SID No. 1234567', 'at 4100 Example Court', 'the house at 1200 N. Example',
       'JOHN ROE, #7654321', 'RICHARD ROE, (#7654321)', 'offender Roe #7654321 entered a cell', 'mailed to: John Roe Jr. 7654321 VDOC Centralized Mail', 'John Roe, No. 7654321, VA DOC', 'JOHN ROE (#54321-098)', 'John Roe 54321-098 FCC Petersburg-Low', 'A# 98765432 ICA-Farmville', 'account numbers 01X234567 & 01X234568 at a bank', '[Handwritten] # 54321', '54321-098', 'R. Roe, No. 7654321, DMCC-2018-0999', 'a house located at 12 Exampel [sic] Drive',
       'he lives at 4100 Example Court', 'a search of 4100 Example Run', 'moved from 7100 Examples Chase, Norfolk, Virginia', 'She was born on March 3, 1980 in Norfolk', 'he lives at 5200 N. Example', 'the house at 99 S. 99th Street', 'JOHN ROE, AB-1234, Plaintiff', 'inmate Roe #QX9876',
       'Rhode Island issued OLN 1234567 to Jane Roe', 'issued OLN X123456789012 to Roe', 'VIN 1 X9 ZZ99Z9ZZ999999', 'Roe was born on July-9, 1950', 'at 4100 Exam-ple Street and the garage', 'of R.D. # 9, Box 999, Tamaqua', 'asked if Roe lived at 4100 Example. In response', 'mail to Roe 999 Example street [sic] Chester', 'a house at 9999 S. 99th in Philadelphia', '(V.A. File No. 999 99 9999)', '555-0100, 555-0101 all ext’s', 'his social security number ending in 9999']
KEEP = ['DCD #185-003 and DCD #185-004', 'policy, DCD/ PID # 124-004', 'POLICY, IB87202 (1988)', 'the SSN requirement in § 6428(g)', 'at age 12, Mr. Trail was admitted', 'Interstate 95 South Bound', '84 W. Va. 59', 'the 8 The St. Cyr decision', 'the 40 West Gang', 'birthday-party (last updated April 8, 2020)', 'In 2019 Baltimore, Maryland paid',
        'United States Courthouse, 101 West Lombard Street, Baltimore', '6500 Cherrywood Lane, Greenbelt', '18701 Roxbury Road, Hagerstown',
        'United States Courthouse, 601 Market Street, Philadelphia', 'the 12 South Dakota cases', 'Roe v. Warden, No. 962477 (Va. May 1, 1997)', 'grievance #8600120 was appealed', 'Bates # 000014', 'land records as Parcel #1003662', 'the domain name @verizon.net', '22 Okla. St. § 721', 'on June 24, 2004 Officer Roe said', '600 Granby Street, Norfolk, Virginia 23510',
        'contact the Courtroom Deputy at (757) 222-7200', 'Supreme Court of the United States, 1 First Street, NE, Washington', 'In 2010 Supreme Court review was sought', 'crimes since the birth of the agency on September 11, 2001',
        'February 4, 2020 BY THE COURT', '241 F.3d 330, 155 Gd Cir. 2001)', 'a 60 Day Extension', '913 Filbert Street, Philadelphia', 'Policy No. ADM-201', 'the 2001 Plan in the 2012 elections', 'chambers at 267-299-7999', 'Report # 757280']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
assert D.short_forms({'4100 North Example Street'}).search('went to 4100 Example to speak')
assert not D.short_forms({'4100 North Example Street'}).search('the 4200 block of Example')
print('ok')
