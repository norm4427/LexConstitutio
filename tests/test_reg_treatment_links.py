"""Offline audit tests for data/reg_treatment.json against local case, CFR, and citator indexes.

Does not modify data/ or docs/ and does not require R2/network access.
Run: python3 -m unittest tests.test_reg_treatment_links
"""
import collections
import glob
import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Duplicate CourtListener cluster IDs already mapped in docs/data/circuit-moved.js
# (documented as broken direct circuit-index links in PLANS/antigravity-reg-treatment-check.md).
KNOWN_MOVED_CASE_IDS = {'2780541', '3066450', '4316875'}

# Entries with ccit/Supreme Court review flags and empty `later`:
# - 8442708 (2016, 824 F.3d 33) carries a misattributed 2020/19-1231 flag that actually reversed
#   ca3/2019/4663473 (2019-09-23, 939 F.3d 567); do not mark 8442708 reversed by 19-1231.
# - 9402324 awaits hand checking for `later`.
KNOWN_UNANNOTATED_LATER_CIDS = {'8442708', '9402324'}


def load_js(rel_path):
    s = (ROOT / rel_path).read_text(encoding='utf-8')
    i = s.index(']=') + 2 if ']=' in s[:80] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


class RegTreatmentLinksAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / 'data' / 'reg_treatment.json').open(encoding='utf-8') as f:
            cls.src = json.load(f)
        cls.pub = load_js('docs/data/reg-treatment.js')
        cls.scotus = {c['id']: c for c in load_js('docs/data/scotus.js')['cases']}
        cls.moved = load_js('docs/data/circuit-moved.js')

        cls.circuit = {}
        for p in sorted(glob.glob(str(ROOT / 'docs' / 'data' / 'circuit-index' / '*.js'))):
            key = os.path.basename(p)[:-3]
            for row in load_js(os.path.relpath(p, ROOT)):
                cls.circuit[(key, str(row['i']))] = row

        cls.cfr_parts = {}
        for p in glob.glob(str(ROOT / 'docs' / 'data' / 'cfr' / 't*.json')):
            tid = os.path.basename(p)[1:-5]
            with open(p, encoding='utf-8') as f:
                data = json.load(f)
            cls.cfr_parts[tid] = {str(x[0]): x[1] for x in data.get('parts', [])}

        raw_flags = load_js('docs/data/ccit-flags.js')
        cls.ccit_flags = collections.defaultdict(list)
        for flag, cids in raw_flags.items():
            if isinstance(cids, list):
                for cid in cids:
                    cls.ccit_flags[str(cid)].append(flag)

    def test_schema_outcomes_quotes_and_published_parity(self):
        self.assertGreaterEqual(len(self.src), 140)
        src_norm = sorted(
            [
                r['title'], r['part'], r['sections'], r['outcome'], r['court'],
                r['case'], r['date'], r['name'], r['cite'], r['quote'],
                r.get('note', ''), r.get('later', ''),
            ]
            for r in self.src
        )
        self.assertEqual(src_norm, sorted(self.pub['rows']))

        for idx, r in enumerate(self.src):
            with self.subTest(idx=idx, name=r['name']):
                self.assertIn(r['outcome'], ('v', 'p', 'u'))
                self.assertRegex(r['date'], r'^\d{4}-\d{2}-\d{2}$')
                self.assertIsInstance(r['sections'], list)
                for piece in r['quote'].split(' … '):
                    self.assertGreaterEqual(len(piece), 12, f'quote piece too short in {r["name"]}')

    def test_cfr_title_and_part_exist_locally(self):
        for idx, r in enumerate(self.src):
            with self.subTest(idx=idx, cfr=f"{r['title']} CFR {r['part']}"):
                parts = self.cfr_parts.get(r['title'])
                self.assertIsNotNone(parts, f"Missing CFR title {r['title']}")
                self.assertIn(r['part'], parts, f"Missing CFR part {r['title']} CFR {r['part']}")
                self.assertNotIn('RESERVED', parts[r['part']].upper())

    def test_case_ids_and_dates_resolve_or_match_known_moved_ids(self):
        broken = set()
        for idx, r in enumerate(self.src):
            if r['court'] == 'sc':
                sc = self.scotus.get(r['case'])
                self.assertIsNotNone(sc, f"Missing SCOTUS case {r['case']} ({r['name']})")
                self.assertEqual(sc.get('dec', '')[:10], r['date'])
                if r['cite']:
                    self.assertEqual(sc.get('cit', ''), r['cite'])
            else:
                key = f"{r['court']}-{r['date'][:4]}"
                entry = self.circuit.get((key, r['case']))
                if entry is None:
                    broken.add(r['case'])
                    self.assertIn(r['case'], self.moved, f"Unmapped missing circuit case {key}/{r['case']}")
                    target = self.moved[r['case']]
                    tcourt, tyear, tcid = target.split('/')
                    canon = self.circuit.get((f'{tcourt}-{tyear}', tcid))
                    self.assertIsNotNone(canon, f"Broken circuit-moved target {target} for {r['case']}")
                    self.assertEqual(canon.get('d'), r['date'])
                else:
                    self.assertEqual(entry.get('d'), r['date'])
                    if entry.get('c') and r['cite']:
                        self.assertEqual(entry['c'], r['cite'])
        self.assertTrue(broken.issubset(KNOWN_MOVED_CASE_IDS), f'Unexpected broken circuit IDs: {broken}')

    def test_no_exact_duplicate_rulings_and_split_rows_have_distinct_sections(self):
        exact_keys = collections.Counter(
            (r['court'], r['case'], r['title'], r['part'], tuple(sorted(r['sections'])))
            for r in self.src
        )
        dups = {k: n for k, n in exact_keys.items() if n > 1}
        self.assertEqual(dups, {}, f'Exact duplicate rulings found: {dups}')

        by_case_part = collections.defaultdict(list)
        for r in self.src:
            by_case_part[(r['court'], r['case'], r['title'], r['part'])].append(r['sections'])
        for k, sec_lists in by_case_part.items():
            if len(sec_lists) > 1:
                for secs in sec_lists:
                    self.assertTrue(secs, f'Multi-row same case/part has empty sections: {k}')

    def test_subsequent_history_flags_surfaced_without_unexpected_gaps(self):
        unannotated = set()
        for r in self.src:
            if r['court'] == 'sc' or r.get('later'):
                continue
            cid = r['case']
            key = f"{r['court']}-{r['date'][:4]}"
            entry = self.circuit.get((key, cid))
            has_rv = bool(entry and entry.get('rv'))
            canon = self.moved.get(cid, '')
            canon_cid = canon.split('/')[-1] if canon else cid
            has_ccit = bool(self.ccit_flags.get(cid) or self.ccit_flags.get(canon_cid))
            if has_rv or has_ccit:
                unannotated.add(cid)
        self.assertTrue(
            unannotated.issubset(KNOWN_UNANNOTATED_LATER_CIDS),
            f'New entries have rv/ccit flags but empty later: {unannotated}',
        )


if __name__ == '__main__':
    unittest.main()
