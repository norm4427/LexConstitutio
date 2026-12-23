"""Washington State Court Rules from the Judicial Branch site. Recheck the court
rules index and the PDF edition before refreshing the pinned digest.

The Supreme Court promulgates these rules and the Administrative Office of the
Courts posts the adopted text as one PDF per rule under /court_rules/pdf/. Only
the promulgated rule text and its heading are imported, under the government
edicts doctrine (U.S. Copyright Office Compendium s 313.6(C)(2)); the trailing
adoption and amendment history and any Comment, References or editorial note are
left out. robots.txt (read 2026-12-23) allows /court_rules/; the site's privacy
and disclaimer notice claims no copyright over the rule text.
"""
from hashlib import sha256
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen, Request
from urllib.robotparser import RobotFileParser

import pymupdf
from fetch_rules_z_wv import OUTPUT

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-z/wa"
SITE = "https://www.courts.wa.gov"
INDEX = SITE + "/court_rules/"
TERMS = SITE + "/?fa=home.notice"
DATE = "2026-12-23"
UA = "Mozilla/5.0 (compatible)"
PIN = "ae5dc9d66e610ac3c0f1b6d558db150e5e8d8330ceff2af5d51a0a18ffe7c11e"  # list HTML + every rule PDF
CREDIT = ("Washington Courts \u00b7 Administrative Office of the Courts \u00b7 court PDF "
          "snapshot \u00b7 verify formatting and amendments against the source")

# fa/group/set for each collection's rule list, and the expected rule count.
SETS = {
    "civil": ("court_rules.list", "sup", "CR", 96),
    "criminal": ("court_rules.list", "sup", "CrR", 65),
    "evidence": ("court_rules.list", "ga", "ER", 67),
    "appellate": ("court_rules.list", "app", "RAP", 150),
}

# A row is: <td>number</td><td><a href="PDF"> Title</a></td>. Group headers use
# a single colspan cell and carry no PDF link, so they do not match.
ROW = re.compile(
    r'<td nowrap valign="top">\s*([^<]+?)\s*</td>\s*'
    r'<td valign="top">\s*<a href="([^"]+\.pdf)">\s*(.*?)\s*</a>',
    re.S,
)
# Editorial trailers to drop: the bracketed adoption/amendment history and any
# annotation block. Matched as a whole trimmed line (with an optional trailing
# number for "Comment 404"), so a title like "NOTE-TAKING BY JURORS" is kept.
# The history line opens with an adoption/amendment verb and names an effective
# date; the leading "[" is optional because a few source PDFs misplace it.
HISTORY_VERB = (r"Adopted|Amended|Effective|Originally|Rescinded|Repealed"
                r"|Formerly|Added|Promulgated|Expired|Suspended|Withdrawn")
TRAILER = re.compile(
    r"^\s*(?:"
    r"\[?(?:" + HISTORY_VERB + r")\b.*\beffective\b.*"
    r"|\[(?:" + HISTORY_VERB + r"|Reserved effective|Rule [\d.()a-z]+ rescinded)\b.*"
    r"|(?:Comments?|References?|Notes?"
    r"|Drafter'?s? Comments?|Task Force Comments?"
    r"|Advisory Committee(?: Comments?| Notes?)?"
    r"|Official Comments?|Comment to .*|Reviser'?s? [Nn]ote)"
    r"(?:\s+\d+[A-Za-z.]*)?"
    r")\s*$",
    re.I,
)
# The Standards for Indigent Defense carry a history block after every standard,
# so those blocks are removed one by one instead of ending the text at the first.
HISTORY_BLOCK = re.compile(r"^\s*\[(?:" + HISTORY_VERB + r")\b[^\]]*\]", re.M)
STATUS = re.compile(
    r"\[(?:RESERVED|RESCINDED|REPEALED|DELETED|ABROGATED|OMITTED|EXPIRED"
    r"|VACATED|TRANSFERRED|SUSPENDED|WITHDRAWN|MOVED)[^\]]*\]", re.I)

# "subsections (b)(4) and" / "(5) of this rule": a cross-reference wrapped onto a line that looks like a new subsection.
# A real new subsection follows a blank line, which leaves a space before the line break.
CROSS_REFERENCE = re.compile(
    r"(\b(?:(?:sub)?sections?|(?:sub)?paragraphs?|rules?|RAP|CrR|CR|ER|GR|RCW|under|in|by|of|to|with|per)"
    r"(?:\s+[\d.A-Z]*\d[\w.]*(?<!\.)(?:\(\w{1,4}\))*|\s+(?:\(\w{1,4}\))+)?(?:,?\s*(?:\(\w{1,4}\))+)*,?(?:\s*(?:and|or|through))?)"
    r"\n(?=\(\w{1,4}\))")


def fetch(url, name, robots):
    path = RAW / name
    if path.exists():
        return path.read_bytes()
    if not robots.can_fetch(UA, url):
        raise ValueError(f"Robots exclusion: {url}")
    RAW.mkdir(parents=True, exist_ok=True)
    time.sleep(2)
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=90) as r:
        if r.url != url:
            raise ValueError(f"Review redirect: {url} -> {r.url}")
        data = r.read()
    path.write_bytes(data)
    return data


