#!/usr/bin/env python3
"""Decisions of North Carolina's administrative law judges, for #/code/state-agency/ncoah (docs/app-agency-text.js).

Source: the Office of Administrative Hearings' archive of decisions published before 2017 (www.oah.nc.gov/administrative-law-judge-decisions):
one page a kind of case and year, a table of cases and, for those it published, the decision as a Word file or PDF; and, from 2017
on, its public case search (www.encoah.oah.state.nc.us/publicsite/), which lists only cases with a published decision. Neither
robots.txt closes any of it. Decisions of a state's judges are government edicts, free to reuse. Cases listed without a published
decision, and child support matters, are left out.

    python scripts/nc_oah.py --fetch [--minutes 240]   # the lists and the files into data/raw/agency/ncoah/
    python scripts/nc_oah.py [--check]                 # data/raw/agency/ncoah-out/ (needs poppler, LibreOffice, tesseract); --check: report only
    python scripts/nc_oah.py --upload                  # to R2, agency/ncoah/
Runs weekly on GitHub (.github/workflows/nc-oah.yml). An id is the docket number, e.g. 05-abc-0209. Files as scripts/build_bia.py describes.
"""
import collections, datetime, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

import lxml.html

import wv_grievances as wv
from build_bia import Links, parse, squash, supreme, upload
from build_state_regs import Statutes
from ny_tax_appeals import before
from wv_grievances import cut, shape, text, tidy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'ncoah')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'ncoah-out')
SITE = 'https://www.oah.nc.gov'
SEARCH = 'https://www.encoah.oah.state.nc.us/publicsite/'
wv.RAW = RAW   # read_all() there reads the scans of this folder


def get(url):
    for wait in (20, 60, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (404, 500):
                print('no answer', e.code, url, flush=True)
                return b''
            raise SystemExit(f'{url}: refused ({e.code}); stopping')
        except OSError:
            if not wait:
                raise
            time.sleep(wait)
        finally:
            time.sleep(1.5)


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    for d in ('ls', 'src'):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)

    def page(url, name):   # the archive is closed, so a list is asked for once
        p = os.path.join(RAW, 'ls', name + '.html')
        if not os.path.exists(p):
            d = get(url)
            if b'</html>' not in d:
                return ''
            with open(p, 'wb') as f:
                f.write(d)
        with open(p, encoding='utf-8', errors='replace') as f:
            return f.read()
    pages, n = [], 0
    while True:
        t = page(f'{SITE}/administrative-law-judge-decisions?page={n}', f'_{n}')
        pages += re.findall(r'href="(/[a-z0-9-]+-decisions?-(?:19|20)\d\d[^"]*)"', t)
        n += 1
        if f'?page={n}"' not in t or n > 40:
            break
    pages = list(dict.fromkeys(pages))
    print(len(pages), 'lists', flush=True)
    if len(pages) < 300:
        raise SystemExit('fewer lists than expected: stopping')
    for p in pages:
        page(SITE + p, p[1:])
    rows, n = listed(), 0
    print(len(rows), 'published decisions', flush=True)
    for r in rows:
        q = os.path.join(RAW, 'src', r['id'])
        if os.path.exists(q):
            continue
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        d = get(r['url'])   # an empty file stands for one that is missing
        if d[:4] not in (b'%PDF', b'\xd0\xcf\x11\xe0', b'PK\x03\x04', b'{\\rt', b'\xffWPC'):
            print('NOT A DOCUMENT', r['id'], r['url'], d[:40], flush=True)
            d = b''
        with open(q, 'wb') as f:
            f.write(d)
        n += 1
        if n % 100 == 0:
            print(n, r['id'], flush=True)
    search(end)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


def fields(t):
    """What a browser would send back with the page's form."""
    out = {}
    for x in re.findall(r'<input\b[^>]*>', t):
        n, v = re.search(r'name="([^"]*)"', x), re.search(r'value="([^"]*)"', x)
        if n and 'type="submit"' not in x:
            out[n.group(1)] = html.unescape(v.group(1)) if v else ''
    for n, x in re.findall(r'<select\b[^>]*name="([^"]*)"(.*?)</select>', t, re.S):
        v = re.search(r'<option[^>]*selected[^>]*value="([^"]*)"', x) or re.search(r'<option[^>]*value="([^"]*)"', x)
        out[n] = html.unescape(v.group(1)) if v else ''
    return out


