"""Fetch the Texas Legislative Council's per-code HTML zips (statutes.capitol.texas.gov
Download page -> tcss.legis.texas.gov/resources/Zips/<CODE>.htm.zip) into data/raw/statecodes/tx/.
Resumable (skips zips already cached), 1 request/second, retries on timeout."""
import json, os, sys, time, urllib.request, zipfile, io
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'raw', 'statecodes', 'tx')
BASE = 'https://tcss.legis.texas.gov/resources'
UA = 'LexConstitutio-research/1.0'

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception as e:
            print('retry', url, e, file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise SystemExit('failed: ' + url)

def main():
    os.makedirs(ROOT, exist_ok=True)
    lst = os.path.join(ROOT, 'dl.json')
    if not os.path.exists(lst):
        open(lst, 'wb').write(get('https://statutes.capitol.texas.gov/assets/StatuteCodeDownloads.json'))
        time.sleep(1)
    codes = json.load(open(lst, encoding='utf-8-sig'))['StatuteCode']
    for c in codes:
        z = os.path.join(ROOT, c['code'] + '.htm.zip')
        d = os.path.join(ROOT, c['code'].lower())
        if not os.path.exists(z):
            open(z, 'wb').write(get(BASE + c['Html']))
            time.sleep(1)
        if not os.path.isdir(d):
            zipfile.ZipFile(z).extractall(d)
        print(c['code'], c['CodeName'], len(os.listdir(d)))

main()
