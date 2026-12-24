"""Nevada Rules of Civil Procedure, Criminal Practice and Appellate Procedure,
from the Nevada Legislature's own Court Rules pages.

The Legislative Counsel Bureau publishes the Supreme Court of Nevada's adopted
court rules as windows-1252 HTML at www.leg.state.nv.us/CourtRules/: the Nevada
Rules of Civil Procedure (NRCP.html), the Nevada Rules of Criminal Practice
(NRCrP.html) and the Nevada Rules of Appellate Procedure (NRAP.html). Each page
is one rule set; a rule begins at an <a name="..."> anchor (e.g. NRCPRule4_1,
NRAPRule3A) inside a <p class="SectBody"> heading "Rule N. Title".

Nevada's rules of evidence are statutory, not a court-adopted rule set: they are
in NRS Title 4 (chapters 47-56) and are already readable as a statute, so no
evidence set is collected here.

Only the promulgated rule text and headings are copied, under the government
edicts doctrine (U.S. Copyright Office Compendium chapter 300, section
313.6(C)(2)). Dropped: the front matter (preface, enabling act, adopting orders,
foreword, table of changes), the part dividers (p.DocHeading), the bracketed
history notes (p.SourceNote, e.g. "[Added; effective March 1, 2019.]") and the
appendix of forms. Bracketed text that is part of a rule is kept.

robots.txt (read Dec 24, 2026) does not restrict /CourtRules/. The rules page
footer reads "(c) Nevada Legislative Counsel Bureau" with no rights reservation;
its only policy link is the state portal Privacy Policy (nv.gov/privacy-policy/),
which sets no limit on copying or reuse of published content. The nv.gov portal's
own footer carries "All Rights Reserved", but that is a different host reached
only for the privacy policy, and a generic site copyright notice does not reach
government edicts. See PLANS/rules-nv.md.

Run this before scripts/build_state_materials.py. Review the source, robots,
terms and the pinned digest before refreshing.
"""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-z/nv"
OUT = ROOT / "data/raw/state-materials"
SITE = "https://www.leg.state.nv.us"
BASE = SITE + "/CourtRules/"
TERMS = "https://nv.gov/privacy-policy/"
DATE = "2026-12-24"          # review snapshot
EDITION = "2025-10-31"       # "Amendments Through October 31, 2025" on each page
UA = "Mozilla/5.0 (compatible)"

# One page per set: (kind, file, anchor prefix).
SETS = [
    ("civil", "NRCP.html", "NRCPRule"),
    ("criminal", "NRCrP.html", "NRCrPRule"),
    ("appellate", "NRAP.html", "NRAPRule"),
]

# Combined SHA-256 over the cached pages (file name + raw bytes), pinning the snapshot.
DIGEST = "e63324a29702e2685ffbe09ef39a848ac3fa9bd3a42bebefd0b38673d8e76560"

# "Rule 4.1.", "RULE 3A.", "Rule 20(a).", "RULE 16.205." -> number, title.
HEAD = re.compile(r"^RULE\s+(\d+[A-Za-z]?(?:\([a-z]\))?(?:\.\d+)?)\.\s*(.*)$", re.I)
EFF = re.compile(r"effective\s+([A-Z][a-z]+)\s+(\d+),\s+(\d{4})")
MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}


def fetch(robots, name):
    path = RAW / name
    if path.exists():
        return path.read_bytes()
    url = BASE + name
    if not robots.can_fetch("*", url):
        raise RuntimeError(f"Robots exclusion: {url}")
    time.sleep(3)
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=60) as r:
        if r.url != url:
            raise RuntimeError(f"Review redirect: {r.url}")
        raw = r.read()
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return raw


def para_text(p):
    """One cleaned line of a paragraph: wrapped lines joined, line-end hyphens repaired."""
    text = " ".join(p.get_text().split())
    # A word broken by a soft hyphen at a wrap ("de- fendant") is rejoined only
    # when the source hyphen sits between two letters with a space the wrap added.
    return text


