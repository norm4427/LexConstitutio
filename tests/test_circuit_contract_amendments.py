"""Regression tests for contract/lease phrases numbered like constitutional amendments (scripts/build_circuits.py).

Run: python3 -m unittest tests.test_circuit_contract_amendments
"""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
os.chdir(ROOT)

import build_circuits as bc  # noqa: E402
import build_opinions as b  # noqa: E402


class ContractAmendmentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lk = b.Linker()

    def _k_links(self, text, year=2020, c_ords=None):
        return [c for c in bc.link_text(self.lk, text, year, c_ords=c_ords) if c[2] == 'k']

    def test_false_contract_and_lease_phrases_excluded(self):
        cases = (
            'On August 17, 2012, the FHFA and Treasury adopted the Third Amendment to the PSPAs.',
            'The parties entered into a Third Amendment to the Lease Agreement.',
            'They executed the Third Amendment to the Senior Preferred Stock Purchase Agreement.',
            'Plaintiff relies on the First Amendment to a Lease dated May 1, 2010.',
            'Under the Second Amendment to the Amended and Restated Credit Agreement, interest accrued.',
            'Tenant breached the Third Amendment to Lease on June 30.',
            'The parties signed the First Amendment to the Purchase and Sale Agreement.',
            'Pursuant to the Second Amendment to Credit Agreement, the maturity date was extended.',
            'Defendant executed the Third Amendment to the Operating Agreement.',
            'The parties adopted the First Amendment to the Master Lease.',
            'The Lease’s Third Amendment extended the renewal term.',
            'Plaintiff relies on the Plan’s Second Amendment for that benefit.',
            'The Third Amendment to the Trust’s Declaration added a trustee.',
            'Under the First Amendment to the Compact, the State collected gaming revenue.',
            'He was served with the Trust’s Third Amendment Complaint yesterday.',
            'Under the Second Amendment to the Sublease, rent increased.',
            'Under the First Amendment to Exhibit A, notice was required.',
            'The parties executed the Third Amendment, dated May 15, 2012, modifying the Lease.',
            'Pursuant to the Second Amendment to the Master Repurchase Agreement, collateral was pledged.',
            'The First Amendment to the 2014 Credit Agreement waived default.',
            'The Third Amendment to the Stock Purchase Agreements barred dividends.',
            'Section 4 of the Third Amendment to the Credit Agreement governs prepayment.',
        )
        for text in cases:
            with self.subTest(text=text):
                a = bc.analyze(text)
                self.assertEqual(dict(a['k']), {}, f'analyze() matched {a["k"]} on: {text}')
                self.assertEqual(self._k_links(text), [], f'link_text() emitted k link on: {text}')

    def test_defined_shorthand_in_same_opinion_excluded_without_affecting_other_amendments(self):
        opinion_text = (
            'On August 17, 2012, FHFA and Treasury adopted the Third Amendment to the PSPAs. '
            'Plaintiffs argue that the Third Amendment effected a Fifth Amendment taking without just compensation.'
        )
        a = bc.analyze(opinion_text)
        self.assertNotIn('am3', a['k'])
        self.assertIn('am5', a['k'])

        html = (
            '<p>On August 17, 2012, FHFA and Treasury adopted the Third Amendment to the PSPAs.</p>'
            '<p>Plaintiffs argue that the Third Amendment effected a Fifth Amendment taking without just compensation.</p>'
        )
        parsed = bc.parse_opinion({'type': '010combined', 'text': html}, self.lk, 2020)
        links = [c[3] for p in parsed['p'] for c in p[4] if c[2] == 'k']
        self.assertNotIn('am3', links)
        self.assertIn('am5', links)

    def test_true_constitutional_citations_preserved(self):
        cases = (
            ('The First Amendment protects freedom of speech.', 'am1'),
            ('The Second Amendment secures the right to keep and bear arms.', 'am2'),
            ('The Third Amendment prohibits quartering soldiers in any house.', 'am3'),
            ('The Fourth Amendment bars unreasonable searches and seizures.', 'am4'),
            ('The Fifth Amendment guarantees due process and bars takings.', 'am5'),
            ('The Fourteenth Amendment, effective July 9, 1868, guarantees equal protection.', 'am14s1'),
            ('Section 2 of the Fourteenth Amendment reduces representation.', 'am14s2'),
            ('We examine the application of the First Amendment to the Communications Act.', 'am1'),
            ('Consider the relationship of the Fourth Amendment to the Federal Rules of Criminal Procedure.', 'am4'),
            ('Rights under the First Amendment to the United States Constitution are fundamental.', 'am1'),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                a = bc.analyze(text)
                self.assertIn(expected, a['k'], f'analyze() dropped {expected} on: {text}')
                self.assertIn(expected, [c[3] for c in self._k_links(text)], f'link_text() dropped {expected} on: {text}')

    def test_mixed_contract_and_constitutional_same_ordinal_preserved(self):
        html = (
            '<p>Plaintiff executed the First Amendment to the Lease Agreement.</p>'
            '<p>Separately, he claims the city violated his First Amendment right to free speech.</p>'
        )
        parsed = bc.parse_opinion({'type': '010combined', 'text': html}, self.lk, 2020)
        p0_links = [c[3] for c in parsed['p'][0][4] if c[2] == 'k']
        p1_links = [c[3] for c in parsed['p'][1][4] if c[2] == 'k']
        self.assertEqual(p0_links, [])
        self.assertEqual(p1_links, ['am1'])


if __name__ == '__main__':
    unittest.main()
