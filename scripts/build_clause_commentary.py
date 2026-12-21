"""Outside commentary links for Annotated Constitution clause panels (link only).

Links each clause in docs/data/clause-xwalk.js to:
  1. The Founders' Constitution (press-pubs.uchicago.edu/founders/tocs/<file>.html)
  2. National Constitution Center's Interactive Constitution (constitutioncenter.org/the-constitution/...)

Every emitted URL is verified live (HTTP 200) unless --no-check is passed.
Writes docs/data/clause-commentary.js (window.CLAUSE_COMMENTARY), mounted by
docs/app-clause-commentary.js on clause panels.
"""
import concurrent.futures
import datetime
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'data', 'clause-commentary.js')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site link check)'}

FOUNDERS_BASE = 'https://press-pubs.uchicago.edu/founders/tocs/'
NCC_BASE = 'https://constitutioncenter.org/the-constitution/'

# Exact filenames verified against https://press-pubs.uchicago.edu/founders/tocs/toc.html
FOUNDERS_MAP = {
    'preamble': [('preamble.html', 'Preamble')],
    'legislative-vesting': [('a1_1.html', 'Art. I, § 1')],
    'house-composition': [('a1_2_1.html', 'Art. I, § 2, cl. 1')],
    'house-qualifications': [('a1_2_2.html', 'Art. I, § 2, cl. 2')],
    'apportionment': [('a1_2_3.html', 'Art. I, § 2, cl. 3')],
    'house-vacancies': [('a1_2_4.html', 'Art. I, § 2, cl. 4')],
    'speaker-impeachment-power': [('a1_2_5.html', 'Impeachment Clauses')],
    'senate-composition': [('a1_3_1-2.html', 'Art. I, § 3, cls. 1–2')],
    'senate-classes': [('a1_3_1-2.html', 'Art. I, § 3, cls. 1–2')],
    'senate-qualifications': [('a1_3_3.html', 'Art. I, § 3, cl. 3')],
    'vice-president-senate': [('a1_3_4-5.html', 'Art. I, § 3, cls. 4–5')],
    'senate-officers': [('a1_3_4-5.html', 'Art. I, § 3, cls. 4–5')],
    'impeachment-trials': [('a1_2_5.html', 'Impeachment Clauses')],
    'impeachment-judgments': [('a1_2_5.html', 'Impeachment Clauses')],
    'elections-clause': [('a1_4_1.html', 'Art. I, § 4, cl. 1')],
    'congress-assemble': [('a1_4_2.html', 'Art. I, § 4, cl. 2')],
    'elections-returns-quorum': [('a1_5.html', 'Art. I, § 5, cls. 1–4')],
    'rules-expulsion': [('a1_5.html', 'Art. I, § 5, cls. 1–4')],
    'journal-clause': [('a1_5.html', 'Art. I, § 5, cls. 1–4')],
    'adjournment-clause': [('a1_5.html', 'Art. I, § 5, cls. 1–4')],
    'speech-debate': [('a1_6_1.html', 'Art. I, § 6, cl. 1')],
    'ineligibility-incompatibility': [('a1_6_2.html', 'Art. I, § 6, cl. 2')],
    'origination': [('a1_7_1.html', 'Art. I, § 7, cl. 1')],
    'presentment': [('a1_7_2-3.html', 'Art. I, § 7, cls. 2–3')],
    'orders-resolutions': [('a1_7_2-3.html', 'Art. I, § 7, cls. 2–3')],
    'taxing-spending': [('a1_8_1.html', 'Art. I, § 8, cl. 1')],
    'borrowing': [('a1_8_2.html', 'Art. I, § 8, cl. 2')],
    'commerce': [('a1_8_3_commerce.html', 'Commerce'), ('a1_8_3_indians.html', 'Indians')],
    'naturalization-bankruptcy': [('a1_8_4_citizenship.html', 'Citizenship'), ('a1_8_4_bankruptcy.html', 'Bankruptcy')],
    'coinage': [('a1_8_5.html', 'Art. I, § 8, cl. 5')],
    'counterfeiting': [('a1_8_6.html', 'Art. I, § 8, cl. 6')],
    'post-office': [('a1_8_7.html', 'Art. I, § 8, cl. 7')],
    'copyright-patent': [('a1_8_8.html', 'Art. I, § 8, cl. 8')],
    'inferior-tribunals': [('a1_8_9.html', 'Art. I, § 8, cl. 9')],
    'define-punish': [('a1_8_10.html', 'Art. I, § 8, cl. 10')],
    'war-powers': [('a1_8_11.html', 'Art. I, § 8, cl. 11')],
    'raise-armies': [('a1_8_12.html', 'Art. I, § 8, cl. 12')],
    'navy-clause': [('a1_8_13.html', 'Art. I, § 8, cl. 13')],
    'military-regulation': [('a1_8_14.html', 'Art. I, § 8, cl. 14')],
    'militia': [('a1_8_15.html', 'Art. I, § 8, cl. 15')],
    'organizing-militia': [('a1_8_16.html', 'Art. I, § 8, cl. 16')],
    'enclave-clause': [('a1_8_17.html', 'Art. I, § 8, cl. 17')],
    'necessary-proper': [('a1_8_18.html', 'Art. I, § 8, cl. 18')],
    'migration-importation': [('a1_9_1.html', 'Art. I, § 9, cl. 1')],
    'habeas': [('a1_9_2.html', 'Art. I, § 9, cl. 2')],
    'attainder-ex-post-facto': [('a1_9_3.html', 'Art. I, § 9, cl. 3')],
    'direct-taxes': [('a1_9_4.html', 'Art. I, § 9, cl. 4')],
    'export-clause': [('a1_9_5.html', 'Art. I, § 9, cl. 5')],
    'port-preference': [('a1_9_6.html', 'Art. I, § 9, cl. 6')],
    'appropriations': [('a1_9_7.html', 'Art. I, § 9, cl. 7')],
    'emoluments': [('a1_9_8.html', 'Art. I, § 9, cl. 8')],
    'contract-clause': [('a1_10_1.html', 'Art. I, § 10, cl. 1')],
    'import-export': [('a1_10_2.html', 'Art. I, § 10, cl. 2')],
    'compact': [('a1_10_3.html', 'Art. I, § 10, cl. 3')],
    'executive-vesting': [('a2_1_1.html', 'Art. II, § 1, cl. 1')],
    'electors-appointment': [('a2_1_2-3.html', 'Art. II, § 1, cls. 2–3')],
    'original-electoral-count': [('a2_1_2-3.html', 'Art. II, § 1, cls. 2–3')],
    'electors-timing': [('a2_1_4.html', 'Art. II, § 1, cl. 4')],
    'natural-born': [('a2_1_5.html', 'Art. II, § 1, cl. 5')],
    'presidential-succession': [('a2_1_6.html', 'Art. II, § 1, cl. 6')],
    'presidential-compensation': [('a2_1_7.html', 'Art. II, § 1, cl. 7')],
    'presidential-oath': [('a2_1_8.html', 'Art. II, § 1, cl. 8')],
    'commander-in-chief': [('a2_2_1.html', 'Art. II, § 2, cl. 1')],
    'pardon': [('a2_2_1.html', 'Art. II, § 2, cl. 1')],
    'treaty': [('a2_2_2-3.html', 'Art. II, § 2, cls. 2–3')],
    'appointments': [('a2_2_2-3.html', 'Art. II, § 2, cls. 2–3')],
    'recess-appointments': [('a2_2_2-3.html', 'Art. II, § 2, cls. 2–3')],
    'take-care': [('a2_3.html', 'Art. II, § 3')],
    'impeachment': [('a1_2_5.html', 'Impeachment Clauses')],
    'judicial-vesting': [('a3_1.html', 'Art. III, § 1')],
    'cases-controversies': [('a3_2_1.html', 'Art. III, § 2, cl. 1')],
    'original-jurisdiction': [('a3_2_2.html', 'Art. III, § 2, cl. 2')],
    'criminal-jury-venue': [('a3_2_3.html', 'Art. III, § 2, cl. 3')],
    'treason': [('a3_3_1-2.html', 'Art. III, § 3, cls. 1–2')],
    'treason-punishment': [('a3_3_1-2.html', 'Art. III, § 3, cls. 1–2')],
    'full-faith-credit': [('a4_1.html', 'Art. IV, § 1')],
    'privileges-immunities-iv': [('a4_2_1.html', 'Art. IV, § 2, cl. 1')],
    'extradition-clause': [('a4_2_2.html', 'Art. IV, § 2, cl. 2')],
    'fugitive-slave': [('a4_2_3.html', 'Art. IV, § 2, cl. 3')],
    'admissions-clause': [('a4_3_1.html', 'Art. IV, § 3, cl. 1')],
    'property-clause': [('a4_3_2.html', 'Art. IV, § 3, cl. 2')],
    'guarantee': [('a4_4.html', 'Art. IV, § 4')],
    'article-v': [('a5.html', 'Article V')],
    'debts-engagements': [('a6_1.html', 'Art. VI, cl. 1')],
    'supremacy': [('a6_2.html', 'Art. VI, cl. 2')],
    'religious-test': [('a6_3.html', 'Art. VI, cl. 3')],
    'ratification-clause': [('a7.html', 'Article VII')],
    'establishment': [('amendI_religion.html', 'Amendment I (Religion)')],
    'free-exercise': [('amendI_religion.html', 'Amendment I (Religion)')],
    'free-speech': [('amendI_speech.html', 'Amendment I (Speech & Press)')],
    'free-press': [('amendI_speech.html', 'Amendment I (Speech & Press)')],
    'assembly-petition': [('amendI_assembly.html', 'Amendment I (Petition & Assembly)')],
    'second-amendment': [('amendII.html', 'Amendment II')],
    'third-amendment': [('amendIII.html', 'Amendment III')],
    'fourth-amendment': [('amendIV.html', 'Amendment IV')],
    'grand-jury': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'double-jeopardy': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'self-incrimination': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'due-process-5': [('amendV_due_process.html', 'Amendment V (Due Process & Taking)')],
    'takings': [('amendV_due_process.html', 'Amendment V (Due Process & Taking)')],
    'sixth-trial': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'confrontation': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'counsel': [('amendV-VI_criminal_process.html', 'Amendments V–VI (Criminal Process)')],
    'seventh-amendment': [('amendVII.html', 'Amendment VII')],
    'eighth-amendment': [('amendVIII.html', 'Amendment VIII')],
    'ninth-amendment': [('amendIX.html', 'Amendment IX')],
    'tenth-amendment': [('amendX.html', 'Amendment X')],
    'eleventh-amendment': [('amendXI.html', 'Amendment XI')],
    'twelfth-amendment': [('amendXII.html', 'Amendment XII')],
}