def search(end):
    """The decisions of 2017 on, a week at a time: the week's cases, each case's docket, and the published documents on it."""
    p, w = os.path.join(RAW, 'new.json'), os.path.join(RAW, 'weeks.json')
    new = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    done = set(json.load(open(w, encoding='utf-8'))) if os.path.exists(w) else set()
    old, jar = {r['id'] for r in listed()} - set(new), [None]

    def ask(url, data=None):
        for wait in (20, 60, 0):
            try:
                with jar[0].open(urllib.request.Request(url, urllib.parse.urlencode(data).encode() if data else None, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code != 500 or not wait:
                    raise SystemExit(f'{url}: refused ({e.code}); stopping')
                time.sleep(wait)
            except OSError:
                if not wait:
                    raise
                time.sleep(wait)
            finally:
                time.sleep(1.5)

    def post(t, target='', arg='', **more):
        return ask(SEARCH + 'search', {**fields(t), **({'__EVENTTARGET': target, '__EVENTARGUMENT': arg} if target else {}), **more}).decode('utf-8', 'replace')
    span = lambda t, k: squash(html.unescape(re.sub(r'<[^>]+>', ' ', (re.search(r'id="%s"[^>]*>(.*?)</(?:span|a)>' % k, t, re.S) or [0, ''])[1])))

    def save():
        for q, x in ((p, new), (w, sorted(done))):
            with open(q + '.part', 'w', encoding='utf-8') as f:
                json.dump(x, f, ensure_ascii=False, indent=0)
            os.replace(q + '.part', q)
    today, day, weeks = datetime.date.today(), datetime.date(2017, 1, 1), []
    while day <= today:
        weeks.append(day)
        day += datetime.timedelta(days=7)
    for day in reversed(weeks):   # newest first; the last ten weeks are asked again, since a decision may be posted late
        if day.isoformat() in done:
            continue
        if time.time() > end:
            print('time is up; run again to go on', flush=True)
            break
        jar[0] = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        till, n = day + datetime.timedelta(days=6), 0
        date = lambda d: f'{d.month}/{d.day}/{d.year}'
        t = post(ask(SEARCH + 'search').decode('utf-8', 'replace'), **{'dteStart$TextBox': date(day), 'dteEnd$TextBox': date(till), 'cmdSearch': 'Search'})
        if 'cmdSearch' not in t and 'repResults' not in t:
            raise SystemExit('the case search answered with something else; stopping')
        cases = re.findall(r'id="repResults_cmdCase_(\d+)" href="javascript:__doPostBack\(&#39;([^&]+)&#39;', t)
        had = {x['no'] for x in new.values() if x['week'] == day.isoformat()}
        for i, target in cases:
            no = span(t, f'repResults_cmdCase_{i}')
            if re.search('CSE|DCS', no) or no in had or not re.fullmatch(r'\d\d[A-Z]{3}\d+', no):
                continue
            case = post(t, target)
            kind = re.search(r'Case Type:\s*(.*?)\s*Judge:', squash(html.unescape(re.sub(r'<[^>]+>', ' ', case))))
            docket = post(case, 'mnuCase', 'Docket')
            for tr in re.findall(r'<tr\b.*?</tr>', docket[docket.find('grdDocket'):], re.S):
                a, d = re.search(r'href="(SearchDocDisplay[^"]*)"', tr), re.search(r'(\d\d?)/(\d\d?)/(\d{4})', re.sub(r'<[^>]+>', ' ', tr))
                if not a or not d:
                    continue
                url = SEARCH + urllib.parse.quote(html.unescape(a.group(1)).replace('\\\\', '\\'), safe='?=&.')
                k = f"{no[:2]}-{no[2:5]}-{no[5:]}".lower()
                while k in old or k in new and new[k]['url'] != url:
                    k += '.2'
                b = ask(url)
                if b[:1024].find(b'%PDF') < 0:
                    print('NOT A DOCUMENT', k, b[:40], flush=True)
                    continue
                with open(os.path.join(RAW, 'src', k), 'wb') as f:
                    f.write(b)
                what = squash(html.unescape(re.sub(r'<[^>]+>', ' ', tr[tr.find(d.group()) + len(d.group()):])))
                new[k] = {'no': no, 'week': day.isoformat(), 'day': f'{d[3]}-{int(d[1]):02d}-{int(d[2]):02d}', 'one': span(t, f'repResults_lblStyle_{i}'), 'two': span(t, f'repResults_lblRespondent_{i}'),
                          'judge': span(t, f'repResults_lblDate_{i}'), 'kind': kind.group(1) if kind else '', 'what': what, 'url': url}
                n += 1
        if till < today - datetime.timedelta(days=70):
            done.add(day.isoformat())
        save()
        print(day, len(cases), 'cases,', n, 'new documents', flush=True)


DAYS = {'918/2015': '9/18/2015'}   # slips of the lists


def near(a, docs):
    """A few cells point to the files' old host; the page's own list of documents has the same file under the site's address."""
    if 'files.nc.gov' not in a:
        return a
    key = lambda x: re.sub(r'\D', '', re.sub(r'\.\w+$', '', urllib.parse.unquote(re.sub(r'/(?:open|download)$', '', x)).rsplit('/', 1)[1]))
    return next((x.replace('/open', '/download') for x in docs if key(x) == key(a)), '')


def listed():
    """The published decisions of every list."""
    out, seen = {}, {}
    for f in sorted(os.listdir(os.path.join(RAW, 'ls'))):
        if f[0] == '_':
            continue
        d = lxml.html.parse(os.path.join(RAW, 'ls', f), lxml.html.HTMLParser(encoding='utf-8')).getroot()
        kind = re.sub(r'^\s*[A-Z]{3}\s*-\s*|\s*Decisions?\s*\d{4}.*$', '', html.unescape(squash((d.xpath('//h1') or d.xpath('//title'))[0].text_content())))
        docs = [x for x in d.xpath('//li//a/@href') if x.startswith('/documents/')]
        for tr in d.xpath('//table//tr'):
            links = [near(x, docs) for x in dict.fromkeys(tr.xpath('.//a/@href')) if '/documents/' in x]
            c = [squash(x.text_content().replace('\xa0', ' ')) for x in tr.xpath('./*')]
            if not links:
                continue
            days = re.findall(r'(\d\d?)/(\d\d?)/?(\d{4}|\d\d)(?!\d)\s*(?:\(([^)]*)\))?', DAYS.get(c[3], c[3])) if len(c) > 7 else []
            yy, code, num = (re.findall(x, y) for x, y in zip((r'\d{2,4}', r'[A-Z]{3}', r'\d+'), c[:3]))
            if not days or not yy or not code or not num or not all(links):
                print('left out:', f, c, links, flush=True)
                continue
            nos = [f'{(yy[i:] or yy[-1:])[0][-2:]} {(code[i:] or code[-1:])[0]} {x}' for i, x in enumerate(num)]
            for (mm, dd, y, note), a in zip(days, links):
                url = urllib.parse.quote(urllib.parse.unquote(urllib.parse.urljoin(SITE, a)), safe=':/')
                y = int(y) % 100 + 2000
                if url in seen:   # one decision for several cases, or listed again in a later year
                    seen[url]['nos'] += [x for x in nos if x not in seen[url]['nos']]
                    continue
                k = re.sub(r'[^0-9a-z]+', '-', nos[0].lower()).strip('-')
                while k in out:
                    k += '.2'
                judge = c[7] if re.fullmatch(r"[A-Z][a-zA-Z'’.\- ]*[a-z][a-zA-Z'’.\- ]*", c[7]) else ''
                out[k] = seen[url] = {'id': k, 'nos': list(nos), 'day': f'{y}-{int(mm):02d}-{int(dd):02d}', 'y': y, 'one': c[4], 'two': c[6], 'judge': judge, 'kind': kind, 'url': url,
                                      'note': next((v for w, v in (('remand', 'On remand'), ('amended', 'Amended'), ('part', 'Partial decision')) if w in note.lower()), '')}
    p = os.path.join(RAW, 'new.json')
    for k, x in (json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}).items():
        if x['what'].startswith('IN:'):     # a paper a party filed, not the judge's
            continue
        what = re.sub(r'^OUT: ?(?:Final Decision (?=Order|Grant|Deny|Dismiss))?|\s*\((?:[A-Z ]+|General)\)$', '', x['what'].replace('MTD', 'Motion to Dismiss').replace('MSJ', 'Summary Judgment'))
        out[k] = {'id': k, 'nos': [f"{x['no'][:2]} {x['no'][2:5]} {x['no'][5:]}"], 'day': x['day'], 'y': int(x['day'][:4]), 'one': x['one'], 'two': x['two'],
                  'judge': re.sub(r'(?<=[a-z])(?=(?:II|III|IV|Jr)$)', ' ', x['judge']), 'kind': x['kind'].replace(' (Article 3)', ''), 'url': x['url'], 'note': '' if re.fullmatch('(?:Final )?Decision', what) else what}
    return sorted(out.values(), key=lambda r: (r['day'], r['id']))


def nameonly(s):
    """A party's name without the address or account number some petitioners typed after (or before) it."""
    place = r'(?:[\s,]+(?:[A-Z][\w.]*[\s,]+){0,3}(?:NC|N\.C\.|North Carolina|FL|SC|VA|GA|TN|NY)(?:,? \d{5}(?:-\d{4})?)?)?'
    s = re.sub(r'(?:Principal Address: ?)?(?<![#\w-])' + STREET + r'(?: [NSEW]\b)?(?:,? (?:Suite|Ste|Apt|Unit|Lot|#) ?[\w-]+)*' + place, ' ', s)
    s = re.sub(r',? \d{2,5} [A-Z][a-z]+ [A-Z][a-z]+$', '', s)     # "5401 Orchard Pond"
    s = re.sub(r'(?:[A-Z][a-z]+,? )(?:NC|North Carolina),? \d{5}(?:-\d{4})?', ' ', s)
    s = re.sub(r'(?:' + PHONE + r'|\bSubscriber ID:? ?\w+|\b(?:SSN|DOB):? ?[\d/-]+|[\w.+-]+@[\w.-]+\w)', ' ', s)
    return re.sub(r'(?:\s*,(?=\s*,)|\s+[.,]*$)', '', re.sub(r'\s+', ' ', s)).strip(' ,;')


def party(s):
    s = nameonly(s) or 'Petitioner'
    s = re.sub(r'\bN\. ?C\.? (?=[A-Z])', 'N.C. ', re.sub(r'\bNc\b', 'NC', tidy(s)) if len(s) > 12 else squash(s)).strip(' ,;')
    return re.sub(r'\b(?:T/A|t/a|D/B/A|d/b/a|T/a|D/b/a)\b', lambda m: m.group().lower(), s)


caption = lambda r: ' v. '.join(x for x in (party(r['one']), party(r['two'])) if x)
cite = lambda r: ', '.join(r['nos'][:3]) + (' and others' if len(r['nos']) > 3 else '')


# ---------------------------------------------------------------- text
def as_pdf():
    """src/<id> (Word or PDF) -> pdf/<id>.pdf"""
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    todo = []
    for k in sorted(os.listdir(os.path.join(RAW, 'src'))):
        s, q = os.path.join(RAW, 'src', k), os.path.join(RAW, 'pdf', k + '.pdf')
        if os.path.exists(q) or not os.path.getsize(s):
            continue
        with open(s, 'rb') as f:
            head = f.read(4)
        if head == b'%PDF':
            os.link(s, q)
        else:
            todo.append((k, s, q, {b'PK\x03\x04': '.docx', b'{\\rt': '.rtf', b'\xffWPC': '.wpd'}.get(head, '.doc')))
    for n in range(0, len(todo), 40):
        with tempfile.TemporaryDirectory() as d:
            for i, (k, s, q, ext) in enumerate(todo[n:n + 40]):
                os.symlink(os.path.abspath(s), os.path.join(d, f'{i}{ext}'))
            try:
                subprocess.run(['soffice', f'-env:UserInstallation=file://{d}/p', '--headless', '--convert-to', 'pdf', '--outdir', d + '/o'] +
                               [os.path.join(d, f'{i}{x[3]}') for i, x in enumerate(todo[n:n + 40])], capture_output=True, timeout=900)
            except subprocess.TimeoutExpired:
                print('LibreOffice took too long', flush=True)
            for i, (k, s, q, ext) in enumerate(todo[n:n + 40]):
                p = os.path.join(d, 'o', f'{i}.pdf')
                if os.path.exists(p):
                    with open(p, 'rb') as a, open(q, 'wb') as b:
                        b.write(a.read())
                else:
                    print('cannot convert', k, ext, flush=True)
        print('converted', min(n + 40, len(todo)), 'of', len(todo), flush=True)


FIRST = re.compile(r"(?:THIS|This|THE|The|ON|On|UPON|Upon|IN|In|NOW|A|AN|An|BASED|Based|BEFORE|Before|PURSUANT|Pursuant|Administrative Law Judge|Petitioners?|Respondents?|It|Having|Following|After|After|Following)\b(?=.*[a-z])")
CAPTION = re.compile(r'STATE OF NORTH|COUNTY|IN THE OFFICE|ADMINISTRATIVE HEARINGS|^[\W\d]*$|\)|^v(?:s|\.|$)|Petitioners?[.,]?$|Respondents?[.,]?$|\d\d [A-Z]{3} \d{3,5}|_{8}|^(?:[A-Z&.,]+ ?){1,9}$')
NUMBER = re.compile(r'(?:FILE NO\.? ?)?\b\d\d ?[A-Z]{3} ?\d{3,5}\b')


def plainer(items):
    """Joins the pieces of each line, tells headings from centred sentences, joins sentences broken before a capital, and begins the
    numbered part after "finds the following facts:" on its own line, where shape() splits it."""
    out = []
    for how, runs, page in items:
        if how == 'row':
            out.append([how, runs, page])
            continue
        new = []
        for t, i in runs:
            t = re.sub(r'\s+', ' ', t)
            if new and new[-1][1] == i:
                new[-1] = (re.sub(r' {2,}', ' ', new[-1][0] + t), i)
            else:
                new.append((t, i))
        t = text(new)
        if how == 'h' and len(re.findall(r'\b[a-z]{2,}', t)) > 5:
            how = 'p'
        last = text(out[-1][1]) if out and out[-1][0] == 'p' else ''
        if how in 'pq' and re.search(r'[A-Za-z,]$', last) and (len(last) > 100 and re.match(r'[A-Z][a-z]+ [a-z]', t) or len(last) > 65 and re.match(r'\d{1,3}\. ', last) and re.match('[A-Z]', t)):
            out[-1] = ['p', out[-1][1] + [(' ', False)] + new, out[-1][2]]
            continue
        m = re.search(r':\s+(?=1\. ?[A-Z])', ''.join(t for t, _ in new))
        out += [[how, before(new, m.end()), page], [how, cut(new, m.end()), page]] if m else [[how, new, page]]
    return out


STREET = r"\b(?:P(?:ost|\.)? ?O(?:ffice|\.)? ?(?:Box|Drawer) ?\d+|\d{1,6}(?:-\w+)? (?:[A-Z0-9][\w.’'-]*,? ){1,6}?(?:St|Street|Rd|Road|Dr|Drive|Ln|Lane|Ave|Avenue|Ct|Court|Cir|Circle|Blvd|Boulevard|Way|Pl|Place|Hwy|Highway|Trail|Trial|Trl|Pkwy|Parkway|Terrace|Loop|Run|Mall|Center|Square|Lanes|Connector|Crossroads|Crossing|Xing|Cove|Pike|Bypass|Alley)\b)"
UNIT = r'(?:\.?,? ?(?:NW|NE|SW|SE|N|S|E|W|[NSEW]\.[EW]\.)(?=[ ,.]|$))?(?:\.?,? ?(?:Suite|Ste|Apt|Unit|Lot|#)\.? ?[\w-]+)?'
CITY = r"(?:(?:High|Chapel|Rocky|Wake|Holly|Elizabeth|New|Mount|Kings|Kill|Carolina|Snow|Spring|Roanoke|Southern|Forest|Morehead|Siler|Red|Hope|Atlantic|Emerald|Ocean|Oak|Black|Blowing|Boiling|Spruce|Lake|Fort|Ft\.?|Pilot|Mill|Fuquay|West|North|South) )?[A-Z][\w.'’-]+(?: \d{1,2})?,? ?"
ZIP = r'(?:N\. ?C\.?|NC|North Carolina|South Carolina|Virginia|Georgia|Tennessee|Florida|[A-Z]{2})[ ,.]*(?:\d{5}(?:-\d{0,4})?)'
PHONE = r'(?:(?:Tel|Fax|FAX|Phone|Telephone)\w*[.:]? ?)?\(?\b\d{3}\)?[ .-]{1,2}\d{3}[.-]\d{4}\b'
FULL = STREET + UNIT + r'.{0,60}?' + ZIP
ADDRESS = re.compile('|'.join((FULL, r"\b(?:\d{1,6}(?:-\d+)? [A-Z].{0,60}?|P(?:ost|\.)? ?O(?:ffice|\.)? ?Box.{0,60}?)" + ZIP, STREET + UNIT, CITY + ZIP, r'\bN\.?C\.? \d{5}(?:-\d{0,4})?', r'[\w.+-]+@[\w.-]+\w', PHONE)))
HOME = re.compile(r"((?:resid\w+|lives|living|address\w*|mailed|sent|served|delivered|Petitioner|Respondent)\b[^.]{0,90}?)(?:" + FULL + '|' + STREET + UNIT + r",? " + CITY + r"(?:N\. ?C\.|NC|North Carolina)|(?<=resid[a-z]{3} at )" + STREET + r"|(?<=resid[a-z]{4} at )" + STREET + r"|(?<=resid[a-z]{4} on )" + STREET + r"|(?<=residence located at )" + STREET + ')')
OFFICE = re.compile(r'[Mm]ail Service|New Hope Church|27447|Department|General Counsel|Agent')
LONE = re.compile(r'(?:' + FULL + r'|' + STREET + UNIT + r'|' + CITY + ZIP + r'|(?:Suite|Apt|Unit|Floor)\b.{0,20})[ .,]*$')
BUSINESS = re.compile(r'permit|establishment|business known|facilit|corporation|company|principal place|registered agent', re.I)

# words that make an address somebody's home, whatever else the sentence says
DWELLS = re.compile(r"((?:\b(?:resid(?:e[ds]?|ing|ence|ences|ency)|liv(?:es|ed|ing)|homes?|house|apartment|trailer|mailing address|(?:his|her|their|[a-z]’s) (?:home )?address|dwelling)\b)[^.;]{0,90}?)(" + FULL + '|' + STREET + UNIT + r'(?:,? ' + CITY + r'(?:N\. ?C\.|NC|North Carolina))?)')
MONTH = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b'
# government offices, whose addresses stay; any other house number goes, a business's too, since a person's home is often named beside one
STATE = re.compile(r"(?i)Mail Service|New Hope Church|27447|Blair Dr|N(?:orth|\.)? ?Blount St|Salisbury St|W(?:est|\.)? Edenton|S(?:outh|\.)? Wilmington St|Umstead Dr|P\.? ?O\.? ?(?:Box|Drawer) (?:629|29622|25000|871|27687|17209|149|2508)\b|27626-0622")
BARE = re.compile(r"(\b(?:resid(?:e[ds]?|ing|ence)|liv(?:es|ed|ing)|homes?|house|apartment|dwelling)\b[^.;\d]{0,45}?\bat )(?!(?:19|20)\d\d\b|\d{1,2} " + MONTH + r")\d{2,5}[A-Z]?,? (?=(?:[NSEW]\. ?)?[A-Z][a-z]+)")
RURAL = re.compile(r"\b(?:(?:Rural )?(?:Route|Rt\.?|RR|RFD) ?#?\d+,? )?Box \d+[A-Z]?(?=[ ,.]*(?:\(|[A-Z][a-z]+|$))|\b(?:Rural )?(?:Route|Rt\.?|RR|RFD) ?#?\d+,? Box \d+\w*")
PARK = re.compile(r"\b[Ll]ot (?:#|[Nn]o\.? )?\w{0,2}\d+\w?,? (?=[^.;,]{0,40}(?:Mobile Home|Trailer|MHP))|\b(?:[Aa]partment|[Aa]pt\.?) #?[A-Z]?-?\d+-?[A-Z]?\b,? ?")
# sentences about a business, an office or a public building keep their address
PUBLIC = re.compile(r"\b(?:Inc|LLC|L\.L\.C|Corp|Corporation|Company|business|establishment|[Ss]tore|Outlet|Shopping|Grocery|Mart|Bar|Grill|[Rr]estaurant|[Cc]lub|nightclub|bar|principal place|registered agent|nursing|hospital|Hospital|clinic|[Cc]ourtroom|[Cc]ourthouse|[Hh]earing [Rr]oom|Building|Lee House|licensed|care facility|plant|landfill|school|School)\b")
HOUSE = re.compile(r"(?<![\w.,$§-])(?<!\d\d/)(\d{3,5}-\d{3,5}|\d{1,5}(?:-?[A-Z])?|P\.? ?O\.? ?(?:Box|Drawer) ?\d+)(?= (?:(?:[A-Z][\w’'-]*|[NSEW]\.|Jr\.|Ft\.|\d{1,3}(?:st|nd|rd|th)|(?<=NC )\d+|(?<=US )\d+|St\.|Dr\.|Mt\.|Old|of|the)\,? ){1,5}?(?:St|Street|Rd|Road|Dr|Drive|Ln|Lane|Ave|Avenue|Ct|Court|Cir|Circle|Blvd|Boulevard|Way|Pl|Place|Hwy|Highway|Trail|Trial|Trl|Pkwy|Parkway|Terrace|Loop|Run|Lanes|Connector|Crossroads|Crossing|Xing|Cove|Pike|Bypass|Alley|Av)\b(?!\. [A-Z][a-z]+[’']s))|\bP\.? ?O\.? ?(?:Box|Drawer) ?\d+")
NOT_HOUSE = re.compile(r"(?:of|and|by|to|,) Dr\b|^\S+ (?:January|February|March|April|May|June|July|August|September|October|November|December|Supreme|United|U\.S|L\.|F\.|N\.C|S\. ?(?:Ct|E)|S Ct|Superior|District|General|Business|Day)\b|\b(?:Supreme|Superior|District|Municipal|Appeals|Circuit|States|Justice|U\.S\.|S\.) (?:Court|Ct)\b")


# addresses in unusual shapes: "3496 NC 18 South", "45b Bayberry Lane", "108 Hobbs Lanes", "601 N Timberly ln apt 43 burgaw"
ODD = r"(?!(?:19|20)\d\d )\d{2,5}[A-Za-z]?(?:-[A-Z])?,? (?:#\w+ )?(?!" + MONTH + r"|(?:Fed|Supp|Exhibit|Ex|AM|PM|Rule|Form|Affidavit|Petitioner|Respondent|Days?|Email|E-mail|Letter|Notice|Mail|Photo\w*|Video|CR|CRS|CVS|CVD|Chapter|Water|Article|Section|N\.C\. (?:App|at|\d)|NCAC|U\.S\.C|CFR|C\.F\.R|S\.E|F\.\d)\b)(?:[NSEW]\.? )?[A-Z][\w’'.-]*(?: (?:[A-Z#][\w’'.-]*|\d{1,4}|ln|st|rd|dr|ave|apt)\b){0,6}"
SENT = re.compile(r"((?:\b[Aa]d+ress(?:es|ed)?\b|\b[Mm]ail(?:ed|ing)?\b|\b[Ss]erved\b|\bsent\b|\bdelivered\b|\bPostal Service\b)[^;]{0,90}?(?:\b(?:at|to|was|is|as|of|on file)\b|: |[“\"]) ?[:“\"]?)(?<![-/\d])(" + ODD + ")")
ZIPPED = re.compile(r"(?:(?<![\w$§.,#-])(?<!SR )(?:\d{1,5}[A-Za-z]?|P\.? ?O\.? ?Box)\b(?!%)(?:(?!\bv\.|\d{5}|; |\b\d{1,5}[A-Za-z]? [A-Z][a-z]).){3,75}?)?(?P<state>\bN\.? ?C\.?|\bNorth Carolina|\bCarolina),?(?P<zip> ?2[78]\d{3}(?:-\d{4})?)\b")
ROUTE = re.compile(r"(?<![\w$§.,-])\d{2,5}(?= (?:(?:N\.? ?C\.?|U\.? ?S\.?|Old|State) )?(?:(?:Highway|Hwy\.?|Rural Road|State Road|SR) ?#?\d{1,4}\b|(?:N\.?C\.?|U\.?S\.?) \d{1,4} (?:North|South|East|West|[NSEW]\b)))")


def broken(t, u):
    """The house numbers near the end of one paragraph whose street runs on into the next."""
    x, out = t + ' ' + u[:90], []
    for m in HOUSE.finditer(x, max(0, len(t) - 70)):
        f = re.match(STREET, x[m.start():])
        if m.end() <= len(t) and (not f or m.start() + f.end() > len(t)) and not NOT_HOUSE.search(x[m.start():m.end() + 70].split(',')[0]) and not STATE.search(x[m.start():m.end() + 90]):
            out.append(m)
    return out


def alone(s):
    """"John Doe, pro se 40 Breezy Heights Marlboro, New York 12542": the address after "pro se" goes."""
    return re.sub(r'(\b[Pp]ro [Ss]e\b|\bPRO SE\b)[\s,]+(?:\d|P\.? ?O\.? ?Box|\[(?:address|number))(?:(?! For Respondent| Respondent| Attorney).)*', r'\1', s) if len(s) < 260 else s


def quiet(s, homes):
    """One passage of the decision itself: homes' addresses go, and other house numbers unless the sentence is about a business or office."""
    def home(m):
        homes.update(x.group() for x in re.finditer(STREET, m.group(2)))
        return m.group(1) + '[address left out]'

    def house(m):
        near = s_[max(0, m.start() - 12):m.start()]
        if re.search(r'\b[Ll]ots?\b[\d, and]*$', near) or NOT_HOUSE.search(s_[m.start():m.end() + 70].split(',')[0]) or re.fullmatch(r'(?:19|20)\d\d', m.group()) and re.search(r'(?:\d,|\b[Ii]n|[Ss]ince|[Dd]uring) $', near):
            return m.group()
        f = re.match(STREET, s_[m.start():])
        if f:       # and wherever else the decision gives it, even as somebody's business address
            homes.add(f.group())
        return '[number left out]' if m.group()[0].isdigit() else '[address left out]'
    def phone(m):
        near = s[max(0, m.start() - 110):m.end() + 40]
        return m.group() if re.search(r'Office|Clerk|[Pp]lease|[Cc]ontact|Services|Division|Department|more information', near) and not re.search(r'\b(?:cell|mobile|home|(?:contact|call) me)\b', near) else '[telephone number left out]'
    s = re.sub(PHONE, phone, s)
    s = re.sub(r'\b\d{3}-\d\d-\d{4}\b', '[number left out]', s)
    s = re.sub(r'(\b(?:DOB|D\.O\.B\.|[Dd]ate of [Bb]irth|[Bb]irth ?date|born on)[^.;\d]{0,25}?)(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,2} [A-Z][a-z]+ \d{4})', r'\1[date left out]', s)

    def known(m, x, a=None, b=None):     # a government office's address stays
        return bool(STATE.search(x[m.start() if a is None else a:(m.end() if b is None else b) + 25]))
    out = []
    for x in re.split(r'(?<=[a-z0-9)\]]\.)(?<!\b(?:Jr|Sr|St|Dr|Mt|Mr|Ms|Rd|Ln|Ct|No)\.)(?<!\b(?:Mrs|Ave|Apt|Ste|Inc|Hwy)\.)(?<!Blvd\.) (?=[A-Z])', s):
        for _ in range(4):     # several homes in one sentence
            y = DWELLS.sub(lambda m: m.group() if re.search(NOT_HOUSE, m.group(2)) else home(m), x)
            y = re.sub(r'(\[address left out\](?:[;,]| and| or|, and|; and) )(?:' + FULL + '|' + STREET + UNIT + ')', r'\1[address left out]', y)
            if y == x:
                break
            x = y
        def gone(m, kept=''):
            homes.update(y.group() for y in re.finditer(STREET, m.group()[len(kept):]))
            return kept + '[address left out]'
        x = HOME.sub(lambda m: m.group() if known(m, x) or NOT_HOUSE.search(m.group()[len(m.group(1)):]) else gone(m, m.group(1)), x)
        x = re.sub(FULL, lambda m: m.group() if known(m, x) or NOT_HOUSE.search(m.group()) else gone(m), x)

        def sent(m):
            if known(m, x, m.start(2), m.end(2)) or NOT_HOUSE.search(m.group(2)):
                return m.group()
            return gone(m, m.group(1))
        x = re.sub(r'(listed the address as\W{1,3})\d{1,5} (?!Mail)[^”"]{4,80}?(?=[”"])', lambda m: m.group() if re.search('(?i)New Hope|Blair Dr|Mail Service|MSC', m.group()) else m.group(1) + '[address left out]', x)
        x = SENT.sub(sent, x)
        x = re.sub(r'(\b(?:resid(?:es|ed|ing)|liv(?:es|ed|ing)|home|address)\b[^.;,]{0,50}? )Lot \d+\b', r'\1[address left out]', x)
        x = ROUTE.sub(lambda m: m.group() if known(m, x, m.start(), m.end()) else '[number left out]', x)
        x = PARK.sub('', RURAL.sub(lambda m: m.group() if STATE.search('P.O. ' + m.group()) else '[address left out]', x)) if not re.search(r'\bExh?s?\b|\bVol', x) else x
        x = re.sub(r'\b([Ll]ot \d+,? )\(\d{2,5}\)', r'\1([number left out])', x)
        x = ZIPPED.sub(lambda m: m.group() if known(m, x, m.start(), m.end()) else '[address left out]' if m.start('state') > m.start() else m.group('state'), x)
        x = re.sub(r',? \b(?:Apartment|Apt\.?) ?#?(?:[A-Z]?-?\d+[A-Z]?|[A-Z])\b(?! (?:unit|building|complex))', '', x)
        x = BARE.sub(lambda m: m.group() if known(m, x) else m.group(1) + '[number left out] ', x)
        s_ = x
        x = HOUSE.sub(lambda m: m.group() if known(m, s_) else house(m), x)
        out.append(x)
    return ' '.join(out)


def discreet(items):
    """Leaves out the addresses, telephone numbers and e-mail addresses of the parties and lawyers in the list of appearances and after
    the judge's signature, and the certificate of service."""
    out, on, homes = [], False, set()
    for n, (how, runs, page) in enumerate(items):
        t = text(runs)
        if n > 3 and re.match(r'(?:CERTIFICATE OF (?:SERVICE|MAILING)\b|A copy of the foregoing\b|On this (?:date|day) mailed)', t, re.I):
            break
        if re.match(r'APPEARANCES?\b|(?:For|Attorney for|FOR) (?:the )?(?:Petitioner|Respondent|PETITIONER|RESPONDENT)|(?:Petitioner|Respondent)s? ?:|This,? the\b|_{6}', t):
            on = True
        elif on and (len(t) > 260 and not ADDRESS.search(t) or t.isupper() and re.match(r'ISSUE|FINDING|WITNESS|EXHIBIT|STATUTE|PROCEDUR|PRELIM|BACKGROUND|DECISION|ORDER|NOTICE|STATEMENT|APPLICABLE|BURDEN', t)):
            on = False
        block = (n < 14 or n > len(items) - 9) and len(t) < 260 and re.search(ZIP + '|' + PHONE, t) and not re.search(r'\b(?:is|was|were|are|has|had|be|that|which|at)\b', t)
        if on or block or ADDRESS.search(t) and re.search(r'\bPETITIONER\b|\b[Pp]ro [Ss]e\b|PRO SE', t):
            s = re.sub(r'(?:\s*,)+(?=\s*(?:[,.]|$))', '', squash(ADDRESS.sub(' ', t))).strip(' ,;')
            s = re.sub(r'\s+(?=[,.](?:\s|$))', '', s)
            s = alone(HOUSE.sub('[number left out]', ROUTE.sub('[number left out]', s)))
            s = re.sub(r'\s*[-–,.]?\s*\b(?:Lane )?(?:Apartment|Apt)\.? ?#?\w?-?\d+\w?\b', '', s)
            if LONE.match(s) or not s:
                continue
            if s != t.strip(' ,;'):
                runs = [(s, False)]
        else:
            s = re.sub(r'[\w.+-]+@[\w.-]+\w', '[e-mail address left out]', t)
            if LONE.match(s):   # the end of a sentence like "mailed to the petitioner at", set on its own line
                continue
            s = alone(quiet(s, homes))
            if not s.strip():
                continue
            runs = [(s, False)] if s != t else runs
        if t.endswith('Administrative Law Judge') and len(t) < 90:   # the initials an electronic signature prints before the judge's name
            m = re.match(r'[A-Z]{1,3} (?=(?:The Honorable )?[A-Z][a-z]+ )', t)
            runs = cut(runs, m.end()) if m and not re.match('IT|SO|THE|NO|IN|A |DS ?$', t) else runs
        out.append([how, runs, page])
    for a, b in zip(out, out[1:]):      # an address broken over two paragraphs: "lived at 12 Oak" and then "Road in Durham"
        t = text(a[1])
        for m in reversed(broken(t, text(b[1]))):
            t = t[:m.start()] + '[number left out]' + t[m.end():]
        if t != text(a[1]):
            a[1] = [(t, False)]
    for x in out if homes else []:      # a home named once is left out everywhere
        t = text(x[1])
        s = re.sub('|'.join(re.escape(h) for h in sorted(homes, key=len, reverse=True)), '[address left out]', t)
        if s != t:
            x[1] = [(s, False)]
    return out


def body(items):
    """Without the caption. -> (items, the issue)"""
    start = 0
    for n, x in enumerate(items[:30]):
        t = ' '.join(x[1]) if x[0] == 'row' else text(x[1])
        if x[0] != 'row' and (len(t) > 60 and FIRST.match(t) or len(t) > 260) and not CAPTION.search(t[:60]):
            start = n
            break
        if re.fullmatch(r'(?:APPEARANCES?|ISSUES?|FINDINGS? OF FACT|STATEMENT OF .*|PROCEDURAL .*|BACKGROUND)[:.]?', t):
            start = n
            break
    items = discreet(shape(plainer(items[start:]), False))
    out = []
    for how, runs, page in items:
        t = text(runs)
        if re.fullmatch(r'[\W_]*|(?:Page )?\d{1,3}', t):
            continue
        out.append(['p' if how == 'h' and len(re.findall(r'[a-z]{2,}', t)) > 5 else how, runs, page])
    issue, on = [], False
    for how, runs, _ in out[:60]:
        t = text(runs)
        m = re.match(r'(?:THE )?ISSUES?(?: PRESENTED| TO BE (?:RESOLVED|DECIDED))?[:.]?\s*(?=$|[A-Z1(])', t)
        if m and not on and (t.isupper() or m.end() > 6):
            on, t = True, t[m.end():]
            if t:
                issue.append(t)
        elif on and (re.match(r"[A-Z][A-Z ,'’&/-]{7,}(?:$|[:.]|\s[A-Z][a-z])", t) or how == 'h' or re.match(r'(?:Based|BASED|Upon|Exhibits?|Witness|For Pet)', t)):
            break
        elif on:
            issue.append(t)
    s = squash(' '.join(issue))
    return out, s if len(s) <= 700 else s[:s.rfind(' ', 0, 700)] + ' …'


GS = re.compile(r"((?:N\. ?C\. ?|North Carolina )?(?:G\. ?S\.|Gen(?:eral|\.) ?Stat(?:utes?|s?\.))(?: ?(?:§§?|[Ss]ections?|[Ss]ecs?\.))? ?)(\d+[A-Z]?-\d+[A-Z]?(?:\.\d+[A-Z]?)?)(?![\w-])")


class Dockets(Links):
    """Links "09 OSP 1234" to that decision, and General Statutes sections to the site's copy."""
    def __init__(self, rows):
        super().__init__([], supreme(), r'\b(\d\d) ?([A-Z]{3} ?\d{3,5})\b', 2005)
        self.by = {}
        for r in rows:
            for no in r['nos']:
                self.by.setdefault(self.norm(no), r['id'])
        self.codes = Statutes('nc')

    norm = staticmethod(lambda s: re.sub(r'(?<=[A-Z])0+', '', re.sub(r'[^0-9A-Z]', '', s.upper())))

    def place(self, a, b):
        return self.by.get(self.norm(a + b))

    def mark(self, runs, year, here, cited):
        out = []
        for p in super().mark(runs, year, here, cited):
            if not isinstance(p, str):
                out.append(p)
                continue
            at = 0
            for m in GS.finditer(p):
                k = self.codes.key(m.group(2))
                if k:
                    out += [p[at:m.start()], ['c:' + k, m.group()]]
                    at = m.end()
            out.append(p[at:])
        return [x for x in out if x]


def one(r):
    q = os.path.join(RAW, 'pdf', r['id'] + '.pdf')
    if not os.path.exists(q):
        return r['id'], None
    old = os.path.exists(q[:-4] + '.ocr.pdf')
    try:
        items, notes, scanned = parse(q[:-4] + '.ocr.pdf' if old else q, 1, old)
        items, issue = body(items)
    except Exception as e:
        print('cannot read', r['id'], type(e).__name__, str(e)[:100], flush=True)
        return r['id'], None
    for n, x in enumerate(notes):
        t = text(x)
        s = quiet(re.sub(PHONE + r'|[\w.+-]+@[\w.-]+\w', '[left out]', t), set())
        notes[n] = x if s == t else [(s, False)]
    return r['id'], (items, notes, issue, old or bool(scanned)) if sum(len(text(i[1])) for i in items) > 400 else None


def main():
    check, rows = '--check' in sys.argv, listed()
    as_pdf()
    if not check:
        wv.read_all()
    L, texts, by = Dockets(rows), {}, collections.defaultdict(list)
    with multiprocessing.Pool() as pool:
        got = dict(pool.imap_unordered(one, rows, 8))
    for r in rows:
        if not got[r['id']]:
            continue
        items, notes, r['issue'], scan = got[r['id']]
        cited, out, page = [], [], 0
        for how, runs, pg in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if pcs:
                out.append(['h', pcs] if how == 'h' else ['p', pcs, pg if pg != page else 0, 1 if how == 'q' else 0])
                page = pg if how != 'h' else page
        foot = [L.mark(n, r['y'], r['id'], cited) for n in notes]
        texts[r['id']] = {'p': out, 'f': [f for f in foot if f], 'cites': list(dict.fromkeys(cited)), 'scan': 3 if scan else 0, 'later': []}
        for c in texts[r['id']]['cites']:
            by[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(bool(r.get('issue')) for r in rows), 'with the issue;', sum(t['scan'] > 0 for t in texts.values()), 'read from pictures;',
          sum(len(t['cites']) for t in texts.values()), 'links between decisions;', sum('["c:' in json.dumps(t['p']) for t in texts.values()), 'link to the General Statutes')
    if check:
        return rows, texts
    if len(rows) < 1500 or len(texts) < .5 * len(rows):
        raise SystemExit('fewer decisions than expected: not publishing')

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    years = collections.defaultdict(list)
    for r in rows:
        years[r['y']].append(r)
    for y, rs in years.items():
        write(f'v/{y}.json', [[r['id'], caption(r), '', y, r['note'], r['url'], [r['kind'] + (f" · Judge {r['judge']}" if r['judge'] else ''), r.get('issue') or ''], [], len(by[r['id']]),
                               1 if r['id'] in texts else 0, r['day'], '', '', cite(r)] for r in rs])
    for k, t in texts.items():
        t['by'] = by[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [caption(r), '', r['y'], cite(r)] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())]})




