"""Private details in the Eastern District of New York's opinions (scripts/district_courts.py --court nyed). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'nyed']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['he lives at 99-99 199th Street in Queens', 'she resided at 9999 Brighton 1st Place in Brooklyn', 'his apartment at 9999 St. John’s Place in Brooklyn', 'who lived at 99 Example Court, Staten Island',
       'JOHN ROE · Petitioner Pro Se · 99A9999 · Green Haven Correctional Facility', 'he was born on March 3, 1980', 'call Mr. Roe at (718) 555-0100']
KEEP = ['No. 99-C-9999, slip op.', '40 E. Actual notice', 'the 2012 Family Court order', 'Officer Roe, Shield No. 99999, testified', '225 Cadman Plaza East, Brooklyn, New York 11201', 'the toll-free number (888) 555-0100']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
print('ok')
