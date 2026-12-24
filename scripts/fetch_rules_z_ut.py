"""Utah court rules from the Utah State Courts' own rules site.

The Supreme Court of Utah promulgates the Rules of Civil Procedure (URCP), Criminal
Procedure (URCrP), Appellate Procedure (URAP) and Evidence (URE). The Administrative
Office of the Courts publishes the current text at legacy.utcourts.gov/rules/. Each
set has a "view all" page, viewall.php?type=<set>, listing every currently active
rule in one page. Only the promulgated rule text and its heading are copied, under
the government edicts doctrine (U.S. Copyright Office Compendium s. 313.6(C)(2)); the
advisory committee notes, amendment history and the "Rule printed on ..." line are
left out.

Source review (checked 2026-12-24): legacy.utcourts.gov/robots.txt (User-agent: *)
disallows neither /rules/ nor viewall.php (only /resources/rules/comments/ and
/resources/rules/approved/, different paths) and sets no Crawl-delay. The rules page
footer reads "© 2017-2026 Utah Courts" and links only a Privacy Policy, which governs
the collection of personal and device data and sets no restriction on copying or
reusing the rule text; there is no "All rights reserved" and no terms-of-use page.
One request per set, three seconds apart, a generic nameless user agent.

The view-all pages state "Only currently active rules are being displayed.
Renumbered, repealed, reserved, and superseded rules are not shown," so every rule
imported here is in force; there are no reserved or repealed placeholders to keep.

Run this before scripts/build_state_materials.py (or _build_one.py ut). Recheck the
source, terms and the pinned digest before refreshing.
"""
from hashlib import sha256
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-z/ut"
OUT = ROOT / "data/raw/state-materials"
SITE = "https://legacy.utcourts.gov"
INDEX = SITE + "/rules/"
TERMS = "https://www.utcourts.gov/en/about/administration/privacy-policy.html"
DATE = "2026-12-24"            # review snapshot (fallback effective date)
UA = "Mozilla/5.0 (compatible)"
PIN = "bca9bde3274863b75aac817d7460585e05181505b060df8393f4519aee26364f"

# set code -> (kind, Utah citation prefix, expected currently-active rule count)
SETS = {
    "urcp": ("civil", "URCP", 115),
    "urcrp": ("criminal", "URCrP", 55),
    "urap": ("appellate", "URAP", 68),
    "ure": ("evidence", "URE", 80),
}

HEAD = re.compile(r"^Rule\s+([0-9]+[A-Za-z]?(?:\.[0-9]+)?)\.?\s*(.*)$", re.S)

# The first block of the advisory-committee-note / amendment-history section. A <p>
# whose text begins this way ends the rule text; everything after it is editorial.
# The leading "(" guard on nothing is unnecessary: every pattern here starts past a
# subsection marker, so a real "(c) Effective date ..." subsection is never matched.
NOTE = re.compile(
    r"^\s*(?:"
    r"(?:\d{4}\s+)?(?:Advisory\s+)?Committee\s+Notes?\b"
    r"|(?:Original\s+)?Advisory\s+Committee\s+Notes?\b"
    r"|ADVISORY\s+COMMITTEE\s+NOTE"
    r"|\d{4}\s+Committee\s+Note\b"
    r"|Legislative\s+Note\b"
    r"|Drafting\s+Note\b"
    r"|\d{4}\s+[Aa]mendments?\b"
    r"|Prior\s+rule\s+amendments\b"
    r"|Note\s+[Aa]dopted\b"
    r"|Adopted\s+20\d\d\b"
    # amendment-history trailer: "Effective November 1, 2017", "Amended effective
    # Feb. 29, 2024, pursuant to ...". A genuine subsection begins with "(", so the
    # anchored "Effective"/"Amended" never swallows "(c) Effective date ...".
    r"|Effective\s+[A-Z][a-z.]+\.?\s+\d"
    r"|Amended\s+effective\b"
    r")", re.I)


def fetch(set_code, robots):
    path = RAW / f"viewall_{set_code}.html"
    if path.exists():
        return path.read_bytes()
    url = f"{INDEX}viewall.php?type={set_code}"
    if not robots.can_fetch("*", url):
        raise ValueError(f"Robots exclusion: {url}")
    RAW.mkdir(parents=True, exist_ok=True)
    time.sleep(3)
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=90) as r:
        if r.url != url:
            raise ValueError(f"Review redirect: {url} -> {r.url}")
        data = r.read()
    path.write_bytes(data)
    return data


def read_robots():
    robots = RobotFileParser(SITE + "/robots.txt")
    with urlopen(Request(robots.url, headers={"User-Agent": UA}), timeout=30) as r:
        robots.parse(r.read().decode("utf-8", "replace").splitlines())
    return robots


def clean_line(text):
    """Collapse wrapped whitespace and repair ligatures in one block's text."""
    text = text.replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\xa0", " ")
    text = re.sub(r"[ \t\r\n]+", " ", text).strip()
    # A line-end hyphen the HTML kept as "word- word" from a wrapped source: these
    # pages do not hyphenate at line ends, so leave real hyphens alone. Nothing to do.
    return text


