"""Finds parties' own filings (briefs, motions, petitions, letters) that the source lists as a court's opinions.

    python scripts/filings_scan.py DIR report.json      # every opinion file under DIR; prints counts only
Runs on GitHub (.github/workflows/private-scan.yml with `look` "filings"). Filings carry home addresses and other private
details, so the report is encrypted there like that of private_scan.py.
"""
import collections, gzip, json, multiprocessing, os, re, sys

WHO = r"(?:APPELL(?:ANT|EE)|PETITIONER|RESPONDENT|RELATOR|STATE|PLAINTIFF|DEFENDANT|MOVANT|CROSS-APPELL(?:ANT|EE)|AMICUS|AMICI)"
WHAT = r"(?:BRIEF|MOTION|REPLY|RESPONSE|PETITION|OBJECTIONS?|APPENDIX|NOTICE|LETTER)"
F = {
    'stamp': (0, 1500, re.compile(r'ACCEPTED\W+(?:[\w.,/: -]+\W+){0,4}?\d\d-\d\d-\d{4,5}-C[RV]|RECEIVED IN\W+(?:The |\d)|FILED IN\W+\d+(?:st|nd|rd|th) COURT OF APPEALS|\bE-?FILED\b|ELECTRONICALLY (?:FILED|RECEIVED)', re.I)),
    'title': (0, 4000, re.compile(rf"\b{WHO}S?[’'`´]?S?[’']?\s(?:[\w’'.,-]+\s){{0,6}}?{WHAT}\b|\b(?:BRIEF|MOTION|REPLY|RESPONSE|PETITION) (?:FOR|OF|TO|IN) [A-Z]{{2,}}")),
    'honorable': (0, 12000, re.compile(r'\bTO THE HONORABLE\b|\bTO THE (?:JUSTICES|JUDGES) OF\b|\bMAY IT PLEASE THE COURT\b', re.I)),
    'parties': (0, 15000, re.compile(r'\bIDENTI(?:TY|FICATION) OF (?:THE )?PARTIES|\bSTATEMENT REGARDING ORAL ARGUMENT|\bORAL ARGUMENT (?:IS )?(?:NOT )?(?:REQUESTED|WAIVED)|\b(?:INDEX|TABLE) OF AUTHORITIES', re.I)),
    'service': (0, None, re.compile(r'\bCERTIFICATE OF (?:SERVICE|COMPLIANCE|CONFERENCE|WORD COUNT|MAILING)\b', re.I)),
    'submitted': (0, None, re.compile(r'\bRespectfully submitted\b|\bPRAYER(?: FOR RELIEF)?\b(?! of)|\bprays? that this (?:Honorable )?Court', re.I)),
    'bar': (0, None, re.compile(r'\b(?:State )?Bar (?:Card )?(?:No\.?|Number|#|ID)[ :]*\d{5,}|\bSBN[ :]*\d{5,}|\bS\.?B\.?O\.?T\.? ?(?:No\.?|#)', re.I)),
}
O = {
    'opinion': (0, 4000, re.compile(r'\b(?:MEMORANDUM )?OPINION\b(?! (?:AND CERT|BELOW))|\bO ?P ?I ?N ?I ?O ?N\b|\bPER CURIAM\b|\bO ?R ?D ?E ?R\b|\bJUDGMENT RENDERED\b')),
    'panel': (0, None, re.compile(r'\bdelivered the (?:unanimous )?opinion|\bPanel consists of|\bBefore (?:Chief )?(?:Justices?|Judges?)\b|\bOpinion (?:by|delivered)|\b(?:Do Not )?Publish\b|\bC\.J\.,|\bJJ\.|, J\.:|\bfiled (?:a|an) (?:concurring|dissenting)', re.I)),
    'ruling': (-5000, None, re.compile(r'\bwe (?:therefore |accordingly |hereby )?(?:affirm|reverse|vacate|dismiss|deny|grant|remand|conclude|hold|overrule)\b|\b(?:is|are) (?:hereby )?(?:affirmed|reversed|denied|dismissed|vacated|overruled)\b|\b(?:AFFIRMED|REVERSED|DISMISSED|VACATED|DENIED|REMANDED)\b', re.I)),
}


def one(p):
    with open(p, 'rb') as f:
        b = f.read()
    try:
        t = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8', 'replace')
        d = json.loads(t[t.index(']=') + 2:].rstrip().rstrip(';'))
        t = '\n'.join(x[0] for o in d['ops'] for x in o['p'])
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return p, None
    def hits(k):
        return {n: len(x) for n, (a, z, rx) in k.items() if (x := rx.findall(t[a:z]))}
    f = hits(F)
    if len(f) < 2 and 'stamp' not in f or not f.keys() & {'stamp', 'title', 'honorable', 'parties'}:
        return p, 0
    return p, {'f': f, 'o': hits(O), 'n': len(t), 'cite': d.get('cite', ''), 'head': t[:900], 'tail': t[-500:]}


def main():
    top, out = sys.argv[1:3]
    files = [os.path.join(d, f) for d, _, fs in os.walk(top) for f in fs if f.endswith('.js')]
    got, bad = {}, 0
    with multiprocessing.Pool() as pool:
        for p, x in pool.imap_unordered(one, files, 50):
            bad += x is None
            if x:
                got[os.path.relpath(p, top)] = x
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(got, f, ensure_ascii=False)
    n = collections.Counter(k.split('/')[0] for k in got)
    print(len(files), 'files read;', bad, 'not opinions;', len(got), 'to look at;', dict(n.most_common(12)), flush=True)


if __name__ == '__main__':
    main()
