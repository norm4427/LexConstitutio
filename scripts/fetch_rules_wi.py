"""Wisconsin Rules of Appellate Procedure (Wis. Stat. ch. 809).

The Supreme Court of Wisconsin promulgates the Rules of Appellate Procedure; they are published by the
Legislative Reference Bureau inside the Wisconsin Statutes (ch. 809). In the official text each
court-promulgated section is tagged "Rule (...)"; the few sections the Legislature added (809.103, .104,
.105, .107, .108) carry no such tag and are left out here. Only the promulgated rule text is copied, under
the government edicts doctrine (U.S. Copyright Office Compendium s. 313.6(C)(2)); the Legislative Reference
Bureau's History, Notes, Comments, Judicial Council Committee Notes and case annotations (all 7-point in the
PDF) and the subchapter headings are excluded. Recheck the source and the pinned PDF before refreshing.

Source (checked Dec 2026): docs.legis.wisconsin.gov robots.txt disallows only /frame, /scroll/, /feed/,
/doc/feed/, /breadcrumbs/, /preferences, /search and one LRB report; the document path /document/statutes/
is allowed. No terms page forbids reuse of the statute text. One request, a generic user agent.

  python scripts/fetch_rules_wi.py
"""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.robotparser import RobotFileParser
import json
import re

import pymupdf
from fetch_rules_z_wv import OUTPUT

RAW = Path(__file__).resolve().parents[1] / "data/raw/rules-z"
SITE = "https://docs.legis.wisconsin.gov"
TERMS = SITE + "/statutes/statutes/809"
PDF = SITE + "/document/statutes/809.pdf"
PIN = "8fecead6ea969c514b57d2018fe5981b2335829defef4951387c18179f0595f2"
DATE = "2026-12-23"
# A generic, nameless user agent (no name or email), as the project requires.
UA = "Mozilla/5.0"
SECNUM = re.compile(r"^809\.\d+$")
# The 43 sections the official text tags "Rule (...)". 809.103/.104/.105/.107/.108 are legislative.
EXPECTED = ("809.01 809.10 809.109 809.11 809.12 809.13 809.14 809.15 809.17 809.18 809.19 809.20 "
            "809.21 809.22 809.23 809.24 809.25 809.26 809.30 809.31 809.32 809.40 809.41 809.42 "
            "809.50 809.51 809.52 809.60 809.61 809.62 809.63 809.64 809.70 809.71 809.80 809.801 "
            "809.802 809.81 809.82 809.83 809.84 809.85 809.86").split()


def fetch(url, name):
    path = RAW / name
    if path.exists():
        return path
    RAW.mkdir(parents=True, exist_ok=True)
    robots = RobotFileParser(SITE + "/robots.txt")
    with urlopen(Request(robots.url, headers={"User-Agent": UA}), timeout=30) as r:
        robots.parse(r.read().decode().splitlines())
    if not robots.can_fetch("*", url):
        raise ValueError(f"Robots exclusion: {url}")
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=90) as r:
        if r.url != url:
            raise ValueError(f"Review redirect: {r.url}")
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise ValueError("Expected a PDF")
    path.write_bytes(data)
    return path


def line_text(line):
    return "".join(s["text"] for s in line["spans"])


