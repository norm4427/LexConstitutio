"""Finds candidate YouTube videos for the course-outline weeks that have none (Learning > Course outlines).

  python scripts/outline_videos.py [--budget N] [--wait-until-reset]   # search (100 quota units each, 1 per videos.list batch); resumable
  python scripts/outline_videos.py --report                            # print the candidates per week for hand review

Needs YT_API_KEY (.keys.env). One search a week, cached in data/raw/media/outline_yt/<course>_<week>.json together with the status
(public, embeddable) and duration of each result; a re-run skips cached weeks, and a 403 (quota) stops the run so it can continue after the
quota resets at midnight Pacific. Nothing is added to the site from here: picks are reviewed by hand and written to
scripts/syllabi_videos.txt (course|week title|video id|title|channel|length), which build_syllabi.py reads.
The daily media job owns the day's quota; this script is meant to run in the hours between the reset (3 AM Eastern) and that job (8 AM)."""
import json, os, re, sys, time, html, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys  # noqa: F401  (loads .keys.env)

OUT = 'data/raw/media/outline_yt'
Q = {  # (course id, week number): search query
    ('conlaw1', 4): 'McCulloch v. Maryland Necessary and Proper Clause explained',
    ('conlaw1', 7): 'Congress taxing and spending power NFIB v. Sebelius South Dakota v. Dole explained',
    ('conlaw1', 9): 'dormant commerce clause preemption constitutional law lecture',
    ('conlaw2', 7): 'intermediate scrutiny sex discrimination equal protection Craig v. Boren United States v. Virginia',
    ('firstam', 2): 'Brandenburg v. Ohio incitement true threats First Amendment explained',
    ('firstam', 3): 'content-based content-neutral speech regulation strict scrutiny First Amendment lecture',
    ('firstam', 4): 'unprotected speech obscenity fighting words First Amendment categories',
    ('firstam', 5): 'New York Times v. Sullivan actual malice defamation First Amendment',
    ('firstam', 7): 'compelled speech First Amendment West Virginia v. Barnette Wooley v. Maynard',
    ('crimpro', 4): 'Terry v. Ohio stop and frisk warrant exceptions automobile exception lecture',
    ('fedcourts', 2): 'Congress jurisdiction stripping Ex parte McCardle exceptions clause lecture',
    ('fedcourts', 4): 'state sovereign immunity Eleventh Amendment lecture',
    ('fedcourts', 5): 'Erie Railroad v. Tompkins explained federal common law',
    ('fedcourts', 6): 'qualified immunity section 1983 explained',
    ('fedcourts', 7): 'habeas corpus AEDPA federal review of state convictions explained',
    ('eqprot', 6): 'sex discrimination Constitution intermediate scrutiny Ruth Bader Ginsburg Reed v. Reed Frontiero',
    ('eqprot', 7): 'Obergefell v. Hodges Lawrence v. Texas Romer v. Evans equal protection sexual orientation',
    ('eqprot', 8): 'San Antonio v. Rodriguez wealth discrimination equal protection education Plyler v. Doe',
    ('admin', 3): 'notice and comment rulemaking Administrative Procedure Act explained',
    ('admin', 4): 'Mathews v. Eldridge procedural due process administrative adjudication',
    ('election', 4): 'partisan gerrymandering Rucho v. Common Cause explained',
    ('election', 6): 'campaign finance Citizens United Buckley v. Valeo explained',
    ('election', 7): 'Electoral College constitutional history Bush v. Gore explained',
    ('history', 4): 'Dred Scott v. Sandford slavery Constitution road to Civil War',
    ('compsys', 3): 'French Revolution Declaration of the Rights of Man and of the Citizen popular sovereignty',
}


def api(path, **p):
    p['key'] = os.environ['YT_API_KEY']
    req = urllib.request.Request('https://www.googleapis.com/youtube/v3/' + path + '?' + urllib.parse.urlencode(p), headers={'User-Agent': 'lexconstitutio-outline-videos'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def reset_time():
    now = datetime.now(timezone.utc); pac = now - timedelta(hours=8)    # Pacific standard time (December)
    return (pac.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1, hours=8, minutes=10))


def search(budget, wait):
    if wait:
        target = reset_time()          # fixed once: recomputing it each loop pushed the target a day ahead after midnight (Dec 6 bug)
        print('waiting until', target.isoformat(), flush=True)
        while datetime.now(timezone.utc) < target:
            time.sleep(60)
    os.makedirs(OUT, exist_ok=True)
    for (c, w), q in Q.items():
        dest = f'{OUT}/{c}_{w}.json'
        if os.path.exists(dest): continue
        if budget <= 0: print('budget used up'); return
        budget -= 1
        try:
            r = api('search', part='snippet', type='video', videoEmbeddable='true', maxResults=10, q=q, relevanceLanguage='en')
            ids = [it['id']['videoId'] for it in r.get('items', [])]
            st = {}
            if ids:
                v = api('videos', part='status,contentDetails,statistics', id=','.join(ids))
                st = {i['id']: i for i in v.get('items', [])}
        except Exception as e:
            print('stopped:', str(e).replace(os.environ['YT_API_KEY'], '<key>'), flush=True); return
        res = []
        for it in r.get('items', []):
            i = it['id']['videoId']; s = st.get(i)
            if not s or not s['status'].get('embeddable') or s['status'].get('privacyStatus') != 'public': continue
            res.append({'id': i, 't': html.unescape(it['snippet']['title']), 'ch': it['snippet']['channelTitle'], 'date': it['snippet']['publishedAt'][:10],
                        'dur': s['contentDetails']['duration'], 'views': int(s['statistics'].get('viewCount', 0))})
        json.dump({'q': q, 'items': res}, open(dest, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('searched', c, w, len(res), flush=True)
        time.sleep(0.3)
    print('done')


def report():
    for (c, w), q in Q.items():
        dest = f'{OUT}/{c}_{w}.json'
        print(f'== {c} {w}: {q}')
        if not os.path.exists(dest): print('   (not searched)'); continue
        for it in json.load(open(dest, encoding='utf-8'))['items']:
            m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', it['dur']); h, mi, s = (int(x or 0) for x in m.groups())
            print(f"   {it['id']} | {it['t'][:80]} | {it['ch']} | {h * 60 + mi}:{s:02d} | {it['views']}")


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--report' in a: report()
    else: search(int(a[a.index('--budget') + 1]) if '--budget' in a else 40, '--wait-until-reset' in a)
