"""Opinions of the United States Court of Federal Claims (#/federal-claims, docs/app-federal-claims.js and app-agency-text.js).

    python scripts/federal_claims.py --fetch     # GovInfo's sitemaps, case records (MODS) and PDFs; each PDF is read once and not kept
    python scripts/federal_claims.py --appeals   # the Federal Circuit decisions on this site that review this court's cases
    python scripts/federal_claims.py [--check]   # build the reader files; --check: report only
    python scripts/federal_claims.py --upload    # send them to r2:opinions/claims/ (needs boto3 and the R2_* keys)

Source: GovInfo's USCOURTS collection, court "cofc", 2014 on (U.S. government works, public domain; robots.txt closes only /core/
and /profiles/). The vaccine cases (case type "vv", mostly awards by special masters) are left out. Kept in data/raw/claims/:
    records.json          {package: [last changed, suit code, suit, title, docket, [[part, docket entry, date]]]}
    read/<package>-<part>.json.gz   {p: items, f: footnotes, s: scanned} as build_bia.parse gives them
    appealed.json         {Federal Circuit id: [[this court's dockets], how it ended, [the citations of this court in it]]}
Needs poppler and, for the few opinions filed as pictures, tesseract. .github/workflows/federal-claims.yml runs all of it every week.

Output, data/raw/claims-out/: the files scripts/build_bia.py describes, with an id "<year>-<docket>-<part>" and years in place of
volumes. Rows end with the citation and [subjects]; a text also has ap: [[address, words]] (appeals) and same: [ids] (the case's
other opinions). The subject is the "nature of suit" the plaintiff chose when filing, so a takings question can also come up in a
contract or "other" case: those whose text discusses one at length are marked "Takings > Raised in another kind of case".
"""
import collections, datetime, glob, gzip, html, json, multiprocessing, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

from build_bia import Links, parse, squash, supreme, title, upload
from claims_older import party
from text_check import check as measure

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'claims')
OUT = os.path.join(ROOT, 'data', 'raw', 'claims-out')
OLDER = os.path.join(ROOT, 'data', 'raw', 'claims-older')
GOV = 'https://www.govinfo.gov/'
R2 = 'https://opinions.lexconstitutio.com/circuit/op/cafc/'
CITE = r'(?<![\d-])(\d{1,3})\s*((?:Fed\.\s?Cl\.|Cl\.\s?Ct\.|Ct\.\s?Cl\.|C\.\s?Cls\.)\s*\d{1,4})(?!\d)'
HEAD = re.compile(r'^\s*Case:? \d:\d\d-\w\w-\d+')        # the filing stamp at the top of every page


# ---------------------------------------------------------------- download
def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'legal-research-index/1.0'}), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b''
            if e.code in (401, 403, 429):
                raise SystemExit(f'{url}: refused ({e.code}); stopping')
        except OSError:
            pass
        time.sleep(4 * (k + 1))
    return None


def tag(s, t):
    m = re.search(rf'<{t}>(.*?)</{t}>', s, re.S)
    return squash(html.unescape(m.group(1))) if m else ''


def record(x, changed):
    """A case's MODS record -> its row in records.json"""
    parts = []
    for b in re.split(r'<relatedItem type="constituent"', x)[1:]:
        n = tag(b, 'partNumber')
        if n.isdigit() and '.pdf"' in b:
            parts.append([int(n), tag(b, 'subTitle'), tag(b, 'dateIssued')])
    return [changed, tag(x, 'natureSuitCode'), tag(x, 'natureSuit'), tag(re.split('<relatedItem', x)[0], 'title'), tag(x, 'caseNumber'), parts]


def dump(path, obj):
    with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.tmp', path)


def load(name, default):
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def ocr(path, out):
    """Reads the page pictures with Tesseract into a PDF that has the text under them"""
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', '300', '-gray', path, os.path.join(t, 'p')], check=True, timeout=600)
        with open(os.path.join(t, 'list'), 'w') as f:
            f.write('\n'.join(os.path.join(t, x) for x in sorted(os.listdir(t)) if x.endswith('.pgm')))
        subprocess.run(['tesseract', os.path.join(t, 'list'), out[:-4], '-l', 'eng', 'pdf'], check=True, capture_output=True, timeout=1800, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})


def unread(items):
    """0 for a readable text, else its share of odd words (100 for none)"""
    t = ' '.join(plain(x[1]) for x in items if x[0] != 'row')
    if len(re.findall(r'[\x80-\x9f\ue000-\uf8ff\ufffd]', t)) > 100:      # a font whose letters can't be read
        return 100
    q = measure(t[:20000]) if len(t) > 900 else {'rate': 100}
    return q['rate'] if q['rate'] > 5 else 0


