"""Plain-English rights questions (#/rights): everyday questions answered only with the Supreme Court's own words.

Each question lists the leading cases with short quotations from the Court's opinion. Every quotation is checked verbatim
against the opinion text the site already serves (data/raw/op_r2/ and docs/data/op/, from the Caselaw Access Project and the
Court's own prints); the page shows the opinion's exact wording (curly quotes and dashes as printed) and links to the
paragraph. A quotation that can't be found stops the build, so nothing unchecked goes live.

The questions and the choice of cases are the site's; no AI-written summary appears on the page.

Output: docs/data/rights.js (window.RIGHTS).  Run from the repo root:  python scripts/build_rights_questions.py
"""
import json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')

# (group, question, [(case name as on the site, year, [quotations])])
Q = [
 ('Police, searches and your phone', 'Can the police search my phone if they arrest me?', [
   ('Riley v. California', 2014, ['Our answer to the question of what police must do before searching a cell phone seized incident to an arrest is accordingly simple—get a warrant']),
   ('Carpenter v. United States', 2018, ['the Government must generally obtain a warrant supported by probable cause before acquiring such records']),
 ]),
 ('Police, searches and your phone', 'Can the police track where I go?', [
   ('United States v. Jones', 2012, ['We hold that the Government’s installation of a GPS device on a target’s vehicle, and its use of that device to monitor the vehicle’s movements, constitutes a “search.”']),
   ('Carpenter v. United States', 2018, ["We decline to grant the state unrestricted access to a wireless carrier's database of physical location information"]),
   ('Kyllo v. United States', 2001, ['Where, as here, the Government uses a device that is not in general public use, to explore details of the home that would previously have been unknowable without physical intrusion, the surveillance is a “search” and is presumptively unreasonable without a warrant']),
 ]),
 ('Police, searches and your phone', 'Can the police come into my home without a warrant?', [
   ('Payton v. New York', 1980, ['the Fourth Amendment has drawn a firm line at the entrance to the house. Absent exigent circumstances, that threshold may not reasonably be crossed without a warrant']),
   ('Florida v. Jardines', 2013, ['The government\'s use of trained police dogs to investigate the home and its immediate surroundings is a "search" within the meaning of the Fourth Amendment']),
   ('Lange v. California', 2021, ['An officer must consider all the circumstances in a pursuit case to determine whether there is a law enforcement emergency']),
   ('Caniglia v. Strom', 2021, ['The question today is whether Cady\'s acknowledgment of these “caretaking” duties creates a standalone doctrine that justifies warrantless searches and seizures in the home. It does not']),
 ]),
 ('Police, searches and your phone', 'Can the police search my car?', [
   ('Arizona v. Gant', 2009, ["Police may search a vehicle incident to a recent occupant's arrest only if the arrestee is within reaching distance of the passenger compartment at the time of the search or it is reasonable to believe the vehicle contains evidence of the offense of arrest"]),
   ('Rodriguez v. United States', 2015, ["a police stop exceeding the time needed to handle the matter for which the stop was made violates the Constitution's shield against unreasonable seizures"]),
   ('Collins v. Virginia', 2018, ['the automobile exception does not permit an officer without a warrant to enter a home or its curtilage in order to search a vehicle therein']),
 ]),
 ('Police, searches and your phone', 'Can the police stop and frisk me on the street?', [
   ('Terry v. Ohio', 1968, ['where a police officer observes unusual conduct which leads him reasonably to conclude in light of his experience that criminal activity may be afoot and that the persons with whom he is dealing may be armed and presently dangerous']),
 ]),
 ('Police, searches and your phone', 'Is the trash I put out for collection private?', [
   ('California v. Greenwood', 1988, ['The issue here is whether the Fourth Amendment prohibits the warrantless search and seizure of garbage left for collection outside the curtilage of a home. We conclude, in accordance with the vast majority of lower courts that have addressed the issue, that it does not']),
 ]),
 ('Police, searches and your phone', 'Can evidence from an illegal search be used against me?', [
   ('Mapp v. Ohio', 1961, ['The ignoble shortcut to conviction left open to the State tends to destroy the entire system of constitutional restraints on which the liberties of the people rest']),
   ('Utah v. Strieff', 2016, ["the officer's discovery of the arrest warrant attenuated the connection between the unlawful stop and the evidence seized incident to arrest"]),
 ]),
 ('Police, searches and your phone', 'When can the police use deadly force?', [
   ('Tennessee v. Garner', 1985, ['Where the suspect poses no immediate threat to the officer and no threat to others, the harm resulting from failing to apprehend him does not justify the use of deadly force to do so']),
 ]),
 ('Arrests and trials', 'Do I have to answer police questions?', [
   ('Miranda v. Arizona', 1966, ['Prior to any questioning, the person must be warned that he has a right to remain silent, that any statement he does make may be used as evidence against him, and that he has a right to the presence of an attorney, either retained or appointed']),
   ('Salinas v. Texas', 2013, ['A witness does not expressly invoke the privilege by standing mute']),
 ]),
 ('Arrests and trials', 'Do I get a lawyer if I can’t afford one?', [
   ('Gideon v. Wainwright', 1963, ['any person haled into court, who is too poor to hire a lawyer, cannot be assured a fair trial unless counsel is provided for him', 'lawyers in criminal courts are necessities, not luxuries']),
 ]),
 ('Arrests and trials', 'Do I have a right to a jury trial?', [
   ('Duncan v. Louisiana', 1968, ['trial by jury in criminal cases is fundamental to the American scheme of justice']),
 ]),
 ('Arrests and trials', 'Can a state take my car or charge an enormous fine?', [
   ('Timbs v. Indiana', 2019, ['The Excessive Fines Clause is therefore incorporated by the Due Process Clause of the Fourteenth Amendment']),
 ]),
 ('Arrests and trials', 'Can someone who was a teenager at the time be sentenced to death or to life without parole?', [
   ('Roper v. Simmons', 2005, ['The Eighth and Fourteenth Amendments forbid imposition of the death penalty on offenders who were under the age of 18 when their crimes were committed']),
   ('Miller v. Alabama', 2012, ['We therefore hold that mandatory life without parole for those under the age of 18 at the time of their crimes violates the Eighth Amendment']),
 ]),
 ('Speech and protest', 'Can my school punish me for what I say?', [
   ('Tinker v. Des Moines', 1969, ['It can hardly be argued that either students or teachers shed their constitutional rights to freedom of speech or expression at the schoolhouse gate']),
   ('Morse v. Frederick', 2007, ['schools may take steps to safeguard those entrusted to their care from speech that can reasonably be regarded as encouraging illegal drug use']),
   ('Mahanoy Area School', 2021, ["America's public schools are the nurseries of democracy"]),
 ]),
 ('Speech and protest', 'Can I be made to salute the flag or say the Pledge?', [
   ('Barnette', 1943, ['If there is any fixed star in our constitutional constellation, it is that no official, high or petty, can prescribe what shall be orthodox in politics, nationalism, religion, or other matters of opinion or force citizens to confess by word or act their faith therein']),
 ]),
 ('Speech and protest', 'Can I burn the flag or say offensive things in protest?', [
   ('Texas v. Johnson', 1989, ['If there is a bedrock principle underlying the First Amendment, it is that the government may not prohibit the expression of an idea simply because society finds the idea itself offensive or disagreeable']),
   ('Snyder v. Phelps', 2011, ['As a Nation we have chosen a different course — to protect even hurtful speech on public issues to ensure that we do not stifle public debate']),
 ]),
 ('Speech and protest', 'When does speech become a crime, like incitement or a threat?', [
   ('Brandenburg v. Ohio', 1969, ['the constitutional guarantees of free speech and free press do not permit a State to forbid or proscribe advocacy of the use of force or of law violation except where such advocacy is directed to inciting or producing imminent lawless action and is likely to incite or produce such action']),
   ('Counterman v. Colorado', 2023, ['The State must show that the defendant consciously disregarded a substantial risk that his communications would be viewed as threatening violence']),
 ]),
 ('Religion', 'Can a public school lead students in prayer?', [
   ('Engel v. Vitale', 1962, ['it is no part of the business of government to compose official prayers for any group of the American people to recite as a part of a religious program carried on by government']),
   ('Kennedy v. Bremerton', 2022, ['Respect for religious expressions is indispensable to life in a free and diverse Republic—whether those expressions take place in a sanctuary or on a field, and whether they manifest through the spoken word or a bowed head']),
 ]),
 ('Guns', 'Do I have a right to own a gun, and to carry it outside my home?', [
   ('District of Columbia v. Heller', 2008, ['the Second Amendment conferred an individual right to keep and bear arms']),
   ('McDonald v. Chicago', 2010, ['the Due Process Clause of the Fourteenth Amendment incorporates the Second Amendment right recognized in Heller']),
   ('New York State Rifle', 2022, ["the Second and Fourteenth Amendments protect an individual's right to carry a handgun for self-defense outside the home"]),
 ]),
 ('Property and family', 'Can the government take my property?', [
   ('Kelo v. New London', 2005, ['Because that plan unquestionably serves a public purpose, the takings challenged here satisfy the public use requirement of the Fifth Amendment']),
   ('Knick v. Township', 2019, ['A property owner has an actionable Fifth Amendment takings claim when the government takes his property without paying for it']),
 ]),
 ('Property and family', 'Can same-sex couples marry?', [
   ('Obergefell v. Hodges', 2015, ['The Court now holds that same-sex couples may exercise the fundamental right to marry']),
 ]),
]


