"""Index longer constitutional CRS reports independently of the flashcards cache."""
import argparse
import csv
import json
import re
import time
import urllib.request
from pathlib import Path
from bs4 import BeautifulSoup

BASE = 'https://www.everycrsreport.com/'
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/data'
TOPIC = re.compile(r'constitutional|U\.S\. Constitution|separation of powers|(?:first|second|fourth|fifth|sixth|eighth|tenth|eleventh|fourteenth|[12]?[0-9]th) amendment|war powers|executive privilege|congressional oversight|impeachment|contempt of congress|presidential (?:power|immunity|removal|pardons?)|president.s (?:power|authority|removal)|nondelegation|due process|equal protection|sovereign immunity|appointments clause|commerce clause|religion clauses?|establishment clause|free (?:speech|exercise)|executive orders|major questions doctrine|speech or debate|commandeering|standing to sue|bill of attainder|political question doctrine|equal rights amendment', re.I)
EXCLUDE = set('RL34481 R47959 R48038 R44944 R46216 RL34362 RL32023 RL32920 RL32696 RL31982 RL32538 RL32357 RL31670 R44338 R44364 R44157 R41775 R46995 R45196 R45421 R46315 R40736 RL30042'.split())
# Anchored names, not broad matches for "speech", "standing" or "power".
TERMS = {
    'commerce-clause': 'Commerce Clause', 'spending-taxing': 'Spending Clause',
    'separation-of-powers': 'separation of powers|executive privilege|executive orders?',
    'appointments-removal': 'Appointments Clause|removal power|power of removal',
    'recess-appointments': 'recess appointments?',
    'speech-or-debate': 'Speech or Debate Clause', 'war-foreign-affairs': 'war powers',
    'presidential-immunity': 'presidential immunity', 'impeachment': 'impeachment',
    'judicial-review': 'judicial review', 'free-exercise': 'free exercise',
    'free-speech': 'free speech|freedom of speech|speech clause',
    'establishment': 'Establishment Clause', 'sovereign-immunity': 'sovereign immunity',
    'political-question': 'political question doctrine', 'takings': 'Takings Clause',
    'equal-protection': 'equal protection', 'substantive-due-process': 'substantive due process',
    'procedural-due-process': 'procedural due process', 'second-amendment': 'Second Amendment',
    'fourth-amendment': 'Fourth Amendment', 'standing': 'standing to sue|Article III standing',
    'self-incrimination': 'self-incrimination', 'major-questions': 'major questions doctrine',
    'campaign-finance': 'campaign finance', 'interpretation': 'constitutional interpretation',
    'anticommandeering': 'anti-?commandeering', 'affirmative-action': 'affirmative action',
    'administrative-state': 'nondelegation doctrine', 'preemption': 'federal preemption',
}
NAMES = {
    'a1s8c3': 'Commerce Clause', 'a1s8c1': 'Spending Clause|Taxing Clause',
    'a1s8c18': 'Necessary and Proper Clause', 'a2s2c2': 'Appointments Clause|Treaty Clause',
    'a2s2c3': 'Recess Appointments Clause', 'a2s3c1': 'Take Care Clause',
    'a1s6c1': 'Speech or Debate Clause', 'a1s7c1': 'Origination Clause',
    'a1s9c7': 'Appropriations Clause', 'a1s9c2': 'Suspension Clause',
    'a6c2': 'Supremacy Clause', 'a4s4c1': 'Guarantee Clause',
    'a4s1c1': 'Full Faith and Credit Clause', 'a5c1': 'Article V convention',
    'am1': 'Establishment Clause|Free Exercise Clause|Free Speech Clause',
    'am5': 'Takings Clause|Self-Incrimination Clause',
}
for i, word in enumerate('First Second Third Fourth Fifth Sixth Seventh Eighth Ninth Tenth Eleventh Twelfth'.split(), 1):
    key = 'am' + str(i)
    NAMES[key] = NAMES.get(key, '') + ('|' if key in NAMES else '') + word + ' Amendment'
USC = re.compile(r'\b([1-9]\d?)\s+U\.?\s*S\.?\s*C\.?\s*§(§?)\s*(\d+[a-zA-Z]*(?:[-–]\d+[a-zA-Z]*)*)(?![\w-])')
ARTICLE = re.compile(r'\b(?:U\.?\s*S\.?\s*Const\.?\s+)?Art(?:icle)?\.?\s+([IVX]+),\s*(?:§|Section)\s*(\d+),\s*Cl(?:ause)?\.?\s*(\d+)\b', re.I)