def block_lines(el):
    """One block's text, with each <br> and each list item on its own line.

    Adjacent inline tags often have no space between them in the source ("case.</strong>The",
    "with<a>Rule 6"), so a space is added where a tag boundary would run two words together.
    """
    out = [""]
    for node in el.descendants:
        if getattr(node, "name", None) in ("br", "li"):
            out.append("• " if node.name == "li" else "")     # the source's own bullets
        elif isinstance(node, NavigableString):
            text = str(node)
            if re.search(r"[a-z.;:,]$", out[-1]) and re.match(r"[A-Z(]", text) or (
                    out[-1].endswith(")") and re.match(r"[A-Z]", text)):
                out[-1] += " "
            out[-1] += text
    return [line for line in map(clean_line, out) if line.strip("• ")]


def table_lines(tbl):
    rows = []
    for tr in tbl.find_all("tr"):
        cells = [clean_line(c.get_text()) for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c != ""]
        if cells:
            rows.append(" | ".join(cells))
    return rows


def rule_text(body):
    """The promulgated rule text of one body div, each subdivision on its own line.

    Walks the body in document order, taking each leaf <p> (every subsection sits in
    its own <p>, some wrapped in <blockquote>) and each <table>, and stops at the
    first <hr> or the first advisory-committee/history paragraph.
    """
    lines = []
    seen_tables = []
    for el in body.find_all(["hr", "table", "p"], recursive=True):
        if el.name == "hr":
            break
        if el.name == "table":
            # emit the table's rows, then skip its <p> descendants below
            for row in table_lines(el):
                lines.append(row)
            seen_tables.append(el)
            continue
        if any(el in t.descendants for t in seen_tables):
            continue  # a <p> inside a table already rendered
        if el.find("p"):
            continue  # its inner paragraphs follow
        text = clean_line(el.get_text())
        if not text:
            continue
        if NOTE.match(text):
            break  # start of the editorial section
        if text.startswith("Rule printed on "):
            continue
        if text.startswith("Only currently active rules are being displayed"):
            continue
        lines.extend(block_lines(el))
    return "\n".join(lines).strip()


def effective_date(gray):
    sm3 = gray.find("div", class_="col-sm-3")
    if sm3:
        m = re.search(r"Effective:\s*(\d{1,2})/(\d{1,2})/(\d{4})", sm3.get_text())
        if m:
            mo, da, yr = (int(x) for x in m.groups())
            return f"{yr:04d}-{mo:02d}-{da:02d}"
    return DATE


def extract(set_code, raw):
    soup = BeautifulSoup(raw, "html.parser")
    grays = [g for g in soup.find_all("div", class_="gray") if g.find("h5")]
    docs = {}
    for g in grays:
        head = clean_line(g.find("h5").get_text())
        m = HEAD.match(head)
        if not m:
            raise ValueError(f"{set_code}: cannot read heading {head!r}")
        number = m.group(1)
        title = m.group(2).strip().rstrip(".").strip()
        if not title:
            raise ValueError(f"{set_code}: empty title for Rule {number}")
        key = number.lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", key):
            raise ValueError(f"{set_code}: bad rule id {key!r}")
        body = g.find_next("div", class_="bottomline")
        text = rule_text(body)
        if not text:
            raise ValueError(f"{set_code}: empty text for Rule {number}")
        if key in docs:
            # The source's "view all" lists Rule 26 (civil) twice. Keep the first
            # display: the two differ only in whitespace and a one-digit typo in a
            # fee table ("$300,000" vs "$300,00"), and the first is correct. Require
            # the same title so a real number clash is never merged silently.
            if docs[key]["title"] != title:
                raise ValueError(f"{set_code}: Rule {number} appears twice with "
                                 f"different titles")
            continue
        docs[key] = dict(id=key, number=f"{SETS[set_code][1]} {number}", title=title,
                         text=text, date=effective_date(g),
                         url=f"{INDEX}view.php?type={set_code}&rule={number}")
    return list(docs.values())


def main():
    robots = read_robots()
    hasher = sha256()
    pages = {}
    for set_code in SETS:
        raw = fetch(set_code, robots)
        hasher.update(set_code.encode())
        # The page prints the time it was opened beside every rule: leave that out of the digest.
        hasher.update(re.sub(rb"Rule printed on [^<]*", b"", raw))
        pages[set_code] = raw
    digest = hasher.hexdigest()
    if PIN is not None and digest != PIN:
        raise ValueError(f"Review the changed Utah rules pages before import ({digest})")
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for set_code, (kind, prefix, expected) in SETS.items():
        docs = extract(set_code, pages[set_code])
        if len(docs) != expected:
            raise ValueError(f"{set_code}: {len(docs)} rules, expected {expected}")
        batch = dict(state="ut", kind=kind, official=True, site=SITE, terms=TERMS,
                     reuse="approved", reviewed=DATE,
                     credit=("Utah State Courts \u00b7 Administrative Office of the Courts "
                             "\u00b7 verify against the official rules"),
                     documents=docs)
        (OUT / f"ut-rules-z-{kind}.json").write_text(
            json.dumps(batch, ensure_ascii=False), encoding="utf8")
        print("ut", kind, len(docs))
        total += len(docs)
    print("ut total", total)
    if PIN is None:
        print("digest", digest)


if __name__ == "__main__":
    main()