# opinions that spoke for fewer than five Justices, named as such on the page
LABEL = {'Salinas v. Texas': 'Justice Alito, for a plurality of three Justices (two more agreed with the result on other grounds)'}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def norm_map(s):
    """Normalized text (quotes, dashes, spaces folded; lower case) and the index map back to s."""
    out, idx = [], []
    prev_space = False
    for i, ch in enumerate(s):
        c = ch
        if c in '‘’ʼ`': c = "'"
        elif c in '“”': c = '"'
        elif c in '—–‒‐-': c = '-'
        elif c.isspace(): c = ' '
        if c == ' ':
            if prev_space:
                continue
            prev_space = True
        else:
            prev_space = False
        out.append(c.lower())
        idx.append(i)
    return ''.join(out), idx


def opinion(cid):
    for p in (os.path.join(ROOT, 'data', 'raw', 'op_r2', cid.replace('/', '_') + '.js'), os.path.join(DATA, 'op', cid.replace('/', '_') + '.js')):
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            k = f'window.OPINIONS["{cid}"]='
            return json.JSONDecoder().raw_decode(s[s.index(k) + len(k):])[0]
    return None


def who(a):
    """'Mr. Justice Black', 'Justice GINSBURGdelivered the opinion' -> 'Justice Black, for the Court'; per curiam -> unsigned."""
    if re.search(r'per curiam', a, re.I):
        return 'The Court, in an unsigned opinion'
    m = re.search(r"(Chief )?Justice\s+([A-Z][A-Za-z'’]*?)(?=delivered|announced|\s|,|\.|$)", a, re.I)
    if not m:
        return 'The opinion of the Court'
    return f"{'Chief ' if m.group(1) else ''}Justice {m.group(2).capitalize() if m.group(2).isupper() else m.group(2)}, for the Court"


