"""Decisions of the Foreign Intelligence Surveillance Court and its Court of Review (#/fisa-court, docs/app-agency-text.js).

    python scripts/fisa_court.py --fetch     # the court's list of public filings, then the PDFs of its orders and opinions
    python scripts/fisa_court.py --read      # the page pictures read with Tesseract -> data/raw/fisa/tsv/
    python scripts/fisa_court.py [--check]   # -> site-data/fisa/, which the site reads from R2 after a push; --check: report only
    python scripts/fisa_court.py --scan      # what a person must read before publishing -> data/raw/fisa/scan.tsv

Sources (U.S. government works, public domain): https://www.fisc.uscourts.gov/public-filings, whose robots.txt allows reading with ten
seconds between requests (--fetch waits 30 and downloads a file once), eff.org for the government's release of the October 2011 opinion, and CourtListener's bulk data for the decisions the reporters
printed (data/raw/statecourts/cl/{fisc,fiscr} from "State courts build", extract only, courts fisc,fiscr). Opinions on Section 702 that the
intelligence agencies release on their own sites are not here: those sites refuse automated readers.

KEEP names the filings that are shown, each with its judge as signed. Orders that only set or extend a deadline, motions and second
copies are left out. --fetch names the orders and opinions posted after SEEN, the day the list was last gone through: read them, add them.

Every PDF is read afresh from its page pictures, since the text under many is poor or missing. bars() finds the blocks with which the
government covered classified words before Tesseract sees the page, and BAR stands for them in the text. rule() finds the line above the
footnotes. The caption, the stamps and the classification marks at the head and foot of a page are left out. Needs poppler, tesseract,
numpy and Pillow for --read alone.
"""
import collections, glob, gzip, html, itertools, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request

from build_bia import Links, squash, supreme
from text_check import check as measure, known

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'fisa')
CL = os.path.join(ROOT, 'data', 'raw', 'statecourts', 'cl')
OUT = os.path.join(ROOT, 'site-data', 'fisa')
SITE = 'https://www.fisc.uscourts.gov'
BAR = '█████'
SMALL = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')

THINGS = 'In re Application of the FBI for an Order Requiring the Production of Tangible Things'
BULK = 'In re Opinions & Orders of This Court Addressing Bulk Collection of Data Under the Foreign Intelligence Surveillance Act'
NOVEL = 'In re Opinions & Orders of This Court Containing Novel or Significant Interpretations of Law'
S215 = 'In re Orders of This Court Interpreting Section 215 of the Patriot Act'
YAHOO = 'In re Directives Pursuant to Section 105B of the Foreign Intelligence Surveillance Act'
FBI = 'In re Accuracy Concerns Regarding FBI Matters Submitted to the FISC'
PAGE = 'In re Carter W. Page, a U.S. Person'
PHONE, PUBLIC, ACC, PEN, S702 = 'Bulk telephone records (Section 215)', 'Public access to court records', 'Accuracy of applications', 'Pen registers', 'Section 702'
AGG = 'In re Motion for Declaratory Judgment of a First Amendment Right to Publish Aggregate Information About FISA Orders'
DIRECT, WALL = 'Directives to providers', 'Sharing with criminal investigators'

# filing: (case, judge as signed, what it is, subject). The name of the filing is the end of its address on the court's site.
KEEP = {
    'october-2011': ('In re DNI/AG 702(g) Certifications', 'John D. Bates', 'Memorandum opinion on “upstream” collection', S702),
    'opinion-and-order': ('In re Motion for Consent to Disclosure of Court Records', 'Reggie B. Walton', 'Opinion and order', PUBLIC),
    'order-july-15-2013': (YAHOO, 'Reggie B. Walton', 'Order for a declassification review', DIRECT),
    'amended-memorandum-opinion-and-primary-order': (THINGS, 'Claire V. Eagan', 'Amended memorandum opinion and primary order', PHONE),
    'opinion-and-order-2': (S215, 'F. Dennis Saylor IV', 'Opinion and order', PUBLIC),
    'order-october-9-2013': (THINGS, 'Mary A. McLaughlin', 'Order on a letter from the Center for National Security Studies', PHONE),
    'memorandum-and-primary-order': (THINGS, 'Mary A. McLaughlin', 'Memorandum and primary order', PHONE),
    'order-october-22-2013': (YAHOO, 'Reggie B. Walton', 'Order on access to documents before publication', DIRECT),
    'order-1': (S215, 'F. Dennis Saylor IV', 'Order to explain the withholding of an opinion', PUBLIC),
    'memorandum-opinion-and-order': (THINGS, 'Mary A. McLaughlin', 'Memorandum opinion and order on friend-of-the-court briefs', PHONE),
    'primary-order-january-3-2014': (THINGS, 'Thomas F. Hogan', 'Primary order', PHONE),
    'order-granting-governments-motion-amend': (THINGS, 'Reggie B. Walton', 'Order granting the government’s motion to amend the primary order', PHONE),
    'opinion-and-order-0': (THINGS, 'Reggie B. Walton', 'Opinion and order on keeping records for civil lawsuits', PHONE),
    'opinion-and-order-1': (THINGS, 'Reggie B. Walton', 'Opinion and order on a temporary restraining order', PHONE),
    'opinion-and-order-3': (THINGS, 'Rosemary M. Collyer', 'Opinion and order on a provider’s petition', PHONE),
    'opinion-and-order-march-21-2014': (THINGS, 'Reggie B. Walton', 'Opinion and order on the motion of plaintiffs in civil lawsuits', PHONE),
    'order-24': (THINGS, 'Rosemary M. Collyer', 'Order on unsealing', PHONE),
    'order-regarding-unsealing-and-publication': (THINGS, 'Rosemary M. Collyer', 'Order regarding unsealing and publication', PHONE),
    'memorandum-opinion': (THINGS, 'James B. Zagel', 'Memorandum opinion and primary order', PHONE),
    'opinion-and-order-5': (S215, 'F. Dennis Saylor IV', 'Opinion and order directing declassification of a redacted opinion', PUBLIC),
    'opinion-and-order-4': (S215, 'F. Dennis Saylor IV', 'Opinion and order granting reconsideration', PUBLIC),
    'opinion-0': (THINGS, 'John D. Bates', 'Opinion', 'Business records (Section 215)'),
    'order-26': (YAHOO, 'Thomas F. Hogan', 'Order lifting the stay', DIRECT),
    'order-regarding-scope-declassification-review': (YAHOO, 'Thomas F. Hogan', 'Order regarding the scope of declassification review', DIRECT),
    'memorandum-opinion-0': (THINGS, 'F. Dennis Saylor IV', 'Memorandum opinion', PHONE),
    'br-15-75-opinion-and-order': (THINGS, 'Michael W. Mosman', 'Opinion and order', PHONE),
    'br-15-75-primary-order-redacted': (THINGS, 'Michael W. Mosman', 'Primary order', PHONE),
    'br-15-99-primary-order-redacted': (THINGS, 'Michael W. Mosman', 'Primary order', PHONE),
    'order-appointing-amicus-curiae': (THINGS, 'Michael W. Mosman', 'Order appointing an amicus curiae', PHONE),
    'br-15-99-opinion-and-order': (THINGS, 'Michael W. Mosman', 'Opinion and order', PHONE),
    'certification-question-law-foreign-intelligence-surveillance-court-review': ('In re [Redacted], a U.S. Person', 'Thomas F. Hogan', 'Certification of a question of law to the Court of Review', PEN),
    'order-march-14-2016': (YAHOO, 'Thomas F. Hogan', 'Order', DIRECT),
    '105bg-07-01-order': (YAHOO, 'Thomas F. Hogan', 'Order ending the declassification review', DIRECT),
    'misc-13-08-opinion-and-order': (BULK, 'Rosemary M. Collyer', 'Opinion and order', PUBLIC),
    're-opinions-orders-court-addressing-bulk-collection-data-under-foreign-intelligence': (BULK, 'Rosemary M. Collyer', 'Order for reconsideration by the full court', PUBLIC),
    'order-28': ('In re Unknown Foreign Intelligence Surveillance Court Orders', 'Rosemary M. Collyer', 'Order denying leave to appear', PUBLIC),
    'misc-13-08-opinion': (BULK, 'James E. Boasberg', 'Opinion of the full court, with a dissent', PUBLIC),
    'certification-questions-law-foreign-intelligence-surveillance-court-review': (BULK, 'Rosemary M. Collyer', 'Certification of a question of law to the Court of Review', PUBLIC),
    'fiscr-18-01-opinion': ('In re Certification of Questions of Law to the Foreign Intelligence Surveillance Court of Review', 'Per curiam', 'Opinion', PUBLIC),
    'order-31': ('In re Motion for Appointment of Thomas C. Goldstein as Amicus Curiae', 'Rosemary M. Collyer', 'Order', 'Friends of the court'),
    'order-33': ('In re All Matters Submitted to the Foreign Intelligence Surveillance Court', 'Rosemary M. Collyer', 'Order on information about the Page applications', ACC),
    'order-32': (FBI, 'Rosemary M. Collyer', 'Order', ACC),
    'order-regarding-handling-and-disposition-information': (PAGE, 'James E. Boasberg', 'Order regarding handling and disposition of information', ACC),
    'order-appointing-amicus-curiae-0': (FBI, 'James E. Boasberg', 'Order appointing an amicus curiae', ACC),
    'opinion-1': (BULK, 'Rosemary M. Collyer', 'Opinion', PUBLIC),
    'corrected-opinion-and-order': (FBI, 'James E. Boasberg', 'Corrected opinion and order', ACC),
    'order-37': (FBI, 'James E. Boasberg', 'Order on the Inspector General’s findings', ACC),
    'opinion-2': ('In re Opinions & Orders by the FISC Addressing Bulk Collection of Data Under the Foreign Intelligence Surveillance Act', 'Per curiam', 'Opinion', PUBLIC),
    'order-41': (FBI, 'James E. Boasberg', 'Order on reporting', ACC),
    'opinion-and-order-9': ('In re Motion for Publication of Records', 'James E. Boasberg', 'Opinion and order', PUBLIC),
    'opinion-and-order-8': (NOVEL, 'James E. Boasberg', 'Opinion and order', PUBLIC),
    'opinion-and-order-7': ('In re Motion of ProPublica, Inc. for the Release of Court Records', 'James E. Boasberg', 'Opinion and order', PUBLIC),
    'opinion-and-order-10': ('In re Opinions and Orders of the FISC Containing Novel or Significant Interpretations of Law', 'David B. Sentelle', 'Opinion and order', PUBLIC),
    'order-regarding-further-disclosures-information': (PAGE, 'James E. Boasberg', 'Order regarding further disclosures of information', ACC),
    'misc-19-02-may-22-2023-order': (FBI, 'Anthony J. Trenga', 'Order on reporting', ACC),
    'order-42': (PAGE, 'Anthony J. Trenga', 'Order respecting the limited disclosure of information', ACC),
    'order-43': ('In re DNI/AG 702(h) Certification 2024-A and Predecessor Certifications', 'Anthony J. Trenga', 'Order on unsealing', S702),
    'order-respecting-limited-use-disclosure-information-purpose-redacting-documents-be': (PAGE, 'Anthony J. Trenga', 'Order respecting the limited use or disclosure of information', ACC),
}
SEEN = '2026-12-24'
PAGES = {'order-28': 1, 'misc-13-08-opinion-and-order': 42, 'order-appointing-amicus-curiae': 5, 'certification-questions-law-foreign-intelligence-surveillance-court-review': 3}      # the rest is an attachment
DATES = {'opinion-0': '2013-02-19'}                       # posted long after it was issued
DOCKETS = {'order-28': 'Not docketed', 'certification-question-law-foreign-intelligence-surveillance-court-review': 'PR/TT 2016', 'order-33': 'Number withheld',
           'opinion-2': 'FISCR 20-01', 'order-43': '702(j)-24-01'}

