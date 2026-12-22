"""Weekly: bring the U.S. Code and the Acts of Congress pages up to date (Windows task "Lex Constitutio weekly U.S. Code refresh").

Checks uscode.house.gov for a new release point. When there is one: downloads it (public domain), rebuilds the Code
(build_uscode.py), then what is made from it: the act pages (build_acts.py), the act names on case pages
(build_act_names.py) and the search inside the Code (build_usc_search.py), and uploads them to R2. With no new release only
the act pages are rebuilt, since the decisions and articles that cite them change between releases.

Nothing is uploaded if a build fails, or if the new Code has lost a title or more than 2% of its sections; the live copy then
stays as it is and the next run tries again.

    python scripts/uscode_weekly.py             run it
    python scripts/uscode_weekly.py --check     only say whether there is a new release
    python scripts/uscode_weekly.py --force     rebuild everything even without a new release

Committing the small files in docs/data and stamping is left to scripts/run_scheduled.ps1 uscode.
"""
import json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = os.path.join(ROOT, 'docs', 'data', 'usc', 'titles.js')
UPLOADED = os.path.join(ROOT, 'data', 'raw', 'uscode', 'uploaded_release.txt')   # the release point last sent to R2 in full
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build script)'}


def titles():
    with open(TITLES, encoding='utf-8') as f:
        return json.loads(f.read().split('=', 1)[1].rstrip().rstrip(';'))


def current_release():
    req = urllib.request.Request('https://uscode.house.gov/download.html', headers=UA)
    page = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    m = re.search(r'xml_uscAll@([\w\-]+)\.zip', page)
    if not m:
        sys.exit('no release point found on uscode.house.gov/download.html')
    return m.group(1)


def run(*args):
    print(time.strftime('%H:%M:%S'), ' '.join(args), flush=True)
    r = subprocess.run([sys.executable, '-u', os.path.join(ROOT, 'scripts', args[0]), *args[1:]], cwd=ROOT)
    if r.returncode:
        sys.exit(f'{args[0]} failed ({r.returncode}); nothing after it was run')


def compare(old, new):
    """problems that say the new build is broken rather than the law changed"""
    a, b = ({x['t']: x['n'] for x in d['titles']} for d in (old, new))
    bad = [f'title {t} is missing' for t in a if t not in b]
    if sum(b.values()) < 0.98 * sum(a.values()):
        bad.append(f'{sum(a.values()):,} sections before, {sum(b.values()):,} now')
    return bad


def main():
    old, rp = titles(), current_release()
    done = open(UPLOADED, encoding='utf-8').read().strip() if os.path.exists(UPLOADED) else old.get('rp')
    new = rp != done or '--force' in sys.argv
    print(f'on the site: {done}; uscode.house.gov: {rp}; ' + ('new release' if new else 'no new release'), flush=True)
    if '--check' in sys.argv:
        return
    if new:
        if not os.path.exists(UPLOADED):   # so a run that stops half way is not taken for a finished one
            with open(UPLOADED, 'w', encoding='utf-8') as f:
                f.write(done or '')
        run('build_uscode.py', '--download')
        run('build_uscode.py')
        bad = compare(old, titles())
        if bad:
            sys.exit('the new Code looks incomplete, not uploaded: ' + '; '.join(bad))
    run('build_acts.py')
    run('build_act_names.py')
    if new:
        run('r2_statutes_sync.py', 'text')
    run('r2_statutes_sync.py', 'acts', 'acts-terms', 'data')
    if new:
        run('build_usc_search.py')
        run('build_usc_search.py', '--upload')
        with open(UPLOADED, 'w', encoding='utf-8') as f:
            f.write(rp)
    print('done', flush=True)


if __name__ == '__main__':
    main()
