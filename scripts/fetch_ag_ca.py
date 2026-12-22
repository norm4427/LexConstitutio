"""Fetch the reviewed California AG opinions into the state materials import directory."""
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pymupdf

SITE = "https://oag.ca.gov"
CACHE = Path(__file__).resolve().parents[1] / "data/raw/ag-ca"
DEST = CACHE.parent / "state-materials/ca-ag.json"
AGENT = "LexConstitutio"
# Reviewed opinion PDFs only. Recheck the source before approving a changed file.
OPINIONS = {
    "89-1201": ("1990-08-07", "Picketing on a private medical clinic parking lot", "First Amendment"),
    "93-212": ("1993-12-30", "Disclosure of closed city council discussions", "First Amendment"),
    "95-311": ("1995-07-25", "Limits on public comment at local agency meetings", "First Amendment"),
    "96-507": ("1996-09-13", "Religious advertising on a school baseball field", "First Amendment"),
    "01-307": ("2001-07-12", "Political buttons at Back-to-School Night", "First Amendment"),
    "23-102": ("2024-04-18", "Open meeting requirements at a State of the City address", "California Constitution"),
    "23-701_0": ("2025-07-31", "Office of Tax Appeals authority to decline to apply a regulation", "California Constitution"),
    "25-1102": ("2026-11-05", "Local referendum power and housing development restrictions", "California Constitution"),
    "89-1203": ("1991-04-11", "Public meeting requirements for labor discussions with city officials", "First Amendment"),
    "90-943": ("1991-10-08", "Former city employees on a civil service commission", "equal protection"),
    "91-808": ("1993-04-20", "Renting public school classrooms for Sunday religious services", "First Amendment"),
    "95-509": ("1996-06-10", "News media access to school campuses and student interviews", "First Amendment"),
    "23-902": ("2024-04-25", "Race and eligibility for supplemental school funding", "equal protection"),
    "84-202": ("1985-07-02", "Sex-based distinctions in life insurance and annuities", "Equal Protection Clause"),
    "93-610": ("1993-12-08", "Warrantless searches of jail inmates’ property after booking", "Fourth Amendment"),
    "99-1103": ("2000-11-17", "Drug detection dogs and searches of students’ belongings", "Fourth Amendment"),
    "79-608": ("1980-03-06", "Seizure of contraband during inspections of community care facilities", "Fourth Amendment"),
    "82-1003_0": ("1982-12-30", "Effective date of California Proposition 6 of June 1982", "California Constitution"),
    "92-201": ("1992-10-06", "School metal detectors and individualized suspicion", "Fourth Amendment"),
    "01-213": ("2001-11-16", "Local police questioning and enforcement of federal immigration laws", "Fourth Amendment"),
    "90-938": ("1991-08-06", "Political signs in mobilehome windows", "First Amendment"),
    "16-603_0": ("2017-07-11", "Voter participation requirements for charter cities and school districts", "California Constitution"),
    "12-301_0": ("2012-05-03", "Police discretion to release impounded vehicles before 30 days", "Fourth Amendment"),
    "93-205": ("1994-01-13", "Race, ethnicity and gender in California State University faculty hiring", "equal protection"),
    "97-809": ("1998-06-02", "Religious admission criteria at private schools", "Establishment Clause"),
    "87-301": ("1987-12-22", "Campaign advertising and Penal Code section 556", "First Amendment"),
    "80-511": ("1980-07-03", "Executive authority to prohibit sexual orientation discrimination in state employment", "equal protection"),
    "17-702_0": ("2018-04-27", "Referendum power over a city’s sale of redevelopment property", "California Constitution"),
    "94-206": ("1994-06-06", "Newsracks and a ban on vending machines on public property", "First Amendment"),
    "11-601_0": ("2013-06-12", "Legislative authority to redirect Off-Highway Vehicle Trust Fund revenues", "California Constitution"),
    "84-902_1": ("1984-11-08", "Sobriety checkpoints and intrusion on motorists", "Fourth Amendment"),
    "99-316": ("1999-09-14", "Charter cities and counties and state public works accounting requirements", "California Constitution"),
    "93-903": ("1994-05-03", "County supervisors’ authority over an elected sheriff’s budget and staffing", "California Constitution"),
    "04-710": ("2005-10-04", "City charter limits on a municipal pension board’s funding decisions", "California Constitution"),
    "90-908": ("1991-01-03", "Fees for government services on public retirement system property", "constitutional"),
    "79-809": ("1979-10-31", "County taxing authority under the Military and Veterans Code and Proposition 13", "California Constitution"),
    "80-1003": ("1981-02-06", "Resource conservation district assessments and constitutional property tax limits", "California Constitution"),
    "79-712": ("1979-11-01", "Subdivision Map Act fees and voter approval for special taxes", "Constitution"),
    "80-1206": ("1981-07-02", "Due process in removal from a court interpreter list", "due process"),
    "80-812": ("1981-09-18", "Hearing rights for minors in private psychiatric facilities", "due process"),
    "88-892": ("1989-01-13", "Quo warranto challenge over an Irvine city council vacancy", "due process"),
}
HASHES = {
    "01-307": "ecc1905d340b4dc6daa0147c68758443c9da88d6d7f3bcfeca061a988a4027e7",
    "23-102": "a13da472fad967656b879945532698d1909819c80fc260d32741e406fa4c0527",
    "23-701_0": "a71f817f35855a9da7f8227bd0fb8e1c74ec1f0244cae6dfd178a2b35cef0d17",
    "25-1102": "e70dde1cf6754db001f3d699301834548db186c04e5f0f0292f8631f9978ae5d",
    "89-1201": "bf6cd2081a896c6b1a635c7077aa498636c334ad93984720cda65be9eec5f7d5",
    "93-212": "141ffa999cd8c747abaee597ef0c2c3eb3d5f5db58d3757b9c1b2957be8a0e22",
    "95-311": "949c2bf7b1d4506290f265164d3f0c4503ae787c81cfe06e0ed3dab822480b02",
    "96-507": "cf217fd803084df17f27c84206e9dba7947f3c5e49946752d4b11191d638544d",
    "89-1203": "d32902c0f350386883998a907901207177081157bb44cb2bdcd81e0824528fe3",
    "90-943": "6ce04452facbb2d60cb5fd40dc4c024fa3c6358e7586c3ebac9a1f21ffd97307",
    "91-808": "9aeeb6635b97d4edbbddf1f1ed937bd3a3869aecd12cb20a0f514822226f0113",
    "95-509": "0a6287ad7fc756230239038111774e18d9d1b90b1829c1502c8d70cbe427874f",
    "23-902": "04669ec8cd6d700693d0259f92ce62b5fb7927ea58700e22f1379237c6cd01ba",
    "84-202": "574ffc7bf3bb3449d525b496336956f04ed31b8b5013830e57ee7c8432bfcfff",
    "93-610": "e0c17b7ec09af50e4446aeb5ccc666fc8ed2e41b13e24672cbcb176fe8fc6cd4",
    "99-1103": "c856c39ccff4a126ed5f44505ab5fed2d88a9720f708a52064da1a922c6cfd3e",
    "79-608": "90ea9a6d9a0070b49f549e1ae57716b8219ba11b4b77f283830354a5fa34fc10",
    "82-1003_0": "243b977e19fe03db879dadd3cc8883ce80add10798f49302f85dc5486fa499f0",
    "92-201": "82f8ee5ca05f348ee4c7fa3b0b0555d72b84c508d46367db58b5b02a42fffced",
    "01-213": "977337c18c6f39552acf2c01fbdf27fdca1fd06481303bcea2018102987d293f",
    "90-938": "e98671c9852a0ce1f09ade1b68783e757657e96b8a630bbb19ec6ec273af7eb5",
    "16-603_0": "9a1fc052d0b761f6afc1b3dc02b6cb66d36d2f62c731231d019268866ea193e8",
    "12-301_0": "c5e9bacdea97e4be06fa6f53ff15cacc8b8afb6edfd7c130c72fe4d7ebef3cd0",
    "93-205": "2f3c9104ffd9dcd394bccd221f97436b226b2a845f920c1a9d28cf7f894e1c87",
    "97-809": "62f3b8722e7b2ee918b060510e79e0100794a2b0fb40f7b264707908e2fd1a82",
    "87-301": "c45380e6905d4fa549807d0d7b364271de6339cf9f5b8d473dc0f2e4dc423fe3",
    "80-511": "45b3c769e1b311ba5bf2779f2fb724b2fcb69a0ffec143d99325b249590dc863",
    "17-702_0": "5f6fb66d980064bec6d500837b00d67ed2528698ea89b1c7aabc5e7ddc38ff76",
    "94-206": "d90509164fc40674f7236faced952290b33038571a6d1b1e9d65cf3d00d5d4ad",
    "11-601_0": "3c5d318101800d0ebca4727c962df03eb6c4a2b0cf941a5daec519e0963397c0",
    "84-902_1": "baf9198f13cc65bf049eefd46a804695212ce9eeef85a4c0f4e9040590c9bd6e",
    "99-316": "545bbff3978213359aebeeff753f26502e765b97958eccbfe85d39161f248288",
    "93-903": "c056c5fc7ca00316aac2dd4342903aca9e9183e15e98d6a97fcce23ca6f1089a",
    "04-710": "20a968e6d3eb2cb52725ba2dd3552dc3b994386cedbfaae12db79f9d9caeefa9",
    "90-908": "fa9862e5c43625fbd8113943b1ce98fd05c8cc9b696b104577ba8f179a0dadde",
    "79-809": "59abfc369c36f015cba96c5a82f714552d16f88a066f70e2c3fc75773875b0f6",
    "80-1003": "007649e6f72b6601241647cab1eb4e3b5405537eec08a8e5887c3cdf6eaa7031",
    "79-712": "f01a53c42499f2f220c5b1330a565ba0c5fb006ec6c7f5ce691ac457ee79ddd7",
    "80-1206": "7062a39fd7924944c0402a66aec5a787ff80b8c5ed1d860686882f5e2b5e02ac",
    "80-812": "c7c8f07c6fc77936d680b4a8c70f11ef9e3b74541b1fa78f4667575f163c4dc4",
    "88-892": "58326899f9b04db1bc5fdfd7e48c7a127cca6a5a07cf4bfd75a1d5f4f9b2236b",
}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=45) as resp:
        if resp.url != url:
            raise ValueError(f"Review redirect for {url}")
        return resp.read()


