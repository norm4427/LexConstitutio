"""Takes Social Security numbers out of texts. Courts and agencies printed some in opinions, mostly before 2000.

mask(s) works on plain words and on the JSON of a page's file alike: it never reaches past a quotation mark or bracket. A number is
taken out when the words before it call it a Social Security number, or when it has the form nnn-nn-nnnn and nothing marks it as a
docket, contract, rule or page number. Every builder that writes opinion texts calls it last, so a rebuild cannot bring one back.
"""
import re

OUT = '[number left out]'
D = '[-\u2010-\u2015\u2212]'
FORM = re.compile(rf'(?<![\w.$§/%=-])\d{{3}} ?{D} ?\d\d ?{D} ?\d{{4}}(?![\w/%]|{D}\w|-?final|\.pdf|, \d{{4}}\b \(| \(Tex\b)')
NAMED = re.compile(r'((?:[Ss]ocial [Ss]ecurity|SOCIAL SECURITY)(?: [Aa]ccount| ACCOUNT)? (?:[Nn]umbers?|NUMBERS?|[Nn]o\.|[Cc]ards?|#)[^"{}\[\]\d]{0,60}?|\bSSA?N\b[^"{}\[\]\d]{0,12}?|\b(?:SS|S\.S\.) ?(?:No\.?|#) ?)(?<![\w.$-])(\d{3}[-\u2010-\u2015. ]{0,3}[\dA-Z]\d[-\u2010-\u2015. ]{0,3}\d{4})(?![\w-])')
# the same after its name with what a scanner did to it: a letter for a digit, spaces inside
X = r'[\dOoIlSBAZ]'
BROKEN = re.compile(rf'((?:[Ss]ocial [Ss]ecurity|SOCIAL SECURITY)(?: [Aa]ccount)? (?:[Nn]umber|NUMBER|[Nn]o\.|#)[^"{{}}\[\]\d]{{0,20}}?|\bSSA?N\b[^"{{}}\[\]\d]{{0,12}}?)(?<![\w.$-])((?:{X} ?){{3}}{D} ?(?:{X} ?){{2}}{D} ?(?:{X} ?){{3}}{X})(?![\w-])')
# a court that hid only the last four
PART = re.compile(rf'(?<![\w.-])\d{{3}}{D}\d\d{D}(?:[xX]{{4}}|\*{{4}})(?!\w)')
# what makes it another kind of number: a rule, a page, a docket, a contract
RULE = re.compile(r'(?:\b(?:OAR|WAC|AC|A\.R\.|MOU|FPMR|TM|Code|[Cc]odified as|[Rr]ules?|[Rr]egulations?|[Ss]ections?|r\.)(?: §)? ?|§+ ?(?:\d+ ?[-\u2010-\u2015] )?|\b(?:[Oo]p\.|[A-Z]\.\d?d?) at |\d at |\d(?:d|th|nd|rd)? \d{1,4}, |\bSOAH (?:[Dd]ocket |DOCKET )?N[Oo0]\.? ?|\bsoAH NO\. ?)$', re.S)
OTHER = re.compile(r'(?:\bNos?\.? ?|\b(?:[Dd]ocket|[Cc]ontract|[Cc]ase|[Aa]ccount|[Cc]laim|RFP|[Pp]ermit|[Pp]roject|[Ll]oan|[Pp]arcel|[Pp]olicy|[Oo]rder|[Rr]eport|[Tt]el\w*|[Pp]hone|[Ff]ax)\.?(?: [Nn]umbers?| [Nn]os?\.?|:)? ?#?|\b[Ss]erial [Nn]umber |\bapplication \()$')
# where the "file number" was the person's own: Pennsylvania's pension boards, Minnesota's workers' compensation court, Social Security appeals, old driver's licences
OWN = re.compile(r'\b(?:SSA?N?|[Ss]ocial [Ss]ecurity)\b[^"]{0,40}$|Employe{1,2}s.{1,2} Retirement Board[^"]{0,50}$|[Ll]icense\b[^"]{0,90}, to wit: No\. $|\bTrust Account number $|\bDebt No\.[^"]{0,30}$')
AFTER = re.compile(r'^,?[^"]{0,40}\(?(?:WCCA|W\.C\.C\.A|Minn\. Workers|HHS Appeals Council|Social Security)')
# the same nine digits written for "none"
NONE = re.compile(r'^(\d)\1*$|^123456789$|^0{3}|^\d{3}00|0000$')


def mask(s):
    crim = re.search(r'\bI[KNS]\d\d ?-', s)       # Delaware's criminal dockets, IK77-07-0012, read as 177-07-0012

    def other(m):
        near = s[max(0, m.start() - 160):m.start()]
        if crim and re.match(r'1[678]\d-(?:0[1-9]|1[0-2])-', m[0]) or ' ' in m[0] and re.search(r'\bv\. [A-Z][^"]{2,40}, $', near):       # a page range set with spaces
            return True
        return RULE.search(near) or OTHER.search(near) and not OWN.search(near) and not AFTER.search(s[m.end():m.end() + 70])

    def form(m):
        return m[0] if NONE.search(re.sub(r'\D', '', m[0])) or m[0][:3] in kin or other(m) else OUT

    def named(m):
        return m[0] if NONE.search(re.sub(r'\W|_', '', m[2])) else m[1] + OUT
    for _ in range(9):       # a list after one "Social Security numbers"
        new = NAMED.sub(named, s)
        if new == s:
            break
        s = new
    s = BROKEN.sub(lambda m: m[1] + OUT if sum(c.isdigit() for c in m[2]) >= 7 and not NONE.search(re.sub(r'\W|_', '', m[2])) else m[0], s)
    s = PART.sub(OUT, s)
    kin = {m[0][:3] for m in FORM.finditer(s) if other(m)}       # contracts of one office begin alike, and a list names them once
    return FORM.sub(form, s)
