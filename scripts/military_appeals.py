"""Opinions of the highest military court (#/military-appeals, docs/app-agency-text.js): the Court of Military Appeals from 1951 and,
under its name since 1994, the Court of Appeals for the Armed Forces.

    python scripts/military_appeals.py [--check]   # data/raw/statecourts/cl/{armfor,cma} -> data/raw/military-out; --check: report only
    python scripts/military_appeals.py --scan      # what is left that a person must read before an upload -> data/raw/military/scan.tsv
    python scripts/military_appeals.py --upload    # to r2:opinions/military/ (needs boto3 and the R2_* keys)

Source: CourtListener's bulk data (Free Law Project; the opinions are public domain), read by "State courts build" with extract on, build
off and courts armfor,cma. Left out: orders of under 600 letters, headnotes, and citations of Lexis and Westlaw. .github/workflows/
military-appeals.yml builds and uploads from that run's number. Output files are the ones scripts/federal_claims.py writes.

PERSONAL DETAILS. Courts-martial name victims, and until about 1990 the court printed the full names of children and of people raped or
abused. protect() puts initials for them, for others in the same case named with Miss, Mrs. or Ms., and for the children of any case. The
rules of scripts/district_courts.py take out addresses, account and telephone numbers and birth dates, and SERVICE service numbers. What was changed goes to
data/raw/military/cuts.tsv and names.tsv, never to a log: a person reads them, and --scan, before the first upload of new opinions.
"""
import collections, difflib, glob, gzip, hashlib, json, multiprocessing, os, re, shutil, sys, time

import claims_older as O
from build_bia import Links, squash, supreme, upload
from claims_older import party
from text_check import check as measure

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CL = os.path.join(ROOT, 'data', 'raw', 'statecourts', 'cl')
RAW = os.path.join(ROOT, 'data', 'raw', 'military')
OUT = os.path.join(ROOT, 'data', 'raw', 'military-out')
OWN = re.compile(r'^(\d+) (M\.J\.|C\.M\.A\.) (\d+)$')
CITE = r'(?<![\d-])(\d{1,3})\s*((?:M\.?\s?J\.?|U\.?\s?S\.?\s?C\.?\s?M\.?\s?A\.?|C\.\s?M\.\s?A\.)\s*\d{1,4})(?!\d)'
KEPT = {10: 1956, 18: 1955, 28: 1950, 42: 1970}             # titles whose section numbers have held since then

# decisions the Supreme Court heard and decided: {citation here: (the site's case id, the name there, date, outcome)}. Checked against both texts.
REVIEWED = {
    '21 M.J. 251': ('1986/85-1581', 'Solorio v. United States', '1987-06-25', 'affirmed'),
    '36 M.J. 337': ('1993/92-1949', 'Davis v. United States', '1994-06-24', 'affirmed'),
    '36 M.J. 224': ('1993/92-1482', 'Weiss v. United States', '1994-01-19', 'affirmed'),
    '39 M.J. 454': ('1994/94-431', 'Ryder v. United States', '1995-06-12', 'reversed'),
    '41 M.J. 213': ('1995/94-1966', 'Loving v. United States', '1996-06-03', 'affirmed'),
    '44 M.J. 442': ('1997/96-1133', 'United States v. Scheffer', '1998-03-31', 'reversed'),
    '48 M.J. 84': ('1998/98-347', 'Clinton v. Goldsmith', '1999-05-17', 'reversed'),
    '66 M.J. 114': ('2008/08-267', 'United States v. Denedo', '2009-06-08', 'affirmed'),
    '76 M.J. 1': ('2017/16-961', 'Dalmazzi v. United States', '2018-06-22', 'dismissed'),
    '76 M.J. 189': ('2017/16-1423', 'Ortiz v. United States', '2018-06-22', 'affirmed'),
    'No. 16-0711/AF': ('2020/19-108', 'United States v. Briggs', '2020-12-10', 'reversed'),
}


# ---------------------------------------------------------------- personal details
SEX = re.compile(r'\brap(?:e|ed|es|ing|ist)\b|sodom|carnal|molest|indecent|sexual|\bincest|prosecutrix|pornograph|prostitut|adulter|fornicat|\bcunnilingus|\bfellatio|\bnude\b|lewd|lascivious', re.I)
N = r"(?:(?:Ma?c|O['’]|D['’]|De|Van|Von|La|Le|St\. ?)?[A-Z][a-zà-ÿ]{2,}(?:-[A-Z][a-z]+)?|[A-Z][A-Z]{3,})"
NAME = rf"(?:{N}|[A-Z]\.)(?: (?:{N}|[A-Z]\.|(?:de|la|van|von|del)(?= [A-Z]))){{0,3}}"
RANK = (r"(?:(?:Private|Pvt|PVT|PFC|Pfc|Corporal|Cpl|CPL|Lance Corporal|Sergeant|Sgt|SGT|SSG|SFC|Staff Sergeant|Airman|Amn|A1C|SrA|Senior Airman|Seaman|SN|SA|SR|Specialist|Spec|SPC|SP4|Petty Officer|Lieutenant|Lt|LT|Captain|Capt|CPT|Ensign|"
        r"Hospital(?:man)?|Recruit|Fireman|Marine|Trainee|Cadet|Midshipman|First Class|Second Class|Third Class|Basic|Miss|Mrs\.?|Ms\.?|Fraulein|Frau|Mademoiselle|Madame|Mr\.?|E-?\d|\(?PO\d\)?|AB|DN|HN|HA)\.? ){0,3}")
