"""Two public-domain Ohio opinion transcriptions. Corrections apply only to pinned scans."""
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pymupdf

SITE = "https://www.ohioattorneygeneral.gov"
CACHE = Path(__file__).resolve().parents[1] / "data/raw/ag-oh"
DEST = CACHE.parent / "state-materials/oh-ag.json"
SCANS = {
    "1928-2801": ("996a4f0a-96fa-4613-ab7e-a20ee1225424",
                  "ec09b2bbc83a45e578f0e4e14db236a4b0b81ce3a03fa7cd65875e603fecadf9"),
    "1929-0712": ("57bca687-747d-43b4-a64b-2aa88952c6b1",
                  "605516fa83790ac57a33d23514bd73feb6aa751b3daa868a7369692ef22473c3"),
}


def scan(name):
    key, expected = SCANS[name]
    url = f"{SITE}/getattachment/{key}/{name}.aspx"
    path = CACHE / (name + ".pdf")
    if not path.exists():
        robots = RobotFileParser(SITE + "/robots.txt")
        robots.read()
        if not robots.can_fetch("LexConstitutio", url):
            raise ValueError(f"Disallowed by robots.txt: {url}")
        time.sleep(max(1, robots.crawl_delay("LexConstitutio") or 0))
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "LexConstitutio"}), timeout=40) as response:
            data = response.read()
            if response.url != url or hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Check changed scan: {url}")
            path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Check cached scan: {url}")
    with pymupdf.open(path) as pdf:
        text = " ".join(" ".join(page.get_text() for page in pdf).split())
    return url, text


def correct(text, edits, paragraphs):
    for old, new in edits.items():
        if old not in text:
            raise ValueError(f"Review OCR at {old}")
        text = text.replace(old, new)
    text = re.sub(r"([a-zA-Z])- ([a-z])", r"\1\2", text)
    for marker in paragraphs:
        if marker not in text:
            raise ValueError(f"Review paragraph {marker}")
        text = text.replace(" " + marker, "\n\n" + marker, 1)
    if "�" in text:
        raise ValueError("Broken OCR")
    return text


def toledo():
    url, raw = scan("1928-2801")
    text = """2801. LAWS—PUBLIC OFFICERS TO ADMINISTER UNTIL DECLARED UNCONSTITUTIONAL BY PROPER COURT.

SYLLABUS:
Administrative public officials, in the administration of laws, should administer the laws as enacted by the proper legislative authorities, even though the constitutionality of such laws may be questionable, unless and until such laws are declared to be unconstitutional by a court of competent jurisdiction.

COLUMBUS, OHIO, October 29, 1928.

Bureau of Inspection and Supervision of Public Offices, Columbus, Ohio.

GENTLEMEN:—""" + "I am in receipt" + raw.split("I am in receipt", 1)[1].split(" 2802.")[0]
    text = correct(text, {"es- established": "established", ".municipal": "municipal",
                          "Sees.": "Secs.", "but arc": "but are", "2480 OPINIONS ": "", "~;ourt": "court"},
                   ['"Are the expenses', 'Article IV, Section 1', '"The judicial power', 'In pursuance',
                    'By the terms', 'I am informed', 'It is well settled', 'This office', 'You are therefore'])
    text += "\n\nRespectfully,\nEDWARD C. TURNER,\nAttorney General."
    return dict(id="1928-2801", number="1928-2801", date="1928-10-29", constitutional=True,
                title="Constitutional objections to funding the Toledo Municipal Court",
                url=url, text=text, links={"Article IV, Section 1": "#/code/ohcons/IV-1",
                                           "Section 7 of Article XVIII": "#/code/ohcons/XVIII-7"})


def water():
    url, raw = scan("1929-0712")
    text = raw.split("1084 OPINIONS ")[1].split(" Respectfully,")[0]
    text = correct(text, {
        "MUNICIPALITY-FURNISHING": "MUNICIPALITY—FURNISHING", "SCHOOLS-DISTRICTS": "SCHOOLS—DISTRICTS",
        "'WHICH": "WHICH", "SERV- ICE-CONSTITUTIONALITY": "SERVICE—CONSTITUTIONALITY",
        "D£strict": "District", "1tsed": "used", "Educatio1~": "Education", " 0. S.": " O. S.",
        "admi1ustrative": "administrative", "!Jy": "by", "CoLuMBus, Oaro": "COLUMBUS, OHIO",
        "GENTLEMEN :-": "GENTLEMEN:—", ".boards": "boards", "muniCipalities": "municipalities",
        "Sc'hool": "School", "] ustice": "Justice", "ATTOR:!I.TEY GENERAL. 1085 ": "",
        "Section. 3963": "Section 3963", "judgmt>nts": "judgments", "in··": "in", "Court of.": "Court of",
        "aJld": "and", "Courts·": "Courts", "1086 OPINIONS ": "", "administratiye": "administrative",
    }, ["SYLLABUS:", "1. In the Second", "2. In view", "COLUMBUS, OHIO", "Bureau of Inspection",
        "GENTLEMEN:", '"Opinion No.', 'It appears that', 'The 1928 opinion', 'In the Columbus School case',
        'The syllabus of the case', '"In the Second', 'You will observe', '"Is the above', 'The opinion was',
        'Inasmuch as', 'Administrative officials', 'The courts in two', 'Because of the unique', 'I am therefore'])
    text += "\n\nRespectfully,\nGILBERT BETTMAN,\nAttorney General."
    return dict(id="1929-0712", number="1929-0712", date="1929-08-07", constitutional=True,
                title="Municipal water charges for schools and conflicting appellate decisions",
                url=url, text=text, links={"Section 4, of Article XVIII": "#/code/ohcons/XVIII-4",
                                           "Section 2, of Article IV": "#/code/ohcons/IV-2"})


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    batch = dict(state="oh", kind="ag", site=SITE, official=True, reviewed="2026-12-18",
                 terms="https://www.copyright.gov/what-is-copyright/", reuse="approved",
                 credit="Ohio Attorney General · Historical scan (check the original for exact text)",
                 documents=[toledo(), water()])
    DEST.parent.mkdir(exist_ok=True)
    DEST.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print("2 historical Ohio opinions")

