"""Opinions of the Illinois Pollution Control Board (#/code/state-agency/ilpcb).

The Board's Clerk's Office On-Line lists every case since 1970 and, for each, what was filed and decided, with the date and the file.
The site has no robots.txt and no terms on reuse, and decisions of a state body are government edicts. Only the Board's own opinions
and orders are taken, never the parties' papers or the lists of people served.

    python scripts/il_pcb.py --lists [--minutes N]   # cases and their decisions into data/raw/agency/ilpcb/, resumes where it stopped
"""
import datetime, gzip, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ilpcb')
SITE = 'https://pcb.illinois.gov'
PAUSE = 1.5
MINE = re.compile(r'opinion|^(?:interim |supplemental |final )?order\b', re.I)      # not "Hearing Officer Order/Correspondence"


def ask(path, form):
    """The JSON a page of the site asks for. An outage is waited out for a while; a refusal stops the job."""
    for wait in (20, 60, 300, 900, 0):
        try:
            time.sleep(PAUSE)
            q = urllib.request.Request(SITE + path, urllib.parse.urlencode(form).encode(), {'User-Agent': 'legal-research-index/1.0'})
            with urllib.request.urlopen(q, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            print(path, e.code, flush=True)
            if e.code not in (500, 502, 503, 504) or not wait:
                raise SystemExit(f'{path}: answered {e.code}; stopping')
        except (OSError, ValueError) as e:
            print(path, repr(e)[:200], flush=True)
            if not wait:
                raise
        time.sleep(wait)


def load(name, empty):
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        return empty
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        return json.load(f)


def save(name, obj):
    p = os.path.join(RAW, name)
    with gzip.open(p + '.part', 'wt', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.part', p)


def day(s):
    """/Date(454654800000)/ is midnight in Illinois."""
    m = re.search(r'-?\d+', s or '')
    return (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=int(m[0]), hours=-5)).date().isoformat() if m else ''


def lists():
    span = 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    os.makedirs(RAW, exist_ok=True)
    cases, at, total = {}, 0, 1
    while at < total:
        d = ask('/Cases/GetCases', {'draw': 1, 'start': at, 'length': 1000, 'order[0][column]': 0, 'order[0][dir]': 'desc', 'CaseNumber': '', 'CaseName': '', 'County': '', 'CaseTypeId[]': '', 'MediaTypeId[]': '', 'CaseSubTypeID[]': '', 'CaseStatusId': -1})
        total = d['recordsTotal']
        if not d['data']:
            break
        for c in d['data']:
            cases[str(c['CaseId'])] = [c['CaseNumber'].strip(), ' '.join((c['CaseName'] or '').split()), c['CaseTypeDescription'] or '', c['MediaType'] or '', c['County'] or '']
        at += len(d['data'])
    print(len(cases), 'cases of', total, flush=True)
    if len(cases) < 15000:
        raise SystemExit('fewer cases than expected: stopping')
    save('cases.json.gz', cases)
    acts, end = load('acts.json.gz', {}), time.time() + span
    new = datetime.date.today().year - 5
    late = [k for k, c in cases.items() if (m := re.search(r'(?:19|20)\d\d', c[0])) and int(m[0]) >= new]       # may still be decided
    todo = [k for k in cases if k not in acts] or late
    print(len(todo), 'cases to look up', flush=True)
    for n, k in enumerate(todo):
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = ask('/Cases/GetCaseActivitiesById', {'draw': 1, 'start': 0, 'length': 2000, 'order[0][column]': 0, 'order[0][dir]': 'desc', 'caseId': k})
        acts[k] = [[day(a['dtActivity']), a['FileType'], ' '.join((a['ActivityNotes'] or '').split()), a['Handle'] or ''] for a in d['data'] if MINE.search(a['FileType'] or '')]
        if n % 500 == 499:
            save('acts.json.gz', acts)
            print(n + 1, cases[k][0], flush=True)
    save('acts.json.gz', acts)
    print(len(acts), 'cases looked up;', sum(map(len, acts.values())), 'opinions and orders;', sum('pinion' in a[1] for v in acts.values() for a in v), 'opinions', flush=True)


if __name__ == '__main__':
    if '--lists' in sys.argv:
        lists()
