"""What scripts/slack_events.py posts to Slack, and what it leaves out."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import slack_events as S


def pr(n, branch, title='A title', **kw):
    return dict(number=n, title=title, html_url=f'https://github.com/o/r/pull/{n}', head={'ref': branch}, **kw)


def run(name, conclusion, at, event='push'):
    return dict(name=name, path=name, conclusion=conclusion, created_at=at, event=event, html_url='https://github.com/o/r/actions/runs/1')


class SlackEvents(unittest.TestCase):
    def test_pull_requests(self):
        say = lambda action, p: S.pr_message({'action': action, 'pull_request': p})
        self.assertIn('Ready for review: <https://github.com/o/r/pull/1|#1> A title (Codex)', say('opened', pr(1, 'codex/x', draft=False)))
        self.assertIsNone(say('opened', pr(1, 'codex/x', draft=True)))
        self.assertIsNone(say('opened', pr(1, 'claude/x', draft=False)))
        self.assertTrue(say('closed', pr(1, 'duet/x', merged=True)).startswith('Merged: '))
        self.assertTrue(say('closed', pr(1, 'duet/x', merged=False)).startswith('Closed without merging: '))

    def test_title_cannot_mention_or_link(self):
        self.assertNotIn('<!channel>', S.pr_line(pr(1, 'codex/x', '<!channel> a\nb')))

    def test_failures(self):
        runs = [run('Fixed', 'failure', '1'), run('Fixed', 'success', '2'), run('Broken', 'success', '1'), run('Broken', 'failure', '2'),
                run('Replaced', 'success', '1'), run('Replaced', 'cancelled', '2'), run('Too slow', 'cancelled', '1', 'schedule')]
        self.assertEqual([r['name'] for r in S.latest_failures(runs)], ['Broken', 'Too slow'])

    def test_summary(self):
        self.assertIsNone(S.summary([], [], []))
        text = S.summary([pr(i, 'claude/x') for i in range(12)] + [pr(99, 'codex/x')], [], [])
        self.assertIn('(13)', text)
        self.assertIn('and 5 more', text)
        self.assertLess(text.index('#99'), text.index('#0'))

    def test_nothing_posted_without_a_real_webhook(self):
        old = os.environ.pop('SLACK_WEBHOOK_URL', None)
        try:
            self.assertTrue(S.post('x'))
            os.environ['SLACK_WEBHOOK_URL'] = 'https://example.com/'
            self.assertFalse(S.post('x'))
        finally:
            os.environ.pop('SLACK_WEBHOOK_URL', None)
            if old:
                os.environ['SLACK_WEBHOOK_URL'] = old


if __name__ == '__main__':
    unittest.main()