KIN = (r"(?:(?:step|grand|foster|god)-?)?(?:daughters?|sons?|child|children)|niece|nephew|(?:little |young |baby )?(?:girls?|boys?|bab(?:y|ies)|infant|toddler|minors?|youth|youngster|teenager)")
HURT = r"(?:alleged |purported |putative |intended |child |rape |sexual |second |first |other )?(?:victims?|prosecutrix|complainants?|complaining witness(?:es)?|assaultee)"
ACT = (r"(?:rap(?:e|ed|es|ing)(?: of| and [a-z]+(?:ing|ed))?|sodomiz(?:ed|ing)|sodomy (?:with|on|upon|of)|molest(?:ed|ing|ation of)|(?:sexually )?(?:assault(?:ed|ing)?|abus(?:ed|ing)|harass(?:ed|ing))(?: (?:on|upon|of))?|fondl(?:ed|ing)|carnal knowledge of|"
       r"(?:sexual )?(?:intercourse|relations|relationship|affair|activity|contact|conduct|sex) (?:with|of)|had sex with|(?:acts?|liberties|assaults?|language|proposals?|exposure|photographs?|pictures) (?:with|upon|on|of|to|toward|against|from)|adultery with|kiss(?:ed|ing)|undress(?:ed|ing))")
INTRO = [
    rf"\b(?:{HURT}|{KIN})(?:(?:,| was| is| \(|, a|, an| named| called| by the name of|, one|, identified as)+ ?(?:then )?)?(?: \w+-year-old (?:girl )?)? ?{RANK}({NAME})",
    rf"\b({NAME}),? (?:(?:was|is|who was) )?(?:an?|the|his|her|their|appellant['’]s|(?:the )?accused['’]s|one of the|then an?)? ?(?:alleged |purported )?(?:[\w-]+ )?(?:(?:years?[- ])?old )?(?:{HURT}|{KIN})\b",
    rf"\b({NAME}),? (?:aged?|who was|then|was|is)? ?\(?(?:\d{{1,2}}|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)[- ](?:years?|months?)[- ](?:old|of age)",
    rf"\b(?:{ACT}) (?:the |a |an |one |his |her |[a-z-]+ ){{0,4}}{RANK}({NAME})",
]
INTRO = [re.compile(x) for x in INTRO]
TITLED = re.compile(rf"\b(?:Miss|Mrs\.?|Ms\.?|Fraulein|Frau|Mademoiselle|Madame) ({NAME})")
# capitals that are no person's name
NOT = set('''The This That These Those There Then They Their She Her Hers His Him Its Our Your Who Whom Whose What When Where Why How Here And But For Nor Yet Not Any All Both Each Every Some Such Same Other Another After Before During Since Until While
Although Because Though Unless Upon With Within Without Under Over From Into Onto Out Off Per Did Does Had Has Have Was Were Are Been Being May Might Must Can Could Shall Should Will Would Let One Two Three Four Five Six Seven Eight Nine Ten First Second Third
Accordingly Moreover However Therefore Thus Hence Indeed Further Furthermore Finally Also Even Only Just Still Again Now Later Once Next Additionally Similarly Likewise Instead Nevertheless Nonetheless Otherwise Subsequently Consequently
January February March April May June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday Christmas Easter
United States America American Congress Senate House Constitution Constitutional Amendment Amendments Court Courts Martial Military Army Navy Naval Air Force Forces Marine Marines Corps Coast Guard Department Defense Justice Justices Judge Judges Chief Senior Circuit District Supreme Appeals Appellate Appellant Appellee
Accused Government Counsel Trial Article Articles Charge Charges Specification Specifications Manual Code Uniform Rule Rules Evidence Federal State Section Title Part Chapter Paragraph Exhibit Appendix Footnote Law Officer Officers Convening Authority Review Board Boards Record Report Reports Investigation
Investigator Agent Special Criminal Division Command Commander Commanding Base Fort Camp Station Hospital Medical Center School Church Bureau Laboratory Office Police Security Staff Advocate General Colonel Major Captain Lieutenant Sergeant Corporal Private Airman Seaman Specialist Petty Ensign Admiral Commodore Doctor Hospitalman Fireman Trainee Recruit Cadet Midshipman Class Mate Boatswain Gunnery Master Warrant
Miss Mrs Mr Ms Dr Rev Father Mother God Lord Bible President Secretary Attorney Clerk Bill Act Acts Statute Sex Sexual Rape Sodomy Assault Assaults Indecent Child Children Abuse Protection Protective Services Service Social Family Advocacy Program Psychiatric Exposure Conduct Offense Offenses Crime Crimes Carnal Knowledge Pornography Prevention
Germany German Germans Korea Korean Japan Japanese Okinawa Okinawan Vietnam Vietnamese Philippines Filipino Philippine France French England English British Britain Italy Italian Spain Spanish Turkey Turkish Iceland Guam Hawaii Alaska Texas California Virginia Carolina Georgia Florida Kansas Kentucky Oklahoma Washington York Jersey Mexico Mexican Panama Puerto Rico Thailand Thai Iraq Iraqi Kuwait Saudi Arabia Cuba Chinese China European Europe Negro Caucasian Black White Asian Indian Hispanic African Alabama Mississippi Louisiana Missouri Maryland Colorado Arizona Nevada Oregon Ohio Illinois Indiana Michigan Minnesota Nebraska Dakota Tennessee Pennsylvania Massachusetts Connecticut Maine Vermont Hampshire Delaware Idaho Utah Montana Wyoming Wisconsin Iowa Arkansas
North South East West Northern Southern Eastern Western City County Town Street Avenue Road Building Barracks Room Hotel Motel Club Bar Hall Park Beach House Lake River Island Islands Pacific Atlantic Ocean
Miranda Tempia Dna Hiv Aids Lsd Cid Nis Ncis Osi Afosi Usc Uscma Ucmj Cmr Mre Rcm Supra Infra Ante Post See Compare Cf Accord Contra Emphasis Footnotes Citations Omitted Opinion Discussion Facts Background Issue Issues Analysis Decision Conclusion Held Holding Whether Did Pursuant Based Given According Regarding Concerning Despite Following Including Involving Having Although
Exhibit Defense Prosecution Panel Members Member Witness Witnesses Victim Victims Question Answer Yes No Sir Honor Mister Expert Report Statement Testimony Exception Doe Roe Bundy Playboy Polaroid Internet Facebook Google Yahoo Skype Tinder Snapchat Instagram Lance Mend Mends Cpl Col Maj Gen Amn Sgt Pfc Capt Fed Volkswagen Fourth Fifth Sixth Seventh Eighth Ninth Tenth Oftentimes Soviets Soviet Russian Russia Nazi Koreans Maori Montagnard Greek Latino Australian Africa Panamanian Philipino Phillipine Benchbook Basic Journalist Yeoman Corpsman
Machinists Machinist Sierra Understandably Concededly Commercially Meanwhile Lastly Miraculously Overview Rights Scout Scouts Geographic Emptying Enrollment Fantasizing Delinquency Forward Council Committees Commandant Monitors Printers Parliament Symposium Guardsmen Deoxyribonucleic Aug Feb Jan Sept Oct Nov Dec Santa San Viet Cong Awol Blockburger Jencks Roviaro
Coolidge Wigmore Frankfurter Stuart Liljeberg Reagan Tailhook Samaritan Springs Aberdeen Belvoir Hood Bliss Devens Ansbach Nuernberg Louisville London Arlington Alexandria Schofield Covid Ever Page Link Prior Boy Americans Seagate Egroup Bond Press-Enterprise Ordinarily Presumably Undoubtedly Clearly Obviously Certainly Generally Specifically Significantly Importantly Interestingly Unfortunately Apparently
Appointed Cross Direct Redirect Asked Answering Stipulation Navy's Wac Wave Waves Wacs Waf Wm Women Woman Man Men Lady Girl Girls Boys Baby Mom Mommy Dad Daddy Grandma Uncle Aunt Sister Brother Husband Wife
AETCI CPPA GMMSN ITSN NJROTC TSGT USDB VCAA SARB OSTC Orange Palm Underwager Mghest Rts Adulteiy'''.split())
NOT |= {w.upper() for w in NOT}
FIRST = set('''Abby Abigail Ada Adele Adrienne Agnes Aiko Aileen Alana Alexa Alexis Alice Alicia Alisha Alison Allison Alma Alyssa Amanda Amber Amelia Amy Ana Anastasia Andrea Angel Angela Angelica Angie Anita Ann Anna Anne Annette Annie Antoinette April Arlene Ashley Audrey Barbara Beatrice Becky Belinda Bernadette Bernice Bertha Beth Bethany Betsy Betty Beverly
Billie Blanche Bobbie Bonnie Brandi Brandy Brenda Bridget Brigitte Brittany Britney Caitlin Caitlyn Camille Candace Candice Candy Carla Carmen Carol Carole Caroline Carolyn Carrie Casey Cassandra Cassie Catherine Cathy Cecilia Celeste Charlene Charlotte Chelsea Cherie Cheryl Chieko Christa Christie Christina Christine Christy Cindy Claire Clara Clarene Claudia Colleen Connie Constance Courtney Cristina Crystal Cynthia
Daisy Dana Danielle Daphne Darla Darlene Dawn Deana Debbie Debby Deborah Debra Dee Deidre Delores Denise Desiree Destiny Diana Diane Dianne Dina Dolores Donna Dora Doreen Doris Dorothy Edith Edna Eileen Elaine Eleanor Elena Elise Elizabeth Ella Ellen Elsa Elsie Emily Emma Erica Erika Erin Esther Ethel Eva Evelyn Faith Fay Felicia Florence Frances Francine Gabrielle Gail Geraldine Gertrude Gina Ginger Ginny Gisela Gladys Glenda Gloria Grace Greta Gretchen Gwen Gwendolyn
Hailey Hannah Hattie Hazel Heather Heidi Helen Helga Henrietta Hilda Hiromi Holly Ida Ilse Ingrid Inge Irene Iris Irma Isabel Ivy Jackie Jacqueline Jamie Jan Jane Janet Janice Janie Jasmine Jean Jeanette Jeanie Jeanne Jeannie Jenna Jennie Jennifer Jenny Jessica Jessie Jill Jo Joan Joann Joanna Joanne Jodi Jodie Jody Josephine Joy Joyce Juanita Judith Judy Julia Julie June Karen Karin Karla Kate Katherine Kathleen Kathryn Kathy Katie Katrina Kay Kayla Keiko Kelli Kelly Kelsey Kendra Kerry Kim Kimberly Krista Kristen Kristi Kristin Kristina Kristine Krystal Kunigunda
Lacey Lana Laura Lauren Laurie Leah Leanne Leslie Lillian Lillie Linda Lindsay Lindsey Lindy Lisa Liza Lois Lola Loretta Lori Lorie Lorna Lorraine Louise Lucille Lucy Lydia Lynette Lynn Lynne Mabel Madeline Maggie Mandy Marcella Marcia Margaret Margarete Margie Maria Marian Marianne Marie Marilyn Marion Marjorie Marla Marlene Marsha Martha Mary Maureen Maxine Megan Meghan Melanie Melinda Melissa Melody Mercedes Meredith Michele Michelle Michiko Mildred Millie Mindy Miranda Misty Mitsuko Molly Mona Monica Monika Myra
Nadia Nadine Nancy Naomi Natalie Natasha Nellie Nichole Nicole Nikki Nina Nora Norma Olga Olivia Pamela Pam Pat Patricia Patsy Patti Patty Paula Paulette Pauline Pearl Peggy Penelope Penny Petra Phyllis Polly Rachel Ramona Raquel Rebecca Regina Renate Renee Rhonda Rita Roberta Robin Robyn Rochelle Ronda Rosa Rosalie Rosario Rose Rosella Rosemarie Rosemary Roxanne Ruby Ruth Sabrina Sachiko Sally Samantha Sandi Sandra Sandy Sara Sarah Selena Shannon Sharon Shawna Sheila Shelby Shelia Shelley Shelly Sheri Sherri Sherry Sheryl Shirley Sieglinde Sonia Sonja Sonya Sophia Sophie Stacey Staci Stacie Stacy Stefanie Stella Stephanie Sue Susan Susanne Susie Suzanne Suzuko Sylvia
Tabitha Tamara Tami Tammie Tammy Tania Tanya Tara Tasha Teresa Terri Terry Tess Thelma Theresa Therese Tiffany Tina Tomiko Toni Tonya Tracey Traci Tracie Tracy Tricia Trisha Trudy Ursula Valerie Vanessa Vera Veronica Vicki Vickie Vicky Victoria Viola Violet Violeta Virginia Vivian Wanda Wendy Whitney Wilma Winona Yoko Yolanda Yoshiko Yumiko Yvette Yvonne Zoe'''.split()) - {'Virginia', 'April', 'June', 'Miranda', 'Faith', 'Grace', 'Joy', 'Dee', 'Jan', 'Pat', 'Rose', 'Violet', 'Pearl', 'Ruby', 'Ivy', 'Dawn'}
# someone named with an office is there on duty, not as the person wronged
DUTY = re.compile(r"\b(?:Agent|SA|Dr\.|Doctor|Judge|Justice|Colonel|Col\.?|LTC|Lt\.? ?Col\.?|LtCol|Major|Maj\.?|MAJ|Captain|Capt\.?|CPT|Cpt|Commander|CDR|LCDR|Detective|Officer|Investigator|Professor|Prof\.|Nurse|Chaplain|Counsel|Esq|INV)\.? (?:[A-Z][a-z'’.-]* )?$")
OFFICE = re.compile(r'\((?:argued|on brief|on the brief|with him|with her)\)|\b(?:For|Counsel for) (?:the )?(?:Appellant|Appellee|Accused|United States|Amicus)', re.I)
# names the rules miss, found by reading. This file is public, so it holds a short hash of each and not the name: {id: hashes}
HIDE = {
    '1952-c8594448': '00b3c3ee65 ae3a07ca88',
    '1991-c8667708': '5583ae6a1d f3d3fb5b2a 7c0702f5a4 6201d04548',
    '1990-c8667294': 'c5ecc85ffd',
    '1992-c8668264': 'adf2b15bf1 a1be8159c7 007d90f794 fbb20cc615',
    '1990-c8667565': 'd728353779 b928141e19',
    '1987-c8666037': 'f8f81c9bcd 56be1e5814 e8fed58dbe',
    '1968-c8596873': '6a81b208c1',
    '1962-c8596107': '56f67f1b1f',
    '1974-c8597943': '06d90332c9',
    '1971-c8597411': 'c73545cee7 da5c85bfdf',
    '1958-c8595412': '95ccaa1aa2',
    '1951-c8594312': '76921eb022 22cf933802 5134f53e4a 1d4ec8d475',
    '1952-c8594458': 'ccdb29c08e f19ea1bc90 e154223572',
    '1953-c8594668': '2d1a05fb65 83a2af27bb 8e1aa6d154',
    '1954-c8594792': 'fe46f8482e 8b0e260fc6 bcb357a7b5',
    '1954-c8594829': '6af906ae1e 566bb47622',
    '1955-c8594974': '500151c20a 04182e690a',
    '1955-c8595010': '54ebf1a3b2 15c72ea157 4846951a0a',
    '1956-c8595143': '45cc9f9f38 0515d9b705',
    '1957-c8595310': '9ac6dd5299 c029f4fa97',
    '1959-c8595677': 'ba0b9da92f 2ec155b780',
    '1960-c8595813': '1126f59541',
    '1977-c8661664': '588ce8c6fc 216e7f0ddc',
    '1980-c8662748': '96573a8e31',
    '1982-c8663826': '65c36fd4e9',
    '1983-c8664060': '043513b138',
    '1983-c8664322': 'c9f9621af7 ab209e18f9 e6442cebba',
    '1983-c8664326': '3db9f165d9 9b7497c379',
    '1983-c8664381': '21b817553e 7525a3e552',
    '1983-c8664408': 'edb33f0603 e454a9c72e',
    '1984-c8664672': 'e6d8ef1e18 549ebeb417',
    '1985-c8665312': 'a7518611bb 3adbe2483a',
    '1986-c8665692': '7858b2921c 11d4ac5ff3 7e7be05416 a9f32e6b90',
    '1986-c8665737': 'f1834477c4 71845f39f2 b2adb5a830 17b1eda724',
    '1987-c8666033': 'a67c2955fe bf3e51c1e2',
    '1987-c8666182': 'e8bfcbccb3 ba82d23690 7eec3097a6 cdc67aa625',
    '1987-c8666201': '001163432e',
    '1988-c8666736': '7b28aa4f1d d6229cfff7 439651ee78',
    '1988-c8666753': 'acd60fa401 5823396474',
    '1988-c8666760': '876737721e',
    '1989-c8666884': 'aebb261953',
    '1990-c8667312': '622982f8a0 2cdda2f1b5 74a0d0ea8a e1e3e9a568 9fa89747a2 37a257ceb0',
    '1990-c8667560': '543e1870f7 e466d184ea 4956a7d30a',
    '1990-c8667563': '1508eb50e6 b2ea742b7d 236d35f089',
    '1991-c8667891': '67ba98d82c 86a9101602 4df8a401ed 8dfe1248bd 3c7a82adc7',
    '1991-c8667916': 'f853f62814 0dc1f5a2df',
    '1992-c8668111': '2748e05a42 8dbd9e6b8f 59d93f7d44 53c18f269a',
    '1992-c8668278': '18186fae9c 780253eb9d 7ab02de5d4 d5a66b0030',
    '1992-c8668413': '564386d49a',
    '1994-c8668894': '88e342359e 3a7495f818',
    '1994-c8669191': 'f8a4cf2e3f',
    '1995-c7351406': '71b0370cc2',
    '1995-c7351413': 'd182f7aaee',
    '1995-c7351494': 'b12f04b8f6',
    '1996-c7351668': 'a8e2927cee',
    '1996-c7351708': 'c4da297346 68edc47e79',
    '1997-c7351723': '83f3f7c74e',
    '1999-c4283124': '2a286eef90 1cddb233e3 72989c7e02 487fd1f822 75d5487457 fbb2cfbd62',
    '1999-c4283164': '89864ec42a',
    '1999-c7352081': 'dd4e429d7b 115acc44b8 34b1ae7c2c 5852d55f5e 66970702f4 fd23de59bc',
    '2000-c4283004': '18c95f3428 6af41a42e5',
    '2003-c4282569': 'b479065e80',
    '2004-c816508': '628caa47ff',
    '2006-c8669358': '5f6264d0f6',
    '2009-c800329': 'a7e6ca850f',
}


