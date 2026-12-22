"""Classify article abstracts (site-data/articles/articles.js `ab`) as real or not: none, too short, citation-only, review-header, boilerplate or
a scrape (contents list, first-page front matter). Used by local_llm_abstracts.py. `python scripts/abstract_quality.py` prints counts and samples."""
import re, json, os, collections, random
BOILER = re.compile(r'JSTOR helps people|discover, use, and build upon|Electronic copy available|Downloaded from|HeinOnline|All rights reserved|This (?:is a )?(?:book )?review of|^Part of Symposium|^Symposium:|^Book Review Symposium|Each year, the Harvard Law Review publishes|hosts the Melville B. Nimmer|Presented at the \d{4} |^Reviewed by|Pp\. [ivxlc\d]+|^Book Review of|^A Review of|^By [A-Z][^.]{3,60}\. [A-Z][^.]+(?:Press|University)|Table of Contents|^Contents\b|^Preface\b|^Foreword\b$|Editor.s Note|^Introduction\.?$', re.I)
CITE = re.compile(r'^\s*\d+\s+[A-Z][\w.&\s]{2,40}\s+\d*\s*\(?\d{4}\)?\.?\s*$|^\s*\d+\s+[A-Za-z. ]+L\.?\s?(?:J|Rev)\.?\s*\d*\s*(?:\(\d{4}\))?\.?\s*$')
def kind(ab):
    ab = re.sub(r'\s+', ' ', (ab or '')).strip()
    if not ab: return 'none'
    if len(ab) < 150: return 'short'
    if CITE.match(ab): return 'cite'
    if BOILER.search(ab[:300]) : return 'boiler'
    if len(re.findall(r'\.{3,}|\s\d{1,3}\s', ab)) > 8 and len(ab) < 1500 and ab.count('.') < 6: return 'toc'
    if ab.count('. ') < 1 and len(ab) < 300: return 'short'
    return 'real'
def load():
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']
if __name__ == '__main__':
    A = load(); txt = {f[:-4] for f in os.listdir('data/raw/core/txt')}
    c = collections.Counter(); ct = collections.Counter(); by = collections.defaultdict(list)
    for a in A:
        k = kind(a.get('ab')); c[k] += 1; by[k].append(a)
        if k != 'real' and a['id'] in txt: ct[k] += 1
    print(len(A), dict(c)); print('with local text', dict(ct), sum(ct.values()), 'of', sum(v for k, v in c.items() if k != 'real'))
    random.seed(3)
    for k in ['short', 'cite', 'boiler', 'toc', 'real']:
        for a in random.sample(by[k], min(5, len(by[k]))): print(k, a['id'], repr((a.get('ab') or '')[:130]))
