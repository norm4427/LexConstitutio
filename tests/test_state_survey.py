"""Offline regression tests for the state-issue review and publication gate."""
import gzip
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_state_issues as build
import local_llm_state_issues as review

ISSUES = json.loads(Path(review.QUEUE).read_text(encoding='utf8'))['issues']
ID = 'stand-your-ground'


class SurveyReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_research(self):
        rows = review.research(ID)
        self.assertEqual(set(rows), set(build.STATES))
        for r in rows.values():
            self.assertTrue(r['url'].startswith('https://'))
            self.assertTrue(r['note'] and r['cite'])
            if r['stance'] == 'none':   # code silent: the note must say where the search looked
                self.assertFalse(r['quote'])
                self.assertIn('Searched', r['note'])
            elif r['stance'] != 'hold':
                self.assertIn(r['stance'], {'syg', 'home'})
                self.assertGreaterEqual(len(r['quote']), 30)
        self.assertEqual(rows['PA']['stance'], 'hold')
        cases = {row['id'] for row in build.js_obj((ROOT / 'docs/data/scotus.js').read_text(encoding='utf8'))['cases']}
        data = json.loads((ROOT / 'data/state_issue_review/stand-your-ground.json').read_text(encoding='utf8'))
        self.assertTrue(all(row[0] in cases for row in data['related']))

    def test_search_can_find_research_excerpts(self):
        # Synthetic shards only test retrieval. They cannot validate the site's actual code.
        path = self.tmp / 'research.jsonl.gz'
        leads = review.research(ID)
        with gzip.open(path, 'wt', encoding='utf8') as out:
            for state, r in leads.items():
                if r['quote']:
                    row = dict(t=state.lower(), k=r['cite'], h='', st='', x=r['quote'])
                    out.write(json.dumps(row, ensure_ascii=False) + '\n')
        found = review._scan_file((path, {ID: ISSUES[ID]}))
        self.assertEqual({h[2].upper() for h in found}, {st for st, r in leads.items() if r['quote']})

    def test_scanner(self):
        samples = {
            'permitless-carry': 'carry a pistol without a permit',
            ID: 'stand his or her ground',
            'marijuana': 'adult-use cannabis',
            'data-privacy': 'right to delete personal data',
            'age-verification': 'reasonable age-verification',
            'reporter-shield': 'journalist cannot be required to disclose',
            'sogi': 'employment discrimination because of gender identity',
        }
        path = self.tmp / 'test.jsonl.gz'
        with gzip.open(path, 'wt', encoding='utf8') as out:
            for k, sample in samples.items():
                for status in ['', 'repealed']:
                    out.write(json.dumps(dict(t='xx', k=k, h='', st=status, x=sample)) + '\n')
        hits = review._scan_file((path, ISSUES))
        for iid in samples:
            self.assertEqual(sum(h[0] == h[3] == iid for h in hits), 1, iid)

    def test_quote_collision(self):
        row = review.research(ID)['FL']
        answer = dict(stance='syg', key='[776.012]', quote=row['quote'])
        first = (12, 'flxlvi', '776.012', '', row['quote'])
        other = (5, 'flother', *first[2:])
        self.assertTrue(review.check(ISSUES[ID], answer, [first])[0])
        self.assertFalse(review.check(ISSUES[ID], answer, [first, other])[0])
        self.assertIn('ambiguous', review.evidence(row, [first, other]))
        self.assertFalse(review.check(ISSUES[ID], {'stance': 'none'}, [first])[0])

    def test_report_never_promotes_silence(self):
        out = self.tmp / 'review.md'
        results = {(ID, 'FL'): dict(stance='none', ok=True),
                   (ID, 'LA'): dict(stance='none', ok=False, reason='no matching section')}
        with patch.object(review, 'REVIEW', out), patch.object(review, 'load_results', return_value=results):
            review.report(ISSUES)
        report = out.read_text(encoding='utf8')
        self.assertEqual(len(re.findall(r'^\| [A-Z]{2} \|', report, re.M)), len(ISSUES)*len(build.STATES))
        self.assertIn('| FL | none | review |', report)
        self.assertIn('| LA |  | review |', report)
        self.assertIn('review Vermont by hand', report)
        self.assertNotIn('| matched |', report)

    def test_failed_spot_checks(self):
        # Stances recorded by the PC review in ops/Storyboard.txt on Dec 21.
        bad = {
            'permitless-carry': dict.fromkeys(['AZ', 'TX', 'FL'], 'permit'),
            ID: {'NY': 'syg'},
            'marijuana': {'CO': 'medical', 'IL': 'medical', 'MI': 'medical',
                          'AZ': 'medical', 'VT': 'medical', 'CA': 'none'},
            'data-privacy': {'TX': 'none'},
        }
        results = {(iid, st): dict(ok=True, stance=v, quote='Real but irrelevant section')
                   for iid, states in bad.items() for st, v in states.items()}
        out = self.tmp / 'review.md'
        with patch.object(review, 'REVIEW', out), patch.object(review, 'load_results', return_value=results):
            review.report(ISSUES)
        text = out.read_text(encoding='utf8')
        self.assertEqual(text.count('stance conflict'), 11)
        self.assertNotIn('| matched |', text)

    def test_look_beyond_the_model_choices(self):
        iid = 'data-privacy'
        lead = review.research(iid)['TX']
        with gzip.open(self.tmp / 'txbc.2.jsonl.gz', 'wt', encoding='utf8') as f:
            for key, status in [('541.051', ''), ('541.052', 'repealed')]:
                row = dict(t='txbc', k=key, h='Rights', x=lead['quote'], st=status)
                f.write(json.dumps(row) + '\n')
        matches = review.find_sources(self.tmp, {'txbc':'tx'}, ISSUES)
        self.assertEqual([r[2] for r in matches[iid]['tx']], ['541.051'])
        out = self.tmp / 'review.md'
        results = {(iid, 'TX'): dict(ok=True, stance='law', quote='Other section', t='txbc', key='541.099')}
        with patch.object(review, 'REVIEW', out), patch.object(review, 'load_results', return_value=results):
            review.report(ISSUES, matches)
        self.assertIn('different section', out.read_text(encoding='utf8'))

    def test_incomplete_download(self):
        with patch.object(build, 'fetch', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete corpus'):
                review.build_corpus(self.tmp, {'flxlvi': 'fl'})

    def test_bad_quote_preserves_last_map(self):
        source = self.tmp / 'source.json'
        output = self.tmp / 'out.js'
        output.write_text('previous', encoding='utf8')
        issue = dict(ISSUES[ID], s={'FL': ['syg', [['flxlvi', '776.012', 'absent quotation']]]})
        source.write_text(json.dumps(dict(cats=[], issues={ID: issue})), encoding='utf8')
        states = 'window.STATES=' + json.dumps({'fl': {'titles': [{'t':'flxlvi'}]}})
        with patch.multiple(build, SRC=source, OUT=output), patch.object(build, 'fetch', return_value=states), \
                patch.object(build, 'section', return_value={'b': [[0, 0, 'other text']]}):
            with self.assertRaises(SystemExit):
                build.main()
        self.assertEqual(output.read_text(encoding='utf8'), 'previous')