def hashed(i, w):
    return hashlib.sha256(f'{i} {w}'.encode()).hexdigest()[:10]


WORD = re.compile(r"[A-Za-zÀ-ÿ'’-]+")
CASE = re.compile(r"\b(?:United States|U\. ?S\.|People|State|Commonwealth|Ex parte|In re|[A-Z][\w.'’&-]+(?: [A-Z][\w.'’&-]+)?) ?v\.? ?(?:the )?(?:[A-Z][\w.'’&-]+,? ?){1,3}|\bIn re [A-Z]\w+|\b[A-Z][\w'’-]+, supra\b|\b[A-Z][\w'’-]+, \d{1,3} (?:M|U|C|F|S)\.")


CITED = {'Craig', 'Ferber', 'Pond', 'Massey', 'Cage'}        # cases on children and rape that opinions then call by one name


def common(paras):
    """Words that also stand in small letters in the court's opinions are words, not names ("Will", "Grace" stay names only when introduced)"""
    return collections.Counter(w for t in paras for w in re.findall(r'\b[a-z]{3,}\b', t))


def protect(i, paras, accused, officials, small):
    """The words to turn into initials in one decision: {word}. paras: its text; accused: the words of the case name; officials: judges and lawyers"""
    t = '\n'.join(p for p in paras if not OFFICE.search(p[:400]))
    bare = CASE.sub(lambda m: ' ' * len(m.group()), t)
    sex = len(SEX.findall(bare)) > 2
    found = collections.Counter()
    for n, rx in enumerate(INTRO):
        if n in (0, 3) and not sex:                          # outside those cases only children: "his daughter Tammy", "Tammy, aged six"
            rx = re.compile(rf"\b(?:{KIN})(?:(?:,| was| \(| named| called)+)? ?({NAME})") if n == 0 else None
        for m in rx.finditer(bare) if rx else ():
            found[m.group(m.lastindex)] += 1
    if sex:
        for m in TITLED.finditer(bare):
            found[m.group(1)] += 1
        # a woman's or girl's first name, with the surname after it
        for m in re.finditer(rf"\b([A-Z][a-z]{{2,}})((?: (?:[A-Z]\.|{N}))*)", bare):
            if m.group(1) in FIRST and not DUTY.search(bare[max(0, m.start() - 40):m.start()]) and not re.match(r' (?:Street|Island|Beach|County|Clinic|Hospital|Center)', bare[m.end(1):]):
                found[m.group()] += 1
    known = HIDE.get(i, '').split()
    out = {w for w in set(re.findall(r"[A-Za-zÀ-ÿ-]+", bare)) if known and w.lower() not in accused and hashed(i, w) in known}
    for name in found:
        words = [w for w in WORD.findall(name) if len(w) > 2]
        words = [re.sub(r"['’]s$", '', w) for w in words]
        if any(w in NOT for w in words) and len(words) == 1:
            continue
        for w in words:
            if w in NOT or w.lower() in accused or w.lower() in officials or w.lower() in ('van', 'von', 'del', 'the', 'and'):
                continue
            if small[w.lower()] > 60 and not re.search(rf"\b(?:Miss|Mrs\.?|Ms\.?|{RANK[3:-10]}) (?:[A-Z]\w+ )?{re.escape(w)}\b", t):
                continue
            if w in CITED and re.search(rf'v\. {w}\b', t):
                continue
            out.add(w)
    return out


