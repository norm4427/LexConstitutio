"""Montana Rules of Court, from the Judicial Branch site (courts.mt.gov).

The Montana Supreme Court promulgates these rules and the State Law Library of
Montana posts the adopted text as one PDF per set under /external/rules/. Three
sets exist: Civil Procedure, Appellate Procedure and Evidence. There is no
separate set of criminal rules (criminal procedure is in the Montana Code
Annotated). Only the promulgated rule text and its title are imported, under the
government edicts doctrine (U.S. Copyright Office Compendium s. 313.6(C)(2)); the
library cover sheet, the Appendix of Forms, the "***No Montana Rules N-M***" gap
markers, the TITLE/Article group headings, running heads and page numbers are
left out. The PDFs are the "(no notes)" compilations, so they carry no
commission comments, advisory notes or amendment history to drop.

Source (checked Dec 2026): courts.mt.gov robots.txt is 404 (no restriction). The
only policy linked from the rules page footer is the State of Montana Internet
Privacy and Security Policy (mt.gov/1240-X06.pdf), a privacy/data-security policy
that places no limit on copying or reusing the content; the mt.gov state portal
carries no terms-of-use or copyright notice. A generic, nameless user agent, one
request every 3 seconds, cached under data/raw. Recheck the source, the edition
dates and the pinned digests before refreshing.

  python3.12 scripts/fetch_rules_z_mt.py
"""
from hashlib import sha256
import json
import re
import time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError

import pymupdf
from fetch_rules_z_wv import OUTPUT

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-z/mt"
SITE = "https://courts.mt.gov"
INDEX = SITE + "/Courts/rules/"
TERMS = "https://mt.gov/1240-X06.pdf"   # the only policy linked from the rules page footer
DATE = "2026-12-24"                     # review snapshot
# A generic, nameless user agent (no name or email), as the project requires.
UA = "Mozilla/5.0 (compatible)"

# One PDF per set: the index page link, the last expected rule number, the
# edition ("Date of Last Amendment" printed on the PDF cover), and the count of
# promulgated rules the import should yield.
SETS = {
    "civil": ("civ_proc.pdf", "86", "2022-06-28", 89),
    "appellate": ("mtr_app_pro.pdf", "30", "2021-10-12", 30),
    "evidence": ("mtr_evid.pdf", "1008", "2007-06-20", 64),
}

# Combined SHA-256 over the index HTML and the three rule PDFs (fetch order).
PIN = "ae6845c8b510f6f68e67677e5dcaa524b271cbf98fe73efee008b810ebf6fa40"

CREDIT = ("Montana Judicial Branch \u00b7 State Law Library of Montana \u00b7 court PDF "
          "snapshot \u00b7 verify formatting and amendments against the source")

# A bold span text that opens a rule: "Rule <num>." (num is digits with an
# optional trailing letter and/or ".<digits>": 4, 4.1, 23.1, 62.1 ...). One
# civil head is printed all-caps ("RULE 23."), so the keyword is matched either
# case.
RULE_HEAD = re.compile(r"^RULE (\d+(?:\.\d+)?[A-Za-z]?)\.", re.I)
# Lines to drop as running heads / page furniture.
RUNNING_HEAD = re.compile(r"^(?:RULES OF CIVIL PROCEDURE|MONTANA RULES OF APPELLATE PROCEDURE"
                          r"|Montana Rules of Evidence)\s*$")
PAGE_NUM = re.compile(r"^\d{1,3}\s*$")
GROUP_HEAD = re.compile(r"^(?:TITLE|Article) [IVXLC]+\b")
GAP_MARKER = re.compile(r"\*{2,}\s*No Montana Rules?.*?\*{2,}")
FORMS_BOUNDARY = re.compile(r"^\s*Form \d+[A-Za-z]?\b")