def fetch(limit=330 * 60, court='cofc', least=4000):
    """Only what changed since the last run: a case's record and opinions are read again when GovInfo changed the case. pdf/, if it
    is there, is read before the network. scripts/trade_court.py calls this for its own court."""
    os.makedirs(os.path.join(RAW, 'read'), exist_ok=True)
    end = time.time() + limit
    listed = {}
    for u in re.findall(rf'https://www\.govinfo\.gov/sitemap/USCOURTS/USCOURTS_{court}_\d{{4}}_sitemap\.xml', (get(GOV + 'sitemap/USCOURTS_sitemap_index.xml') or b'').decode()):
        for k, d in re.findall(rf'<loc>[^<]*/(USCOURTS-{court}-[\w-]+)</loc>\s*<lastmod>([^<]+)', (get(u) or b'').decode()):
            if '-vv-' not in k:
                listed[k] = d
    if len(listed) < least:
        raise SystemExit(f'GovInfo lists only {len(listed)} cases: stopping')
    recs, lock, bad = load('records.json', {}), threading.Lock(), []
    want = [k for k in sorted(listed) if recs.get(k, [''])[0] != listed[k]]
    print(len(listed), 'cases listed;', len(want), 'new or changed', flush=True)

    def one(k):
        if time.time() > end:
            return
        x = get(f'{GOV}metadata/pkg/{k}/mods.xml')
        if not x or b'<mods' not in x:
            bad.append(k)
            return
        r, old = record(x.decode('utf-8', 'replace'), listed[k]), {p[0]: p for p in recs.get(k, [0] * 5 + [[]])[5]}
        for p in r[5]:
            q = os.path.join(RAW, 'read', f'{k}-{p[0]}.json.gz')
            if os.path.exists(q) and (k not in recs or old.get(p[0]) == p):
                continue
            local = os.path.join(RAW, 'pdf', f'{k}-{p[0]}.pdf')
            d = open(local, 'rb').read() if os.path.exists(local) else get(f'{GOV}content/pkg/{k}/pdf/{k}-{p[0]}.pdf')
            if not d or d[:4] != b'%PDF':
                bad.append(f'{k}-{p[0]}')
                continue
            with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
                f.write(d)
                f.flush()
                try:
                    items, notes, scan = parse(f.name, 1, False, HEAD)
                    if unread(items):                      # a page image with no text under it, or a poor one
                        with tempfile.TemporaryDirectory() as t:
                            ocr(f.name, os.path.join(t, 'read.pdf'))
                            again = parse(os.path.join(t, 'read.pdf'), 1, False, HEAD)
                        if unread(again[0]) < unread(items):
                            items, notes, scan = again[0], again[1], [1]
                except (subprocess.SubprocessError, OSError, ValueError, IndexError, KeyError) as e:
                    print('  unreadable:', k, p[0], type(e).__name__, e, flush=True)
                    items, notes, scan = [], [], []
            with gzip.open(q + '.tmp', 'wt', encoding='utf-8') as f:
                json.dump({'p': items, 'f': notes, 's': bool(scan)}, f, ensure_ascii=False, separators=(',', ':'))
            os.replace(q + '.tmp', q)
        with lock:
            recs[k] = r
            if len(recs) % 200 == 0:
                dump(os.path.join(RAW, 'records.json'), recs)
                print(len(recs), 'cases', flush=True)
    with ThreadPoolExecutor(int(os.environ.get('WORKERS', 4))) as ex:
        list(ex.map(one, want))
    for k in [k for k in recs if k not in listed]:
        print('  no longer listed:', k)
        del recs[k]
    dump(os.path.join(RAW, 'records.json'), recs)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())
    print(len(recs), 'cases;', len(bad), 'failed', bad[:10])
    if len(bad) > 40:
        raise SystemExit('too many failures')