SERVICE = [('service', re.compile(r'\b(?:RA|US|AF|ER|NG|FR|WA|UR|BR|O)[ -]?\d{1,2}[ -]?\d{3}[ -]?\d{3}\b')),
           ('service', re.compile(r'\b(?:[Ss]ervice|[Ss]erial) (?:[Nn]umber|[Nn]o\.)s?[ :]*([A-Z]{0,2}[ -]?\d[\d ,-]{4,12}\d)')),
           ('service', re.compile(r'(?<![\d.,§-])(\d{3} \d{2} \d{2}|\d{3}(?:-| | — ?)\d{2}(?:-| |—)\d{4})(?![\d-])')),
           ('service', re.compile(r'\baccount, numbered (\d{6,})')),
           ('home', re.compile(r'\b\d+[A-Z-]* (?:[A-Z]\w+ ){1,3}(?:Apt\. ?#?\d+|(?:Terrace )?Apartments\b)|(?<=Apartment )\d+(?= on \d+\w\w Court)|\bDorm \d+,? Unit \d+|\bHousing Unit \w+, \w+ Manor|\b\d\d[A-Z] [A-Z]\w+(?=, Las Vegas)|(?<=garage at the rear of )\d+ \w+ Street'))]
LEFT = '[number left out]'
THING = re.compile(r'watch|revolver|carbine|rifle|pistol|weapon|recorder|money order|radio|camera|\bCard\b')      # "a carbine, serial number 7479073"
REPORTER = re.compile(r'\d+ (?:Ohio|Am|S|How|Pa|Penn) St\b')                                                     # "106 Ohio St 151" is no address


