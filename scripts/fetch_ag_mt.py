"""Two historical Montana AG opinions checked against the printed pages of volume 12."""
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

import pymupdf

SITE = "https://courts.mt.gov"
RAW = Path(__file__).resolve().parents[1] / "data/raw"
PINS = {
    27: "435a7c69bc9ece5e926b7290435868178033bf875f4df1bf8c3c7304b35f7fa8",
    30: "50ddc33fb4df1884ed36094346c18199c1b0bc365f0e3f08a5efa5ab939dcafc",
}


def opinion(page, title, date, start, paragraphs):
    url = f"{SITE}/external/ag-opinions/12/{page}.pdf"
    path = RAW / f"ag-mt/{page}.pdf"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        policy = RobotFileParser(SITE + "/robots.txt")
        policy.read()
        if not policy.can_fetch("LexConstitutio", url):
            raise ValueError(f"Disallowed by robots.txt: {url}")
        time.sleep(max(3, policy.crawl_delay("LexConstitutio") or 0))
        with urlopen(Request(url, headers={"User-Agent": "LexConstitutio"}), timeout=45) as response:
            raw = response.read()
            if response.url != url or sha256(raw).hexdigest() != PINS[page]:
                raise ValueError(f"Check changed scan: {url}")
            path.write_bytes(raw)
    if sha256(path.read_bytes()).hexdigest() != PINS[page]:
        raise ValueError(f"Review changed local scan: {path}")
    with pymupdf.open(path) as doc:
        raw = " ".join(" ".join(p.get_text() for p in doc).split())
    # Start with the syllabus. The scan of pages 30–31 includes two other opinions.
    text = raw[raw.index(start):]
    signature = "Very truly yours, L. A. FOOT, Attorney General."
    text = text[:text.index(signature)+len(signature)]
    text = re.sub(r"OPINIONS OF THE ATTORNEY GENERAL (?:31 )?", "", text)
    text = re.sub(r"(?<=[a-z])- (?=[a-z])", "", text)
    # Retain the printed spelling 'Liser' in the ratification opinion.
    for old, new in [("constt:uing", "construing"), ("reI.", "rel."), ("alI", "all"),
                     ("therein) .", "therein)."), ("pUblication", "publication"),
                     ("resisted,.", "resisted,"), ("law-the constitution-or", "law—the constitution—or")]:
        text = text.replace(old, new)
    for marker in [*paragraphs, signature]:
        if " " + marker not in text:
            raise ValueError(f"Review paragraph: {marker}")
        text = text.replace(" " + marker, "\n\n" + marker, 1)
    return dict(id=f"12-{page}", number=f"12-{page}", title=title, date=date,
                constitutional=True, url=url, text=text)


if __name__ == "__main__":
    rows = [
        opinion(27, "Legislative vote required to ratify a federal constitutional amendment",
                "1927-02-09", "The power of a state legislature",
                ["Under either", "Hon. W.", "My dear Governor", "You have requested",
                 "Article V of", '"The Congress', "An examination", "Hawke v. Smith, 253",
                 "In the case of Hawke", "In the same case", '"Ratification by',
                 "In the case of Liser", "Since, therefore", "Let us now", "Section 40",
                 "It will be observed", "It is therefore my opinion"]),
        opinion(30, "Payment for publishing proposed state constitutional amendments",
                "1927-02-22", "In view of the requirements of section 9",
                ["G. M. Moss", "My dear Mr. Moss", "You have requested", "Under the rule",
                 "My conclusion", "1st.", "2nd.", "3rd.", "It is obvious", "For reasons",
                 "In this connection", "However much"]),
    ]
    batch = dict(state="mt", kind="ag", site=SITE, official=True, reviewed="2026-12-21",
                 terms="https://www.copyright.gov/what-is-copyright/", reuse="approved",
                 credit="Montana Attorney General · Historical scan, volume 12", documents=rows)
    output = RAW / "state-materials/mt-ag.json"
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