def fetch(url, name, robots):
    path = RAW / name
    if path.exists():
        return path.read_bytes()
    if robots is not None and not robots.can_fetch(UA, url):
        raise ValueError(f"Robots exclusion: {url}")
    RAW.mkdir(parents=True, exist_ok=True)
    time.sleep(3)
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=90) as r:
        if r.url.rstrip("/") != url.rstrip("/"):
            raise ValueError(f"Review redirect: {url} -> {r.url}")
        data = r.read()
    path.write_bytes(data)
    return data


def read_robots():
    """courts.mt.gov has no robots.txt (404); treat a 404 as no restriction."""
    robots = RobotFileParser(SITE + "/robots.txt")
    try:
        with urlopen(Request(robots.url, headers={"User-Agent": UA}), timeout=30) as r:
            robots.parse(r.read().decode().splitlines())
    except HTTPError as e:
        if e.code in (401, 403):
            raise ValueError(f"robots.txt returned {e.code}; stop")
        robots.allow_all = True   # 404 and the like: nothing is disallowed
    return robots


def dict_lines(pdf):
    """(is_bold, text) per line of the body pages, in reading order, page 1 skipped."""
    out = []
    for page in pdf:
        if page.number == 0:
            continue  # the library cover sheet
        spans_by_line = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = [s for s in line["spans"] if s["text"]]
                if spans:
                    spans_by_line.append((line["bbox"][1], spans))
        # A marker such as "(2)" can sit a point or two below the words beside
        # it; pieces of one printed line are put back in left-to-right order.
        rows = []
        for top, spans in sorted(spans_by_line, key=lambda t: t[0]):
            if rows and top - rows[-1][0] < 4:
                rows[-1][1].append(spans)
            else:
                rows.append((top, [spans]))
        for _, pieces in rows:
            pieces.sort(key=lambda p: p[0]["bbox"][0])
            out.extend(pieces)
    return out


def title_and_body(spans_runs):
    """From the span runs of a rule (head line onward), return (title, body).

    The title is the bold text after "Rule <num>." up to and including the first
    period that closes the bold run; the body is everything after it. Works for
    the one all-caps head ("RULE 23.") the same as the mixed-case heads.
    """
    # Flatten to a list of (bold, char) across all lines, with a newline token
    # between lines so wrapped text can be rejoined deliberately.
    chars = []
    for i, line in enumerate(spans_runs):
        if i:
            chars.append((False, "\n"))
        for s in line:
            bold = "Bold" in s["font"]
            for c in s["text"]:
                chars.append((bold, c))
    # Leading whitespace before the head.
    lead = 0
    while lead < len(chars) and chars[lead][1].isspace():
        lead += 1
    head = "".join(c for _, c in chars[lead:])
    m = RULE_HEAD.match(head)
    if not m:
        raise ValueError(f"Not a rule head: {head[:50]!r}")
    number = m.group(1)
    rest = chars[lead + m.end():]          # drop the "Rule <num>." / "RULE <num>." prefix
    title_chars, body_chars, in_title = [], [], True
    for j, (bold, c) in enumerate(rest):
        if in_title:
            if not bold and not c.isspace():
                in_title = False         # body text reached before a closing period
                body_chars.append(c)
                continue
            title_chars.append(c)
            if bold and c == ".":
                in_title = False         # the period closes the bold title
                continue
        else:
            body_chars.append(c)
    title = re.sub(r"\s+", " ", "".join(title_chars)).strip().rstrip(".").strip()
    body = join_body(body_chars)
    return number, title, body


def join_body(body_chars):
    rest = body_chars
    text = "".join(rest)
    lines = text.split("\n")
    kept = []
    for ln in lines:
        s = ln.strip()
        if not s or RUNNING_HEAD.match(s) or PAGE_NUM.match(s):
            continue
        s = GAP_MARKER.sub("", s).strip()
        if not s:
            continue
        kept.append(s)
    body = "\n".join(kept)
    body = body.replace("\ufb01", "fi").replace("\ufb02", "fl")
    # A lettered/numbered subdivision or a capitalised new sentence after a
    # finished clause starts its own line; other line breaks are wrapping.
    body = re.sub(r"\n(?=\([0-9a-zA-Z]{1,4}\)|\u2022)", "\0", body)
    body = re.sub(r"(?<=\w)-\n(?=[a-z])", "-", body)   # keep a real hyphen, drop the break
    body = re.sub(r"\n", " ", body)
    body = re.sub(r"\0", "\n", body)
    body = re.sub(r"[ \t]{2,}", " ", body)
    return re.sub(r"\n{2,}", "\n", body).strip()