def swap(runs, spans):
    """Puts new words for the spans [(start, end, new)] of a paragraph's text, keeping its italics"""
    for s, e, new in sorted(spans, reverse=True):
        at, out, done = 0, [], False
        for t, i in runs:
            a, b = max(s - at, 0), min(e - at, len(t))
            if a < b:
                out.append([t[:a] + ('' if done else new) + t[b:], i])
                done = True
            else:
                out.append([t, i])
            at += len(t)
        runs = [r for r in out if r[0]]
    return runs


def clean(runs, hide, homes, log):
    """One paragraph with the personal details taken out"""
    import district_courts as D
    t = ''.join(a for a, _ in runs)
    spans = [(s, e, D.LEFT[k]) for s, e, k in D.private(t, homes) if not REPORTER.match(t[s:e]) and not re.match(r' v\b', t[e:])]
    for k, rx in SERVICE:
        spans += [(m.start(rx.groups and 1), m.end(rx.groups and 1), D.LEFT[k] if k == 'home' else LEFT) for m in rx.finditer(t) if not THING.search(t[max(0, m.start() - 60):m.start()])]
    if hide:
        cases = [m.span() for m in CASE.finditer(t)]
        for m in re.finditer(r"\b(?:" + '|'.join(sorted(map(re.escape, hide), key=len, reverse=True)) + r")(?=\b|['’]s)", t):
            if not any(a <= m.start() < b for a, b in cases):
                spans.append((m.start(), m.end() + (t[m.end():m.end() + 1] == '.' and t[m.end():m.end() + 3].strip('. ')[:1].islower()), m.group()[0] + '.'))
    keep, last = [], 0
    for s, e, new in sorted(set(spans)):
        if s >= last:
            keep.append((s, e, new))
            log.append(f'{t[max(0, s - 70):s]}<<{t[s:e]}>>{t[e:e + 40]}'.replace('\n', ' '))
            last = e
    return swap(runs, keep) if keep else runs


