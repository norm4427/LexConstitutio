"""Agency guidance labels (scripts/build_guidance.py): what is kept, and which sentences count as a document speaking of itself."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_guidance as G


def doc(title, action='Notice.', type='Notice'):
    return {'title': title, 'action': action, 'type': type}


class Kept(unittest.TestCase):
    def test_guidance_is_kept(self):
        for d in (doc('Enforcement Guidance on Harassment in the Workplace'), doc('Social Security Ruling 22-2p; Titles II and XVI'),
                  doc('Employee Status; Withdrawal', 'Interpretive rule.', 'Rule'), doc('Uniform Financial Institutions Rating System', 'Policy statement.', 'Rule')):
            self.assertTrue(G.keep(d), d)

    def test_lookalikes_are_not(self):
        for d in (doc('Agency Information Collection Activities; Guidance for Industry on Dispute Resolution'), doc('Dietary Guidelines Advisory Committee Meeting'),
                  doc('Self-Regulatory Organizations; Proposed Rule Change To Amend an Interpretation'), doc('Circular Welded Pipe From Korea'),
                  doc('Regional Haze Regulations and Guidelines for BART Determinations', 'Final rule.', 'Rule'), doc('Truth in Lending', 'Final rule; official interpretation.', 'Rule'),
                  doc('Effluent Limitations Guidelines for Steam Electric Plants', 'Final rule.', 'Rule'), doc('Annual Update of the HHS Poverty Guidelines')):
            self.assertFalse(G.keep(d), d)

    def test_stage(self):
        self.assertEqual(G.stage_of('Draft Guidance for Industry on Labels', 'Notice.'), 'd')
        self.assertEqual(G.stage_of('Regulatory Guide 1.2', 'Regulatory guide; withdrawal.'), 'w')
        self.assertEqual(G.stage_of('Guidance for Industry on Labels', 'Notice of availability.'), 'f')


class Force(unittest.TestCase):
    def test_own_words(self):
        for want, s in (('n', 'It does not establish any rights for any person and is not binding on FDA or the public.'),
                        ('n', 'The contents of this guidance document do not have the force and effect of law and do not bind the public in any way.'),
                        ('s', 'SSRs do not have the same force and effect as statutes or regulations, but they are binding on all components of the Social Security Administration.'),
                        ('p', 'This final guidance contains both binding and nonbinding provisions.'),
                        (None, 'Several commenters argued that the guidance is not legally binding.'),
                        (None, 'The Supreme Court has held that guidance documents do not have the force and effect of law.'),
                        (None, 'Whether the policy would be binding on the States is a separate question.'),
                        (None, 'The rule is legally binding on importers.')):
            self.assertEqual(G.own_words(s), want, s)

    def test_only_whole_sentences_are_quoted(self):
        ex = 'finalized last year. The guidance is <span class="match">not binding on</span> the public. You can use an alternative'
        self.assertEqual(G.sentences(ex), ['The guidance is not binding on the public.'])
        self.assertEqual(G.sentences('part of a sentence that is <span class="match">not binding on</span> the public.'), [])

    def test_by_type(self):
        self.assertEqual(G.label('p', []), ('t', ''))
        self.assertEqual(G.label('g', []), ('u', ''))
        self.assertEqual(G.label('r', [], True), ('s', ''))


class Refs(unittest.TestCase):
    def test_refs(self):
        self.assertEqual(G.refs('Section 721 (50 U.S.C. 4565) and 31 CFR part 800', []), [('c', '31', '800'), ('u', '50', '4565')])

    def test_draft_and_final_share_a_name(self):
        self.assertEqual(G.base_title('Draft Guidance for Industry on Drug Labels; Availability'), G.base_title('Guidance for Industry on Drug Labels; Availability'))


if __name__ == '__main__':
    unittest.main()