def read_robots():
    robots = RobotFileParser(SITE + "/robots.txt")
    with urlopen(Request(robots.url, headers={"User-Agent": UA}), timeout=30) as r:
        robots.parse(r.read().decode().splitlines())
    return robots


def clean(text):
    """Drop the heading and trailing history/annotations; keep the rule text."""
    lines = text.replace("\xa0", " ").split("\n")
    # Cut at the first editorial trailer.
    for i, line in enumerate(lines):
        if TRAILER.match(line):
            lines = lines[:i]
            break
    # Drop the heading: the leading "CODE number" line and the all-caps title
    # line(s). The title has no lowercase letters; the body begins at the first
    # line that has a lowercase letter or opens a subsection like "(a)".
    body = []
    in_head = True
    for i, line in enumerate(lines):
        s = line.strip()
        if in_head:
            if i == 0:
                continue  # the "CODE number" line
            if s == "" or (s and not any(c.islower() for c in s)
                           and not re.match(r"\([a-z]\)", s)):
                continue  # blank or an all-caps title continuation line
            in_head = False
        body.append(line.rstrip())
    joined = "\n".join(body)
    # These PDFs never split words, so a hyphen at a line end is a real one.
    joined = re.sub(r"(?<=\w)-[ \t]*\n[ \t]*(?=[a-z0-9])", "-", joined)
    # Rejoin wrapped lines, keeping subsection markers ( (a) (1) (A) (i) ) and
    # the status marker on their own line.
    joined = re.sub(r"[ \t]*\n[ \t]*(?!\([a-zA-Z0-9]{1,4}\)|\[|Standard \d+(?:\.\d+)?\.\s+[A-Z\[])", " ", joined)
    joined = CROSS_REFERENCE.sub(r"\1 ", joined)
    joined = re.sub(r"[ \t]{2,}", " ", joined)
    joined = re.sub(r"\n{2,}", "\n", joined).strip()
    return joined


def extract(set_code, pdf_data, url):
    with pymupdf.open(stream=pdf_data, filetype="pdf") as doc:
        pages = doc.page_count
        text = "\n".join(pg.get_text() for pg in doc)
    if url.endswith("_Standards.pdf"):
        text = HISTORY_BLOCK.sub("", text)
    body = clean(text)
    if not body:
        # Reserved/repealed placeholders: keep the status marker if present.
        m = STATUS.search(text)
        body = m.group(0) if m else ""
    return body, pages, url


def list_rules(set_code, html):
    docs = []
    seen = set()
    for num, href, title in ROW.findall(html):
        # Skip the RAP appendix of forms (APP_RAP_FORM*.pdf): these are court
        # forms, not adopted rules, and reuse the rule numbers.
        if re.search(r"_FORM\d", href, re.I):
            continue
        num = re.sub(r"\s+", " ", num).strip()
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", title)).strip()
        url = urljoin(INDEX, href)
        # The id must match [a-z0-9][a-z0-9.-]*: collapse a numeric range
        # ("18.18 - 18.20" -> "18.18-18.20") and spaces ("3.1 Stds" -> "3.1-stds").
        key = re.sub(r"\s*-\s*", "-", num.lower())
        key = re.sub(r"\s+", "-", key)
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", key):
            raise ValueError(f"Unexpected rule number {set_code} {num!r}")
        if key in seen:
            raise ValueError(f"Duplicate rule {set_code} {num}")
        seen.add(key)
        docs.append((key, num, title, url))
    return docs


def build():
    robots = read_robots()
    hasher = sha256()
    batches = {}
    for kind, (fa, group, set_code, expected) in SETS.items():
        list_url = f"{INDEX}?fa={fa}&group={group}&set={set_code}"
        html = fetch(list_url, f"list_{set_code}.html", robots).decode("utf-8", "replace")
        hasher.update(html.encode("utf-8", "replace"))
        rules = list_rules(set_code, html)
        if len(rules) != expected:
            raise ValueError(f"Review changed {kind} count {len(rules)} (expected {expected})")
        docs = []
        for key, num, title, url in rules:
            name = url.rsplit("/", 1)[-1]
            data = fetch(url, name, robots)
            if data[:4] != b"%PDF":
                raise ValueError(f"Not a PDF: {url}")
            hasher.update(data)
            body, _pages, _u = extract(set_code, data, url)
            if not body:
                raise ValueError(f"Empty rule text: {kind} {num} ({url})")
            docs.append(dict(id=key, number=f"{set_code} {num}", title=title,
                             text=body, date=DATE, url=url))
        batches[kind] = docs
    return batches, hasher.hexdigest()


def main():
    batches, digest = build()
    if PIN is not None and digest != PIN:
        raise ValueError(f"Review changed Washington sources before import ({digest})")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for kind, docs in batches.items():
        if len({d["id"] for d in docs}) != len(docs):
            raise ValueError(f"Duplicate rules in {kind}")
        batch = dict(state="wa", kind=kind, site=SITE, terms=TERMS, official=True,
                     reviewed=DATE, reuse="approved", documents=docs, credit=CREDIT)
        (OUTPUT / f"wa-rules-z-{kind}.json").write_text(
            json.dumps(batch, ensure_ascii=False), encoding="utf8")
        print("wa", kind, len(docs))
        total += len(docs)
    print("wa total", total)
    if PIN is None:
        print("digest", digest)


if __name__ == "__main__":
    main()