# ---------------------------------------------------------------- subjects
SUBJECTS = [        # words, how often they must appear
    ('Constitution › Searches and seizures', r'\bFourth Amendment|unreasonable search|probable cause to search|exclusionary rule|search authorization|reasonable expectation of privacy', 4),
    ('Constitution › Self-incrimination and confessions', r'\bMiranda\b|self-incrimination|privilege against|right to remain silent|coerced confession|\bFifth Amendment (?:right|privilege)', 4),
    ('Constitution › Right to counsel', r'\bSixth Amendment right to (?:the )?(?:effective )?(?:assistance of )?counsel|ineffective assistance|effective assistance of counsel|\bStrickland\b|right to counsel|denied (?:the )?(?:assistance of )?counsel', 4),
    ('Constitution › Confronting witnesses', r'Confrontation Clause|right (?:to|of) confront\w*|\bCrawford v\.|testimonial hearsay', 3),
    ('Constitution › Double jeopardy', r'[Dd]ouble [Jj]eopardy|former jeopardy|\bBlockburger\b', 3),
    ('Constitution › Due process', r'\b[Dd]ue [Pp]rocess\b', 4),
    ('Constitution › Speech and religion', r'\bFirst Amendment|freedom of (?:speech|religion|expression|the press)|free exercise', 3),
    ('Constitution › Speedy trial', r'\bSixth Amendment right to a speedy|\bBarker v\. Wingo|\bBarker\b factors|constitutional right to a speedy', 2),
    ('Constitution › Cruel and unusual punishment', r'\bEighth Amendment|cruel (?:and|or) unusual', 3),
    ('Constitution › Equal protection', r'[Ee]qual [Pp]rotection', 3),
    ('Constitution › Appointment of judges and separation of powers', r'Appointments Clause|[Ss]eparation of powers', 2),
    ('Constitution › Who can be tried by court-martial', r'\bO[’\']Callahan\b|\bRelford\b|\bSolorio\b|service[- ]connect(?:ion|ed)|cases arising in the land or naval forces|jurisdiction over (?:the )?(?:civilians|accused|person)', 3),
    ('Military justice › Unlawful command influence', r'command (?:influence|control)', 3),
    ('Military justice › Warnings under Article 31', r'\bArticle 31\b', 4),
    ('Military justice › Sentences', r'sentence appropriateness|reassess(?:ment of)? the sentence|sentencing (?:proceeding|hearing|authority)|v\. Sales\b|sentence reassessment', 4),
    ('Military justice › Guilty pleas', r'guilty pleas?|providen(?:ce|cy|t)|\bCare\b inquiry', 5),
]
SUBJECTS = [(s, re.compile(x), n) for s, x, n in SUBJECTS]


def subjects(t):
    return [s for s, rx, n in SUBJECTS if len(rx.findall(t)) >= n]


# ---------------------------------------------------------------- reading
BENCH = 'Quinn Latimer Brosman Ferguson Kilday Darden Duncan Cook Perry Fletcher Everett Cox Sullivan Crawford Gierke Wiss Effron Baker Erdmann Stucky Ryan Ohlson Sparks Maggs Hardy Johnson'.split()       # every judge of the court since 1951
HEADS = re.compile(r'\s*United States v\. [\w’\'-]+, (?:U\.S\. )?Nos?\. ?[\d-]+(?:/\w+)?(?: and [\d-]+/\w+)?,? ?(?:Opinion of the Court|(?:Chief |Senior )*Judge [A-Z]{4,},(?: with whom [^.]{5,60} joins?,)? (?:concurring|dissenting)(?: in part| in the (?:judgment|result)| and)*(?: (?:concurring|dissenting)(?: in part| in the judgment)?)?)?(?: \d{1,3}(?= ))?')
START = re.compile(r'delivered the (?:judgment|opinion)|^\W*(?:PER CURIAM|Per Curiam|OPINION OF THE COURT|Opinion of the Court)\b|^(?:Chief |Senior )?Judge [A-Z]{3,}\b|^[A-Z]{4,}, (?:Chief |Senior )?Judge')


def rows_of(p):
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        for line in f:
            yield json.loads(line)


def plain(runs):
    return squash(''.join(r[0] for r in runs))


def bench(w):
    """A surname as printed, often misread ("Brosmán", "Feeguson") -> the judge of this court it means, else ''"""
    w = re.sub(r"[^A-Za-z]", '', w.split()[-1]).title() if w.split() else ''
    w = {'Hilda': 'Kilday', 'Paulsman': 'Brosman'}.get(w, w)
    return next(iter(difflib.get_close_matches(w, BENCH, 1, .7)), '')