def matches(text, patterns):
    return {k for k, pattern in patterns.items() if pattern and re.search(r'\b(?:' + pattern + r')\b', text, re.I)}


def references(text, valid):
    clauses = matches(text, NAMES)
    for roman, section, clause in ARTICLE.findall(text):
        if roman.upper() in ('I', 'II', 'III', 'IV'):
            n = ('I', 'II', 'III', 'IV').index(roman.upper()) + 1
            clauses.add(f'a{n}s{section}c{clause}')
    statutes = {t + '/' + (re.split(r'[-–]', s)[0] if plural or '–' in s else s) for t, plural, s in USC.findall(text) if int(t) <= 54 and t != '53'}
    return sorted(clauses & valid), sorted(statutes)


def newest(rows):
    latest = {}
    for r in rows:
        n = r['number']
        if re.fullmatch(r'RL?\d+', n) and (n not in latest or r['latestPubDate'] > latest[n]['latestPubDate']):
            latest[n] = r
    return [r for n,r in latest.items() if n not in EXCLUDE and TOPIC.search(r['title']) and r['latestHTML']]


def download(url, path):
    req = urllib.request.Request(BASE + url, headers={'User-Agent': 'LexConstitutio/1.0 (CRS reports)'})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read()
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)


def load(name):
    return json.loads((DATA / (name + '.js')).read_text(encoding='utf8').split('=', 1)[1].strip().rstrip(';'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / 'data/raw/crs')
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    cache = args.cache / 'legal'
    cache.mkdir(parents=True, exist_ok=True)
    catalog = args.cache / 'reports.csv'
    if args.refresh or not catalog.exists():
        download('reports.csv', catalog)
    doctrines = {x['id']: x['name'] for x in load('doctrines')['d']}
    labels = {x['id']: x['label'] for x in load('constitution')['units']}
    docs = []
    with catalog.open(encoding='utf-8-sig') as f:
        rows = newest(csv.DictReader(f))
    for row in rows:
        n, title, path = row['number'], row['title'].strip(), row['latestHTML']
        if not re.fullmatch(r'files/[\w.-]+\.html', path) or '_' + n + '_' not in path:
            raise ValueError(path)
        file = cache / Path(path).name
        if not file.exists():
            time.sleep(.4)
            download(path, file)
        soup = BeautifulSoup(file.read_bytes(), 'lxml', from_encoding='utf8')
        for superscript in soup.find_all('sup'):
            superscript.replace_with(' ')
        text = ' '.join(soup.get_text().split())
        if len(text) < 3000 or (n not in text[:1500] and n not in text[-1000:]):
            print('Review before import:', n)
            continue
        summary = []
        head = soup.find(lambda t: t.name == 'h2' and t.get_text(strip=True) == 'Summary')
        if head:
            for tag in head.find_next_siblings():
                if tag.name not in ('p','ul','ol'):
                    break
                for para in ([tag] if tag.name == 'p' else tag.find_all('li')):
                    value = ' '.join(para.get_text().split())
                    if value:
                        summary.append(value)
        d = matches(title + ' ' + ' '.join(summary), TERMS) & doctrines.keys()
        c, u = references(text, labels.keys())
        if not (c or d):
            print('No constitutional index match:', n)
            continue
        docs.append(dict(id=n, title=title, date=row['latestPubDate'], path=path,
                         d=sorted(d), c=c, u=u, summary=summary))
    if not docs:
        raise ValueError('No reports')
    docs.sort(key=lambda x: (x['date'], x['id']), reverse=True)
    result = dict(reports=docs, doctrines={k:v for k,v in doctrines.items() if any(k in r['d'] for r in docs)},
                  clauses={k:v for k,v in labels.items() if any(k in r['c'] for r in docs)})
    (DATA / 'crs-legal.js').write_text('window.CRS_LEGAL=' + json.dumps(result, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf8')
    print(len(docs), 'reports', len(result['doctrines']), 'doctrines', len(result['clauses']), 'clauses',
          len({s for x in docs for s in x['u']}), 'sections', sum(bool(x['summary']) for x in docs), 'summaries')


if __name__ == '__main__':
    main()