def body_lines(pdf):
    """(page, line) for the promulgated rule text in reading order (two columns, left then right).

    Excludes the running-head band, the bold-italic certification footer, the 7-point contents,
    history, notes and annotations, and the all-caps chapter and subchapter headings.
    """
    out = []
    for page in pdf:
        mid = page.rect.width / 2
        cols = ([], [])
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = line["spans"]
                if not spans or line["bbox"][1] < 50:
                    continue
                if any(s["font"].endswith("BoldItalic") for s in spans):
                    continue
                if not any(round(s["size"], 1) >= 8.5 for s in spans if s["text"].strip()):
                    continue
                col = 0 if line["bbox"][0] < mid else 1
                cols[col].append((line["bbox"][1], line))
        for c in cols:
            c.sort(key=lambda t: t[0])
            out.extend((page.number + 1, l) for _, l in c)
    # A chapter or subchapter heading is its label line plus the all-caps title lines right after it.
    # Other all-caps lines are kept: many subsection headings wrap onto a line of their own.
    kept, heading = [], False
    for page_no, line in out:
        text = line_text(line).strip()
        if re.match(r"(?:SUB)?CHAPTER\b", text):
            heading = True
        elif text and not (heading and text.isupper() and not re.match(r"\(|809\.", text)):
            heading = False
        if not heading:
            kept.append((page_no, line))
    return kept


def join(lines):
    text = "\n".join(line_text(l).rstrip() for l in lines)
    text = text.replace("\ufb01", "fi").replace("\ufb02", "fl")
    # Compounds that break at their own hyphen keep it; every other line-end hyphen splits a word.
    text = re.sub(r"\b(no|cross|pre|well|client|appellant|respondent)-\n"
                  r"(merit|appellants?|respondents?|appeals?|review|settled|counseling|cross)\b",
                  r"\1-\2", text, flags=re.I)
    text = re.sub(r"([a-z])-\n([a-z])|([A-Z])-\n([A-Z])", r"\1\2\3\4", text)  # word split at a line end
    text = re.sub(r"(\d)-\n([a-z])", r"\1-\2", text)  # "3-judge" keeps its hyphen
    # A subsection label that opens a line after a finished clause starts a paragraph.
    text = re.sub(r"([.:;]|; and|; or)[ \t]*\n[ \t]*(?=\([0-9a-z]{1,4}\)|\d{1,2}\. )", r"\1\0", text)
    text = re.sub(r"\s+", " ", text)
    return re.sub(r" ?\0 ?", "\n", text).strip()


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != PIN:
        raise ValueError("Review the changed Wisconsin ch. 809 PDF before import")
    with pymupdf.open(path) as pdf:
        lines = body_lines(pdf)
    sections, cur = [], None
    for page, line in lines:
        first = line["spans"][0]
        ft = first["text"].strip()
        if first["font"] == "NimbusSans-Bold" and SECNUM.match(ft):
            cur = dict(num=ft, page=page, lines=[])
            sections.append(cur)
        if cur is not None:
            cur["lines"].append(line)
    docs = {}
    for sec in sections:
        num = sec["num"]
        full = join(sec["lines"])
        heading = full[len(num):].strip()
        if not heading.startswith("Rule ("):
            continue  # a legislative section, not a court-promulgated rule
        m = re.match(r"Rule \((.+?)\)\.\s*", heading)
        if not m:
            raise ValueError(f"Could not read the rule heading for {num}: {heading[:60]}")
        title = re.sub(r"\s+", " ", m.group(1)).strip()
        text = heading[m.end():].strip()
        if not text or num in docs:
            raise ValueError(f"Empty or duplicate rule {num}")
        docs[num] = dict(id=num.removeprefix("809."), number=num, title=title, text=text,
                         date=DATE, url=f"{PDF}#page={sec['page']}")
    if list(docs) != EXPECTED:
        raise ValueError("Check the Wisconsin ch. 809 rule sequence: "
                         + repr(set(docs) ^ set(EXPECTED)))
    return list(docs.values())


if __name__ == "__main__":
    documents = extract(fetch(PDF, "wi809.pdf"))
    batch = dict(state="wi", kind="appellate", site=SITE, terms=TERMS, official=True,
                 reviewed=DATE, reuse="approved", documents=documents,
                 credit="Wisconsin Supreme Court · Rules of Appellate Procedure (Wis. Stat. ch. 809), "
                        "published by the Legislative Reference Bureau · snapshot · verify against the official text")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "wi-rules-z-appellate.json").write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print("wi appellate", len(documents))