ROMAN_AM = {
    1: 'i', 2: 'ii', 3: 'iii', 4: 'iv', 5: 'v', 6: 'vi', 7: 'vii', 8: 'viii', 9: 'ix', 10: 'x',
    11: 'xi', 12: 'xii', 13: 'xiii', 14: 'xiv', 15: 'xv', 16: 'xvi', 17: 'xvii', 18: 'xviii',
    19: 'xix', 20: 'xx', 21: 'xxi', 22: 'xxii', 23: 'xxiii', 24: 'xxiv', 25: 'xxv', 26: 'xxvi', 27: 'xxvii',
}
ROMAN_ART = {'1': 'i', '2': 'ii', '3': 'iii', '4': 'iv', '5': 'v', '6': 'vi', '7': 'vii'}


def ncc_url_for(key):
    if key == 'pre':
        return NCC_BASE + 'preamble', 'Preamble'
    m = re.match(r'^am(\d{1,2})', key)
    if m:
        n = int(m.group(1))
        if n in ROMAN_AM:
            return f'{NCC_BASE}amendments/amendment-{ROMAN_AM[n]}', f'Amendment {ROMAN_AM[n].upper()}'
    m = re.match(r'^a([1-7])', key)
    if m:
        r = ROMAN_ART[m.group(1)]
        return f'{NCC_BASE}articles/article-{r}', f'Article {r.upper()}'
    return None, None