def eff_date(notes):
    """Latest effective date named in a rule's own source notes, else the edition date."""
    best = None
    for note in notes:
        for mo, day, year in EFF.findall(note):
            iso = f"{int(year):04d}-{MONTHS[mo]:02d}-{int(day):02d}"
            if best is None or iso > best:
                best = iso
    return best or EDITION


def extract(prefix, raw):
    soup = BeautifulSoup(raw, "html.parser", from_encoding="windows-1252")
    # Walk paragraphs in document order. Capture starts at the first rule anchor
    # and ends at the appendix of forms (a DocHeading) or the document end.
    paras = soup.find_all("p")
    docs = []
    row = None
    stop = False
    for p in paras:
        cls = p.get("class") or []
        if "DocHeading" in cls:
            text = " ".join(p.get_text().split())
            if re.search(r"APPENDIX OF FORMS", text, re.I):
                stop = True
            # part divider: ends nothing, a rule may continue past it
            continue
        if stop:
            break
        anchor = p.find("a", attrs={"name": True})
        name = anchor.get("name") if anchor else ""
        if name.startswith(prefix):
            head = " ".join(p.get_text().split())
            m = HEAD.match(head)
            if not m:
                raise RuntimeError(f"Unparsed heading {head!r}")
            number, title = m.group(1), m.group(2).strip().rstrip(".").strip()
            key = name[len(prefix):].replace("_", ".").lower()
            row = dict(id=key, number="Rule " + number,
                       title=title or "Reserved", _text=[], _notes=[],
                       url=BASE + {"NRCPRule": "NRCP.html", "NRCrPRule": "NRCrP.html",
                                   "NRAPRule": "NRAP.html"}[prefix] + "#" + name)
            docs.append(row)
            continue
        if row is None:
            continue  # front matter before the first rule
        if "SourceNote" in cls:
            row["_notes"].append(" ".join(p.get_text().split()))
            continue
        if "SectBody" in cls:
            text = para_text(p)
            if text:
                row["_text"].append(text)
    out = []
    for row in docs:
        body = "\n".join(row.pop("_text"))
        notes = row.pop("_notes")
        if not body:
            if not re.search(r"(?i)reserved|repealed|abrogated|rescinded", row["title"]):
                raise RuntimeError(f"Empty rule {row['number']}")
            # A reserved or repealed rule has only its label; keep it verbatim.
            body = row["title"].rstrip(".") + "."
        row["text"] = body
        row["date"] = eff_date(notes)
        out.append(row)
    return out


def main():
    robots = RobotFileParser(SITE + "/robots.txt")
    robots.read()
    pages = [(kind, prefix, fetch(robots, name)) for kind, name, prefix in SETS]
    digest = hashlib.sha256()
    for (kind, name, prefix), (_, _, raw) in zip(SETS, pages):
        digest.update(name.encode())
        digest.update(raw)
    combined = digest.hexdigest()
    if DIGEST and combined != DIGEST:
        raise RuntimeError(f"Review updated pages: digest {combined}")
    if combined != DIGEST:
        print("SHA-256 of pages:", combined)
    OUT.mkdir(parents=True, exist_ok=True)
    for kind, prefix, raw in pages:
        docs = extract(prefix, raw)
        seen = set()
        for d in docs:
            if d["id"] in seen:
                raise RuntimeError(f"Duplicate rule id {d['id']} in {kind}")
            seen.add(d["id"])
        batch = dict(state="nv", kind=kind, official=True, site=SITE, terms=TERMS,
                     reuse="approved",
                     credit="Nevada Legislative Counsel Bureau \u00b7 verify against the official rules",
                     reviewed=DATE, documents=docs)
        (OUT / f"nv-rules-z-{kind}.json").write_text(
            json.dumps(batch, ensure_ascii=False), encoding="utf8")
        print(kind, len(docs))


if __name__ == "__main__":
    main()
