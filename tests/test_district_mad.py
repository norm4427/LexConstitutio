"""Private details in the District of Massachusetts's opinions (scripts/district_courts.py --court mad), its cases filed under Washington's court, and
second copies under a shortened name. Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'mad']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['She lives at 9 Fenway', 'his home at 12 Example Hill, Dorchester', 'resides at 14 Example Park, Roxbury', 'searched the second floor of 31 Example Street', 'evicted from 88 EXAMPLE TERRACE', 'he owned 2 McExample Court in Peabody, Massachusetts, and lived there',
       'JOHN ROE, W-54321, Plaintiff', 'Richard Roe (W54321), a prisoner', 'JOHN ROE T54321; MARY DOE', 'dismissal to Richard Roe, #54321-098, Federal Correctional Institution',
       'after passing his thirtieth birthday. His date of birth was August 3, 1950.']
KEEP = ['United States Courthouse, 1 Courthouse Way, Boston, Massachusetts', 'the State House, 24 Beacon Street, Boston', 'whether the 1979 Congressional Extension was valid', 'June 6, 2014 Order Concerning Extension of Time',
        "Prisoners' Legal Services, 10 Winthrop Square, Boston; call (617) 482-4123", 'under County Sheriff Policy S530, officers', 'The Fall of the American Jury, 8 Seton Hall Cir. R. 1', '60 Ohio St. L.J. 99, 100-01']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
# filed under the District of Columbia, told by the case number
assert D.massachusetts('Civil Action No. 18-11417-DJC', '2019-05-03') and not D.massachusetts('Civil Action No. 18-1417 (ABC)', '2019-05-03')
# one case number, however it is written
assert D.case_nos({'docket': '1:18-cv-11417'}) == D.case_nos({'docket': 'C.A. No. 18–11417–DJC'}) == {'18-11417'}
print('ok')