def check_url(url):
    try:
        req = urllib.request.Request(url, method='HEAD', headers=UA)
        r = urllib.request.urlopen(req, timeout=12)
        return url, r.status, None
    except urllib.error.HTTPError as e:
        if e.code == 405:
            # Retry with GET (some servers reject HEAD)
            try:
                req = urllib.request.Request(url, headers=UA)
                r = urllib.request.urlopen(req, timeout=12)
                return url, r.status, None
            except Exception as e2:
                return url, 0, str(e2)
        return url, e.code, str(e)
    except Exception as e:
        return url, 0, str(e)


def main():
    no_check = '--no-check' in sys.argv
    s = open(os.path.join(ROOT, 'docs', 'data', 'clause-xwalk.js'), encoding='utf-8').read()
    xwalk = json.loads(re.search(r'window\.\w+\s*=\s*(\{.*\});?\s*$', s, re.S).group(1))

    by_clause = {}
    all_urls = set()
    for cid, row in xwalk['c'].items():
        key = row[0]
        f_links = [[FOUNDERS_BASE + fn, lbl] for fn, lbl in FOUNDERS_MAP.get(cid, [])]
        nu, nlbl = ncc_url_for(key)
        n_links = [[nu, nlbl]] if nu else []
        if f_links or n_links:
            entry = {}
            if f_links:
                entry['f'] = f_links
                for u, _ in f_links:
                    all_urls.add(u)
            if n_links:
                entry['n'] = n_links
                for u, _ in n_links:
                    all_urls.add(u)
            by_clause[cid] = entry

    bad = []
    if not no_check:
        print(f'Checking {len(all_urls)} unique external URLs ...', flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for url, status, err in ex.map(check_url, sorted(all_urls)):
                if status != 200:
                    bad.append((url, status, err))
                    print(f'  FAIL {status} {url} ({err})', flush=True)
        print(f'URL check done: {len(all_urls) - len(bad)}/{len(all_urls)} returned 200 OK', flush=True)
        # Drop any non-200 URL so we only emit verified live links
        bad_set = {u for u, _, _ in bad}
        if bad_set:
            for cid in list(by_clause.keys()):
                for k in ('f', 'n'):
                    if k in by_clause[cid]:
                        by_clause[cid][k] = [x for x in by_clause[cid][k] if x[0] not in bad_set]
                        if not by_clause[cid][k]:
                            del by_clause[cid][k]
                if not by_clause[cid]:
                    del by_clause[cid]

    n_fc = sum(1 for v in by_clause.values() if 'f' in v)
    n_ncc = sum(1 for v in by_clause.values() if 'n' in v)
    out = {
        'v': 1,
        'built': datetime.date.today().isoformat(),
        'c': by_clause,
    }
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.CLAUSE_COMMENTARY=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT) // 1024} KB): {len(by_clause)} clauses ({n_fc} Founders\', {n_ncc} NCC)')


if __name__ == '__main__':
    main()
