"""Strip digest-style subject headings and trailing case citations from student-note titles.

Old recent-case notes (Harvard, Yale, Virginia, Columbia, Michigan, Seton Hall, North Carolina ...) came with titles like
  "Constitutional Law. Freedom of Speech. Teachers Have Right to ... in Classroom. James v. Board of Education, 461 F. 2d 566 (2d Cir.) ..."
  "Constitutional Law - Freedom of Religion - Judicially Mandated Blood Transfusion ... - John F. Kennedy Memorial Hosp. v. Heston, 58 N.J. 576 (1971)."
clean_title() returns the headline alone ("Teachers Have Right to ... in Classroom"), or None when the title is not of that form.

Rules (strict, so a real title is never cut):
  - Segments are split on ". " (dot style) or " - " (dash style); abbreviations (v., Co., U. S., Cir., Mr. ...) never end a segment.
  - Trailing citation: from the first segment that starts a case name ("X v. Y", In re, Ex parte, ...) or a statute cite to the end,
    and only when that tail ends in a citation (a year or court in parentheses, or a reporter / Stat. / U.S.C. cite).
  - Leading headings: the first segment must be a known digest heading (HEADINGS, or a short "... Law" / "... Amendment" phrase).
    Further short segments (up to 8 words, no verdict words like Held/Holds/Unconstitutional) are sub-headings while a longer
    segment still follows.
  - Exactly one headline must remain; titles that hold several notes, or nothing but headings and a case, are left alone.
fix_titles.py applies this to site-data/articles/articles.js (keeping the original in `tf`); merge_new.py and merge_recent.py apply it to new records.
"""
import re

HEADINGS = set(x.strip().lower() for x in '''
Constitutional Law|State Constitutional Law|Constitutional Law of Other Countries|Comparative Law|Federal Courts|Federal Jurisdiction|
Federal Procedure|Federal Practice|Federal Habeas Corpus|Habeas Corpus|Taxation|Income Taxes|Inheritance Taxes|State and Local Taxation|
First Amendment|Fourth Amendment|Fifth Amendment|Sixth Amendment|Eighth Amendment|Fourteenth Amendment|Second Amendment|
Due Process|Due Process of Law|Equal Protection|Equal Protection of the Laws|Establishment Clause|Free Exercise Clause|Commerce Clause|
Administrative Law|Labor Law|Labor Relations|Interstate Commerce|Criminal Law|Criminal Procedure|Criminal Law and Procedure|Courts|
Eminent Domain|Public Utilities|Civil Rights|Statutes|Elections|Election Law|Corporations|Foreign Corporations|Mandamus|Carriers|
Contempt|Public Officers|Aliens|Admiralty|Injunctions|Schools|Schools and School Districts|Extradition|Trusts|Zoning|Bankruptcy|
Evidence|Police Power|Intoxicating Liquors|States|Workmen's Compensation|Workmen's Compensation Acts|Contracts|Sales|Conflict of Laws|
Banks and Banking|Separation of Powers|Tort Law|Torts|Federalism|State Constitutions|Environmental Law|Municipal Corporations|Legislation|
Sovereign Immunity|Civil Procedure|International Law|Search and Seizure|Searches and Seizures|Military Law|Right to Counsel|Insurance|
Trade Regulation|Trade Restraints|Securities|Securities Regulation|Antitrust|Antitrust Law|Debtor and Creditor|Armed Services|
Colleges and Universities|Attorneys|Attorney and Client|Poverty Law|Libel and Slander|Defamation|Adoption|Wills|Local Government Law|
Real Property|Property|Future Interests|Fluoridation|Freedom of Speech|Freedom of the Press|Freedom of Religion|Freedom of Association|
Religion|Speech|Juries|Jury|Jury Trial|Trial by Jury|Indians|Native Americans|Immigration|Immigration Law|Family Law|Domestic Relations|
Husband and Wife|Parent and Child|Infants|Juvenile Courts|Prisons|Prisoners|Officers|Public Officials|Elections and Voting|Voting|
Voting Rights|Health Law|Education|Education Law|Communications|Communications Law|Copyright|Patents|Trademarks|Remedies|Damages|
Declaratory Judgments|Judgments|Res Judicata|Appeal and Error|Pleading|Procedure|Practice|Jurisdiction|Venue|Removal of Causes|
Workers' Compensation|Unemployment Compensation|Social Security|Welfare|Public Welfare|Employment Discrimination|Employment Law|
Civil Service|Licenses|Occupational Licensing|Obscenity|Censorship|Searches|Self-Incrimination|Double Jeopardy|Treaties|War|
War Powers|Foreign Affairs|National Security|Government Employees|Public Employees|Taxation of Federal Instrumentalities|
Intergovernmental Immunity|Political Questions|Standing|Mootness|Ripeness|Justiciability|Legislatures|Legislative Investigations|
Apportionment|Reapportionment|Constitutional Law and Civil Rights|Constitutional Criminal Procedure|Criminal Justice|Sentencing|
Capital Punishment|Death Penalty|Prisoners' Rights|Mental Health|Abortion|Privacy|Right of Privacy|Gun Control|Firearms|
Telecommunications|Internet Law|Cyberlaw|Energy Law|Water Law|Natural Resources|Oil and Gas|Mines and Minerals|Labor|
Unions|Picketing|Strikes|Master and Servant|Negligence|Nuisance|Landlord and Tenant|Mortgages|Garnishment|Usury|Gambling|
Food and Drugs|Health|Hospitals|Physicians and Surgeons|Physicians|Bills and Notes|Negotiable Instruments|Agency|Partnership|
Corporate Law|Securities Law|Tax|Tax Law|Federal Taxation|State Taxation|Estate Tax|Gift Tax|Customs|Tariffs|Postal Service|
Mails|Radio|Television|Broadcasting|Press|Libel|Constitutional Law -- Due Process|Federal-State Relations|Federal Preemption|Preemption
'''.replace('\n', '').split('|') if x.strip())
NOT_HEADINGS = {'developments in the law', 'symposium', 'book review', 'book reviews', 'note', 'notes', 'comment', 'comments',
                'recent cases', 'recent decisions', 'the supreme court', 'foreword', 'introduction'}
