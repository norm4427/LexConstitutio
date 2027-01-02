"""Offline regression tests for scripts/reg_treatment.py redirect lookup and validation.

Covers:
  - Resolving the three moved circuit IDs via docs/data/circuit-moved.js while preserving
    Supreme Court paths and existing publication IDs.
  - Failing closed on malformed, mismatched, chained, duplicate, or missing-target mappings.
  - Tightened problems() checks: outcome in {'v', 'p', 'u'} and ordered, non-overlapping
    ellipsis quotation pieces.
  - Compatibility check across all 140 local entries in data/reg_treatment.json.

Run: python3 -m unittest -v tests.test_reg_treatment_validation
"""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import reg_treatment as T  # noqa: E402


class _FakeResponse:
    def __init__(self, payload_bytes):
        self._payload = payload_bytes

    def read(self):
        return self._payload


class RedirectLookupTests(unittest.TestCase):
    def test_known_moved_circuit_ids_resolve_to_canonical_r2_targets(self):
        expected = {
            ('ca5', '2780541', '2015-02-19'): f'{T.R2}circuit/op/ca5/2015/8442127.js',
            ('cadc', '3066450', '2012-08-24'): f'{T.R2}circuit/op/cadc/2012/807354.js',
            ('ca7', '4316875', '2016-10-31'): f'{T.R2}circuit/op/ca7/2016/8443010.js',
        }
        for (court, cid, date), url in expected.items():
            with self.subTest(court=court, cid=cid):
                self.assertEqual(T.resolve_opinion_target(court, cid, date), url)

    def test_opinion_uses_canonical_target_and_parses_mocked_gzip_js(self):
        js_body = 'window.OP_SHARDS["8442127"]={"ops":[{"k":"majority","p":["We hold the rule exceeds statutory authority."]}]};'
        gz = gzip.compress(js_body.encode('utf-8'))
        seen_urls = []

        def fake_urlopen(req, timeout=60):
            seen_urls.append(req.full_url)
            return _FakeResponse(gz)

        with mock.patch('urllib.request.urlopen', side_effect=fake_urlopen):
            text = T.opinion('ca5', '2780541', '2015-02-19')

        self.assertEqual(seen_urls, [f'{T.R2}circuit/op/ca5/2015/8442127.js'])
        self.assertIn('We hold the rule exceeds statutory authority.', text)

    def test_scotus_paths_preserved_even_if_id_appears_in_moved_map(self):
        url = T.resolve_opinion_target(
            'sc',
            '2020/19-1231',
            '2021-04-01',
            moved={'2020/19-1231': 'ca3/2021/9999999'},
        )
        self.assertEqual(url, f'{T.R2}scotus/op/2020_19-1231.js')

    def test_fail_closed_on_malformed_mismatched_chained_or_missing_targets(self):
        bad_cases = [
            # Malformed target syntax
            ('ca5', '2780541', '2015-02-19', {'2780541': 'ca5/2015'}, None),
            ('ca5', '2780541', '2015-02-19', {'2780541': '../etc/passwd'}, None),
            ('ca5', '2780541', '2015-02-19', {'2780541': 8442127}, None),
            # Court mismatch
            ('ca5', '2780541', '2015-02-19', {'2780541': 'ca9/2015/8442127'}, None),
            # Year mismatch
            ('ca5', '2780541', '2015-02-19', {'2780541': 'ca5/2016/8442127'}, None),
            # Non-self chained redirect
            ('ca5', '2780541', '2015-02-19', {'2780541': 'ca5/2015/8442127', '8442127': 'ca5/2015/9999999'}, None),
            # Canonical target absent from circuit-index
            ('ca5', '2780541', '2015-02-19', {'2780541': 'ca5/2015/999999999'}, T.CIRCUIT_INDEX_DIR),
            # Canonical target exists in circuit-index but date mismatches
            ('ca5', '2780541', '2015-02-20', {'2780541': 'ca5/2015/8442127'}, T.CIRCUIT_INDEX_DIR),
            # Malformed lookup key
            ('ca5', '../bad', '2015-02-19', {}, None),
            ('ca5', '2780541', 'bad-date', {}, None),
        ]
        for court, cid, date, moved, idx_dir in bad_cases:
            with self.subTest(court=court, cid=cid, date=date, moved=moved):
                with self.assertRaises(ValueError):
                    T.resolve_opinion_target(court, cid, date, moved=moved, index_dir=idx_dir)

    def test_load_circuit_moved_rejects_conflicting_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_js = Path(tmp) / 'circuit-moved.js'
            bad_js.write_text(
                'window.CIRCUIT_MOVED={"100":"ca5/2015/200","100":"ca5/2015/300"};\n',
                encoding='utf-8',
            )
            with self.assertRaises(ValueError):
                T.load_circuit_moved(str(bad_js))

    def test_build_preserves_existing_publication_ids_with_mocked_lookups(self):
        sample_rows = [
            {
                'title': '9',
                'part': '11',
                'sections': ['11.25'],
                'outcome': 'v',
                'court': 'ca5',
                'case': '2780541',
                'date': '2015-02-19',
                'name': 'Contender Farms, L.L.P. v. USDA',
                'cite': '779 F.3d 258',
                'quote': 'We vacate the regulation in full as exceeding statutory authority.',
                'note': 'synthetic test',
                'later': '',
            }
        ]
        op_js = 'window.OP_SHARDS["8442127"]={"ops":[{"k":"majority","p":["We vacate the regulation in full as exceeding statutory authority."]}]};'

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            list_path = tdir / 'reg_treatment.json'
            site_path = tdir / 'reg-treatment.js'
            list_path.write_text(json.dumps(sample_rows), encoding='utf-8')

            with (
                mock.patch.object(T, 'LIST', str(list_path)),
                mock.patch.object(T, 'SITE', str(site_path)),
                mock.patch('urllib.request.urlopen', return_value=_FakeResponse(op_js.encode('utf-8'))),
                mock.patch.object(T, 'sections_of', return_value={'11.25'}),
            ):
                T.build()

            written = site_path.read_text(encoding='utf-8')
            payload = json.loads(written[written.index('=') + 1:].rstrip().rstrip(';'))
            self.assertEqual(len(payload['rows']), 1)
            # Publication ID remains '2780541' while opinion lookup fetched canonical 8442127
            self.assertEqual(payload['rows'][0][5], '2780541')