def circuit(since='2010'):
    """The Federal Circuit's decisions on this site since then with the United States as a party."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'docs', 'data', 'circuit-index', 'cafc-[12]*.js'))):
        if p[-7:-3] < since:
            continue
        with open(p, encoding='utf-8') as f:
            s = f.read()
        out += [r for r in json.loads(s[s.index('=[') + 1:].rstrip().rstrip(';')) if re.search(r'United States|\bU\. ?S\.|\bUSA?\b', r['n'])]
    return out


END = re.compile(r'\b(AFFIRMED|REVERSED|VACATED|DISMISSED|REMANDED)\b')


def appeals(court=r'Court\s+of\s+Federal\s+Claims', rep=r'(?<![\d-])(\d{1,3})\s*(Fed\.\s?Cl\.)\s*(\d{1,4})(?!\d)', since='2010'):
    """What each of those decisions says it reviews ("Appeal from the United States Court of Federal Claims in No. 1:18-cv-00178-PEC")
    and the ending printed in capitals after its last paragraph."""
    got = load('appealed.json', {})
    todo = [r for r in circuit(since) if str(r['i']) not in got]

    def one(r):
        d = get(f"{R2}{r['d'][:4]}/{r['i']}.js")
        if not d:
            return None
        s = (gzip.decompress(d) if d[:2] == b'\x1f\x8b' else d).decode('utf-8')
        s = s[s.index(']=') + 2:].rstrip().rstrip(';')
        ops = json.loads(s)['ops']
        text = [p[0] for p in ops[0]['p']] if ops else []
        m = re.search(court + r'\s+in\s+(?:[Cc]ase\s+)?[Nn]os?\.\s*([^·]{5,900}?)(?:,?\s+(?:Senior |Chief )*Judge|$)', ' '.join(text[:14]))
        dk = sorted({f'{int(a):02d}-{int(b)}' for a, b in re.findall(r'\b(\d\d)-[a-z]{2}-(\d{1,5})', m.group(1), re.I)}) if m else []
        loud = [t for t in text[-12:] if t.upper() == t and re.search('[A-Z]{3}', t) and len(t) < 160 and not re.search(r'\bCOSTS?\b', t)]
        how = ' '.join(loud) if any(END.search(t) for t in loud) and len(loud) < 4 else ''
        k = END.search(how)
        whole = ' '.join(text)
        below = sorted({squash(f'{a} {b} {c}') for a, b, c in re.findall(rep, whole)}) if re.search(court, whole[:5000]) else []
        return str(r['i']), [dk, squash(how[k.start():].split('APPENDIX')[0].replace('·', ' ')).rstrip('.') if k else '', below]
    with ThreadPoolExecutor(8) as ex:
        for x in ex.map(one, todo):
            if x:
                got[x[0]] = x[1]
    dump(os.path.join(RAW, 'appealed.json'), got)
    print(len(todo), 'Federal Circuit decisions read;', sum(bool(v[0]) for v in got.values()), 'review this court')


# ---------------------------------------------------------------- the record
def subject(code, name):
    """The court's nature-of-suit codes, in plain groups"""
    n = int(code) if code.isdigit() else 0
    name = squash(re.sub(r'\((?:CDA|COFC)\)', '', name))
    after = name.split(' - ', 1)[1] if ' - ' in name else name
    if 509 <= n <= 514:
        return 'Takings › ' + {510: 'Personal property', 511: 'Failed savings institutions', 512: 'Land and other real property', 513: 'Rails to trails'}.get(n, 'Other')
    if n in (138, 140):
        return 'Bid protests › ' + ('Before the award' if n == 138 else 'After the award')
    if 100 <= n < 200:
        return 'Contracts › ' + ({'Contract': 'Other', '': 'Other'}.get(after, after))
    if 200 <= n < 300:
        return 'Tax › ' + {'Income, Individual': 'Individual income', 'Income, Corporate': 'Corporate income'}.get(after, re.sub(r'\s*\d+:\d+.*', '', after).rstrip('; ') or 'Other')
    if 300 <= n < 340:
        return 'Civilian pay › ' + (after or 'Other')
    if 340 <= n < 400:
        return 'Military pay › ' + (after or 'Other')
    return {504: 'Tribal claims', 508: 'Patents and copyright › Patents', 502: 'Patents and copyright › Copyright', 515: 'Unjust conviction',
            536: 'Spent nuclear fuel'}.get(n, 'Other claims')


NOISE = [r'\*+[^*]*(?:POST|DOCKET)[^*]*\*+\.?', r'^\W*(?:[Rr][Ee]-?)?(?:DOCKETED|[Dd]ocketed) (?:FOR|for) [A-Za-z ’\']*?(?:WEBSITE|PURPOSES|PUBLICATION|[Ww]ebsite|[Pp]urposes|[Pp]ublication)\W*',
         r'\(?\bService (?:on|to) parties\b[^.()]*[.)]*', r'\bCopy (?:to|served on) parties\b\.?', r'\((?:Main Document|Attachment)[^()]*(?:\([^()]*\)[^()]*)*\)',
         r'\bModified (?:on|in)\b.*$', r'\((?:Plaintiff|Pro se)[^()]*(?:served|mail)[^()]*(?:\([^()]*\)[^()]*)*\)', r'\([a-z]{2,4}\d{0,2}\)', r'\((?!USA|LLC|CDA)[A-Z]{2,3}\d{0,2}\)(?=\W*$)', r'\[Entry re-?docketed[^\]]*\]?', r'\b(?:The )?Clerk is directed to enter judgment\b[^.]*\.?',
         r'\bSigned by\b.*?(?:Judge|Master)\s+(?:[A-Z][\w’\'-]+\.?,? ?|[A-Z]\. ?){1,5}(?:Jr\.|III|II)?\.?', r'\bNo redactions (?:were )?(?:requested|proposed)[^.]*\.?']