PRINTED = {'opinion-2': '957 F.3d 1344'}
# filings that the court's site does not have: {filing: (day, docket, address)}
EXTRA = {'october-2011': ('2011-10-03', 'Number withheld', 'https://www.eff.org/files/filenode/fisc_opinion_-_unconstitutional_surveillance_0.pdf')}
# CourtListener's number: (case, judge, what it is, subject, citation, docket, words the text begins with, the court's PDF, if its site has one)
OLDER = {
    2360191: ('In re All Matters Submitted to the Foreign Intelligence Surveillance Court', 'Royce C. Lamberth', 'Memorandum opinion of the full court', WALL, '218 F. Supp. 2d 611', 'Multiple 02-429', 'MEMORANDUM OPINION', ''),
    779850: ('In re Sealed Case', 'Per curiam', 'Opinion', WALL, '310 F.3d 717', 'FISCR 02-001', 'PER CURIAM', ''),
    1375564: ('In re Motion for Release of Court Records', 'John D. Bates', 'Memorandum opinion', PUBLIC, '526 F. Supp. 2d 484', 'Misc. 07-01', 'MEMORANDUM OPINION', ''),
    1457359: (YAHOO, 'Bruce M. Selya', 'Opinion', DIRECT, '551 F.3d 1004', 'FISCR 08-01', 'SELYA, Chief', ''),
    9344075: ('In re Certified Question of Law', 'Per curiam', 'Opinion', PEN, '858 F.3d 591', 'FISCR 16-01', 'Per Curiam', 'opinion'),
}
# a filing with a poor scan: {filing: CourtListener's number, for a second reading}
SECOND = {'october-2011': 1038012}
# notes read as part of the text: {filing: [(first words, the note's number)]}
MOVE = {}
# misreadings put right by hand from the page: {filing or CourtListener's number: [(as read, as printed)]}. In a filing each must be found once;
# a new text that starts with h: is a heading, and one that starts with + goes on from the paragraph before it
FIX = {
    'october-2011': [
        ('BACKGROUND', 'h:I. BACKGROUND'), ('c. The Governinent’s First', 'C. The Government’s First'), ('D. The May.9', 'D. The May 9'), ('EB, The', 'E. The'), ('IL. REVIEW OF CERTIFICATIONS █████', 'h:II. REVIEW OF CERTIFICATIONS █████'),
        ('Amended CLA', 'Amended CIA'), ('THE OREN', ''), ('Director of National Intelligence, the Department of Justice, and the Court that the', '+Director of National Intelligence, the Department of Justice, and the Court that the'),
        ('ti, Dissemination', 'h:ii. Dissemination'), ('(BY),', ''), ('WASHINGTON, D.C,', ''), ('2011, at 4°SS p Eastern Time,', '2011.')],
    'amended-memorandum-opinion-and-primary-order': [
        ('I Background.', 'h:I. Background.'), ('Legislative Re-enactment or Ratification.', 'h:c. Legislative Re-enactment or Ratification.'), ('eee █████ expires on', '+expires on')],
    'opinion-and-order-2': [('Litigation.', '+Litigation.')],
    'primary-order-january-3-2014': [
        ('NSA’s Office of General Counsel (OGC)', 'NSA’s Office of General Counsel (OGC) shall first determine that any selection term reasonably believed to be used by a United States (U.S.) person is not regarded as associated with █████ solely on the basis of activities that are protected by the First Amendment to the Constitution.'),
        ('first determine that any selection te easonably belie to be use United Stat 5.) person is not regard associ with █████ lely on the basis of activiti tare protected by the First Amendment to the Constitution,', ''),
        ('TOP SECKETHSYINOUFUOKN deemed', '+deemed')],
    'opinion-and-order-3': [('I. CONCLUSION', 'III. CONCLUSION'), ('is denicd.', 'is denied.')],
    'memorandum-opinion': [('telligence Surveillance Court', ''), ('may be oN under', 'may be done under'), 
                           ('Records o/ █████', 'Records of █████')],
    'opinion-and-order-5': [('OPINION AND ORDER DIRECTING', 'OPINION AND ORDER DIRECTING DECLASSIFICATION OF REDACTED OPINION'), ('I. Analysis', 'II. Analysis')],
    'opinion-and-order-4': [('I. Request for Reconsideration', 'II. Request for Reconsideration')],
    'opinion-0': [
        ('eovernment’s anvlication', 'government’s application'), ('underlymg', 'underlying'), ('Court for - an order', 'Court for an order'), ('(ora successor', '(or a successor'),
        ('1861(b\\2A)', '1861(b)(2)(A)'), ('application, he Court mmst find that it meets the foroguing requirements, on § 1861(c1)', 'application, the Court must find that it meets the foregoing requirements. Id. § 1861(c)(1)'),
        ('investigation o1 █████', 'investigation of █████'), 
        ('at The records soul)! by the government are all tangible Gungs, █████ including', 'at 3. The records sought by the government are all tangible things, █████, including'),
        ('5a █████ dossession, Id. at 2-3; see also jd, at 6 (setting forth facts identifying █████', '█████s in █████ possession. Id. at 2-3; see also id. at 6 (setting forth facts identifying █████.'), ('to the annlication. █████', 'According to the application, █████'),
        ('█████ i █████', '█████'), ('G Analysis', 'h:C. Analysis'), ('one to █████', 'one to protect against international terrorism. █████'), ('applicatian', 'application'), ('first amendment, None', 'first amendment. None'), ('applicution', 'application'),
        ('statement tha █████ ~ seems', 'statement that █████ – seems'), ('first amendment.‘ Indeed', 'first amendment. Indeed'), ('App. at! █████ ; █████ lemphasis added)', 'App. at 8 █████ (emphasis added)'),
        ('regardin| █████ own words and ‘conduct', 'regarding █████ own words and conduct'), ('The Count is', 'The Court is'), ('conduct o █████', 'conduct of █████'), ('is ‘not conducted solely', 'is “not conducted solely'),
        ('investigating █████ tot only', 'investigating █████ not only'), ('international terrorist)', 'international terrorism)'), ('as.discussed', 'as discussed'), ('activities o █████', 'activities of █████'),
        ('investigation 0] █████', 'investigation of █████'), ('investigation off █████', 'investigation of █████'), ('ehave-captioued', 'above-captioned'), ('to an . authorized', 'to an authorized'), ('againat international tecroriam', 'against international terrorism'),
        ('Issued this ae of', 'Issued this 19th day of'), ('101(4)(20)', '101(a)(20)'), ('invoive', 'involve'), ('Sec Brandenburg y. Ohio', 'See Brandenburg v. Ohio')],
    'order-26': [('this shy of November', 'this ___ day of November')],
    'certification-question-law-foreign-intelligence-surveillance-court-review': [
        ('ORC', ''), ('Oke', ''), ('STURT ORC', ''), ('ERE HOR SOE', ''), ('Post-Cut-Through Digits Post-cut', 'Post-cut'), ('provided. however', 'provided, however'), ('added).? Under', 'added). Under'), ('FORA would', '+would'),
        ('1803i)(1), (3A)', '1803(i)(1), (3)(A)')],
    'misc-13-08-opinion-and-order': [('BACKGROUND AND PROCEDURAL POSTURE', 'h:BACKGROUND AND PROCEDURAL POSTURE'), ('e. Opinion and Order, [Redacted], Docket No. PR/TT [Redacted] (Kollar-', 'p:• Opinion and Order, [Redacted], Docket No. PR/TT [Redacted] (Kollar-'),
        ('Kotelly, J.)', '+Kotelly, J.)'), ('© Memorandum Opinion', '• Memorandum Opinion')],
    'misc-13-08-opinion': [('II. Conclusion', 'III. Conclusion'), ('injury-in-fact to pursue it. 1 Background', 'injury-in-fact to pursue it.')],
    'fiscr-18-01-opinion': [('AN ign han w.', '')],
    'order-regarding-handling-and-disposition-information': [('- The Court understands', 'The Court understands'), ('concerning fie', 'concerning'), ('Vacle █████', ''), ('above- ~———~ referenced', 'above-referenced'), ('publication. :', 'publication.')],
    'opinion-1': [('Opinions at Issue.', '+Opinions at Issue.'), ('Experience', 'h:Experience'), ('Logic', 'h:Logic'), ('ROSEMARY M. Ey ER', ''), ('Il. The First Amendment Does', 'II. The First Amendment Does'),
        ('° Memorandum, In re', 'p:• Memorandum, In re'), ('° Amended Memorandum', 'p:• Amended Memorandum')],
    'opinion-and-order-10': [('Davi DAVID B. SENTELLE Presiding Judge, United States Foreign Intelligence Surveillance Court of Review', '')],
    'order-43': [('ST', '')],
    'order-respecting-limited-use-disclosure-information-purpose-redacting-documents-be': [('AND THE SENATE JUDICIARY COMMITTEE', '+AND THE SENATE JUDICIARY COMMITTEE')],
    '9344075': [('§ 180S(i)', '§ 1803(i)'), ("RISC's", "FISC's"), ('RISC’s', 'FISC’s'), ('18 U-.S.C.', '18 U.S.C.'), ('impossi■ble', 'impossible'), ('title IY', 'title IV'), ('title TV', 'title IV'), ('3127(3). 1 It', '3127(3). It'),
                ('§ 8121(c)', '§ 3121(c)'), ('definitional- language', 'definitional language'), ('United Slates', 'United States'), ('only jf the', 'only if the'), ('⁷ 2 The', '⁷ The'), ('trap- and-trace', 'trap-and-trace'),
                ('modem c', 'modern c'), ('Vemonia', 'Vernonia'), ('In that ease', 'In that case'), ('in this ease', 'in this case'), ('may riot examine', 'may not examine'), ('application- for', 'application for'), ('ensure that, the', 'ensure that the'),
                ('represents.—and', 'represents—and'), ("cut-through' digits", 'cut-through digits'), ('cut-thr.ough', 'cut-through'), ('103 d Cong', '103d Cong'), ('Techs, and', 'Techs. and'), ('Tech, and', 'Tech. and'), ('S. Comm, on', 'S. Comm. on'), ('H. Comm, on', 'H. Comm. on'), ('F.2dat916', 'F.2d at 916'), (' nonia Sch', 'nonia Sch'), (' onia Sch', 'onia Sch')],
    '2360191': [('must *allow', 'must allow')],
    '1375564': [('See, egg.,', 'See, e.g.,')],
}