def extract(kind, pdf_data):
    last = SETS[kind][1]
    with pymupdf.open(stream=pdf_data, filetype="pdf") as doc:
        lines = dict_lines(doc)
    rules, cur, done, skip_head = [], None, False, False
    for spans in lines:
        text = "".join(s["text"] for s in spans)
        s = text.strip()
        if FORMS_BOUNDARY.match(s) and done:
            break   # the Appendix of Forms begins after the last rule
        first = spans[0]
        is_head = "Bold" in first["font"] and RULE_HEAD.match(first["text"].lstrip())
        if is_head:
            skip_head = False
            if cur is not None:
                rules.append(cur)
            cur = []
            cur.append(spans)
            if RULE_HEAD.match(first["text"].lstrip()).group(1) == last:
                done = True
            continue
        # A TITLE/Article group heading and its bold subtitle/continuation lines
        # (e.g. "TITLE II. Commencing ... Motions, and" wrapping to "Orders")
        # are dropped so they never attach to the preceding rule.
        # They are set in bold or italic; "Article VI." in regular type is a
        # cross-reference inside a rule (evidence Rule 404(a)(3)).
        if GROUP_HEAD.match(s) and re.search("Bold|Italic", first["font"]):
            skip_head = True
            continue
        if skip_head:
            # keep skipping bold continuation lines of the heading; a regular
            # line or a subsection marker ends the heading.
            if "Bold" in first["font"] and not s.startswith("("):
                continue
            skip_head = False
        if cur is not None:
            cur.append(spans)
    if cur is not None:
        rules.append(cur)
    docs, seen = [], set()
    for spans_runs in rules:
        number, title, body = title_and_body(spans_runs)
        if not body:
            raise ValueError(f"Empty rule text: {kind} Rule {number}")
        key = number.lower()
        if key in seen:
            raise ValueError(f"Duplicate rule {kind} {number}")
        seen.add(key)
        docs.append(dict(id=key, number="Rule " + number, title=title, text=body,
                         date=SETS[kind][2], url=f"{SITE}/external/rules/{SETS[kind][0]}"))
    return docs


def build():
    robots = read_robots()
    hasher = sha256()
    html = fetch(INDEX, "index.html", robots).decode("utf-8", "replace")
    hasher.update(html.encode("utf-8", "replace"))
    batches = {}
    for kind, (pdf_name, last, edition, expected) in SETS.items():
        url = f"{SITE}/external/rules/{pdf_name}"
        if url.replace(SITE, "").strip("/") not in html.replace("&amp;", "&"):
            raise ValueError(f"Rules page no longer links {pdf_name}")
        data = fetch(url, pdf_name, robots)
        if data[:4] != b"%PDF":
            raise ValueError(f"Not a PDF: {url}")
        hasher.update(data)
        docs = extract(kind, data)
        if len(docs) != expected:
            raise ValueError(f"Review changed {kind} count {len(docs)} (expected {expected})")
        batches[kind] = docs
    return batches, hasher.hexdigest()


def main():
    batches, digest = build()
    if PIN is not None and digest != PIN:
        raise ValueError(f"Review changed Montana sources before import ({digest})")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for kind, docs in batches.items():
        batch = dict(state="mt", kind=kind, site=SITE, terms=TERMS, official=True,
                     reviewed=DATE, reuse="approved", documents=docs, credit=CREDIT)
        (OUTPUT / f"mt-rules-z-{kind}.json").write_text(
            json.dumps(batch, ensure_ascii=False), encoding="utf8")
        print("mt", kind, len(docs))
        total += len(docs)
    print("mt total", total)
    if PIN is None:
        print("digest", digest)


if __name__ == "__main__":
    main()
