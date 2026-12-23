"""Wisconsin Statutes in the reader: labels of numbered items, titles that end with a parenthesis, headings split at a line end."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import build_state_codes as B   # noqa: E402
import wi_repair as W   # noqa: E402


class Labels(unittest.TestCase):
    def setUp(self):
        self.old = dict(B.WI_VOCAB)
        B.WI_VOCAB['plain'], B.WI_VOCAB['hyph'] = {'appeal': 9}, {'time-share': 3}

    def tearDown(self):
        B.WI_VOCAB.clear()
        B.WI_VOCAB.update(self.old)

    def test_label_keeps_to_itself(self):
        got = B.wi_blocks(['(1) (a) If one applies:', '1. The circuit court agrees.', 'a. “Agrees” is defined.', '(L) 1. In this paragraph:'])
        self.assertEqual([b[2] for b in got], [
            '<b class="usc-num">(1)</b> <b class="usc-num">(a)</b> If one applies:',
            '<b class="usc-num">1.</b> The circuit court agrees.',
            '<b class="usc-num">a.</b> “Agrees” is defined.',
            '<b class="usc-num">(L)</b> <b class="usc-num">1.</b> In this paragraph:'])

    def test_title_ending_in_parenthesis(self):
        self.assertEqual(B.wi_strip_title('809.01 Rule (Definitions). In this chapter:', '809.01', 'Rule (Definitions)'), 'In this chapter:')
        self.assertEqual(B.wi_strip_title('1.01 Title. (1) Text.', '1.01', 'Title'), '(1) Text.')

    def test_heading_split_at_line_end(self):
        self.assertEqual(B.wi_join(['(1) NOTICE OF AP-', 'PEAL. Filing.']), '(1) NOTICE OF APPEAL. Filing.')
        self.assertEqual(B.wi_join(['TIME-', 'SHARE']), 'TIME-SHARE')
        self.assertEqual(B.wi_join(['RIGHT-OF-', 'WAY']), 'RIGHT-OF-WAY')
        self.assertEqual(B.wi_join(['SINGLE-', 'AND DOUBLE']), 'SINGLE- AND DOUBLE')

    def test_repair_matches_a_new_build_and_repeats_safely(self):
        old = {'h': 'Rule (Appeal)', 'b': [[0, '', '). (1) NOTICE OF AP- PEAL. See s. <a href="#/code/wi809/809.01">809.01</a> (1).'],
                                           [1, 'a', '<b class="usc-num">(a)</b> Either:'], [2, 'a/1', '<b class="usc-num">1. T</b> The court.']]}
        new = W.section(old, {'809.01': 'wi809'})
        self.assertEqual(new['b'], [[1, '1', '<b class="usc-num">(1)</b> NOTICE OF APPEAL. See s. <a href="#/code/wi809/809.01">809.01</a> (1).'],
                                    [2, '1/a', '<b class="usc-num">(a)</b> Either:'], [3, '1/a/1', '<b class="usc-num">1.</b> The court.']])
        self.assertEqual(W.section(new, {'809.01': 'wi809'}), new)


if __name__ == '__main__':
    unittest.main()