# ---------------------------------------------------------------- the court's site
def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; research reader)'})
    with urllib.request.urlopen(r, timeout=180) as f:
        d = f.read()
    time.sleep(30)                                         # Crawl-delay in robots.txt: 10 on the court's site, 30 on eff.org
    return d


def rows(s):
    """[[filed, posted], title, page, [dockets], [[pdf, bytes]]] for each line of a page of the table of public filings"""
    for r in re.findall(r'<tr class="(?:odd|even)[^>]*>(.*?)</tr>', s, re.S):
        cell = {k: v for k, v in re.findall(r'<td class="views-field views-field-([\w-]+)"\s*>(.*?)</td>', r, re.S)}
        page = re.search(r'href="(/public-filings/[^"]+)">(.*?)</a>', cell['title'], re.S)
        yield [re.findall(r'content="(\d{4}-\d\d-\d\d)', r)[:2], squash(html.unescape(page.group(2))), page.group(1),
               [squash(html.unescape(x)) for x in re.findall(r'<a [^>]*>(.*?)</a>', cell['field-case-reference-1'], re.S)], re.findall(r'href="([^"]+)" type="application/pdf; length=(\d+)"', r)]


def fetch():
    os.makedirs(os.path.join(RAW, 'pdf'), exist_ok=True)
    L, n = [], 0
    while n < 60:
        got = list(rows(get(f'{SITE}/public-filings?page={n}').decode('utf-8')))
        L, n = L + got, n + 1
        if len(got) < 20:
            break
    if len(L) < 350:
        raise SystemExit(f'only {len(L)} filings: has the page changed?')
    with open(os.path.join(RAW, 'keep.json'), 'w', encoding='utf-8') as f:
        json.dump(L, f)
    for r in L + [[[''], '', '/' + k, [], [[EXTRA[k][2], 0]]] for k in EXTRA]:
        p = os.path.join(RAW, 'pdf', slug(r) + '.pdf')
        if slug(r) not in KEEP and r[0][-1] > SEEN and re.search(r'\b(?:order|opinion|memorandum|certification)\b', r[1], re.I):
            print('new, not in KEEP:', r[0][0], r[1], SITE + r[2])
        if slug(r) in KEEP and not os.path.exists(p):
            with open(p + '.tmp', 'wb') as f:
                f.write(get(r[4][0][0]))
            os.replace(p + '.tmp', p)


def slug(r):
    return urllib.parse.unquote(r[2].rsplit('/', 1)[1])


