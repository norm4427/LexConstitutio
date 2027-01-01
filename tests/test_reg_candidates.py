"""Offline unit tests for scripts/check_reg_candidates.py using synthetic fixtures.

Covers:
  - Distinguishing Court opinions from separate opinions, quotations, party attributions,
    and non-C.F.R./state-law rules.
  - Deduplicating against existing data/reg_treatment.json records.
  - Detecting incomplete C.F.R. references (no C.F.R. citation, part absent from local
    docs/data/cfr/t*.json, or part-only citation without section pin).
  - Running the CLI --json report on a synthetic directory.

Run: python3 -m unittest tests.test_reg_candidates
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import check_reg_candidates as CRC  # noqa: E402


def _write_op(op_dir, filename, cid, cite, first_pg, ops):
    payload = {'v': 1, 'cite': cite, 'first': first_pg, 'ops': ops}
    content = f'window.OPINIONS=window.OPINIONS||{{}};window.OPINIONS[{json.dumps(cid)}]={json.dumps(payload)};'
    (op_dir / filename).write_text(content, encoding='utf-8')


class RegCandidatesTest(unittest.TestCase):
    def _build_fixture_env(self, tmp):
        root = Path(tmp)
        op_dir = root / 'op'
        cfr_dir = root / 'cfr'
        bycase_dir = cfr_dir / 'bycase'
        op_dir.mkdir()
        cfr_dir.mkdir()
        bycase_dir.mkdir()

        # Local CFR outline: Title 40 Part 52 and Title 29 Part 825 exist; Title 40 Part 999 does not.
        (cfr_dir / 't40.json').write_text(
            json.dumps({'date': '2026-07-01', 'parts': [['52', 'PART 52—APPROVAL AND PROMULGATION OF IMPLEMENTATION PLANS']]}),
            encoding='utf-8',
        )
        (cfr_dir / 't29.json').write_text(
            json.dumps({'date': '2026-07-01', 'parts': [['825', 'PART 825—THE FAMILY AND MEDICAL LEAVE ACT OF 1993']]}),
            encoding='utf-8',
        )

        # Existing reg_treatment.json containing 2001/00-6029 (duplicate test)
        treatment_path = root / 'reg_treatment.json'
        treatment_path.write_text(
            json.dumps([
                {
                    'title': '29',
                    'part': '825',
                    'sections': ['825.700'],
                    'outcome': 'p',
                    'court': 'sc',
                    'case': '2001/00-6029',
                    'date': '2002-03-19',
                    'name': 'Ragsdale v. Wolverine World Wide, Inc.',
                    'cite': '535 U.S. 81',
                    'quote': 'We hold that the regulation is contrary to the Act and beyond the Secretary of Labor’s authority',
                }
            ]),
            encoding='utf-8',
        )

        scotus_path = root / 'scotus.js'
        scotus_path.write_text(
            'window.SCOTUS=' + json.dumps({
                'cases': [
                    {'id': '2025/25-001', 'n': 'Synthetic Clean Air Case v. EPA', 'dec': '2025-06-01'},
                    {'id': '2025/25-002', 'n': 'Synthetic Separate Opinion Case', 'dec': '2025-06-02'},
                    {'id': '2025/25-003', 'n': 'Synthetic Quotation & Attribution Case', 'dec': '2025-06-03'},
                    {'id': '2001/00-6029', 'n': 'Ragsdale v. Wolverine World Wide, Inc.', 'dec': '2002-03-19'},
                    {'id': '2025/25-004', 'n': 'Synthetic Incomplete No-CFR Case', 'dec': '2025-06-04'},
                    {'id': '2025/25-005', 'n': 'Synthetic Missing-Part CFR Case', 'dec': '2025-06-05'},
                    {'id': '2025/25-006', 'n': 'Synthetic Part-Only Citation Case', 'dec': '2025-06-06'},
                    {'id': '2025/25-007', 'n': 'Synthetic State-Law & Court-Rule Case', 'dec': '2025-06-07'},
                ]
            }) + ';',
            encoding='utf-8',
        )

        (bycase_dir / '00.json').write_text(
            json.dumps({
                '2025/25-001': [['40', '52', 1, ['52.21']]],
                '2001/00-6029': [['29', '825', 1, ['825.700']]],
                '2025/25-006': [['40', '52', 1, []]],
            }),
            encoding='utf-8',
        )

        # 1) Qualifying Court opinion ruling on 40 C.F.R. § 52.21
        _write_op(op_dir, '2025_25-001.js', '2025/25-001', '605 U.S. 100', 100, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ['Background on 40 C.F.R. § 52.21(b)(1).', [[0, '104']]],
                ['We hold that 40 C.F.R. § 52.21(b)(1) is invalid because it exceeds the agency authority.', [[0, '105']]],
            ], 'fn': []}
        ])

        # 2) Separate opinions (concurrence and dissent) only
        _write_op(op_dir, '2025_25-002.js', '2025/25-002', '605 U.S. 200', 200, [
            {'k': 'majority', 'a': 'Justice A', 'p': [['We affirm on standing without reaching 40 C.F.R. § 52.21.', []]], 'fn': []},
            {'k': 'concurrence', 'a': 'Justice B', 'p': [['We conclude that 40 C.F.R. § 52.21 is invalid.', []]], 'fn': []},
            {'k': 'dissent', 'a': 'Justice C', 'p': [['We uphold 40 C.F.R. § 52.21.', []]], 'fn': []},
        ])

        # 3) Inside quotation and party attribution inside majority opinion
        _write_op(op_dir, '2025_25-003.js', '2025/25-003', '605 U.S. 300', 300, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ['The lower panel wrote: “We conclude that 40 C.F.R. § 52.21(b)(1) is invalid under the statute.”', []],
                ['Petitioners contend that we conclude that 40 C.F.R. § 52.21(b)(1) is unlawful, which we need not decide.', []],
            ], 'fn': []}
        ])

        # 4) Duplicate of existing sc entry 2001/00-6029
        _write_op(op_dir, '2001_00-6029.js', '2001/00-6029', '535 U.S. 81', 81, [
            {'k': 'majority', 'a': 'Justice Kennedy', 'p': [
                ['We hold that the regulation, 29 C.F.R. § 825.700, is contrary to the Act.', [[0, '96']]],
            ], 'fn': []}
        ])

        # 5) Incomplete reference: no C.F.R. citation at all
        _write_op(op_dir, '2025_25-004.js', '2025/25-004', '605 U.S. 400', 400, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ['We hold that the regulation is invalid under the statute.', []],
            ], 'fn': []}
        ])

        # 6) Incomplete reference: C.F.R. part 40/999 absent from local t40.json
        _write_op(op_dir, '2025_25-005.js', '2025/25-005', '605 U.S. 500', 500, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ['We hold that 40 C.F.R. § 999.1 is invalid.', []],
            ], 'fn': []}
        ])

        # 7) Part-only citation (no section pin), still flags incomplete_reference_flags
        _write_op(op_dir, '2025_25-006.js', '2025/25-006', '605 U.S. 600', 600, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ['We hold that the agency rule under 40 C.F.R. Part 52 is invalid.', [[0, '612']]],
            ], 'fn': []}
        ])

        # 8) Non-CFR state-law / Court Rule false positives
        _write_op(op_dir, '2025_25-007.js', '2025/25-007', '605 U.S. 700', 700, [
            {'k': 'majority', 'a': 'Justice A', 'p': [
                ["See this Court's Rule 15.2, and we vacate the judgment below.", []],
                ["Florida's rule is invalid under the Eighth Amendment.", []],
            ], 'fn': []}
        ])

        return op_dir, cfr_dir, bycase_dir, treatment_path, scotus_path

    def test_distinguishes_court_ruling_separate_opinions_quotations_duplicates_and_incomplete_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            op_dir, cfr_dir, bycase_dir, treatment_path, scotus_path = self._build_fixture_env(tmp)
            report = CRC.scan_local_opinions(
                op_dir=str(op_dir),
                cfr_dir=str(cfr_dir),
                bycase_dir=str(bycase_dir),
                treatment_path=str(treatment_path),
                scotus_path=str(scotus_path),
            )

            counts = report['counts']
            self.assertEqual(counts['local_op_files_scanned'], 8)
            self.assertEqual(counts['existing_sc_in_local_ops'], 1)

            cand_cases = {c['case']: c for c in report['candidates']}
            self.assertIn('2025/25-001', cand_cases)
            c1 = cand_cases['2025/25-001']
            self.assertTrue(c1['is_court_opinion'])
            self.assertEqual(c1['pinpoint_page'], '105')
            self.assertEqual(c1['local_cfr_parts'], ['40/52'])
            self.assertEqual(c1['pinned_cfr_sections'], ['52.21'])
            self.assertEqual(c1['incomplete_reference_flags'], [])

            # Part-only citation flags incomplete reference while remaining traceable for hand check
            self.assertIn('2025/25-006', cand_cases)
            self.assertIn('part_only_no_section_pin', cand_cases['2025/25-006']['incomplete_reference_flags'])

            # Check exclusions
            by_case_excl = {}
            for item in report['excluded']:
                by_case_excl.setdefault(item['case'], []).append(item)

            # Separate opinions
            self.assertEqual(len(by_case_excl['2025/25-002']), 2)
            for item in by_case_excl['2025/25-002']:
                self.assertFalse(item['is_court_opinion'])
                self.assertIn('separate_opinion', item['exclusion_reasons'])

            # Quotations & party attribution
            reasons_003 = {r for item in by_case_excl['2025/25-003'] for r in item['exclusion_reasons']}
            self.assertIn('inside_quotation', reasons_003)
            self.assertIn('party_or_lower_court_attribution', reasons_003)

            # Duplicate of existing reg_treatment.json record
            self.assertIn('duplicate_existing_treatment', by_case_excl['2001/00-6029'][0]['exclusion_reasons'])

            # Incomplete references: no CFR citation, and CFR part absent from local outline
            self.assertIn('no_cfr_citation', by_case_excl['2025/25-004'][0]['exclusion_reasons'])
            self.assertIn('cfr_part_not_in_local_outline', by_case_excl['2025/25-005'][0]['exclusion_reasons'])
            self.assertIn('raw_cfr_absent_from_local_t_json', by_case_excl['2025/25-005'][0]['incomplete_reference_flags'])

            # Non-CFR state-law / Court-rule hits
            reasons_007 = {r for item in by_case_excl['2025/25-007'] for r in item['exclusion_reasons']}
            self.assertIn('non_cfr_rule_or_state_law', reasons_007)

    def test_cli_json_report_on_synthetic_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            op_dir, cfr_dir, bycase_dir, treatment_path, scotus_path = self._build_fixture_env(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / 'scripts' / 'check_reg_candidates.py'),
                    '--op-dir', str(op_dir),
                    '--cfr-dir', str(cfr_dir),
                    '--bycase-dir', str(bycase_dir),
                    '--treatment', str(treatment_path),
                    '--scotus', str(scotus_path),
                    '--json',
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            report = json.loads(proc.stdout)
            self.assertTrue(report['offline_only'])
            self.assertEqual(report['counts']['local_op_files_scanned'], 8)
            self.assertIn('separate_opinion', report['exclusion_reason_counts'])
            self.assertIn('duplicate_existing_treatment', report['exclusion_reason_counts'])
            self.assertIn('no_cfr_citation', report['exclusion_reason_counts'])
            self.assertIn('cfr_part_not_in_local_outline', report['exclusion_reason_counts'])

    def test_bycase_title_part_matching_and_unmatched_visibility(self):
        # 1) 40 CFR 52.21 elsewhere in bycase, only 40 CFR 999.21 in opinion part under test
        part_info = {
            'kind': 'majority',
            'author': 'Justice A',
            'bit': 1,
            'is_court_opinion': True,
            'text': 'We hold that 40 C.F.R. § 999.21 is invalid.',
            'fn_start': 1000,
            'page_spans': [(0, '100')],
        }
        res = CRC.classify_passage_hit(
            cid='2025/25-099',
            part_info=part_info,
            passage_kind='bad',
            start=0,
            end=len(part_info['text']),
            local_cfr_hits={},
            raw_cfr_hits=CRC.scan_raw_cfr(part_info['text']),
            bycase_entries=[['40', '52', 1, ['52.21']]],
            existing_by_case={},
        )
        self.assertEqual(res['status'], 'excluded')
        self.assertIn('cfr_part_not_in_local_outline', res['exclusion_reasons'])
        self.assertIn('raw_cfr_absent_from_local_t_json', res['incomplete_reference_flags'])
        self.assertEqual(res['local_cfr_parts'], [])
        self.assertEqual(res['unmatched_cfr_parts'], ['40/999'])
        self.assertEqual(res['unmatched_cfr_sections'], ['999.21'])

        # 2) Same part number (52) under a different title (29) must not match 40/52
        part_info_diff_title = {
            'kind': 'majority',
            'author': 'Justice A',
            'bit': 1,
            'is_court_opinion': True,
            'text': 'We hold that 29 C.F.R. § 52.1 is invalid.',
            'fn_start': 1000,
            'page_spans': [(0, '100')],
        }
        res_diff_title = CRC.classify_passage_hit(
            cid='2025/25-098',
            part_info=part_info_diff_title,
            passage_kind='bad',
            start=0,
            end=len(part_info_diff_title['text']),
            local_cfr_hits={},
            raw_cfr_hits=CRC.scan_raw_cfr(part_info_diff_title['text']),
            bycase_entries=[['40', '52', 1, ['52.21']]],
            existing_by_case={},
        )
        self.assertEqual(res_diff_title['status'], 'excluded')
        self.assertIn('cfr_part_not_in_local_outline', res_diff_title['exclusion_reasons'])
        self.assertIn('raw_cfr_absent_from_local_t_json', res_diff_title['incomplete_reference_flags'])
        self.assertEqual(res_diff_title['unmatched_cfr_parts'], ['29/52'])

        # 3) Unmatched 40/999 alongside valid 40/52 stays visible and flagged
        with tempfile.TemporaryDirectory() as tmp:
            op_dir, cfr_dir, bycase_dir, treatment_path, scotus_path = self._build_fixture_env(tmp)
            _write_op(op_dir, '2025_25-008.js', '2025/25-008', '605 U.S. 800', 800, [
                {'k': 'majority', 'a': 'Justice A', 'p': [
                    ['We hold that 40 C.F.R. §§ 52.21, 999.21 are invalid.', [[0, '805']]],
                ], 'fn': []},
                {'k': 'dissent', 'a': 'Justice B', 'p': [
                    ['We hold that 40 C.F.R. § 999.21 is valid.', [[0, '810']]],
                ], 'fn': []},
            ])
            (bycase_dir / '01.json').write_text(
                json.dumps({'2025/25-008': [['40', '52', 1, ['52.21']]]}),
                encoding='utf-8',
            )
            report = CRC.scan_local_opinions(
                op_dir=str(op_dir),
                cfr_dir=str(cfr_dir),
                bycase_dir=str(bycase_dir),
                treatment_path=str(treatment_path),
                scotus_path=str(scotus_path),
            )
            maj = next(h for h in report['candidates'] if h['case'] == '2025/25-008')
            self.assertEqual(maj['local_cfr_parts'], ['40/52'])
            self.assertEqual(maj['unmatched_cfr_parts'], ['40/999'])
            self.assertEqual(maj['unmatched_cfr_sections'], ['999.21'])
            self.assertIn('raw_cfr_absent_from_local_t_json', maj['incomplete_reference_flags'])

            dis = next(h for h in report['excluded'] if h['case'] == '2025/25-008')
            self.assertIn('cfr_part_not_in_local_outline', dis['exclusion_reasons'])
            self.assertIn('raw_cfr_absent_from_local_t_json', dis['incomplete_reference_flags'])
            self.assertEqual(dis['unmatched_cfr_parts'], ['40/999'])

    def test_footnote_page_marker_and_blank_pinpoint_after_body_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            op_dir, cfr_dir, bycase_dir, treatment_path, scotus_path = self._build_fixture_env(tmp)
            _write_op(op_dir, '2025_25-009.js', '2025/25-009', '605 U.S. 100', 100, [
                {'k': 'majority', 'a': 'Justice A', 'p': [
                    ['Body opening.', [[0, '106']]],
                    ['Body ends on page 106.', []],
                ], 'fn': [
                    ['1', [['We hold that 40 C.F.R. § 52.21 is invalid in unmarked footnote 1.', []]]],
                    ['2', [['We hold that 40 C.F.R. § 52.21 is invalid in marked footnote 2.', [[0, '104']]]]],
                    ['3', [['We hold that 40 C.F.R. § 52.21 is invalid in unmarked footnote 3.', []]]],
                ]},
            ])
            report = CRC.scan_local_opinions(
                op_dir=str(op_dir),
                cfr_dir=str(cfr_dir),
                bycase_dir=str(bycase_dir),
                treatment_path=str(treatment_path),
                scotus_path=str(scotus_path),
            )
            fn_hits = [h for h in report['excluded'] if h['case'] == '2025/25-009']
            self.assertEqual(len(fn_hits), 3)
            for h in fn_hits:
                self.assertTrue(h['in_footnote'])
                self.assertIn('footnote_only', h['exclusion_reasons'])
            self.assertIsNone(fn_hits[0]['pinpoint_page'])
            self.assertEqual(fn_hits[1]['pinpoint_page'], '104')
            self.assertIsNone(fn_hits[2]['pinpoint_page'])


if __name__ == '__main__':
    unittest.main()