# a segment never ends at these words (the "." belongs to an abbreviation)
ABBR = set('''v vs no nos co cos corp inc ltd bros dist comm'n ass'n dep't dept ry r.r ct cir cert sup app div jud super mfg nat'l int'l
mr mrs ms dr jr sr st ave bd bldg ctr gov govt gen atty ex rel et al cf id ibid sec secs art arts ch cl amend const ed eds vol pt pts
supp misc d f s l n e w u ann rev stat code tit fed reg op ops dec cong sess res pub priv h.r s.j t.c b.r cl.ct ct.cl f.2d f.3d f.4th
n.y n.j n.c n.d s.c s.d n.h n.m w.va mass cal ill pa ind fla wash tex ky tenn ga ala miss la ark mo kan neb okla colo ariz nev
ore mich wis minn conn md del va vt me mont wyo ida utah alaska haw r.i p.r d.c iowa ohio cty twp sch hosp univ u.s.c c.f.r
gen'l admin'r ex'r adm'r m.d n.v s.a s.p.a plc l.p l.l.c llc assoc ass'ns jan feb mar apr jun jul aug sept sep oct nov dec
pac rep atl so wl reh'g en banc etc ins min mill mfrs bancorp sav fin ind'l elec tel transp ry r'y ass'n'''.split())
VERDICT = re.compile(r"\b(?:held|holds?|holding|upheld|uphold|is|are|was|were|not|has|have|had|may|must|does|do|did|can|cannot|will|"
                     r"invalid|valid|unconstitutional|constitutional|violates?|violation|denied|granted|requires?|permits?|"
                     r"bars?|allowed|refused|sustained|struck|void|overruled|reversed|affirmed|re-examined|revisited|upholds|invalidates|strikes|finds|"
                     r"rejects|deems|recognizes|becomes|announces|adopts|preserves|defines|denies|expands|mandates?|creates|limits|extends)\b", re.I)