def read_pdf(path, number):
    pages = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, 1):
            lines = [" ".join(line.split()) for line in page.get_text().splitlines() if line.strip()]
            if not lines or any("�" in line for line in lines):
                raise ValueError(f"Check text layer on page {i} of {path}")
            if lines[:2] in ([number, str(i)], [str(i), number]):
                del lines[:2]
            if lines[-2:] in ([str(i) + ".", number], [str(i), number]):
                del lines[-2:]
            # A footnote can precede the header in the extracted reading order.
            if number in lines:
                j = lines.index(number)
                if lines[j:j+2] == [number, str(i)]:
                    del lines[j:j+2]
                elif j and lines[j-1] == str(i):
                    del lines[j-1:j+1]
            if number == "92-201" and lines[-1:] == [str(i)]:
                lines.pop()
            pages.append("\n".join(line for line in lines if not re.fullmatch(r"[_: ]+|[-]{20,}\u00ad?|`", line)))
    return "\n\n".join(pages)


def references(text):
    links = {}
    for match in re.finditer(r"(Gov\.|Government|Ed\.|Pen\.|Penal|Insurance|Code Civ\. Proc\.)(?: Code)?(?:,? (?:§§?|section) |, '' )(\d+(?:\.\d+)?)(?![\w]|\.\d)", text):
        code = {"Government":"gov", "Gov.":"gov", "Ed.":"edc", "Pen.":"pen", "Penal":"pen", "Insurance":"ins", "Code Civ. Proc.":"ccp"}[match[1]]
        if len(match[2].split(".")[0]) >= 6 or (code, match[2]) in {("edc", "40040"), ("pen", "6021"), ("ins", "790.031")}:
            continue  # avoid merged footnotes and former Education Code numbering
        links[match[0]] = f"#/code/ca{code}/{match[2]}"
    for match in re.finditer(r"Cal\. Const\., art\.? ([IVX]+), § (\d+(?:\.\d+)?)", text):
        links[match[0]] = f"#/code/cacons/{match[1]}-{match[2]}"
    return links


