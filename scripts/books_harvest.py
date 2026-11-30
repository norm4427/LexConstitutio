"""Candidate books for the "All books" expansion (roadmap phase 6): Open Library subject searches, English, with an author, a
first-publication year and a publisher, in the subjects of constitutional law. Writes data/raw/books_cands/ol_cands.json
{work key: {title, authors, year, editions, ratings, publisher, subjects}}; books_classify.py then has the local model keep the
real constitutional-law books and sort them into the Books sections. Resumable (queries done are in done_queries.txt).
   python scripts/books_harvest.py"""
import json, os, time, urllib.parse, urllib.request
OUT = 'data/raw/books_cands'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'LexConstitutio/1.0 (book catalog; contact via GitHub norm4427)'}
SUBJECTS = ['constitutional law', 'constitutional history', 'united states constitution', 'judicial review', 'civil rights', 'freedom of speech',
            'freedom of religion', 'due process of law', 'equal protection of the law', 'separation of powers', 'federalism', 'united states supreme court',
            'right of privacy', 'abortion', 'affirmative action', 'capital punishment', 'criminal procedure', 'executive power', 'war and emergency powers',
            'election law', 'voting rights', 'right to bear arms', 'freedom of the press', 'church and state', 'legal history', 'citizenship', 'discrimination',
            'constitutional amendments', 'constitutional conventions', 'judges', 'administrative law', 'freedom of assembly', 'search and seizure',
            'comparative constitutional law', 'originalism', 'slavery', 'reconstruction', 'commerce clause', 'federal courts', 'states rights',
            'bill of rights', 'first amendment', 'fourteenth amendment', 'impeachment', 'separation of church and state', 'political questions and judicial power',
            'jurisprudence', 'constitutional law united states cases', 'civil liberties', 'free speech', 'electoral college', 'presidents powers and duties']
FIELDS = 'key,title,author_name,first_publish_year,edition_count,publisher,subject,ratings_count,language'

def get(url):
    for att in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
        except Exception: time.sleep(5 * (att + 1))
    return None

def main():
    path = f'{OUT}/ol_cands.json'
    cands = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    dq = f'{OUT}/done_queries.txt'
    done = set(open(dq).read().split('\n')) if os.path.exists(dq) else set()
    for s in SUBJECTS:
        for page in range(1, 21):
            q = f'{s}|{page}'
            if q in done: continue
            j = get('https://openlibrary.org/search.json?' + urllib.parse.urlencode({'q': f'subject:"{s}"', 'language': 'eng', 'limit': 100, 'page': page, 'fields': FIELDS, 'sort': 'editions'}))
            if not j or not j.get('docs'): done.add(q); open(dq, 'a').write(q + chr(10)); break
            for d in j['docs']:
                if not d.get('author_name') or not d.get('first_publish_year') or not d.get('publisher') or (d.get('edition_count') or 0) < 2: continue
                if d['key'] in cands: continue
                cands[d['key']] = {'title': d['title'], 'authors': d['author_name'][:4], 'year': d['first_publish_year'], 'editions': d.get('edition_count'),
                                   'ratings': d.get('ratings_count') or 0, 'publisher': d['publisher'][0], 'subjects': (d.get('subject') or [])[:12]}
            done.add(q); open(dq, 'a').write(q + chr(10))
            json.dump(cands, open(path, 'w', encoding='utf-8'))
            print(q, len(cands), flush=True)
            time.sleep(1.5)
            if len(j['docs']) < 100: break
    print('finished', len(cands), flush=True)
main()
