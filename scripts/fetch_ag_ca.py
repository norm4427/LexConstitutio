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
            if lines[-2:] == [str(i) + ".", number]:
                del lines[-2:]
            pages.append("\n".join(line for line in lines if not re.fullmatch(r"[_: ]+", line)))
    return "\n\n".join(pages)


def references(text):
    links = {}
    for match in re.finditer(r"(Gov\.|Government|Ed\.|Penal|Code Civ\. Proc\.)(?: Code)?(?:,? (?:§§?|section) |, '' )(\d+(?:\.\d+)?)(?![\w]|\.\d)", text):
        code = {"Government":"gov", "Gov.":"gov", "Ed.":"edc", "Penal":"pen", "Code Civ. Proc.":"ccp"}[match[1]]
        if len(match[2].split(".")[0]) >= 6 or (code, match[2]) in {("edc", "40040"), ("pen", "6021")}:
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
                 reuse="approved", reviewed="2026-12-18", documents=documents)
    DEST.parent.mkdir(exist_ok=True)
    DEST.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print(f"{len(documents)} reviewed California opinions")


if __name__ == "__main__":
    main()