def entry(s):
    """A docket entry -> (reported, the judge, what the opinion did)"""
    m = re.search(r'Signed by\s+((?:(?:Chief|Senior|Special)\s+)*(?:Judge|Master))\s+((?:[A-Z][a-z]?\.\s*|[A-Z][\w’\'-]+\s*,?\s*(?:(?=Jr)|(?<!,)|(?=III))){1,5}(?:Jr\.?|III|II)?)', s)
    judge = squash(m.group(2)).strip(' ,') if m else ''
    judge = re.sub(r'(?<=[a-z]{2})\.$', '', judge) if not judge.endswith('Jr.') else judge
    rep = 0 if re.search(r'\bUN-?(?:REPORTED|PUBLISHED)\b', s, re.I) else 1 if re.search(r'\b(?:REPORTED|PUBLISHED)\b', s, re.I) else None
    for x in NOISE:
        s = re.sub(x, ' ', s)
    s = squash(re.sub(LOUD, lambda w: w.group().lower(), s))
    s = re.sub(r'\b(cross-?)?motion(?= (?:to|for) [A-Z])', lambda m: 'Cross-Motion' if m.group(1) else 'Motion', s)
    m = ACTION.search(s)                                   # only what the court did; the rest is the clerk's bookkeeping
    if not m:
        return rep, judge, ''
    s = re.split(r'(?<!\b[A-Z])(?<!\bv)(?<!\bNo)(?<!\bNos)(?<!\bInc)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)(?<!\bJr)(?<!\bCorp)(?<!\bCo)\.\s*(?=[^a-z\s]|$)|\[|\*|;?\s*(?:U\.S\. )?Certified|\b(?:Joint )?Status Report\b|(?i:\bno costs\b|\bthe clerk\b)', s[m.start():])[0]
    s = re.sub(r'(?<=[a-z,] )\[?\d{1,3}\]?(?:, (?:and )?\d{1,3})* (?=[A-Z][a-z]|[a-z]+[\'’]s? |the |MOTION|motion|cross-motion|initial)', '', s)   # "granting 41 Motion": the motion's docket number
    out = []
    for x in re.split(r'\s*;\s*(?:and\s+)?', s):
        x = re.sub(r'(?: (?:and|of|to|for|the|by|as))+$', '', squash(x).strip(' ;,.*-'))
        if x and x.lower() not in [y.lower() for y in out]:
            out.append(x)
    s = '; '.join(out)
    if s.count('(') != s.count(')') or len(s) > 600:
        s = s.rsplit(';', 1)[0] if ';' in s else ''
    return rep, judge, s[:1].upper() + s[1:] if len(s.split()) > 2 and '; ' not in s[-3:] else ''


ACTION = re.compile(r'\b(?:(?:grant|deny|dismiss|approv|award|stay|vacat|adopt|overrul|sustain|deferr|certify|remand|transferr|lift|reconsider|revers|enter(?=ing (?:judgment|partial))|find|direct|sett(?=ing aside))ing|(?:grant|deni|dismiss|stay|vacat|remand|transferr)ed)\b', re.I)
# words the clerk types in capitals; any other word in capitals may be a name and stays
LOUD = (r'\b(?:GRANT(?:S|ED|ING)?|DEN(?:Y|IES|IED|YING)|DISMISS(?:ES|ED|ING)?|MEMORANDUM|OPINIONS?|ORDERS?|ORDERING|AND|OR|THE|FOR|OF|TO|IN|ON|BY|AS|WITH|FROM|PARTS?|MOTIONS?|CROSS|JUDGMENT|SUMMARY|PARTIAL|MOOT|'
        r'PUBLIC|VERSION|REDACTED|REISSUED|REISSUING|AMENDED|CORRECTED|FINAL|TRIAL|POST|ADMINISTRATIVE|RECORD|COURT|DIRECTING|DIRECTED|DIRECTS|AWARDING|FINDING|FINDS|STAYING|STAY|CASE|WITHOUT|PREJUDICE|SEALED|UNSEALED|'
        r'COMPLAINT|CLAIMS?|RECONSIDERATION|PRELIMINARY|INJUNCTION|PLAINTIFFS?|DEFENDANT|TRANSFER|TRANSFERRING|COMPEL|DISCOVERY|LEAVE|FILE|RULING|RE|IS|ARE|ATTORNEY|FEES|COSTS|REMAND(?:ED|ING)?|VACAT(?:ED|ING)|DECISION|BENCH)\b')
SMALL = r'\b(Of|And|The|For|In|On|By|To|At|A|An|Et|Al)\b'


MANDATE = re.compile(r'\b((?:(?:AFFIRMED|REVERSED|VACATED|REMANDED|DISMISSED)(?:[ -]IN[ -]PART)?,?(?: AND)? ?)+)[^*;]{0,60}?\bMANDATE\b,?\s*(?:(?:DATED|OF|ISSUED|ON)\s*)*([A-Z][A-Za-z]+ \d{1,2}, ?\d{4}|\d{1,2}/\d{1,2}/\d{4})?', re.I)


# district judges whose orders came along with a case transferred from their court
ELSEWHERE = {'James E. Boasberg', 'Tanya S. Chutkan', 'Stephanie A. Gallagher', 'Robert Pitman', 'Michael R. Barrett', 'Edmund A. Sargus', 'Sarah S. Vance', 'John M. Facciola'}


def undone(s):
    """The clerk's note on an opinion the Federal Circuit has since ruled on -> (what it did, the mandate's date)"""
    m = MANDATE.search(s)
    return (squash(m.group(1)).rstrip(' ,').lower(), (m.group(2) or '').title()) if m else None