class ValidationHardeningTests(unittest.TestCase):
    BASE = {
        'sections': ['713.7'],
        'outcome': 'p',
        'quote': 'we GRANT REVIEW of and VACATE 40 C.F.R. § 713.7(b)(2)',
    }
    TEXT = (
        'Accordingly, we GRANT REVIEW of and *12 VACATE 40 C.F.R. § 713.7 (b)(2) '
        'for lack of authority, and we DENY REVIEW of the remaining provisions.'
    )

    def test_outcome_rejects_empty_and_multi_char_substrings_of_vpu(self):
        for bad_outcome in ('', 'vp', 'pu', 'vpu', 'x', None, 1):
            with self.subTest(outcome=bad_outcome):
                probs = T.problems({**self.BASE, 'outcome': bad_outcome}, self.TEXT, {'713.7'})
                self.assertIn('outcome', probs)

        for good_outcome in ('v', 'p', 'u'):
            with self.subTest(outcome=good_outcome):
                probs = T.problems(
                    {**self.BASE, 'outcome': good_outcome},
                    self.TEXT,
                    {'713.7'},
                )
                self.assertEqual(probs, [])

    def test_ellipsis_pieces_must_be_ordered_and_non_overlapping(self):
        # Identical piece repeated twice cannot match the single occurrence in TEXT
        dup_quote = 'we GRANT REVIEW of and VACATE … we GRANT REVIEW of and VACATE'
        self.assertTrue(T.problems({**self.BASE, 'quote': dup_quote}, self.TEXT, {'713.7'}))

        # Overlapping slice inside the same occurrence cannot satisfy the second piece
        overlap_quote = 'we GRANT REVIEW of and VACATE … GRANT REVIEW of and VACATE 40 C.F.R.'
        self.assertTrue(T.problems({**self.BASE, 'quote': overlap_quote}, self.TEXT, {'713.7'}))

        # Whitespace-only piece of length >= 12 must not pass
        blank_quote = 'we GRANT REVIEW of and VACATE …             '
        self.assertTrue(T.problems({**self.BASE, 'quote': blank_quote}, self.TEXT, {'713.7'}))

        # Distinct ordered non-overlapping pieces pass, including when a phrase genuinely appears twice
        ok_quote = 'we GRANT REVIEW of and VACATE … DENY REVIEW of the remaining provisions'
        self.assertEqual(T.problems({**self.BASE, 'quote': ok_quote}, self.TEXT, {'713.7'}), [])

        twice_text = 'First, we vacate the rule in part. Later, we vacate the rule in full.'
        twice_quote = 'we vacate the rule … we vacate the rule'
        self.assertEqual(
            T.problems({'sections': ['713.7'], 'outcome': 'p', 'quote': twice_quote}, twice_text, {'713.7'}),
            [],
        )

    def test_all_140_local_entries_resolve_and_pass_strict_problems_with_synthetic_text(self):
        rows = json.loads((ROOT / 'data' / 'reg_treatment.json').read_text(encoding='utf-8'))
        self.assertEqual(len(rows), 140)
        for idx, e in enumerate(rows):
            with self.subTest(idx=idx, court=e['court'], case=e['case']):
                url = T.resolve_opinion_target(e['court'], e['case'], e['date'])
                if e['court'] == 'sc':
                    self.assertTrue(url.startswith(f'{T.R2}scotus/op/'))
                else:
                    self.assertTrue(url.startswith(f'{T.R2}circuit/op/{e["court"]}/{e["date"][:4]}/'))
                synthetic_opinion = 'Preface. ' + e['quote'].replace(' … ', ' intervening words ') + ' Conclusion.'
                self.assertEqual(T.problems(e, synthetic_opinion, set(e['sections'])), [])


if __name__ == '__main__':
    unittest.main()