STATUTE_START = re.compile(r"^(?:Pub\.\s*L\.|Act of (?:[A-Z][a-z]+\.? \d+, )?\d{4}\b|[A-Z][\w.'’ ]{0,80}?\bAct\b(?: of \d{4})?,|\d+ U\.\s?S\.\s?C\.|[A-Z][a-z]{1,5}\. (?:Const|Laws|Stat|Rev|Code)\b|[A-Z][a-z]+ (?:Const|Rev|Gen)\. (?:Laws|Stat|Code|art)\b)")
# the tail must hold a citation: a reporter cite (461 F. 2d 566, 45 S. E. 327), a statute cite, or a court/year parenthetical
CITE = re.compile(r"\b\d+\s+(?:\(?[A-Z][\w.'()]*\s?){1,5}\d+\b|\bStat\.\s*\d+|\bU\.\s?S\.\s?C\.|\bch\.\s*\d+|"
                  r"\([^()]*\b(?:1[6-9]\d\d|20\d\d)\)|\((?:[A-Z][a-z]*\.?\s?){1,3}\)\.?\s*$")


def _segments(t, dash):
    """Split a title into (segment, separator) pieces."""
    if dash:
        parts = re.split(r'(\s+(?:-{1,3}|–|—)\s+)', t)
    else:
        parts = re.split(r'((?:(?<=[a-z0-9)\]"”’\'])|(?<=\b[A-Z]{3})|(?<=\b[A-Z]{4}))\.\s+(?=["“(]?[A-Z]))', t)
    segs, buf = [], ''
    for i in range(0, len(parts), 2):
        piece = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ''
        buf += piece
        last = re.findall(r"[\w'’.]+$", buf)
        last = last[0].lower().rstrip('.') if last else ''
        if sep and not dash and (last in ABBR or re.fullmatch(r'[a-z]', last) or re.fullmatch(r'(?:[a-z]\.)+[a-z]', last)):
            buf += sep; continue          # "v. ", "Co. ", "U. S." : not a segment end
        segs.append(buf.strip())
        buf = ''
    if buf.strip():
        segs.append(buf.strip())
    return segs


def is_heading(s):
    k = s.strip().strip('.').strip().lower().replace('’', "'")
    if k in NOT_HEADINGS:
        return False
    if k in HEADINGS:
        return True
    w = k.split()
    return 1 < len(w) <= 4 and w[-1] in ('law', 'amendment', 'clause') and not VERDICT.search(k) and not re.search(r'\bv\b|\d', k)


ENDWORDS = set('a an the and or but nor of to in on at by for from with within without under over upon into onto between against '
               'among through as than via per toward towards'.split())


SUBVERDICT = re.compile(r"\b(?:held|holds?|holding|upheld|uphold|is|are|was|were|not|has|have|had|may|must|does|do|did|can|cannot|"
                        r"will|invalid|valid|violates?|denied|granted|requires?|permits?|bars?|allowed|refused|sustained|struck|"
                        r"void|overruled|reversed|affirmed)\b", re.I)


def _is_sub(s):
    """A digest sub-heading: "Freedom of Speech", "Suits to Which a State Is a Party", "Section 1983", "Transportation Act of 1920"."""
    w = s.split()
    k = re.sub(r"\b(?:which|whom)(?:\s+\S+){1,5}$", '', s, flags=re.I)             # short relative clause: "... to Which a State Is a Party"
    k = re.sub(r"\b(?:Section|Sections|Title|Article|Rule|Act of|Amendment)\s+[\dIVXL]+\b|\b(?:of|Act)\s+1[789]\d\d\b", '', k)
    return len(w) <= 10 and w[-1].lower() not in ENDWORDS and not SUBVERDICT.search(k) and not re.search(r'\bv\.|\d|[?!"“]', k)


CONNECT = set("of the and for in on at de la le von van ex rel rel. et al al. & d' du del des ins. co. no. a to from against".split())


def _abbr_pieces(x):
    """True when every '. ' break inside a case name follows a short abbreviation (Pub. Educ. & Relig.), not a sentence end."""
    pieces = _segments(x, False)
    return all(len(p.split()) <= 4 and len((re.findall(r"[\w'’]+$", p) or [''])[0]) <= 5 for p in pieces[:-1])


def _case_start(seg):
    """True when seg opens with a case name: In re / Ex parte ..., or capitalized words then "v." (no verdict words)."""
    if re.match(r"(?:In re|Ex[- ]parte|Ex rel\.?|Matter of|In the Matter of|Petition of|Application of|Estate of|Opinion of the Justices|"
                r"Advisory Opinion)\b", seg, re.I):
        return True
    m = re.match(r"(.{1,140}?)\s+v\.?\s+([^;(]*?)(?=,\s*\d|,\s*(?:Cr\.|No\.|Cert|Reh|\d)|\s*\(|\s+\d|\s*;|\s*:|\.?\s*$)", seg)
    if not m:
        return False
    left, right = m.group(1).split(), m.group(2).split()
    return len(left) <= 15 and len(right) <= 15 and not VERDICT.search(m.group(1) + ' ' + m.group(2)) \
        and all(w[:1].isupper() or w[:1].isdigit() or w.lower() in CONNECT for w in left + right) \
        and _abbr_pieces(m.group(1)) and _abbr_pieces(m.group(2))