def judge(r, paras):
    """Who wrote the opinion: as CourtListener has it, else as its first lines say"""
    head = ' '.join(paras)[:900]
    by = squash(next((o['author'] for o in r['ops'] if o['type'] in ('020lead', '010combined') and o['author']), ''))
    who = bench(by)
    for p in [] if who else paras[:12]:
        if re.match(r'\W*(?:Pe[re] ?C[uü][er][ií]a[mn]|Pee Cueiam)', p[:40], re.I):
            return 'Per curiam'
        m = re.match(r"([A-Z][A-Za-zÀ-ÿ. ’'-]{2,40}?),? ?\(?((?:Chief |Senior |Acting |Associate )*J[uú]['’]?dge|C\. ?J\.|S?\.? ?J\.)(?:\W{0,3}$| ?[:,(]|,? delivered)", p[:150])
        visitor = re.match(r"([A-Z][A-Za-z’'-]+), (?:Circuit|District) Judge", p)
        turned = re.match(r"(?:Chief |Senior )?Judge ([A-Z]{4,}),? (?:announced|delivered)", p)
        if visitor:
            return visitor.group(1)
        who = bench((m or turned).group(1)) if m or turned else ''
        if who:
            break
    return 'Chief Judge ' + who if who and re.search(re.escape(who) + r',?\s*(?:Chief Judge|C\. ?J\.)|Chief Judge ' + re.escape(who), head, re.I) else who


def name(n):
    n = squash(re.sub(r'\bv\. The\b', 'v.', n.replace("'", '’')))
    n = re.sub(r'\bUSA?\b|\bU\.S\.(?=,? v)', 'United States', n)
    return re.sub(r'\b[A-Z]{3,}\b', lambda m: m.group().title(), n) if n.isupper() else n


def first(r):
    """A decision -> its row and text, before the names are looked at"""
    r['cites'] = [re.sub(r'\bUSCMA\b', 'C.M.A.', c) for c in r['cites']]
    items, notes = O.text(r, OWN)
    if any('<pre' in (o['text'] or '')[:3000] for o in r['ops']):      # a PDF's text: its caption gives service data and the page shows the rest
        at = next((i for i, x in enumerate(items[:60]) if START.search(plain(x[1]))), 0)
        items = items[at:]
        for x in items:
            x[1] = [[HEADS.sub(' ', t), i] for t, i in x[1]]
        items = [x for x in items if re.search(r'\w', plain(x[1])) and not re.fullmatch(r'\W*\d{1,3}\W*', plain(x[1]))]
    t = ' '.join(plain(x[1]) for x in items)
    if len(t) < 600:
        return None
    own = [c for c in r['cites'] if OWN.match(c)]
    if r['date'] < '1951' or any(re.search(r'M\.J\. (?:[5-9]\d\d|\d{4})$', c) for c in own):      # Virginia's court of 1869, and the courts of military review, printed from page 500 on
        return 0
    mj = next((c for c in own if 'M.J.' in c), own[0] if own else '')
    other = next((c for c in r['cites'] if re.match(r'\d+ C\.M\.R\. \d', c)), '')
    return ([f"{r['date'][:4]}-c{r['id']}", name(r['name'] or r['full']), judge(r, [plain(x[1]) for x in items]), r['date'], re.sub(r'^Nos?\.\s*', '', squash(r['docket'] or ''))[:80], [mj, other], subjects(t)],
            {'p': items, 'f': notes}, r['judges'])


class Own(Links):
    def place(self, v, p):
        return self.dec(volume(v, p), int(re.search(r'(\d+)$', p).group(1)), True)


def volume(v, series):
    return int(v) + (0 if re.match(r'M', series) else 1000)


_G = {}


