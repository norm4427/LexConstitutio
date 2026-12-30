"""Takes Social Security numbers out of texts. Courts and agencies printed some in opinions, mostly before 2000.

mask(s) works on plain words and on the JSON of a page's file alike: it never reaches past a quotation mark or bracket. A number is
taken out when the words before it call it a Social Security number, or when it has the form nnn-nn-nnnn and nothing marks it as a
docket, contract, rule or page number. Every builder that writes opinion texts calls it last, so a rebuild cannot bring one back.
"""
import re

OUT = '[number left out]'
D = '[-\u2010-\u2015\u2212]'
FORM = re.compile(rf'(?<![\w.$§/%=-])\d{{3}} ?{D} ?\d\d ?{D} ?\d{{4}}(?![\w/%]|{D}\w|-?final|\.pdf|, \d{{4}}\b \(| \((?:Tex|HHS)\b)')
NAMED = re.compile(r'((?:[Ss]ocial [Ss]ecurity|SOCIAL SECURITY)(?: [Aa]ccount| ACCOUNT)? (?:[Nn]umbers?|NUMBERS?|[Nn]o\.|#)[^"{}\[\]\d]{0,60}?|\bSSA?N\b[^"{}\[\]\d]{0,12}?|\bSS ?(?:No\.?|#) ?)(?<![\w.$-])(\d{3} ?[-\u2010-\u2015. ]? ?[\dA-Z]\d ?[-\u2010-\u2015. ]? ?\d{4})(?![\w-])')
# what makes it another kind of number
OTHER = re.compile(r'(?:\bNos?\.? ?|\b(?:[Dd]ocket|[Cc]ontract|[Cc]ase|[Aa]ccount|[Cc]laim|RFP|[Pp]ermit|[Pp]roject|[Ll]oan|[Pp]arcel|[Pp]olicy|[Rr]egulation|[Rr]ule|[Ss]ection|OAR|WAC|A\.?R\.?|FPMR|TM|Code|Serial|[Oo]rder|[Rr]eport|[Tt]el\w*|[Pp]hone|[Ff]ax)\.?(?: [Nn]umbers?| [Nn]os?\.?|:)? ?#?|§ ?|\d(?:d|th|nd|rd)? \d{1,4}, |U\.S\. \d+, |\bapplication \()$')
OWN = re.compile(r'\b(?:SSA?N?|[Ss]ocial [Ss]ecurity)\b[^"]{0,30}$')
# the same nine digits written for "none"
NONE = re.compile(r'^(\d)\1*$|^123456789$|^0{3}|^\d{3}00|0000$')


def mask(s):
    def other(m):
        near = s[max(0, m.start() - 60):m.start()]
        return OTHER.search(near) and not OWN.search(near)

    def form(m):
        return m[0] if NONE.search(re.sub(r'\D', '', m[0])) or m[0][:3] in kin or other(m) else OUT

    def named(m):
        return m[0] if NONE.search(re.sub(r'\D', '', m[2])) else m[1] + OUT
    for _ in range(9):       # a list after one "Social Security numbers"
        new = NAMED.sub(named, s)
        if new == s:
            break
        s = new
    kin = {m[0][:3] for m in FORM.finditer(s) if other(m)}       # contracts of one office begin alike, and a list names them once
    return FORM.sub(form, s)