# ---------------------------------------------------------------- the page pictures
def bars(a):
    """The black blocks on a page (300 dots to the inch): [left, top, right, bottom]. A block in steps gives a rectangle for each step."""
    import numpy as np
    b, high, wide = 8, 4, 8                                # squares of 8 dots; letters, even bold ones, never fill 4 by 8 of them
    h, w = a.shape[0] // b * b, a.shape[1] // b * b
    dark = a[:h, :w].reshape(h // b, b, w // b, b).mean((1, 3)) < 110
    t = np.pad(dark.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    full = t[high:, wide:] - t[:-high, wide:] - t[high:, :-wide] + t[:-high, :-wide] >= high * wide - 2
    solid = np.zeros_like(dark)
    for y, x in zip(*np.nonzero(full)):
        solid[y:y + high, x:x + wide] = True
    out, live = [], []
    for y in range(solid.shape[0] + 1):
        ends = np.flatnonzero(np.diff(np.concatenate([[0], solid[y].astype(int), [0]]))) if y < solid.shape[0] else []
        runs, now = [(int(s), int(e)) for s, e in zip(ends[::2], ends[1::2])], []
        for s, e in runs:
            k = next((r for r in live if abs(r[0] - s) < 3 and abs(r[2] - e) < 3), None)
            if k:
                live.remove(k)
            now.append(k or [s, y, e])
        out += [[r[0] * b, r[1] * b, r[2] * b, y * b] for r in live if y - r[1] >= high - 1]
        live = now
    return out


def rule(a):
    """The thin lines across part of the page: [left, top, right]. The last one low on a page stands over the footnotes."""
    import numpy as np
    d = a[::2, ::2] < 140
    out = []
    for y in range(20, d.shape[0] - 20, 2):
        band = d[y:y + 5].any(0).astype(int)
        ends = np.flatnonzero(np.diff(np.concatenate([[0], band, [0]])))
        for s, e in zip(ends[::2], ends[1::2]):
            if 120 <= e - s <= 1000 and d[y - 10:y - 3, s:e].mean() < .03 and d[y + 8:y + 14, s:e].mean() < .05 and (not out or y * 2 - out[-1][1] > 12):
                out.append([int(s * 2), y * 2, int(e * 2)])
    return out


def ocr(path):
    """A PDF -> data/raw/fisa/tsv/<filing>.json, one {w, h, bars, rules, words} a page"""
    import numpy as np
    from PIL import Image
    out = os.path.join(RAW, 'tsv', os.path.basename(path)[:-4] + '.json')
    if os.path.exists(out):
        return
    pages = []
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', '300', '-gray', path, os.path.join(t, 'p')], check=True)
        for f in sorted(glob.glob(os.path.join(t, '*.pgm'))):
            a = np.array(Image.open(f))
            black, lines = bars(a), rule(a)
            for x0, y0, x1, y1 in black:
                a[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6] = 255
            Image.fromarray(a).save(f)
            s = subprocess.run(['tesseract', f, '-', '-l', 'eng', '--dpi', '300', 'tsv'], check=True, capture_output=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout.decode('utf-8', 'replace')
            words = []
            for c in (x.split('\t') for x in s.split('\n')[1:]):
                if len(c) == 12 and c[0] == '5' and c[11].strip():
                    words.append([int(c[2]), int(c[3]), int(c[4]), *map(int, c[6:10]), round(float(c[10])), c[11]])
            pages.append({'w': a.shape[1], 'h': a.shape[0], 'bars': black, 'rules': lines, 'words': words})
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(pages, f, ensure_ascii=False)


def read():
    import multiprocessing
    os.makedirs(os.path.join(RAW, 'tsv'), exist_ok=True)
    with multiprocessing.Pool() as pool:
        for _ in pool.imap_unordered(ocr, [p for p in glob.glob(os.path.join(RAW, 'pdf', '*.pdf')) if os.path.basename(p)[:-4] in KEEP]):
            pass


# ---------------------------------------------------------------- pages -> paragraphs and notes
MARKS = re.compile(r'^\W*(?:Approved for public release.*|\W*(?:Page|age)? ?\d{1,3}\W*|(?:\S* ?){0,3}(?:\S*(?:N[O0G]F[O0]R|NOFOR|ORCON|SECR[EF]|CLASSIF|CLASS ED|SSIFIED|FOUO)\S*)(?: ?\S*){0,3}|IN RE\W+(?:CERTIF|OPINIONS).{0,70}|.{0,3}In re (?:Certif|Opinions).{0,70}|\(continued.{0,3}\W*|\(?\W*\.\W*(?:\.\W*)?continued\W*)$')
HEADS = re.compile(r'^\W*(?:(?:CORRECTED |AMENDED |MEMORANDUM )*OPINION\b|(?:PRIMARY )?ORDER\b|MEMORANDUM\b|CERTIFICATION OF QUESTION)(?!.* (?:REQUIRING|OF THE)\b)|^PER CURIAM|^BOASBERG, J')
STAMP = re.compile(r'(?:Deputy|Clerk|FISC),? certify|certify that this doc|true and corr?ect|^\W*(?:the )?original\W*$|LeeAnn Fl?ynn|Clerk of Court|^Filed$|Foreign Intelligence Surveillance Court$|^of Review$|^(?:Presiding )?Judge, United States', re.I)


class Line:
    pass


def lines(page):
    """The printed lines of a page, top to bottom, with BAR where the ink was"""
    rows = collections.OrderedDict()
    for b, p, n, x, y, w, h, conf, t in page['words']:
        if h < 130 and not (conf < 35 and not re.search(r'\w{2}', t)):
            rows.setdefault((b, p, n), []).append([x, y, x + w, y + h, t, conf])
    out = []
    for ws in rows.values():
        L = Line()
        L.ws, L.mid = ws, sorted((w[1] + w[3]) / 2 for w in ws)[len(ws) // 2]
        near = next((o for o in out if abs(o.mid - L.mid) < 14 and (min(w[0] for w in o.ws) > max(w[2] for w in ws) or max(w[2] for w in o.ws) < min(w[0] for w in ws))), None)
        if near:
            near.ws += ws
        else:
            out.append(L)
    for x0, y0, x1, y1 in page['bars']:
        mid = y0 + min(24, (y1 - y0) / 2)
        L = min(out, key=lambda o: abs(o.mid - mid), default=None)
        inside = [o for o in out if y0 - 4 < o.mid < y1 + 4]
        for o in inside or ([L] if L and abs(L.mid - mid) < 22 else []):
            o.ws.append([x0, y0, x1, y1, BAR, 100])
        if not inside and not (L and abs(L.mid - mid) < 22):
            L = Line()
            L.ws, L.mid = [[x0, y0, x1, y1, BAR, 100]], mid
            out.append(L)
    for L in out:
        L.ws.sort()
        L.raw = ' '.join(w[4] for w in L.ws)
        for end in (0, -1):                                # specks beside the line
            while len(L.ws) > 1 and L.ws[end][5] < 40 and L.ws[end][4] != BAR and not known(re.sub(r'[^a-z]', '', L.ws[end][4].lower()) or 'zq') and not re.search(r'\d', L.ws[end][4]):
                L.ws.pop(end)
        plainw = [w for w in L.ws if w[4] != BAR] or L.ws
        L.left, L.right = L.ws[0][0], max(w[2] for w in L.ws)
        L.top, L.low = min(w[1] for w in plainw), max(w[3] for w in plainw)
        L.text = re.sub(rf'{BAR}(?: {BAR})+', BAR, ' '.join(w[4] for w in L.ws))
        L.conf = sum(w[5] for w in L.ws) / len(L.ws)
    return sorted(out, key=lambda o: o.mid)


def noise(L, page):
    """A stamp, a classification mark, a page number or a smudge"""
    if re.fullmatch(r'(?:\W*[(][b6B][)][({][1l3][)]\W*(?:[({][b6B][)][({]?[1l3][)]\W*)?|\W*[(][)b][(]3[)]\W*)', re.sub(rf'{BAR}| ', '', L.text)):
        return True                                         # the reason for a black block, in the margin
    edge = L.mid < .11 * page['h'] or L.mid > .885 * page['h']
    t = L.text
    if MARKS.match(L.raw) and (edge or not re.search(r'[a-z]{4}', L.raw) or 'pproved' in t or 'ontinued' in t):
        return True
    ws = re.findall(r"[A-Za-z]{2,}", t)
    good = sum(known(w.lower()) for w in ws)
    return BAR not in t and (L.conf < 45 and not re.match(r'(?:19|20)\d\d\.', t) and good < .7 * max(1, len(ws)) or edge and L.conf < 70 and good < .5 * max(1, len(ws)) or not re.search(r'\w', t))


def joined(a, b):
    """A line added to the ones before it: a word cut at the end of a line is put together, a compound keeps its hyphen"""
    m = re.search(r"([A-Za-z]+)-$", a)
    n = re.match(r'([a-z]+)', b)
    if m and n:
        w = (m.group(1) + n.group(1)).lower()
        return a[:-1] + b if known(w) and m.group(1).lower() not in ('well', 'self', 'far', 'so', 'long', 'high', 'low') else a + b
    return f'{a} {b}' if a and not a.endswith('—') else a + b


def close(L):
    """Where the notes begin on a double-spaced page whose line above them was not found: the closely set lines at its foot that reach the margin"""
    step, i = pitch(L), len(L) - 1
    if step < 95 or len(L) < 8:
        return 0
    while i > 0 and L[i].mid - L[i - 1].mid < .8 * step:
        i -= 1
    foot, left = L[i:], sorted(x.left for x in L)[len(L) // 5]
    if len(foot) < 2 or i < 3 or min(x.left for x in foot[1:]) > left + 40 or any(SIGN.search(x.text) for x in foot):
        return 0
    return foot[0].mid - 5


def layout(pages, last=0):
    """-> [[kind, words, page]], [notes]. kind: h a heading, p a paragraph, q a quotation set in from the margin"""
    items, notes, begun, part = [], [], False, 0
    for n, page in enumerate(pages[:last or None], 1):
        L = [x for x in lines(page) if not noise(x, page)]
        L = [x for i, x in enumerate(L) if not ((i < 2 or i > len(L) - 3) and len(x.text) < 18 and re.search(rf'\b(?:{n}|{n - 1}|{n + 1})\b', x.text) and not re.search(r'[a-z]{4}|\d{4}|[).,]$', x.text) or re.fullmatch(r'\W*[FT]OP\W*', x.text))]
        top = 0 if begun else next((x.mid for x in L if HEADS.match(x.text) and x.text.upper() == x.text), page['h'])
        low = [r for r in page['rules'] if r[1] > top and r[1] > .25 * page['h'] and r[2] - r[0] < .5 * page['w']]
        cut = next((r[1] for r in reversed(low) if any(x.mid > r[1] + 10 and x.mid < r[1] + 175 for x in L) and not any(SIGN.search(x.text) for x in L if r[1] < x.mid < r[1] + 160)), page['h'])
        if cut == page['h'] and begun:
            cut = close(L) or cut
        main, foot = [x for x in L if x.mid < cut], [x for x in L if x.mid >= cut]
        if not begun:
            at = next((i for i, x in enumerate(main) if HEADS.match(x.text) and (x.text.upper() == x.text or 'writing' in x.text)), None)
            if at is None:
                continue
            begun, main = True, main[at:]
        if main:
            full = [x for x in main if len(x.text) > 45] or main
            lefts = sorted(x.left for x in full)
            margin, right = lefts[len(lefts) // 5], sorted(x.right for x in full)[-(len(full) // 5) - 1]
            prev = None
            for x in main:
                m = re.match(r'(?:(\d|[a-h]|[A-H]|[IVX]+),|([a-h])) (?=[A-Z])', x.text)
                if m and titled(x.text[m.end():]):          # "1, The Scope" for 1. The Scope
                    x.text = f'{m[1] or m[2]}. {x.text[m.end():]}'
            for at, x in enumerate(main):
                gap = x.mid - prev.mid if prev else 0
                after = main[at + 1].mid - x.mid if at + 1 < len(main) else pitch(main)
                centred = x.left > margin + 110 and x.right < right - 90 and abs((x.left + x.right) / 2 - (margin + right) / 2) < 45
                loud = x.text.upper() == x.text and re.search(r'[A-Z]{4}', x.text)
                sign = SIGN.search(x.text)
                if centred and not sign and BAR not in x.text and (loud or titled(x.text) or min(x.left - margin, right - x.right) > 250 and len(x.text) < 50):
                    if items and items[-1][0] == 'h' and items[-1][2] == n and prev and gap < 110:
                        items[-1][1] = joined(items[-1][1], x.text)
                    else:
                        items.append(['h', x.text, n])
                    x.sign, x.head, x.gap = False, True, 0
                    prev = x
                    continue
                item, heading = LIST.match(x.text), titled(x.text) and (x.right < right - 60 or prev is None or gap > pitch(main) * 1.2)
                if heading and item and not sign or heading and x.right < right - 350 and prev and re.search(r'[.:”\d]\W*$', prev.text) and len(re.findall(r'[A-Z][a-z]{3,}', x.text)) > 1 and at + 1 < len(main) and re.match(r'[A-Z“]', main[at + 1].text) and not sign or items and prev and items[-1][0] == 'h' and items[-1][2] == n and prev.head and titled(x.text) and abs(x.left - prev.left) < 160:
                    if items and items[-1][0] == 'h' and prev and prev.head and not item:
                        items[-1][1] = joined(items[-1][1], x.text)
                    else:
                        items.append(['h', x.text, n])
                    x.sign, x.head, x.gap = False, True, 0
                    prev = x
                    continue
                x.head = False
                if items and items[-1][0] == 'q' and len(items[-1][3]) == 2 and x.left < margin + 45 and not re.search(r'[.:;”]$', items[-1][1]):
                    items[-1][0] = 'p'                      # its first lines only looked like a quotation
                hang = bool(items) and items[-1][0] != 'h' and bool(LIST.match(items[-1][1])) and not item and x.left > margin + 45 and (prev is None or gap < 1.5 * pitch(main))
                deep = x.left > margin + 95 and x.right > margin + 95
                black = not re.sub(rf'{BAR}|\W', '', x.text) and items and items[-1][0] != 'h'
                new = not black and (not items or items[-1][0] == 'h' or prev is not None and (x.left > margin + 45 and prev.left < x.left - 45 or prev.right < right - 260 and x.left > margin + 45 and abs(prev.left - x.left) > 45 or gap > 1.4 * after and gap > 1.3 * pitch(main) and gap > 1.3 * prev.gap or gap > 170 or items[-1][0] == 'q' and x.left > margin + 45 and prev.gap and gap > 1.4 * prev.gap)
                       or prev is None and x.left > margin + 45 and items[-1][0] != 'q' or sign or prev is not None and prev.sign
                       or items[-1][0] == 'q' and x.left < margin + 45 or item and prev is not None and (prev.right < right - 60 or gap > 1.2 * pitch(main) or abs(x.left - prev.left) > 40))
                if new and not (hang and not sign):
                    items.append(['p', x.text, n])
                    items[-1].append([x.left - margin])
                else:
                    items[-1][1] = joined(items[-1][1], x.text)
                    if len(items[-1]) > 3:
                        items[-1][3].append(x.left - margin)
                        if len(items[-1][3]) > 1 and min(items[-1][3][:4]) > 80 and x.right < right + 20 and deep:
                            items[-1][0] = 'q'
                x.sign, x.gap = bool(sign), 0 if new else gap
                prev = x
        part += n > 1 and any(k[0] == 'h' and k[2] == n and k[1] == 'PRIMARY ORDER' for k in items)
        for i, x in enumerate(foot):
            edge = min(y.left for y in foot)
            ended = not notes or re.search(r'[.”)?:’]\W?$', notes[-1][2])
            start = x.left > edge + 45 and (i + 1 == len(foot) or foot[i + 1].left < x.left - 30) and ended
            last = next((k[1] for k in reversed(notes) if k[1]), 0)
            short = ended and (i == 0 or foot[i - 1].right < max(y.right for y in foot) - 120)
            m = re.match(r"(\d{1,2})\s*(?=[A-Z“\"‘(\[§█])", x.text)
            m = m if m and (start or i == 0 and ended or (x.left > edge + 20 or ended) and last < int(m[1]) < last + 5) else None
            sign = m or (start or short) and re.match(r"(?:[^\w\s“(\[█]{1,3}\d?|[SI|l]|\d\W)\s?(?=[A-Z“])", x.text)
            if not notes or m or sign or start and (sign or re.match(r'[A-Z“(\[█]', x.text)):
                notes.append([part, int(m[1]) if m else 0, x.text[sign.end():] if sign else x.text])
            else:
                notes[-1][2] = joined(notes[-1][2], x.text)
    notes = numbered(notes)
    whole = []
    for k in items:                                         # a sentence that goes on is one paragraph
        t = whole[-1] if whole else None
        if t and k[0] != 'h' and t[0] != 'h' and re.match(r'[a-z(]', k[1]) and not LIST.match(k[1]) and re.search(r'[a-z,’]$|\b(?:v|No|Nos|at|Id|See|Mem|Op)\.$|-$', t[1]):
            t[1] = joined(t[1], k[1])
        else:
            whole.append(k)
    items = whole
    items[0:1] = [['h', *k[1:]] if len(k[1]) < 160 else k for k in items[0:1]]
    kept, side = [], 0
    for i, k in enumerate(items):
        t, done = k[1], kept and kept[-1]
        if k[0] == 'h':
            t = re.sub(r"(?<=[.a-z])[?'’|\"* ]+$", '', re.sub(r'^(?:IL|Il|ll)(?=\W|$)', 'II', re.sub(r'^(?:Til|Ill|IIl|lll|II\]|Til)(?=\W|$)', 'III', t)))
            k[1] = t = re.sub(r'^([A-H]|[IVX]+),(?=$| [A-Z])', r'\1.', t)
            if not re.fullmatch(r'(?:[IVX]+|[A-H])\.?(?: [A-Z]\.?)?', t) and not any(known(w.lower()) for w in re.findall(r'[A-Za-z]{3,}', t)):
                continue
        k[1] = t = re.sub(r'^(?:L|\|)(?=\.? (?:[A-Z][a-z]+\.?|Background\.)$)', 'I', re.sub(r'^[|»] (?=[A-Z])', '', t))
        if len(t) < 130 and (SKIP.search(t) and kept or re.fullmatch(r'[a-z ]{1,12}\W*', t)):
            continue
        if done and DONE.search(done[1]) and done[2] == k[2] and len(t) < 70 and not HEADS.match(t):       # a signature
            continue
        if done and done[0] == 'h' and k[0] != 'h' and done[2] == k[2]:
            if LIST.match(done[1]) and (re.match(r'[a-z(]', t) and not re.match(r'\(\w\)', t) or BAR in done[1] and t.startswith(BAR) or re.search(r'\bis$', done[1])):             # a sentence, not a heading
                done[0], done[1] = 'p', joined(done[1], t)
                continue
            if re.search(r' (?:the|of|an?|to|and|for|in|its|their|with|by|on)$', done[1]) and len(t) < 70:
                done[1] = joined(done[1], t)
                continue
        if k[0] != 'h' and re.match(r"[>°]\d? ?[A-Z]|['’*]\d? [A-Z]", t) and not re.match(r'\W+(?:Amended )?Memorandum', t):
            side = k[2]                                     # a page whose line above the notes was not found
        if side == k[2] and k[0] != 'h' and i:
            notes.append(['• ' + re.sub(r"^[>°'’*]\d? ?", '', t)])
            continue
        kept.append(k)
    items = kept
    end = next((i for i in range(len(items) - 1, max(-1, len(items) - 14), -1) if DONE.search(items[i][1])), None)
    if end is not None and all(len(k[1]) < 110 for k in items[end + 1:]):       # the signature and the clerk's stamp
        del items[end + 1:]
    return [[k[0], mend(k[1]), k[2]] for k in items], [re.sub(r'^(•|[⁰¹²³⁴-⁹]+) (?:[S|Il‘"“*°-]|“1) (?=[A-Z][a-z])', r'\1 ', mend(x[0])) for x in notes]


def numbered(notes):
    """[[part, number as read or 0, words]] -> [[number + words]]. The small numbers are often misread or lost, so a number is kept only
    where the numbers read around it agree, one that was lost is filled in where just one fits, and the rest get a dot"""
    out = []
    for part in sorted({x[0] for x in notes}):
        L = [x for x in notes if x[0] == part]
        best = [[] for _ in L]                              # the longest run of numbers that rises, and by no less than the notes between
        for j, (_, r, _) in enumerate(L):
            if r and r <= j + 1 + max(3, len(L) // 2):
                runs = [best[i] for i in range(j) if best[i] and r - L[i][1] >= max(1, .7 * (j - i))] + [[]] * (r >= .7 * (j + 1))
                best[j] = max(runs, key=len) + [j] if runs else []
        keep = max(best, key=len, default=[])
        if len(keep) < len(L) / 3:
            keep = []
        if len(L) == 1:
            L[0][1], keep = 1, [0]
        no = [L[j][1] if j in keep else 0 for j in range(len(L))]
        at = [-1, *keep, len(L)]
        for a, b in zip(at, at[1:]):
            lo = no[a] if a >= 0 else 0
            if b == len(L) and b - a <= 4 and len(keep) > 1 or b < len(L) and no[b] - lo == b - a:
                for j in range(a + 1, b):
                    no[j] = lo + j - a
        out += [[(str(k).translate(SMALL) if k else '•') + ' ' + x[2]] for k, x in zip(no, L)]
    return out


def mend(t):
    """Misreadings that can only be one thing: "Jd. at 4" and "/d. at 4" for Id., "acopy" for a copy, "FB]" for FBI"""
    t = re.sub(r'(?<![\w.])[/J1l]d(?=[.,] (?:at|\(|[A-Z])|\.$)', 'Id', t)
    t = re.sub(r'(?:^|(?<= ))\W?xpires on (?=the|\d)', 'expires on ', t)
    months = 'January|February|March|April|May|June|July|August|September|October|November|December'
    t = re.sub(rf'\b([Tt]his|on|on the)(?!\s+(?:the )?\d{{1,2}}(?:st|nd|rd|th|d) day)\S{{0,6}}(?: \S{{1,5}}){{0,3}}? ?\S{{0,4}}[dA%n]?ay of,? ?({months})\b', lambda m: f"{m[1].split()[0]}{' the' if m[1] != 'this' and m[1] != 'This' else ''} ___ day of {m[2]}", t)     # written in by hand
    t = re.sub(r'\b([Aa])ttome', r'\1ttorne', re.sub(r'\b([Ii])ntemational', r'\1nternational', t))
    t = re.sub(r'\b(Article|Part|Title) (?:ITI|IIT|ITT|I1I|TI1|HI|IIl)\b', r'\1 III', re.sub(r'(?<=Enterprise )(?:IT|Il|I1)\b', 'II', t))
    t = re.sub(r'\bSO (?=U\.S\.C)', '50 ', re.sub(r'1803\(\)\)', '1803(j)', re.sub(r'\((\w{1,2})\\\((\w{1,2})\)', r'(\1)(\2)', re.sub(r'\bUS\.C\.', 'U.S.C.', t))))
    t = re.sub(r'\b([A-Za-z]{3,})[\]!](?=[ ,.;]|$)', lambda m: m[1] + 'l' if not known(m[1]) and known(m[1] + 'l') else m[1] if known(m[1]) and '[' not in t else m[0], t).replace('Int’]', 'Int’l').replace('DoJ]', 'DoJ').replace('Do]', 'DoJ')
    t = re.sub(r'““(?=[A-Z]+”)', '“', t)
    t = re.sub(r' \|(?= |$)', '', t.replace('{', '[').replace('}', ']'))
    t = re.sub(r'\[([A-Za-z])[lJ]([a-z]+)', lambda m: f'[{m[1]}]{m[2]}' if known((m[1] + m[2]).lower()) else m[0], t)       # "[gliven" for [g]iven
    t = re.sub(r'\b(it|of|at|by|to|such|in)(is|the|a|an|any|this)\b', lambda m: m[0] if known(m[0]) else f'{m[1]} {m[2]}', t).replace('conceming', 'concerning').replace('concemed', 'concerned')
    t = re.sub(rf'(?<={BAR} )(?:_D|\W)?(ncluding|olely|xpires|ontain|ould)\b', lambda m: {'ncluding': 'including', 'olely': 'solely', 'xpires': 'expires'}.get(m[1], m[0]), t)
    t = re.sub(rf'(?:^• )?(?:{BAR} )?\S{{0,6}} ?(?:Chie\S*|LeeAnn \S+|Hall,)? ?\S* ?\S* ?Deputy Clerk,.{{0,120}}(?:original?|orig\w*|copy)\b.{{0,12}}$', '', t)
    t = re.sub(r'(?<=[.,;”)a-z])[°*](?= |$)', '', t)            # what is left of a note's number
    if '‘' not in t:
        t = re.sub(r'(?<=[a-z][.,])’(?= [A-Z]|$)', '', t)
    t = re.sub(r'\b([Ii])d, (?=at |§|\()', r'\1d. ', re.sub(r'\bInre\b', 'In re', t))
    t = re.sub(r'\bJn re\b', 'In re', re.sub(r'\b(U\. ?S\. ?C|S\. Ct|F\. Supp|v), (?=[§\dA-Z])', r'\1. ', t))
    t = re.sub(r'^II\]$', 'III', t)
    t = re.sub(r'\bFB\](?=\W|$)', 'FBI', t).replace(' ’s ', '’s ').replace(" 's ", '’s ')
    t = re.sub(rf'{BAR}(?: {BAR})+', BAR, t)
    return squash(re.sub(r'(?<![\w’\'.-])a([a-z]{4,})\b', lambda m: m[0] if known(m[0]) or not known(m[1]) else 'a ' + m[1], t))


LIST = re.compile(r'(?:\(\d\)[A-Z]\.|\(?(?:[A-Za-z]|\d{1,2}|[ivx]{1,4})\)|(?:[A-Ha-h]|[IVX]{1,4}|[ivx]{1,4}|\d{1,2})\.|•) ')


def titled(t):
    """Whether a line reads like a heading: nearly every long word has a capital, and it does not end like a sentence"""
    ws = re.findall(r"[A-Za-z][A-Za-z’'-]{3,}", LIST.sub('', t, count=1))
    return bool(ws) and len(t) < 95 and not re.match(r'On [A-Z]', t) and not re.search(r'[.;:,”]$', t) and sum(w[0].isupper() for w in ws if w not in SMALLWORDS) >= .99 * sum(w not in SMALLWORDS for w in ws)


SMALLWORDS = {'with', 'from', 'that', 'under', 'into', 'over', 'upon', 'through', 'against', 'before', 'after', 'does', 'have', 'been', 'were', 'which', 'when', 'their', 'between'}
SIGN = re.compile(r'^\W*(?:Presiding )?(?:Judge|Jud ?ge),? United|^(?:SO ORDERED|IT IS SO ORDERED|ENTERED this|Entered this|SIGNED this|Signed)|^(?:[A-Z]+[. ]+){2,4}[A-Z]{4,}(?: IV)?\W*$|Intelligence Surveillance Court(?: of Review)?$')

SKIP = re.compile(r'^(?:UNITED STATES|FOREIGN INTELLIGENCE SURVEILLANCE COURT|W[Aa][Ss][Hh][Ii][Nn][Gg][Tt][Oo][Nn], D\. ?C\.|Unclassified)$|^\W*Remainder of (?:this )?page|astern Time$|^/s/ |^(?:Presiding )?Judge, United|^(?:United States )?(?:Foreign )?Intelligence Surveillance Court$|^(?:[A-Z]\. ?)?[A-Z]{4,} [A-Z]\. ?[A-Z]{4,}(?: IV)?(?: Judge, United .*)?$|^IN RE APPLICATION OF THE|^ORDER REQUIRING THE PRODUCTION|^OF TANGIBLE THINGS|ocket Number: BR|^IT IS SO ORDERED\.$|^Date\W*(?:Time)?$|^\W*\d\d-\d\d-\d{4} P|MARY A\S*\s?McLAUGHLIN|MOSMAN May$|emainder of this page|^The remainder|Deputy Clork|^Security Procedures Established Purs|F\. DENNIS SAYLOR')
DONE = re.compile(r'(?:SO ORDERED|[Ee]ntered|ENTERED|SIGNED|Signed|ISSUED|Issued|DATED|Dated)\b.{0,70}$')


def pitch(main):
    d = sorted(b.mid - a.mid for a, b in zip(main, main[1:]))
    return d[len(d) // 2] if d else 99



# ---------------------------------------------------------------- the reader's files
OWN = re.compile(r'^(\d+) (F\.[234]d|F\.4th|F\. Supp\.(?: [23]d)?) (\d+)$')
CITE = r'(?<![\d-])(\d{1,4})\s*((?:F\. ?[23]d|F\. ?4th|F\. ?Supp\. ?[23]d)\s*\d{1,4})(?!\d)'
REVIEW = 'Court of Review'
SUBJECTS = [        # words, how often they must appear
    ('Constitution › Fourth Amendment', r'\bFourth Amendment|unreasonable search|reasonable expectation of privacy', 3),
    ('Constitution › First Amendment', r'\b[Ff]irst [Aa]mendment|qualified right of access|right of (?:public )?access', 3),
    ('Constitution › Standing and the power of the court', r'\bArticle III\b|\binjury[- ]in[- ]fact\b', 3),
    ('Constitution › Separation of powers', r'[Ss]eparation of powers', 2),
]
SUBJECTS = [(k, re.compile(x), n) for k, x, n in SUBJECTS]


class Own(Links):
    def place(self, v, p):
        return self.dec(int(v) + series(p), int(re.search(r'(\d+)$', p).group(1)), True)


def series(p):
    """One number for a volume of any reporter"""
    k = re.sub(r'\d+$', '', re.sub(r'[ .]', '', p))
    return {'F2d': 0, 'F3d': 2000, 'F4th': 4000, 'FSupp': 6000, 'FSupp2d': 8000, 'FSupp3d': 10000}.get(k, 20000)


def older():
    """The decisions the reporters printed, from CourtListener -> rows and texts, for the ones OLDER names"""
    import claims_older as O
    with open(os.path.join(RAW, 'keep.json'), encoding='utf-8') as f:
        pdf = {slug(r): r[4][0][0] for r in json.load(f) if r[4]}
    for c in ('fisc', 'fiscr'):
        for p in sorted(glob.glob(os.path.join(CL, c, 'cases-*.jsonl.gz'))):
            with gzip.open(p, 'rt', encoding='utf-8') as f:
                for r in map(json.loads, f):
                    if int(r['id']) in OLDER:
                        name, by, kind, topic, cite, docket, start, page = OLDER[int(r['id'])]
                        items, notes = tidy(*O.text(r, OWN), start)
                        for old, new in FIX.get(r['id'], []):
                            for run in [y for x in items for y in x[1]] + [y for n in notes for y in n]:
                                run[0] = run[0].replace(old, new)
                        yield ({'id': f"{r['date'][:4]}-c{r['id']}", 'name': name, 'by': by, 'day': r['date'], 'dk': docket, 'kind': kind, 'topic': topic, 'cite': cite,
                                'url': pdf[page] if page else '', 'review': docket.startswith('FISCR'), 'scan': 0}, items, notes)


def tidy(items, notes, start):
    """A printed decision without its caption, its notes out of the text, and without the paragraph numbers a publisher added"""
    items = [[x[0], spaced(x[1]), *x[2:]] for x in items if x[0] != 'row']
    notes = [spaced(n) for n in notes]
    words = lambda x: ''.join(t for t, _ in x[1]).strip()
    items = items[next(i for i, x in enumerate(items) if start.lower() in words(x)[:60].lower()):]
    if re.search(r'^(?:\W*per curiam|[A-Z. ]+, [\w ]*Judge)\W*$', words(items[0]), re.I):
        items = items[1:]
    end = next((i for i, x in enumerate(items) if words(x) == 'NOTES'), len(items))
    notes = [n for n in notes if words([0, n]) != 'Notes:']
    for x in items[end + 1:]:
        if re.match(r'\[(?:\d+|\*)\]', words(x)) or not notes:
            notes.append(x[1])
        else:
            notes[-1] = notes[-1] + [[' ', False]] + x[1]
    note = lambda m: '*' if m[1] == '*' else m[1].translate(SMALL)
    numbered = sum(bool(re.match(r'\d+\. ', words(x))) for x in items) > .6 * len(items)
    out, gone = [], 0
    for x in items[:end]:
        if re.fullmatch(r'[A-Z. ]+, [\w ]*Judge\.', words(x)):
            continue
        if numbered:
            m = re.match(r'(\d+)(?:\. *|$)', words(x))
            if m and int(m[1]) == gone + 1:
                gone += 1
                x[1] = strip(x[1], r'\s*\d+(?:\.\s*|\s*$)') or [['* * * *', False]]
                x[1][:1] = [['(' + x[1][0][0], x[1][0][1]]] if x[1] and re.match(r'[A-Z]\) ', x[1][0][0]) else x[1][:1]
            elif re.match(r'\. ', words(x)):
                x[1] = strip(x[1], r'\s*\.\s*')
        if not words(x):
            continue
        x[1] = spaced([[re.sub(r'\[(\d{1,2}|\*)\]', note, t), i] for t, i in x[1]])
        if re.match(r'Id\.|\d+ U\.S\.C', words(x)):
            x[0] = 'p'
        elif re.fullmatch(r'\d', words(x)) or re.match(r'The \d{4} \w+$', words(x)) or len(words(x)) < 90 and titled(words(x).rstrip('.')) and not re.search(r'\d{3}|§', words(x)):
            x[0] = 'h'
        out.append(x)
    ready = []
    for n in notes:
        n = [[re.sub(r'^\[(\d{1,2}|\*)\]', note, t) if j == 0 else t, i] for j, (t, i) in enumerate(n)]
        n[0][0] = re.sub(r'^([⁰¹²³⁴-⁹]+|\*)\s*', r'\1 ', n[0][0])
        ready.append(n)
    return out, ready


def spaced(runs):
    """[[words, italic]] with the marks of Windows as real ones and the space between words and italics that the file lost"""
    out = []
    for t, i in runs:
        t = re.sub(r'[\x80-\x9f]', lambda m: m[0].encode('latin-1').decode('cp1252', 'ignore'), re.sub(r'(?<=[⁰¹²³⁴-⁹])(?=[A-Z])', ' ', t))
        if out and i != out[-1][1] and re.search(r'[a-z,)]$|[⁰¹²³⁴-⁹]$', out[-1][0]) and re.match(r'[A-Za-z]', t):
            t = ' ' + t
        out.append([t, i])
    return out


def strip(runs, rx):
    """Take what rx matches off the front of [[words, italic]]"""
    n = len(re.match(rx, ''.join(t for t, _ in runs))[0])
    out = []
    for t, i in runs:
        out.append([t[n:], i])
        n = max(0, n - len(t))
    return [x for x in out if x[0]]


def twice(items, notes, cid):
    """A poor scan read against CourtListener's reading of it: a word that is no word gives way to the one the other reading has there"""
    import difflib
    import claims_older as O
    r = next(r for p in glob.glob(os.path.join(CL, 'fisc*', 'cases-*.jsonl.gz')) for r in map(json.loads, gzip.open(p, 'rt', encoding='utf-8')) if int(r['id']) == cid)
    other = [w for x in O.text(r, OWN)[0] if x[0] != 'row' for w in ''.join(t for t, _ in x[1]).split()]
    core = lambda w: re.sub(r'^\W+|\W+$', '', w)
    odd = lambda w: len(w) > 1 and re.fullmatch(r"[A-Za-z][a-z'’]*", w) and (w in ('ot', 'aud', 'ta', 'ave', 'ox', 'fo', 'ate', 'js') or not known(w.lower()))
    texts = [x[1] for x in items] + notes
    mine = [[i, w] for i, t in enumerate(texts) for w in t.split()]
    n = 0
    for op, a, b, c, d in difflib.SequenceMatcher(None, [w for _, w in mine], other, autojunk=False).get_opcodes():
        if op == 'replace' and b - a == d - c:
            for m, o in zip(mine[a:b], other[c:d]):
                x, y = core(m[1]), core(o)
                if odd(x) and not odd(y) and re.fullmatch(r'[A-Za-z][a-z]+', y) and difflib.SequenceMatcher(None, x, y).ratio() >= .5:
                    m[1], n = m[1].replace(x, y), n + 1
    print(f'{n} words from the second reading')
    texts = [' '.join(w for j, w in G) for _, G in itertools.groupby(mine, key=lambda m: m[0])]
    return [[x[0], t, *x[2:]] for x, t in zip(items, texts)], texts[len(items):]


def order(note):
    """The number a note starts with"""
    return int(re.match('[⁰¹²³⁴-⁹]+', note)[0].translate(str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')))


def filings():
    """The decisions on the court's own site"""
    with open(os.path.join(RAW, 'keep.json'), encoding='utf-8') as f:
        L = {slug(r): r for r in json.load(f)}
    for k, (name, by, kind, topic) in KEEP.items():
        r = L.get(k) or [[EXTRA[k][0]], '', '', [EXTRA[k][1]], [[EXTRA[k][2], 0]]]
        with open(os.path.join(RAW, 'tsv', k + '.json'), encoding='utf-8') as f:
            items, notes = layout(json.load(f), PAGES.get(k, 0))
        day = DATES.get(k, r[0][0])
        dk = DOCKETS.get(k) or ', '.join(r[3])
        if k in SECOND:
            items, notes = twice(items, notes, SECOND[k])
        fixes = FIX.get(k, [])
        for old, new in fixes:
            hits = [x for x in items if x[1] == old] or [x for x in items if new and old in x[1]] or [n for n in range(len(notes)) if old in notes[n]]
            if len(hits) != 1:
                raise SystemExit(f'{k}: {len(hits)} places for the repair of {old!r}')
            if isinstance(hits[0], int):
                notes[hits[0]] = notes[hits[0]].replace(old, new)
                continue
            x, at = hits[0], items.index(hits[0])
            if new[:2] in ('h:', 'p:'):
                x[0], new = new[0], new[2:]
            if new.startswith('+'):
                items[at - 1][1] = joined(items[at - 1][1], x[1].replace(old, new[1:]))
                del items[at]
            else:
                x[1] = x[1].replace(old, new)
        for old, mark in MOVE.get(k, []):
            x, = [x for x in items if x[1].startswith(old)]
            items.remove(x)
            at = next((i for i, n in enumerate(notes) if n.startswith(mark + ' ')), None)
            if at is None:
                notes.insert(next((i for i, n in enumerate(notes) if re.match('[⁰¹²³⁴-⁹]', n) and order(n) > order(mark)), len(notes)), f'{mark} {x[1]}')
            else:
                notes[at] += ' ' + x[1]
        clerk = r'(?:LeeAnn|Deputy|[Cc]ertify that this).{0,90}(?:correct|orig|copy|CODY)|Shiei Vapiay'                    # her stamp, beside or below the last note
        notes = ['' if re.search(clerk, n) and len(n) < 160 else re.sub(r'(?:United States Foreign Intelligence Surveillance Court )?(?:G Win I, )?LeeAnn Flynn .{0,140}$', '', n) for n in notes]
        items = [x for x in items if x[1].strip() and not (len(x[1]) < 160 and re.search(clerk, x[1]))]
        items = [x if x[0] != 'h' or len(x[1]) < 260 else ['p', *x[1:]] for x in items]
        yield ({'id': f"{day[:4]}-{re.sub(r'[^a-z0-9]+', '-', dk.split(',')[0].lower()).strip('-')}-{day[5:7]}{day[8:]}", 'name': name, 'by': by, 'day': day, 'dk': dk, 'kind': kind, 'topic': topic,
                'cite': PRINTED.get(k, ''), 'url': r[4][0][0], 'review': dk.startswith('FISCR'), 'scan': 3}, [[x[0], [[x[1], False]], x[2]] for x in items], [[[n, False]] for n in notes if n.strip()])


def write(path, obj):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def main():
    got = sorted([*older(), *filings()], key=lambda x: (x[0]['day'], x[0]['id']))
    rows = [r for r, _, _ in got]
    for k, n in collections.Counter(r['id'] for r in rows).items():
        if n > 1:                                          # two decisions in one case on one day
            for j, r in enumerate([r for r in rows if r['id'] == k][1:], 2):
                r['id'] += f'-{j}'
    for r in rows:
        m = OWN.match(r['cite'])
        r['v'], r['p'] = (int(m.group(1)) + series(m.group(2)), int(m.group(3))) if m else (0, 0)
        r['show'] = r['cite'] or (r['dk'] if r['dk'].startswith('N') else 'No. ' + r['dk'].split(',')[0])
    L, by, done = Own([r for r in rows if r['v']], supreme(), CITE, 2004), collections.defaultdict(list), {}
    for r, items, notes in got:
        cited, out, last, y = [], [], 0, int(r['day'][:4])
        for kind, runs, page in items:
            if kind == 'row':
                continue
            pcs = L.mark(runs, y, r['id'], cited)
            if pcs:
                out.append(['h', pcs] if kind == 'h' else ['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
                last = page if kind != 'h' else last
        done[r['id']] = {'p': out, 'f': [n for n in (L.mark(n, y, r['id'], cited) for n in notes) if n], 'cites': list(dict.fromkeys(cited)), 'scan': r['scan']}
        full = ' '.join(''.join(t for t, _ in x[1]) for x in items if x[0] != 'row') + ' '.join(''.join(t for t, _ in n) for n in notes)
        r['sub'] = [k for k, rx, n in SUBJECTS if len(rx.findall(full)) >= n] + [r['topic']] + [REVIEW] * r['review']
        r['odd'] = measure(full)['rate']
        for c in done[r['id']]['cites']:
            by[c].append(r['id'])
    con = sum(any(k.startswith('Constitution') for k in r['sub']) for r in rows)
    print(len(rows), 'decisions;', sum(r['review'] for r in rows), 'of the Court of Review;', con, 'constitutional;', sum(len(t['cites']) for t in done.values()), 'links between them')
    print('  most odd words:', sorted(((r['odd'], r['id']) for r in rows), reverse=True)[:6])
    if '--check' in sys.argv:
        return
    shutil.rmtree(OUT, ignore_errors=True)
    label = {r['id']: [r['name'], r['by'], r['day'], r['show'], ''] for r in rows}
    years = collections.defaultdict(list)
    for r in rows:
        i, t = r['id'], done[r['id']]
        dockets = set(r['dk'].split(', ')) if re.search(r'\d', r['dk']) else set()
        t.update(by=by[i], same=[o['id'] for o in rows if o is not r and dockets & set(o['dk'].split(', '))], ap=[])
        t['n'] = {k: label[k] for k in [*t['by'], *t['cites'], *t['same']]}
        write(f'tx/{i}.json', t)
        years[int(r['day'][:4])].append([i, r['name'], r['by'], int(r['day'][:4]), r['dk'], r['url'], [r['kind']], [], len(by[i]), 1, r['day'], '', '', r['show'], r['sub']])
    write('v/all.json', [x for _, G in sorted(years.items()) for x in G])
    for y, G in years.items():
        write(f'v/{y}.json', G)
    n = collections.Counter(k for r in rows for k in r['sub'])
    first = [k for k, _, _ in SUBJECTS]
    write('index.json', {'got': time.strftime('%Y-%m-%d'), 'total': len(rows), 'texts': len(rows), 'all': 1, 'vols': [[y, len(G), y, y] for y, G in sorted(years.items())],
                         'subjects': [k for k in first if n[k]] + sorted((k for k in n if k not in first and k != REVIEW), key=lambda k: -n[k]) + [REVIEW], 'constitution': con})


def scan():
    """Home addresses, numbers and the like that are left, for a person to read. Prints counts alone, since the repo is public"""
    import district_courts as D
    n, out = collections.Counter(), []
    for f in sorted(glob.glob(os.path.join(OUT, 'tx', '*.json'))):
        with open(f, encoding='utf-8') as g:
            t = json.load(g)
        for x in [p[1] for p in t['p']] + t['f']:
            q = ''.join(p if isinstance(p, str) else p[1] for p in x)
            for k, rx in D.RX_LOOK:
                for m in rx.finditer(q):
                    n[k] += 1
                    out.append(f'{k}\t{os.path.basename(f)[:-5]}\t{q[max(0, m.start() - 110):m.end() + 60]}')
            if D.private(q):
                n['PRIVATE'] += 1
                out.append(f'PRIVATE\t{os.path.basename(f)[:-5]}\t{q[:400]}')
    with open(os.path.join(RAW, 'scan.tsv'), 'w', encoding='utf-8') as g:
        g.write('\n'.join(out))
    print('scan:', dict(n))


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--read' in sys.argv:
        read()
    elif '--scan' in sys.argv:
        scan()
    else:
        main()
