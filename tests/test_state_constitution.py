"""scripts/build_state_constitution.py: section parsing, subsections, titles and the constitution a citation refers to.
    python -m unittest discover -s tests -p test_state_constitution.py
"""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_state_constitution as bsc  # noqa: E402


class Parse(unittest.TestCase):
    def test_title_and_body(self):
        self.assertEqual(bsc.split_title('VOTING DISQUALIFICATIONS A person convicted of a felony'), ('VOTING DISQUALIFICATIONS', 'A person convicted of a felony'))
        self.assertEqual(bsc.split_title("CRIME VICTIMS' RIGHTS. (a) Crime victims"), ("CRIME VICTIMS' RIGHTS", '(a) Crime victims'))
        self.assertEqual(bsc.split_title('MUNICIPALITIES AND UNITS OF LOCAL GOVERNMENT "Municipalities" means')[0], 'MUNICIPALITIES AND UNITS OF LOCAL GOVERNMENT')
        self.assertEqual(bsc.title_case("STATE'S ATTORNEYS - SELECTION, SALARY"), "State's Attorneys - Selection, Salary")
        self.assertEqual(bsc.title_case('COMMANDER-IN-CHIEF AND OFFICERS'), 'Commander-in-Chief and Officers')

    def test_subsections(self):
        p = bsc.paragraphs('(a) One. See subsection (b) below. (b) Two: (1) x or (2) y. (c) Three, then (i) an officer and (ii) another.')
        self.assertEqual([x[:3] for x in p], ['(a)', '(b)', '(c)'])
        self.assertEqual(len(bsc.paragraphs('No subsections (a) here.')), 1)
        self.assertEqual(len(bsc.paragraphs('(a) A "quoted." (b) Next.')), 2)
        self.assertEqual(len(bsc.paragraphs('(a) Kept. (b) (Removed) (c) (Removed) (d) Last.')), 4)

    def test_page(self):
        us = bsc.parse_page('SECTION 1. ONE Text one. (Source: Illinois Constitution.) SECTION 8.1. TWO. (a) Text. (b) More. '
                            '(Source: Amendment adopted at general election November 4, 2014.)', '1')
        self.assertEqual([u['id'] for u in us], ['1.1', '1.8.1'])
        self.assertEqual(us[1]['src'], 'Amendment adopted at general election November 4, 2014.')
        self.assertEqual(len(us[1]['p']), 2)

    def test_whole_1970(self):
        with tempfile.TemporaryDirectory() as d:
            old = bsc.OUT_DIR
            bsc.OUT_DIR = d
            try:
                bsc.build('il', '1970')
            finally:
                bsc.OUT_DIR = old
            s = open(os.path.join(d, 'il-1970.js'), encoding='utf-8').read()
        self.assertTrue(s.startswith('window.STATE_CONST=window.STATE_CONST||{};window.STATE_CONST["il-1970"]={'))
        self.assertEqual(s.count('\n'), 0)
        K = json.loads(re.search(r'\]=(\{.*\});$', s).group(1))
        U = {u['id']: u for u in K['units']}
        arts = {}
        for u in K['units']:
            arts[u['art']] = arts.get(u['art'], 0) + 1
        self.assertEqual(arts, {'pre': 1, '1': 26, '2': 2, '3': 8, '4': 15, '5': 21, '6': 19, '7': 12, '8': 4, '9': 11,
                                '10': 3, '11': 2, '12': 5, '13': 8, '14': 4, 'ts': 7})
        self.assertEqual(sum(1 for u in K['units'] if u['src'].startswith('Amendment')), 14)
        self.assertEqual(U['1.6']['title'], 'Searches, Seizures, Privacy and Interceptions')
        self.assertEqual(len(U['7.6']['p']), 13)
        self.assertEqual(len(U['4.8']['p']), 4)
        self.assertEqual(len(K['amend']), 26)
        self.assertTrue(all(u['p'] and all(p.strip() for p in u['p']) for u in K['units']))


if __name__ == '__main__':
    unittest.main()