STATES = r'(?:[A-Z]{2}|North Carolina|South Carolina|Virginia|Georgia|Florida|Tennessee|New York|Texas|Ohio|Maryland|Pennsylvania|New Jersey|California|Illinois)'


def places(x):
    """The spots of a built passage that may still name a private address: a street, a ZIP code or a "lives at 12 ..." that is not a government office's."""
    out = []
    for rx in (STREET, r'\b(?!(?:CR|CRS|DOJ|WL|DHR|OSP|IF|CV|EHR|EO|LX|JD|LEXIS|DEQ|PO) |NC \d{5} [A-Z])' + STATES + r',? \d{5}(?:-\d{4})?\b(?! ?\()',
               r"\b(?:resid(?:es|ed|ing) (?:at|on)|liv(?:es|ed|ing) (?:at|on)|(?:home|residence|mailing) (?:address|at|on|located)|[Pp]ro [Ss]e)\b[^.;]{0,50}?\b(?!(?:19|20)\d\d\b)\d{2,5}[A-Za-z]? (?!" + MONTH + r')[A-Z]'):
        for m in re.finditer(rx, x):
            if not (STATE.search(x[max(0, m.start() - 60):m.end() + 25]) or NOT_HOUSE.search(m.group()) or re.search(r'L\. Ed|St\. Mary', m.group())):
                out.append(m)
    return out