def find_quote(d, q):
    nq, _ = norm_map(q.strip())
    order = sorted(range(len(d['ops'])), key=lambda i: d['ops'][i].get('k') not in ('majority', 'plurality', 'per curiam'))
    for oi in order:
        if re.search(r'concurr|dissent', d['ops'][oi].get('a', ''), re.I):
            continue
        for pi, para in enumerate(d['ops'][oi]['p']):
            t = para[0]
            nt, idx = norm_map(t)
            k = nt.find(nq)
            if k >= 0:
                a, b = idx[k], idx[k + len(nq) - 1] + 1
                return {'op': oi, 'para': pi, 'q': t[a:b], 'kind': d['ops'][oi].get('k'), 'author': who(d['ops'][oi].get('a', ''))}
    return None


def usreports(cit):
    """(url, opinion text) from the official U.S. Reports print (Library of Congress, public domain; cached in data/raw/rights_pdf/)."""
    m = re.match(r'^(\d+) U\.S\. (\d+)$', cit)
    if not m or int(m.group(1)) > 576:
        return None
    k = f'usrep{int(m.group(1)):03d}{int(m.group(2)):03d}'
    url = f'https://tile.loc.gov/storage-services/service/ll/usrep/usrep{int(m.group(1)):03d}/{k}/{k}.pdf'
    d = os.path.join(ROOT, 'data', 'raw', 'rights_pdf')
    os.makedirs(d, exist_ok=True)
    pdf, txt = os.path.join(d, k + '.pdf'), os.path.join(d, k + '.txt')
    if not os.path.exists(pdf):
        req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio research site'})
        open(pdf, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
        time.sleep(2)
    if not os.path.exists(txt):
        subprocess.run(['pdftotext', '-q', '-enc', 'UTF-8', pdf, txt], check=True)
    t = open(txt, encoding='utf-8', errors='replace').read()
    starts = list(re.finditer(r'((?:Chief\s+|Mr\.\s+|Mr\.\s+Chief\s+)?Justice\s+[A-Za-z]+)\s+delivered\s+the\s+opinion\s+of\s+the\s+Court\.', t, re.I))   # the opinion, not the syllabus
    return url, (t[starts[0].end():] if starts else t), (who(starts[0].group(1)) if starts else 'The opinion of the Court')


def find_in_print(t, q):
    flat = re.sub(r'\s+', ' ', t)
    nt, idx = norm_map(flat)
    nq, _ = norm_map(q.strip())
    k = nt.find(nq)
    if k < 0:
        return None
    return {'q': flat[idx[k]:idx[k + len(nq) - 1] + 1], 'kind': 'majority', 'author': 'Opinion of the Court'}


def main():
    S = load_js(os.path.join(DATA, 'scotus.js'))['cases']
    by_cit = {}
    for c in S:
        if c.get('cit') and not c.get('sp'):
            by_cit.setdefault(c['cit'], []).append(c)
    groups, bad = [], 0
    for g, question, cases in Q:
        rows = []
        for name, year, quotes in cases:
            hits = [c for c in S if name.lower() in c['n'].lower() and abs(int(c.get('y') or 0) - year) <= 1]
            if not hits:
                print('NO CASE', name, year); bad += 1; continue
            c = hits[0]
            cands = [c] + [x for x in by_cit.get(c.get('cit') or '', []) if x is not c]
            d = src_id = None
            for x in cands:
                d = opinion(x['id'])
                if d:
                    src_id = x['id']; break
            if not d:
                pdf = usreports(c.get('cit') or '')
                if not pdf:
                    print('NO TEXT', name, c['id'], c.get('cit')); bad += 1; continue
                url, txt, author = pdf
                qs = []
                for q in quotes:
                    f = find_in_print(txt, q)
                    if not f:
                        print('NOT FOUND (print)', name, '|', q[:90]); bad += 1; continue
                    f['author'] = author
                    qs.append(f)
                rows.append({'id': c['id'], 'n': c['n'], 'cit': c.get('cit', ''), 'y': c.get('y'), 'pdf': url,
                             'src': 'United States Reports (Library of Congress)', 'quotes': qs})
                continue
            qs = []
            for q in quotes:
                f = find_quote(d, q)
                if not f:
                    print('NOT FOUND', name, '|', q[:90]); bad += 1; continue
                qs.append(f)
            for x in qs:
                if name in LABEL:
                    x['author'] = LABEL[name]
            rows.append({'id': c['id'], 'op_id': src_id, 'n': c['n'], 'cit': c.get('cit', ''), 'y': c.get('y'), 'src': d.get('src', ''), 'quotes': qs})
        gi = next((x for x in groups if x['g'] == g), None)
        if not gi:
            gi = {'g': g, 'qs': []}; groups.append(gi)
        gi['qs'].append({'q': question, 'slug': re.sub(r'[^a-z0-9]+', '-', question.lower().replace('’', '')).strip('-')[:60], 'cases': rows})
    for g in groups:
        for q in g['qs']:
            for c in q['cases']:
                for x in c['quotes']:
                    print(f"  {c['n'][:28]:28} | {x.get('author', '')[:40]:40} | {x['q'][:80]}")
    if bad:
        print(f'{bad} problems; nothing written'); return 1
    n = sum(len(x['qs']) for x in groups)
    open(os.path.join(DATA, 'rights.js'), 'w', encoding='utf-8', newline='\n').write('window.RIGHTS=' + json.dumps({'groups': groups}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'{n} questions, {sum(len(q["cases"]) for x in groups for q in x["qs"])} case entries, all quotations found verbatim')


if __name__ == '__main__':
    sys.exit(main())