def main():
    CACHE.mkdir(exist_ok=True)
    policy = None
    documents = []
    for name, (issued, title, topic) in OPINIONS.items():
        url = f"{SITE}/system/files/opinions/pdfs/{name}.pdf"
        path = CACHE / f"{name}.pdf"
        if not path.exists():
            if policy is None:
                policy = RobotFileParser()
                policy.parse(fetch(SITE + "/robots.txt").decode().splitlines())
            if not policy.can_fetch(AGENT, url):
                raise ValueError(f"Disallowed by robots.txt: {url}")
            time.sleep(max(10, policy.crawl_delay(AGENT) or 0))
            data = fetch(url)
            if hashlib.sha256(data).hexdigest() != HASHES[name]:
                raise ValueError(f"Review changed source {url}")
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
            raise ValueError(f"Review changed local copy {path}")
        number = name.split("_")[0]
        body = read_pdf(path, number)
        flat = " ".join(body.split())
        issue_date = datetime.fromisoformat(issued).strftime("%B %d, %Y").replace(" 0", " ")
        if number not in flat[:500] or issue_date.upper() not in flat[:500].upper() or topic not in flat:
            raise ValueError(f"Review opinion identity: {url}")
        documents.append(dict(id=number, number=number, title=title, date=issued, text=body,
                              constitutional=True, links=references(body), url=url))
    batch = dict(state="ca", kind="ag", site=SITE, official=True, terms=SITE + "/conditions",
                 credit="California Department of Justice · Original PDF (check extracted text against the PDF)",
                 reuse="approved", reviewed="2026-12-21", documents=documents)
    DEST.parent.mkdir(exist_ok=True)
    DEST.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print(f"{len(documents)} reviewed California opinions")


if __name__ == "__main__":
    main()