def scan():
    """Lists decisions whose built text may still hold a private address: numbers and places only, never the words, since the job's log is public.
    Stops the job when a decision not yet read by a person is among them."""
    found, folder = [], os.path.join(OUT, 'tx')
    for f in sorted(os.listdir(folder)):
        with open(os.path.join(folder, f), encoding='utf-8') as h:
            paras = [''.join(x if isinstance(x, str) else str(x[-1]) for x in p[1]) for p in json.load(h)['p']]
        for i, x in enumerate(paras):
            found += [f'{f[:-5]}:{i}'] * len(places(x))
            found += [f'{f[:-5]}:{i}'] * len(broken(x, paras[i + 1]) if i + 1 < len(paras) else [])
    with open(os.path.join(OUT, 'names.json'), encoding='utf-8') as h:
        found += [f'{k}:name' for k, v in json.load(h).items() if re.search(STREET + '|' + PHONE + r'|(?:NC|Carolina),? \d{5}|Subscriber', v[0])]
    print(len(found), 'places to look at in', len({x.split(':')[0] for x in found}), 'decisions: an address other than a government office')
    print(' '.join(found))
    with open(os.path.join(ROOT, 'scripts', 'nc_oah_checked.txt'), encoding='utf-8') as h:
        fine = {x.strip() for x in h if x.strip() and x[0] != '#'}
    new = sorted({x.split(':')[0] for x in found} - fine)
    if new:
        raise SystemExit('not uploading: read these decisions, mend quiet() or add them to scripts/nc_oah_checked.txt: ' + ' '.join(new))


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--scan' in sys.argv:
        scan()
    elif '--upload' in sys.argv:
        upload(OUT, 'agency/ncoah/')
    else:
        main()
