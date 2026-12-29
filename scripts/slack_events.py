"""Posts pull requests, failed jobs and a daily summary to the Lex Constitutio Slack channel (ops/coordination.md).
Run by .github/workflows/slack.yml, which gives it the event. Without SLACK_WEBHOOK_URL it prints the message and posts nothing.
By hand, to see today's summary: GITHUB_REPOSITORY=owner/name python scripts/slack_events.py"""
import datetime as dt, json, os, re, sys, urllib.error, urllib.request

AGENTS = {'claude': 'Claude', 'codex': 'Codex', 'duet': 'Duet', 'antigravity': 'Antigravity', 'kiro': 'Kiro'}
FAILED = {'failure', 'timed_out', 'startup_failure'}
SHOWN = 8   # titles listed under one heading of the summary


def esc(s):
    """Slack reads <...> as links and mentions, so a title must not be able to hold one."""
    return re.sub(r'\s+', ' ', str(s)).strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def link(url, text):
    return f'<{url}|{esc(text).replace("|", "/")}>'


def agent(branch):
    return AGENTS.get(branch.split('/')[0].lower(), 'Owner')


def pr_line(p):
    return f'{link(p["html_url"], "#%d" % p["number"])} {esc(p["title"])} ({agent(p["head"]["ref"])})'


def pr_message(event):
    p = event['pull_request']
    who = agent(p['head']['ref'])
    if who == 'Claude':
        return None
    if event['action'] == 'closed':
        return ('Merged: ' if p.get('merged') else 'Closed without merging: ') + pr_line(p)
    return None if p.get('draft') else 'Ready for review: ' + pr_line(p)


def run_message(event):
    r = event['workflow_run']
    return f'Failed on main: {link(r["html_url"], r["name"])}' if r['conclusion'] in FAILED else None


def latest_failures(runs):
    """Each workflow's newest finished run on main, where that run failed. A cancelled run counts only when it was a scheduled one
    (GitHub calls a run that hit its time limit cancelled); others were replaced by a newer push."""
    newest = {}
    for r in sorted(runs, key=lambda r: r['created_at'], reverse=True):
        if r['conclusion'] in ('skipped', 'neutral') or (r['conclusion'] == 'cancelled' and r['event'] != 'schedule'):
            continue
        newest.setdefault(r['path'], r)   # not by name: a run of a broken workflow file is named after the file
    return [r for r in sorted(newest.values(), key=lambda r: r['name']) if r['conclusion'] in FAILED | {'cancelled'}]


def section(title, lines):
    if not lines:
        return []
    more = [f'and {len(lines) - SHOWN} more'] if len(lines) > SHOWN else []
    return [f'*{title} ({len(lines)})*'] + ['• ' + x for x in lines[:SHOWN] + more]


def summary(merged, waiting, failures):
    others_first = sorted(merged, key=lambda p: agent(p['head']['ref']) == 'Claude')
    parts = [section('Merged in the last day', [pr_line(p) for p in others_first]),
             section('Waiting for review', [pr_line(p) for p in sorted(waiting, key=lambda p: p['number'])]),
             section('Jobs whose latest run failed', [link(r['html_url'], r['name']) for r in failures])]
    return '\n\n'.join('\n'.join(p) for p in parts if p) or None


def get(path):
    q = urllib.request.Request(f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/{path}',
                               headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'slack-events'})
    if os.environ.get('GH_TOKEN'):
        q.add_header('Authorization', 'Bearer ' + os.environ['GH_TOKEN'])
    with urllib.request.urlopen(q, timeout=60) as r:
        return json.load(r)


def pages(path, key=None, most=10):
    out = []
    for n in range(1, most + 1):
        got = get(f'{path}&per_page=100&page={n}')
        got = got[key] if key else got
        out += got
        if len(got) < 100:
            break
    return out


def daily():
    now = dt.datetime.now(dt.timezone.utc)
    since = lambda days: (now - dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')
    closed = pages('pulls?state=closed&sort=updated&direction=desc', most=2)
    merged = [p for p in closed if (p['merged_at'] or '') >= since(1)]
    waiting = [p for p in pages('pulls?state=open') if not p['draft']]
    runs = pages(f'actions/runs?branch=main&status=completed&created=%3E%3D{since(8)}', 'workflow_runs')   # weekly jobs too
    return summary(merged, waiting, latest_failures(runs))


def post(text):
    url = os.environ.get('SLACK_WEBHOOK_URL', '').strip()
    print(text)
    if not url:
        print('::notice::SLACK_WEBHOOK_URL is not set, so nothing was posted.')
        return True
    if not url.startswith('https://hooks.slack.com/'):
        print('::warning::SLACK_WEBHOOK_URL is not a Slack webhook address; nothing was posted.')
        return False
    body = json.dumps({'text': text, 'unfurl_links': False, 'unfurl_media': False}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(url, body, {'Content-Type': 'application/json'}), timeout=30).close()
        return True
    except urllib.error.HTTPError as e:   # Slack names the reason in the body, e.g. no_service; the address is never printed
        print(f'::warning::Slack refused the message: {e.code} {e.read(200).decode(errors="replace")}')
    except OSError as e:
        print(f'::warning::Slack could not be reached: {type(e).__name__}')
    return False


def main():
    kind = os.environ.get('GITHUB_EVENT_NAME', 'workflow_dispatch')
    if kind in ('pull_request_target', 'workflow_run'):
        with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as f:
            event = json.load(f)
        text = pr_message(event) if kind == 'pull_request_target' else run_message(event)
        if text:
            post(text)   # a Slack fault is a warning here, not a red cross on someone's pull request
        return 0
    text = daily()
    if not text and kind == 'workflow_dispatch':
        text = 'Test: GitHub can post here. Nothing to report today.'
    return 0 if not text or post(text) else 1


if __name__ == '__main__':
    sys.exit(main())