def _cite_tail(segs, sep='. '):
    """Index of the first segment of a trailing citation, or len(segs)."""
    for i in range(1, len(segs)):
        tail = sep.join(segs[i:])
        if _case_start(tail) or STATUTE_START.match(tail):
            return i if CITE.search(tail) else len(segs)
    return len(segs)


def _case_name(seg):
    """'Tinker v. Independent Community School District, 89 S. Ct. 733 (1969)' -> 'Tinker v. Independent Community School District'."""
    n = re.split(r",\s*(?:\d|\(|Cr\.|No\.|Cert)|\s+\d+\s+[A-Z]|\s+\(|;", seg)[0].strip().rstrip('.,;')
    return n if _case_start(n) and len(n) <= 90 else ''


def clean_title(t):
    if not t or len(t) < 25:
        return None
    t0 = re.sub(r'\s+', ' ', t).strip()
    dash = bool(re.match(r"^[A-Z][\w'’,& ]{2,60}?\s+(?:-{1,3}|–|—)\s+", t0))
    dot = bool(re.match(r"^[A-Z][\w'’,&:\- ]{2,60}?\.\s+[\"“(]?[A-Z]", t0))
    if not (dash or dot):
        return None
    dash = dash and not (dot and is_heading(re.split(r'\.\s', t0)[0]))
    segs = _segments(t0, dash)
    if len(segs) < 2 or not is_heading(segs[0]):
        return None
    sep = ' - ' if dash else '. '
    end = _cite_tail(segs, sep)
    if dash and end == len(segs):         # dash style with the case after a period: "... - Plain View Doctrine. Texas v. Brown, 103 S. Ct. 1535"
        last = _segments(segs[-1], False)
        k = _cite_tail(last)
        if 0 < k < len(last):
            segs = segs[:-1] + ['. '.join(last[:k]), '. '.join(last[k:])]
            end = len(segs) - 1
    cases = [c for c in (_case_name(x) for x in re.split(r';\s*', '. '.join(segs[end:]))) if c]
    body = segs[:end]
    i = 1
    while i < len(body) - 1 and _is_sub(body[i]):
        i += 1
    rest = body[i:]
    if len(rest) != 1:
        return None                       # several notes in one record, or no headline left
    h = rest[0].strip().rstrip('.').strip()
    h = re.sub(r"\.?\s*\((?:In re |Ex parte )?[^()]*?\bv\.[^()]*\)$", '', h)        # "... Rights. (Widmar v. Vincent)"
    for m in re.finditer(r",\s+", h):                                            # "..., South Carolina v. Katzenbach, 86 S. Ct. 803"
        tail = h[m.end():]
        if _case_start(tail) and CITE.search(tail):
            cases.insert(0, _case_name(tail))
            h = h[:m.start()]
            break
    cases = [c for c in cases if c]
    if len(h.split()) < 3 or is_heading(h) or _case_start(h) and ':' not in h and not VERDICT.search(h):
        return None                       # only a heading, a case name or a fragment left
    if len(h.split()) < 6 and not VERDICT.search(h):
        prev = body[i - 1].strip().rstrip('.') if i >= 2 else ''
        if len(prev.split()) >= 3 and ':' not in prev and not is_heading(prev):
            h = prev + ': ' + h           # "Limitation of Police Power: Prohibition of Employment Agencies"
        elif cases:
            h += (' ' if h[-1] in '?!' else ': ') + cases[0]   # "Right of Free Speech: Tinker v. Independent Community School District"
        else:
            return None                   # "Constitutional Law -- Fighting Words or Free Speech?": the heading is part of the title
    if h[:1] in '"“' and h.count('"') + h.count('“') + h.count('”') == 1:
        h = h[1:]
    h = re.sub(r'\s+:', ':', h)
    return h if h != t0 else None


if __name__ == '__main__':
    import sys
    for line in sys.stdin:
        print(clean_title(line.strip()))