def second(a):
    """The text with names and numbers taken out and its citations linked -> the opinions it cites, what was changed"""
    import district_courts as D
    r, T, benches = a
    paras = [''.join(x for x, _ in p[1]) for p in T['p']] + [''.join(x for x, _ in n) for n in T['f']]
    accused = {w.lower() for w in WORD.findall(r['name'])}
    officials = _G['officials'] | {w.lower() for w in WORD.findall(benches or '')}
    hide = protect(r['id'], paras, accused, officials, _G['small'])
    homes = {D.core(p[s:e]) for p in paras for s, e, k in D.private(p) if k == 'home'}
    log, cited, out, last, L, y = [], [], [], 0, _G['links'], r['y']

    def mark(runs):
        got = L.mark(clean(runs, hide, homes, log), y, r['id'], cited)
        return [p[1] if p[0].startswith('c:') and y < KEPT.get(int(p[0][2:].split('/')[0]), 1995) else p for p in got]
    for kind, runs, page in T['p']:
        pcs = mark(runs)
        if pcs:
            out.append(['h', pcs] if kind == 'h' else ['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
            last = page if kind != 'h' else last
    notes = [n for n in map(mark, T['f']) if n]
    full = ' '.join(paras)
    return r['id'], {'p': out, 'f': notes, 'cites': list(dict.fromkeys(cited)), 'scan': 4 if r['cites'][0] and r['y'] < 2012 else 0}, sorted(hide), log, measure(full[:20000])['rate'] > 7


def write(path, obj):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def shown(pieces):
    """The words of a paragraph in a reader file"""
    return ''.join(x if isinstance(x, str) else x[1] for x in pieces)


def scan():
    """Lists what is left for a person to read. The log is public, so it prints counts only; the passages go to scan.tsv"""
    import district_courts as D
    n, rows = collections.Counter(), []
    files = glob.glob(os.path.join(OUT, 'tx', '*.json'))
    for f in files:
        with open(f, encoding='utf-8') as g:
            t = json.load(g)
        i = os.path.basename(f)[:-5]
        for q in [shown(p[1]) for p in t['p']] + [shown(p) for p in t['f']]:
            for k, rx in D.RX_LOOK + SERVICE:
                for m in rx.finditer(q):
                    if REPORTER.match(m.group()) or k == 'service' and THING.search(q[max(0, m.start() - 60):m.start()]):
                        continue
                    n[k] += 1
                    rows.append(f'{k}\t{i}\t{q[max(0, m.start() - 110):m.end() + 60]}')
            if any(not REPORTER.match(q[s:e]) and not re.match(r' v\b', q[e:]) for s, e, _ in D.private(q)):
                n['PRIVATE'] += 1
                rows.append(f'PRIVATE\t{i}\t{q[:300]}')
    with open(os.path.join(RAW, 'scan.tsv'), 'w', encoding='utf-8') as g:
        g.write('\n'.join(rows))
    print('scan:', len(files), 'opinions;', dict(n))
    if not files or n['PRIVATE'] or n['service'] or n['home']:
        raise SystemExit('private details are left in the reader files')


def main():
    os.makedirs(RAW, exist_ok=True)
    recs = [r for c in ('cma', 'armfor') for p in sorted(glob.glob(os.path.join(CL, c, 'cases-*.jsonl.gz'))) for r in rows_of(p)]
    if len(recs) < 10000:
        raise SystemExit(f'only {len(recs)} decisions: is the extract whole?')
    with multiprocessing.Pool() as pool:
        got = list(pool.imap(first, recs, 50))
    short, others = got.count(None), got.count(0)
    got = [x for x in got if x]
    del recs
    odd = set(O.misdated([x[0] for x in got]))
    seen, keep = {}, []
    for x in sorted(got, key=lambda x: -sum(len(plain(p[1])) for p in x[1]['p'])):      # one opinion twice: the longer copy
        k = (x[0][5][0] or x[0][3], party(x[0][1].replace('United States v. ', '')))
        if x[0][0] not in odd and k not in seen:
            seen[k] = 1
            keep.append(x)
    twice = len(got) - len(keep) - len(odd)
    rows, texts, benches = [], {}, {}
    for (i, n, by, date, dk, cites, sub), T, bench in sorted(keep, key=lambda x: (x[0][3], x[0][0])):
        m = OWN.match(cites[0])
        rows.append({'id': i, 'name': n, 'by': by, 'day': date, 'y': int(date[:4]), 'dk': dk, 'cites': cites, 'sub': sub, 'show': cites[0] or cites[1] or 'No. ' + dk,
                     'v': volume(m.group(1), m.group(2)) if m else 0, 'p': int(m.group(3)) if m else 0})
        texts[i], benches[i] = T, bench
    pages = collections.Counter((r['v'], r['p']) for r in rows)
    _G['links'] = Own([r for r in rows if r['v'] and pages[r['v'], r['p']] == 1], supreme(), CITE, 2010)
    _G['small'] = common(plain(x[1]) for T in texts.values() for x in T['p'])
    _G['officials'] = {j.lower() for j in BENCH}
    by, done, names, cuts, poor = collections.defaultdict(list), {}, [], [], set()
    with multiprocessing.get_context('fork').Pool() as pool:
        for i, t, hide, log, bad in pool.imap(second, [(r, texts[r['id']], benches[r['id']]) for r in rows], 20):
            if bad:
                poor.add(i)
                continue
            done[i] = t
            names += [f"{i}\t{' '.join(hide)}"] if hide else []
            cuts += [f'{i}\t{x}' for x in log]
            for c in t['cites']:
                by[c].append(i)
    for f, L in (('names.tsv', names), ('cuts.tsv', cuts)):
        with open(os.path.join(RAW, f), 'w', encoding='utf-8') as g:
            g.write('\n'.join(L))
    rows = [r for r in rows if r['id'] in done]
    n = collections.Counter(s for r in rows for s in r['sub'])
    con = sum(any(s.startswith('Constitution') for s in r['sub']) for r in rows)
    print(len(rows), 'opinions;', short, 'short orders,', others, 'of other courts,', twice, 'second copies,', len(odd), 'with a wrong date and', len(poor), 'unreadable left out;', sum(not r['by'] for r in rows), 'without an author;',
          sum(not r['v'] for r in rows), 'without a citation;', sum(len(t['cites']) for t in done.values()), 'links;', len(names), 'with names turned into initials;', len(cuts), 'changes;', con, 'constitutional')
    print(n)
    if '--check' in sys.argv:
        return
    if len(rows) < 7500:
        raise SystemExit('fewer opinions than expected')
    shutil.rmtree(OUT, ignore_errors=True)               # nothing from an earlier build stays
    cases = supreme()
    who = {r['show']: r for r in rows}
    up = {}
    for c, (case, title, date, did) in REVIEWED.items():
        if c not in who or case not in cases.values():
            raise SystemExit(f'{c}: not found')
        us = next(k for k, v in cases.items() if v == case)
        up[who[c]['id']] = [[f'#/case/{case}', title, us, date, did]]
    label = {r['id']: [r['name'], r['by'], r['day'], r['show'], ''] for r in rows}
    same = collections.defaultdict(list)
    for r in rows:
        for d in set(re.findall(r'\d[\d,-]{3,}', r['dk'])):
            same[d.replace(',', ''), party(r['name'].replace('United States v. ', ''))].append(r['id'])
    kin = collections.defaultdict(set)
    for L in same.values():
        for i in L:
            kin[i].update(x for x in L if x != i)
    years = collections.defaultdict(list)
    for r in rows:
        i, t = r['id'], done[r['id']]
        t.update(by=by[i], same=sorted(kin[i], key=lambda k: label[k][2]), ap=up.get(i, []))
        t['n'] = {k: label[k] for k in [*t['by'], *t['cites'], *t['same']] if k in label}
        write(f'tx/{i}.json', t)
        years[r['y']].append([i, r['name'], r['by'], r['y'], r['dk'], '', [], [], len(by[i]), 1, r['day'], r['cites'][1] if r['cites'][0] else '', '', r['show'], r['sub']])
    for y, L in years.items():
        write(f'v/{y}.json', L)
    write('v/all.json', [x for _, L in sorted(years.items()) for x in L])
    first_ = [s for s, _, _ in SUBJECTS]
    write('index.json', {'got': time.strftime('%Y-%m-%d'), 'total': len(rows), 'texts': len(rows), 'all': 1, 'vols': [[y, len(L), y, y] for y, L in sorted(years.items())],
                         'subjects': sorted(n, key=first_.index), 'constitution': con})


if __name__ == '__main__':
    if '--upload' in sys.argv:
        upload(OUT, 'military/')
    elif '--scan' in sys.argv:
        scan()
    else:
        main()
