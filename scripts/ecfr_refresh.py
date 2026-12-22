"""Keep the Code of Federal Regulations reader (#/code/cfr) current with the eCFR.

The reader's text is a snapshot (GovInfo eCFR bulk XML -> build_cfr.py -> package_cfr.py -> publish_cfr_r2.py, PLANS/cfr.md).
This script asks the eCFR (www.ecfr.gov/api/versioner/v1, Office of the Federal Register; public domain, no key) what
changed since that snapshot, and can replace just the changed parts.

  python scripts/ecfr_refresh.py                 # check: write docs/data/cfr/status.json (what the eCFR shows as
                                                 # amended after the reader's text), download nothing
  python scripts/ecfr_refresh.py --update        # also download the changed parts' current XML and rebuild their
                                                 # text in data/raw/cfr/src, keeping the old text in data/raw/cfr/history/
  python scripts/ecfr_refresh.py --update --publish   # then run publish_cfr_r2.py (rebuild and upload to R2) and mark
                                                      # the updated titles current in status.json
  python scripts/ecfr_refresh.py --titles 40 21  # limit to some titles
  python scripts/ecfr_refresh.py --baseline 2026-12-17   # first run only: the date the published text reflects
                                                         # (default: the "ed" date in the published titles.js on R2)

Dated snapshots: every downloaded part is kept as data/raw/cfr/updates/<eCFR date>/title-<t>/part-<p>.xml, and the text it
replaced as data/raw/cfr/history/<old date>/<t>/<p>.json.gz.

docs/data/cfr/status.json (small, committed; read by docs/app-cfr.js):
    {"checked": "2026-12-20", "ecfr": "2026-12-18",            # when this ran; the eCFR's own "up to date as of"
     "titles": {"40": {"text": "2026-12-17", "amended": "2026-12-19", "issue": "2026-12-19"}},   # text = reader's text date
     "pending": {"40": {"52": "2026-12-19"}}}                  # parts amended after the reader's text, latest amendment date
"""
import argparse, datetime as dt, gzip, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_cfr  # noqa: E402  (blocks(), tag(), text(): the same reading of the eCFR XML as the snapshot)

RAW = os.path.join(ROOT, 'data', 'raw', 'cfr')
SRC, STRUCT, UPD, HIST = (os.path.join(RAW, x) for x in ('src', 'structure', 'updates', 'history'))
STATUS = os.path.join(ROOT, 'docs', 'data', 'cfr', 'status.json')
API = 'https://www.ecfr.gov/api/versioner/v1/'
R2_TITLES = 'https://statutes.lexconstitutio.com/cfr/data/titles.js'
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}   # the full-text endpoint requires compression
PART_ID = re.compile(r'[0-9A-Za-z][0-9A-Za-z._-]*')


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                body = r.read()
                return gzip.decompress(body) if body[:2] == b'\x1f\x8b' else body
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(5 * (i + 1))


def load_status(path=STATUS):
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    return {'checked': '', 'ecfr': '', 'titles': {}, 'pending': {}}