def named(raw, texts):
    """"ALBERT et al v. USA" -> "Albert v. United States", in the capitals the opinion's own text uses for the name if it does."""
    one = squash(re.sub(r'\s*,?\s*\bet al\b\.?', '', re.split(r'\s+v\.?\s+', raw, maxsplit=1)[0], flags=re.I)).strip(' ,')
    if one.isupper() or one == one.upper():
        rx = re.sub(r"\\?[ ,.'’]+", lambda m: r"[ ,.'’]+", re.escape(one.replace(',', ' ').replace('.', ' ').strip()).replace(r'\ ', ' '))
        seen = collections.Counter(m.group() for m in (x for t in texts for x in re.finditer(r'\b' + rx + r'\b\.?', t, re.I)) if not m.group().isupper() and m.group()[0].isupper() and sum(w[0].islower() and w not in ('of', 'and', 'the', 'for', 'in', 'on', 'de', 'la', 'by', 'to', 'at', 'd/b/a') for w in m.group().split()) == 0)
        if seen:
            got = squash(seen.most_common(1)[0][0])
            one = got if one.endswith('.') or not re.search(r'[a-z]{4}\.$', got) else got[:-1]
        else:
            short = {w for w in re.findall(r'\b[A-Z]{2,5}\b', one) if sum(len(re.findall(rf'\b{w}\b', t)) for t in texts) > 2 and not any(re.search(rf'\b{w.title()}\b', t) for t in texts)}
            one = title(one)
            one = re.sub(r'\b[A-Z][a-z]{1,4}\b', lambda m: m.group().upper() if m.group().upper() in short - {'INC', 'CORP', 'CO', 'LTD', 'AND', 'THE', 'OF', 'FOR'} else m.group(), one)
            one = one[:1] + re.sub(SMALL, lambda m: m.group().lower(), one[1:])
            one = re.sub(r'\b(Llc|Llp|Lp|Pllc|Usa|Jv|Pc)\b', lambda m: m.group().upper(), one)
    one = re.sub(r'\b(Inc|Corp|Co|Ltd|Jr)$', r'\1.', one)
    one = re.sub(r'^(.*?),? \(the\)$', r'The \1', one, flags=re.I)
    two = re.split(r'\s+v\.?\s+', raw, maxsplit=1)
    if len(two) < 2:
        return one
    return one + ' v. ' + ('United States' if re.fullmatch(r'(?:THE )?(?:USA|UNITED STATES|U\.S\.)(?: OF AMERICA)?(?:,? et al\.?)?', two[1].strip(), re.I) else title(two[1].strip()))


# ---------------------------------------------------------------- the text
START = re.compile(r'^\W*(?:[A-Z][A-Za-z’\'-]*[ ,:;/&()\d–-]+){0,14}(?:OPINION|ORDER|DECISION|RULING|FINDINGS)\b', re.S)
COUNSEL = re.compile(r'\bfor (?:the )?(?:plaintiff|defendant|intervenor|protest|petitioner|respondent|movant|amic|United States)|, (?:appearing |proceeding )?pro se\b|\b[Oo]f [Cc]ounsel|Department of Justice', re.I)


def plain(runs):
    return squash(''.join(r[0] for r in runs))


HANGS = re.compile(r'(?<!\w)(?:the|an?|of|to|and|or|by|in|on|as|for|with|that|from|its|their|is|are|was|were|at|this|which)$')     # a sentence that goes on


TITLE = re.compile(r'(?:^|(?<=[a-z\d)”][.”)] )|(?<=[a-z]\.\) ))(?:[IVX]{1,4}|[A-H]|\d)\. (?!Cir|Cl\b|Supp|App)(?:[A-Z][\w’\'“”-]*|of|the|and|to|a|an|for|in|on|by|under|or|with|is|are|not|was|from|as|at|that|its|’s|&|,|[a-z]{4,}|\d{4})(?:,? (?:[“(]?[A-Z][\w’\'“”)-]*|[a-z][a-z’-]*|§|\d[\d().a-z]*|&)){0,18}$')


def joined(items):
    """A short first line can pass for a centred heading, and a quotation or a page can break a sentence: put the paragraph together."""
    out = []
    for kind, runs, page in items:
        if kind != 'row':
            t = plain(runs)
            if re.fullmatch(r'\W*(?:AUTHENTICATED\W*)?(?:U\.?S\.? GOVERNMENT\W*)?(?:INFORMATION\W*)?(?:GPO)?\W*', t):     # the seal on a page picture
                continue
            long = re.findall(r"[A-Za-z][a-z'’]{3,}", t)
            if kind == 'h' and len(long) > 4 and sum(w[0].islower() for w in long) > 0.6 * len(long) or kind == 'h' and len(t) > 40 and HANGS.search(t) and re.search(r'[a-z]{3} [a-z]{2}', t):
                kind = 'p'
            if out and out[-1][0] == 'h' and kind in 'pq' and re.match(r'[a-z(]', t) and len(plain(out[-1][1])) > 40 and not plain(out[-1][1]).isupper():
                out[-1][0] = 'p'
                out[-1][1] += [[' ', False]] + runs
                continue
            if out and out[-1][0] in 'pq' and kind in 'pq' and (re.search(r'[a-z,]$', plain(out[-1][1])) and re.match(r'[a-z(]', t) or HANGS.search(plain(out[-1][1]))):
                out[-1][1] += [[' ', False]] + runs
                continue
        out.append([kind, list(runs), page])
    done = []
    for kind, runs, page in out:                            # "... grants the motion. I. Background": the next heading, set at the margin
        t = plain(runs) if kind in 'pq' else ''
        if TITLE.match(t):
            kind = 'h'
        m = TITLE.search(runs[-1][0].rstrip()) if t and kind != 'h' else None
        if m and m.start():
            done += [[kind, runs[:-1] + [[runs[-1][0][:m.start()], runs[-1][1]]], page], ['h', [[m.group(), False]], page]]
        else:
            done.append([kind, runs, page])
    return done


