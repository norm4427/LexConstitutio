"""Decide whether an OpenAlex record is one of our articles, before its citation count is used (refresh_cites.py, cite_lookup.py).

A title search returns every work whose title contains ours, in every field: "Recent Developments", an unsigned column in the
Oklahoma Law Review, once took the count of "Recent Developments in Role Theory" (sociology). So a match needs all of:
  title    the same title, or the same but for a subtitle after a colon that one side leaves out, or a long title (8+ words)
           that one side cuts short. A longer title that merely starts with ours is another work. Signed works may differ by
           a typo or a word or so, never in a number.
  year     within 2 years; the same year for a recurring title, or an unsigned one of fewer than 5 words
  author   a shared surname; for a short or recurring title outside our journal, the first initials must agree too. When
           either side lists no author, the record must be in our journal; or have no journal (or only a repository) and a
           title of 3+ words that no other article of ours has.
When nothing qualifies the article gets no count: a missing count is better than another work's.
"""
import collections, difflib, re, unicodedata

RULE = 2          # stored with each cached count; counts cached under an older rule are looked up again, never applied
SELECT = 'id,display_name,cited_by_count,publication_year,authorships,primary_location'


def norm(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', t or '') if not unicodedata.combining(c))
    t = re.sub(r'<[^>]+>', '', t).lower().replace('&amp;', 'and').replace('&', 'and')
    return ' '.join(re.sub(r'[^a-z0-9 ]', '', re.sub(r'[\s\u2010-\u2015/-]+', ' ', t)).split())


def bare(t):
    return re.sub(r'^(the|an|a) ', '', norm(t))


def main_part(t):
    """The title before its subtitle ('' when it has none)."""
    p = re.split(r':\s|\?\s+(?=\S)|\s[\u2013\u2014-]+\s|\u2014', t or '', maxsplit=1)
    return bare(p[0]) if len(p) > 1 else ''


def search_phrase(t):
    """The words to search for: the main title when it is long enough to be distinctive, at most 12 words. Apostrophes
    stay, because the search does not find "don't" under "dont"."""
    def words(x):
        x = re.sub(r"[\u2018\u2019]", "'", x)
        return re.sub(r"(?<!\w)'|'(?!\w)|[^\w' ]", ' ', x.lower()).split()
    m = words(re.split(r'[:?]', t or '')[0])
    return ' '.join((m if len(m) >= 4 else words(t or ''))[:12])


def names(people):
    """{surname: initials of the given names} for 'First Last' or 'Last, First' names."""
    out = {}
    for n in people:
        n = re.sub(r',?\s+(jr|sr|ii|iii|iv)\.?$', '', norm_name(n), flags=re.I)
        last, _, first = n.partition(',') if ',' in n else (n.split()[-1] if n.split() else '', '', n)
        s = re.sub(r'[^a-z]', '', last.lower())
        if s:
            out[s] = {w[0] for w in re.findall(r'[a-z]+', first.lower()) if w != s}
    return out


def norm_name(n):
    return ''.join(c for c in unicodedata.normalize('NFD', n or '') if not unicodedata.combining(c)).strip()


def same_title(ours, theirs):
    a, b = bare(ours), bare(theirs)
    if not a or not b:
        return False
    if a == b:
        return True
    ma, mb = main_part(ours), main_part(theirs)
    if (ma and not mb and ma == b) or (mb and not ma and mb == a):
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short.split()) >= 8 and long_.startswith(short + ' ')


def nearly_same_title(ours, theirs):
    """The same title but for a typo, a lost space or a changed word; only for works that share an author."""
    a, b = bare(ours), bare(theirs)
    if a.replace(' ', '') == b.replace(' ', ''):
        return True
    return (min(len(a), len(b)) >= 30 and re.findall(r'\d+', a) == re.findall(r'\d+', b)
            and difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.92)


def recurring(articles):
    """Titles that more than one article in the index carries (yearly columns, forewords, case names)."""
    n = collections.Counter(bare(a.get('tf', a['t'])) for a in articles)
    return {t for t, c in n.items() if c > 1}


def journal_key(name):
    return re.sub(r'\b(the|of|and|on|in|for)\b|\s', '', norm(re.sub(r'\(.*?\)', '', name or '')))


def is_match(article, work, journal, repeats):
    """article: a record of articles.js; work: an OpenAlex work (SELECT); journal: the article's journal name;
    repeats: recurring(all articles)."""
    title, theirs_t = article.get('tf', article['t']), work.get('display_name')
    y, wy = article.get('y'), work.get('publication_year')
    if y and wy and abs(y - wy) > 2:
        return False
    ours = names(article.get('a') or [])
    theirs = names([(x.get('author') or {}).get('display_name') for x in work.get('authorships') or []])
    shared = [s for s in ours if s in theirs]
    if ours and theirs and not shared:
        return False
    if not (same_title(title, theirs_t) or (shared and nearly_same_title(title, theirs_t))):
        return False
    src = (work.get('primary_location') or {}).get('source') or {}
    at_home = bool(journal) and journal_key(journal) in [journal_key(n) for n in (src.get('display_name') or '').split('/')]
    if at_home and shared:
        return True
    length, again = len(norm(title).split()), bare(title) in repeats
    if y and wy and y != wy and (again or (not shared and length < 5)):
        return False
    if at_home:
        return True
    if shared:
        return (length >= 5 and not again) or any(not ours[s] or not theirs[s] or ours[s] & theirs[s] for s in shared)
    return length >= 3 and not again and (not src or src.get('type') == 'repository')


def best_count(article, works, journal, repeats):
    """The highest count among the records that are this article (OpenAlex sometimes holds two), or None."""
    return max((w.get('cited_by_count') or 0 for w in works if is_match(article, w, journal, repeats)), default=None)


def needs_proof(article, repeats):
    """An unsigned, recurring or one- or two-word title: a count that a search can't confirm is removed, not kept."""
    title = article.get('tf', article['t'])
    return not article.get('a') or bare(title) in repeats or len(norm(title).split()) < 3