def save_status(st, path=STATUS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(st, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    os.replace(tmp, path)


def published_baseline(fetch=get):
    """The date in the published titles.js on R2 (the eCFR's 'up to date as of' when the reader's text was published)."""
    body = fetch(R2_TITLES).decode('utf-8')
    m = re.search(r'"ed"\s*:\s*"(\d{4}-\d{2}-\d{2})"', body)
    if not m:
        raise SystemExit('No edition date in the published titles.js; pass --baseline YYYY-MM-DD')
    return m.group(1)


def changed_parts(t, since, fetch=get):
    """{part: latest amendment date} for content versions issued after `since` (the eCFR lists one row per section version)."""
    after = (dt.date.fromisoformat(since) + dt.timedelta(days=1)).isoformat()
    url = f'{API}versions/title-{t}.json?' + urllib.parse.urlencode({'issue_date[gte]': after})
    data = json.loads(fetch(url))
    parts = {}
    for v in data.get('content_versions') or []:
        p = str(v.get('part') or '').strip()
        if not PART_ID.fullmatch(p):
            continue
        when = v.get('amendment_date') or v.get('date') or v.get('issue_date') or ''
        if when > parts.get(p, ''):
            parts[p] = when
    return parts


def check(titles, status, baseline, fetch=get, today=None):
    """Update status in place from the eCFR's title list and change log. Returns {title: {part: date}} pending."""
    meta = json.loads(fetch(API + 'titles.json'))
    status['checked'] = (today or dt.date.today()).isoformat()
    status['ecfr'] = max((x.get('up_to_date_as_of') or '' for x in meta.get('titles') or []), default='')
    pending = {}
    for x in meta.get('titles') or []:
        t = str(x.get('number'))
        if x.get('reserved') or (titles and t not in titles):
            continue
        row = status['titles'].setdefault(t, {})
        row.setdefault('text', baseline)
        row['amended'] = x.get('latest_amended_on') or ''
        row['issue'] = x.get('latest_issue_date') or ''
        if row['issue'] and row['issue'] > row['text']:
            parts = changed_parts(t, row['text'], fetch)
            if parts:
                pending[t] = parts
        if t in status['pending'] and t not in pending:
            del status['pending'][t]
    status['pending'].update(pending)
    return pending


def part_items(xml_bytes, part):
    """The reader's item list (["h", text], ["p", text], ["row", cells], ["note", text]) for one part of eCFR XML."""
    root = ET.fromstring(xml_bytes)
    node = None
    for el in root.iter():
        if build_cfr.tag(el).startswith('DIV') and el.get('TYPE', '').upper() == 'PART' and build_cfr.clean(el.get('N')) == part:
            node = el
            break
    if node is None:
        return None
    heading = next((build_cfr.text(c) for c in node if build_cfr.tag(c) == 'HEAD'), f'Part {part}')
    body = list(build_cfr.blocks(node))
    if body and body[0] == ['h', heading]:
        body.pop(0)
    return body


def update(pending, status, fetch=get):
    """Download each pending part at the eCFR's latest issue date and replace its text. Returns {title: date used}."""
    done = {}
    for t, parts in sorted(pending.items(), key=lambda kv: int(kv[0])):
        date = status['titles'][t]['issue']
        for p in sorted(parts):
            url = f'{API}full/{date}/title-{t}.xml?' + urllib.parse.urlencode({'part': p})
            try:
                xml = fetch(url)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                xml = None   # removed or renumbered: the eCFR has no such part on that date
            snap = os.path.join(UPD, date, f'title-{t}', f'part-{p}.xml')
            os.makedirs(os.path.dirname(snap), exist_ok=True)
            if xml is not None:
                with open(snap, 'wb') as f:
                    f.write(xml)
            items = part_items(xml, p) if xml is not None else []
            if items is None:
                raise ValueError(f'{t} CFR part {p}: no PART division in the eCFR XML for {date}')
            dest = os.path.join(SRC, t, f'{p}.json.gz')
            if os.path.exists(dest):
                old = os.path.join(HIST, status['titles'][t]['text'], t, f'{p}.json.gz')
                os.makedirs(os.path.dirname(old), exist_ok=True)
                if not os.path.exists(old):
                    shutil.copy2(dest, old)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(gzip.compress(json.dumps(items, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 6, mtime=0))
            print(f'{t} CFR part {p}: {len(items)} items as of {date}', flush=True)
        # new or renamed parts need the title's outline again
        cached = os.path.join(STRUCT, f'{t}.json')
        if os.path.exists(cached):
            os.remove(cached)
        done[t] = date
    return done


def mark_published(status, done):
    for t, date in done.items():
        status['titles'][t]['text'] = date
        status['pending'].pop(t, None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--titles', nargs='*', default=[], help='only these titles')
    ap.add_argument('--update', action='store_true', help='download and rebuild the changed parts')
    ap.add_argument('--publish', action='store_true', help='then run publish_cfr_r2.py and mark the titles current')
    ap.add_argument('--baseline', help='date the published text reflects (first run only)')
    args = ap.parse_args()
    status = load_status()
    baseline = args.baseline or (min((r.get('text') for r in status['titles'].values()), default='') or published_baseline())
    pending = check(set(args.titles), status, baseline)
    save_status(status)
    n = sum(len(p) for p in pending.values())
    print(f'eCFR up to date as of {status["ecfr"]}; {n} parts in {len(pending)} titles amended after the reader\'s text', flush=True)
    if not (args.update and pending):
        return
    if not os.path.isdir(SRC):
        raise SystemExit(f'{SRC} is missing: extract the CFR data branch first (see PLANS/cfr.md)')
    done = update(pending, status)
    if args.publish:
        subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'publish_cfr_r2.py')], check=True)
        mark_published(status, done)
        save_status(status)
        print('Published; run sh scripts/stamp.sh and commit docs/data/cfr/status.json', flush=True)
    else:
        print('Text rebuilt in data/raw/cfr/src; run with --publish (or publish_cfr_r2.py) to upload', flush=True)


if __name__ == '__main__':
    main()