def body(items):
    """Leaves out the caption (the page shows the parties, docket and date above the text) but keeps the lawyers. The text starts at
    the heading OPINION or ORDER, or else at the judge's name."""
    at = None
    for i, (kind, runs, page) in enumerate(items[:90]):
        if page > 3:
            break
        if kind == 'row':
            continue
        t = plain(runs)
        loud = re.sub(r'[^A-Za-z]', '', t)
        if len(t) < 260 and START.match(t) and sum(c.isupper() for c in loud) > 0.7 * len(loud) and not re.search(r'Court of Federal Claims|\bv\.|Filed|Plaintiff', t):
            at = i
            break
        if len(t) < 90 and re.match(r'^[A-Z][\w’\'. -]{2,40},\s*(?:Chief |Senior )?Judge\b', t):
            at = i
            break
        if len(t) > 420 and re.search(r'[a-z]{3}\. [A-Z]', t) and not COUNSEL.search(t):
            at = i
            while at and items[at][0] != 'row' and not re.match(r'[A-Z0-9“"]', plain(items[at][1])):   # the paragraph began higher up
                at -= 1
            break
    if at is None:
        return joined(items), False
    out = []
    for kind, runs, page in items[:at]:
        if kind == 'row':
            continue
        t = plain(runs)
        t = squash(re.split(r'[_*]{6,}|(?:Defendant|Plaintiffs?)(?:-Intervenor)?s?\.\s*[)*|]*\s*(?=[A-Z][a-z]+ )', t)[-1]).strip('_*)| ')
        if COUNSEL.search(t) and len(t) > 30 and '*' not in t and t.count(')') < 6:
            out.append(['c', [[t, False]], page])
    return out + joined(items[at:]), True


TAKING = re.compile(r'\b(?:just compensation|[Tt]akings? (?:[Cc]lause|claims?|cases?|liability)|(?:regulatory|physical|categorical|per se|temporary|permanent|Fifth Amendment) takings?|inverse condemnation)\b')


class Own(Links):
    """Only a citation to an opinion's first page is linked: a page in between may belong to an opinion that isn't here."""
    def place(self, v, p):
        return self.dec(volume(v, p), int(re.search(r'(\d+)$', p).group(1)), True)


def volume(v, series):
    """One number for a volume of any of the court's three reporters"""
    return int(v) + (0 if series[0] == 'F' else 1000 if re.match(r'Cl', series) else 2000)


KEPT = {5: 1970, 10: 1960, 26: 1955, 28: 1950, 37: 1965, 42: 1970}      # titles whose section numbers have held since then


def finish_older(year):
    """Writes the texts of a year before 2014 -> {id: the opinions it cites}, [those too garbled to show]"""
    with open(os.path.join(OLDER, 't', year + '.json'), encoding='utf-8') as f:
        T = json.load(f)
    L, y, got, poor = _L[0], int(year), {}, []
    for k, t in T.items():
        full = ' '.join(plain(x[1]) for x in t['p'])
        if measure(full[:20000])['rate'] > 7:
            poor.append(k)
            continue
        cited, out, last = [], [], 0

        def mark(runs):
            return [p[1] if p[0].startswith('c:') and y < KEPT.get(int(p[0][2:].split('/')[0]), 1995) else p for p in L.mark(runs, y, k, cited)]
        for kind, runs, page in t['p']:
            pcs = mark(runs)
            if pcs:
                out.append(['h', pcs] if kind == 'h' else ['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
                last = page if kind != 'h' else last
        got[k] = list(dict.fromkeys(cited))
        write(f'tx/{k}.json', {'p': out, 'f': [n for n in map(mark, t['f']) if n], 'cites': got[k], 'scan': 4})
    return got, poor


def write(name, obj):
    p = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def complete(a):
    """Adds to an opinion's file what the others say of it"""
    key, more = a
    p = os.path.join(OUT, 'tx', key + '.json')
    with open(p, encoding='utf-8') as f:
        t = json.load(f)
    t.update(more)
    write(f'tx/{key}.json', t)


_L = []


def finish(a):
    """One opinion's text for the reader, or None when there is none fit to read (the page then leads to the PDF)"""
    key, year, T, items, full = a
    if len(full) < 400:
        return None
    q = measure(full[:15000] + ' ' + full[-5000:] if len(full) > 24000 else full)
    poor = q['rate'] if T['s'] or q['verdict'] != 'ok' else 0
    if poor > 7:
        return None
    L, cited, out, last = _L[0], [], [], 0
    for kind, runs, page in items:
        if kind == 'row':
            out.append(['row', runs])
            continue
        pcs = L.mark([[re.sub(r'_{5,}', ' ', t), i] for t, i in runs], year, key, cited)
        if pcs:
            out.append(['h', pcs] if kind == 'h' else ['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
            last = page if kind != 'h' else last
    notes = [L.mark(n, year, key, cited) for n in T['f']]
    return {'p': out, 'f': [n for n in notes if n], 'cites': list(dict.fromkeys(cited)), 'scan': 1 if T['s'] or poor > 2.5 else 0}


def main():
    check = '--check' in sys.argv
    recs, ap = load('records.json', {}), load('appealed.json', {})
    with open(os.path.join(OLDER, 'rows.json'), encoding='utf-8') as f:
        before = [dict(zip(('id', 'name', 'by', 'day', 'dk', 'cites', 'sub'), r)) for r in json.load(f)]
    with open(os.path.join(OLDER, 'cites.json'), encoding='utf-8') as f:
        cites = json.load(f)
    rows, none, away = [], [], 0
    for k, (_, code, suit, name, docket, parts) in sorted(recs.items()):
        m = re.match(r'\d+:(\d\d)-([a-z]+)-(\d+)', docket)
        if not m:
            continue
        dk = f'{m.group(1)}-{int(m.group(3))}'
        for n, sub, date in parts:
            rep, judge, did = entry(sub)
            if judge in ELSEWHERE or re.search(r'\bTransferred from\b', sub, re.I) and 'REPORTED' not in sub:
                away += 1                                     # another court's order, filed before the case came here
                continue
            p = os.path.join(RAW, 'read', f'{k}-{n}.json.gz')
            T = {'p': [], 'f': [], 's': False}
            if os.path.exists(p):
                with gzip.open(p, 'rt', encoding='utf-8') as f:
                    T = json.load(f)
            rows.append({'id': f'{date[:4]}-{dk}-{n}', 'y': int(date[:4]), 'day': date, 'dk': dk, 'rep': rep, 'by': judge, 'did': did, 'after': undone(sub), 'raw': name, 'T': T,
                         'url': f'{GOV}content/pkg/{k}/pdf/{k}-{n}.pdf', 'sub': [subject(code, suit)], 'cite': cites.get(f'{dk}|{date}', '')})
    rows.sort(key=lambda r: (r['day'], r['dk'], r['id']))
    judges = collections.Counter(r['by'] for r in rows)
    known = [j for j, n in judges.items() if n > 7 and ' ' in j]
    for r in rows:                                          # an entry cut off in the judge's name
        if r['by'] and r['by'] not in known:
            full = [j for j in known if j.startswith(r['by']) or r['by'].startswith(j) or j.split()[0::len(j.split()) - 1] == r['by'].split()]
            r['by'] = full[0] if len(full) == 1 else r['by'] if len(r['by'].split()) > 1 else ''
    if len({r['id'] for r in rows}) != len(rows):
        raise SystemExit('two opinions share an id')
    for r in rows:
        m = re.match(r'(\d+) Fed\. Cl\. (\d+)$', r['cite'])
        r['v'], r['p'] = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    for r in before:
        m = re.match(r'(\d+) (\D+) (\d+)$', r['cites'][0])
        r['v'], r['p'] = (volume(m.group(1), m.group(2)), int(m.group(3))) if m else (0, 0)
        r.update(y=int(r['day'][:4]), show=r['cites'][0] or r['cites'][1] or 'No. ' + r['dk'], did='', after=None, rep=None)
    pages = collections.Counter((r['v'], r['p']) for r in rows + before)       # two short decisions can start on one page
    L = Own([r for r in rows + before if r['v'] and pages[r['v'], r['p']] == 1], supreme(), CITE, 2013)
    texts, by, scans, uncut = {}, collections.defaultdict(list), 0, 0
    case = collections.defaultdict(list)
    for r in rows:
        case[r['dk']].append(r)
    for r in rows:
        r['items'], r['cut'] = body(r['T']['p'])
        r['full'] = ' '.join(plain(x[1]) if x[0] != 'row' else ' '.join(x[1]) for x in r['items'])
    for rs in case.values():                               # one name for the whole case
        name = named(rs[0]['raw'], [r['full'] for r in rs])
        for r in rs:
            r['name'] = name
    _L.append(L)
    with multiprocessing.get_context('fork').Pool() as pool:
        for r, t, cut in zip(rows, pool.imap(finish, [(r['id'], r['y'], r['T'], r['items'], r['full']) for r in rows], 20), [r['cut'] for r in rows]):
            full = r['full']
            for k in ('T', 'items', 'cut', 'full'):
                del r[k]
            if not t:
                none.append(r['id'])
                continue
            uncut += not cut
            scans += t['scan']
            if not r['sub'][0].startswith('Takings') and len(TAKING.findall(full)) >= 12:
                r['sub'].append('Takings › Raised in another kind of case')
            texts[r['id']] = t
            for c in t['cites']:
                by[c].append(r['id'])
        shutil.rmtree(os.path.join(OUT, 'tx'), ignore_errors=True)
        got = {}
        for g, poor in pool.imap_unordered(finish_older, sorted({r['id'][:4] for r in before}, reverse=True)):
            got.update(g)
            none += poor
    for r in before:
        for c in got.get(r['id'], []):
            by[c].append(r['id'])
    days = {r['id']: r['day'] for r in rows + before}
    for c in by:
        by[c].sort(key=lambda k: days[k])
    # a case's other opinions: the same docket and the same first party
    group = collections.defaultdict(list)
    for r in before + rows:
        for d in set(re.findall(r'\b(?:\d{1,3}-\d{1,4}|\d{4,6}|[A-Z]-\d{1,4})', r['dk'])):
            group['-'.join(str(int(x)) if x.isdigit() else x for x in d.split('-')), party(r['name'])].append(r)
    same = collections.defaultdict(set)
    for rs in group.values():
        for r in rs:
            same[r['id']].update(x['id'] for x in rs if x is not r and abs(x['y'] - r['y']) < 25)
    up, starts = collections.defaultdict(list), collections.defaultdict(list)
    for r in before + rows:
        if r['v']:
            starts[r['show'] if 'cites' in r else r['cite']].append(r)
    for c in sorted(circuit(), key=lambda c: c['d']):
        dks, how, below = ap.get(str(c['i']), [[], '', []])
        x = [f"#/circuit/cafc/{c['d'][:4]}/{c['i']}", c['n'], c['c'], c['d'], how.capitalize()]
        for d in dks:
            up[d].append(x)
        for r in (r for b in below for r in starts[b]):       # the same party, and a citation of the opinion it appealed from
            if party(r['name']) == party(c['n']) and 0 <= int(c['d'][:4]) - r['y'] < 4 and r['day'] < c['d'] and r['dk'] not in dks:
                up[r['id']].append(x)
    print(len(rows), 'opinions in', len(case), 'cases;', len(texts), 'with text,', scans, 'of them scans;', len(none), 'without;', uncut, 'with the caption left in;',
          sum(r['rep'] is None for r in rows), 'not marked reported or unreported;', sum(not r['by'] for r in rows), 'without a judge;', sum(bool(r['v']) for r in rows), 'with a reporter citation;',
          sum(len(t['cites']) for t in texts.values()), 'links between opinions;', sum(d in up for d in case), 'cases with an appeal here;', sum(bool(r['after']) for r in rows), 'marked reversed, vacated or affirmed by the clerk;', away, 'orders of other courts left out')
    print(len(before), 'older opinions;', len(got), 'with text;', sum(map(len, got.values())), 'links from them;', sum(r['id'] in up for r in before), 'with an appeal here;', sum(map(bool, same.values())), 'with others in the same case')
    print(collections.Counter(s for r in rows + before for s in r['sub'] if s.startswith('Takings')))
    if check:
        return rows, texts, none
    if len(rows) < 5700 or len(texts) < 0.93 * len(rows) or len(before) < 22000 or len(got) < 0.98 * len(before):
        raise SystemExit('fewer opinions than expected: not publishing')

    kind = {1: 'Reported', 0: 'Unreported', None: ''}
    years, order = collections.defaultdict(list), []
    for r in rows:
        years[r['y']].append(r)
        r['show'] = r['cite'] or 'No. ' + r['dk']
        order += r['sub']
    for r in before:
        years[r['y']].append(r)
        order += r['sub']
    whole = []
    for y, rs in sorted(years.items()):                      # an older opinion's address on CourtListener follows from its id
        rs.sort(key=lambda r: (r['day'], r['id']))
        whole.append([[r['id'], r['name'], r['by'], y, r['dk'], r.get('url', ''), [r['did']] if r['did'] else [], [[r['after'][0], '']] if r['after'] else [], len(by[r['id']]), 1 if r['id'] in texts or r['id'] in got else 0,
                       r['day'], r['cites'][1] if 'cites' in r and r['cites'][0] else kind[r['rep']], '', r['show'], r['sub']] for r in rs])
        write(f'v/{y}.json', whole[-1])
    write('v/all.json', [r for rs in whole for r in rs])
    names = {r['id']: [r['name'], r['by'], r['day'], r['show'], ''] for r in rows + before}

    def ties(r, cited):
        kin = sorted(same[r['id']] | {x['id'] for x in case.get(r['dk'], []) if x['id'] != r['id']}, key=lambda k: (days[k], k))
        return {'by': by[r['id']], 'ap': up.get(r['id'], []) + (up.get(r['dk'], []) if 'cites' not in r or r['y'] > 2005 else []), 'same': kin, 'n': {k: names[k] for k in [*by[r['id']], *cited, *kin]}}
    for r in rows:
        t = texts.get(r['id'])
        if t:
            if r['after']:
                t['later'] = [f"{r['after'][0].capitalize()} by the Federal Circuit" + (f", mandate of {r['after'][1]}" if r['after'][1] else '')]
            t.update(ties(r, t['cites']))
            write(f"tx/{r['id']}.json", t)
    with multiprocessing.get_context('fork').Pool() as pool:
        for _ in pool.imap_unordered(complete, ((r['id'], ties(r, got[r['id']])) for r in before if r['id'] in got), 100):
            pass
    write('names.json', names)
    n = collections.Counter(order)
    first = ['Takings', 'Bid protests', 'Contracts', 'Tax', 'Military pay', 'Civilian pay', 'Tribal claims', 'Patents and copyright', 'Unjust conviction', 'Spent nuclear fuel', 'Other claims']
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows) + len(before), 'texts': len(texts) + len(got), 'all': 1, 'vols': [[y, len(rs), y, y] for y, rs in sorted(years.items())],
                             'subjects': sorted(n, key=lambda s: (first.index(s.split(' › ')[0]), s.endswith('Other'), 'another kind' in s, -n[s])),
                             'takings': sum(any(s.startswith('Takings') for s in r['sub']) for r in rows + before)})


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--appeals' in sys.argv:
        appeals()
    elif '--upload' in sys.argv:
        upload(OUT, 'claims/')
    else:
        main()
