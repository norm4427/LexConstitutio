"""Court of Appeals of Georgia rules, from the court's own rule pages.

The Court of Appeals of Georgia publishes its adopted rules as individual HTML
pages at www.gaappeals.gov (effective March 26, 2026). The site's robots.txt
disallows only /wp-admin/, so these pages are open to automated access. Only the
promulgated rule text and headings are copied, under the government edicts
doctrine (U.S. Copyright Office Compendium chapter 300, section 313.6(C)(2)); the
navigation, download links, Spanish summary and the effective-date note are left
out. The complete-rules PDF the pages link lives under /wp-content/uploads/,
which robots.txt does not restrict, but the per-rule HTML pages are used instead
so the reader links straight to the rule.

These are the appellate court's own rules. Georgia's rules of civil and criminal
procedure and its evidence law are in the O.C.G.A. (statute), not court-adopted
rule sets, and the Supreme Court Rules live only under the robots-blocked
/wp-content/uploads/ path on gasupreme.gov, so neither is collected here.

Run this before scripts/build_state_materials.py. Review the source, terms and
effective date before refreshing the pinned digest.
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
RAW = ROOT / "data/raw/rules-a/ga"
OUT = ROOT / "data/raw/state-materials"
SITE = "https://www.gaappeals.gov"
TERMS = SITE + "/privacy-policy/"
DATE = "2026-12-23"          # review snapshot
EFFECTIVE = "2026-03-26"     # the rules' stated effective date
UA = "Mozilla/5.0 (compatible)"

# The 22 rule pages listed on https://www.gaappeals.gov/court-rules/ (Rules 1-46,
# Rules 15 and 22 reserved), in rule-number order.
PAGES = [
    "rules-1-8", "rules-9-10", "rules-11-15", "rule-16", "rules-17-21", "rule-22",
    "rules-23-27", "rules-28-29", "rule-30", "rule-31", "rule-32", "rules-33-36",
    "rule-37", "rule-38", "rule-39", "rule-40", "rule-41", "rule-42", "rule-43",
    "rule-44", "rule-45", "rule-46",
]

# Combined SHA-256 over the cached pages (slug + raw bytes), pinning the snapshot.
DIGEST = "db62691cf36e32eee810667e9f22c73c0bbfb39c744e38517895c5c4c3058a92"

HEAD = re.compile(r"^Rule (\d+(?:\.\d+)?)\.?\s*(.*)$", re.S)


def fetch(robots, slug):
    path = RAW / (slug + ".html")
    if path.exists():
        return path.read_bytes()
    url = f"{SITE}/{slug}/"
    if not robots.can_fetch("*", url):
        raise RuntimeError(f"Robots exclusion: {url}")
    time.sleep(1.5)
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=60) as r:
        if r.url.rstrip("/") != url.rstrip("/"):
            raise RuntimeError(f"Review redirect: {r.url}")
        raw = r.read()
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return raw


def block_text(el):
    for br in el.select("br"):
        br.replace_with("\n")
    if el.name in ("ul", "ol"):
        return "\n".join(" ".join(li.get_text().split()) for li in el.find_all("li", recursive=False))
    if el.name == "table":
        rows = []
        for tr in el.select("tr"):
            rows.append(" | ".join(" ".join(c.get_text().split()) for c in tr.select("td,th")))
        return "\n".join(rows)
    lines = [" ".join(line.split()) for line in el.get_text().splitlines()]
    # A code citation broken after its own hyphen ("5-6-<br>34") is rejoined.
    return re.sub(r"(\d-)\n(\d)", r"\1\2", "\n".join(x for x in lines if x))


# A section separator: the page title (e.g. "Rules 23-27 Briefs") or a part
# header ("VII. BRIEFS"), never a single promulgated rule.
SECTION = re.compile(r"^(?:Rules?\s+\d+(?:-\d+)?\b|[IVXLC]+\.\s)", re.I)


def extract(slug, raw):
    soup = BeautifulSoup(raw, "html.parser", from_encoding="utf-8")
    content = soup.select_one("article .entry-content")
    if content is None:
        raise RuntimeError(f"No content area in {slug}")
    docs = []
    row = None
    for el in content.find_all(["h1", "h2", "h3", "h4", "h5", "p", "ul", "ol", "table"], recursive=True):
        text = block_text(el)
        if el.name in ("h1", "h2", "h3", "h4", "h5"):
            head = " ".join(el.get_text().split())
            m = HEAD.match(head)
            if m:  # a promulgated rule or sub-rule heading, e.g. "Rule 33.1."
                number, title = m.group(1), m.group(2).strip().rstrip(".").strip()
                row = dict(id=number, number="Rule " + number,
                           title=title or "Reserved",
                           text="", date=EFFECTIVE, url=f"{SITE}/{slug}/")
                docs.append(row)
                continue
            if el.name in ("h1", "h2") or SECTION.match(head):
                row = None  # section/part header or page title
                continue
            # a lettered subpart heading inside a rule: keep it as body text
        if row is None or not text or text in ("Back to Top", "Return to top"):
            continue
        row["text"] = (row["text"] + "\n\n" + text).strip() if row["text"] else text
    for doc in docs:
        if not doc["text"]:
            if not re.search("reserved", doc["title"], re.I):
                raise RuntimeError(f"Empty rule {doc['number']} in {slug}")
            doc["text"] = "Reserved."
    return docs


def main():
    robots = RobotFileParser(SITE + "/robots.txt")
    robots.read()
    pages = [(slug, fetch(robots, slug)) for slug in PAGES]
    digest = hashlib.sha256()
    for slug, raw in pages:
        digest.update(slug.encode())
        digest.update(raw)
    combined = digest.hexdigest()
    if DIGEST and combined != DIGEST:
        raise RuntimeError(f"Review updated pages: digest {combined}")
    docs = []
    seen = set()
    for slug, raw in pages:
        for doc in extract(slug, raw):
            if doc["id"] in seen:
                raise RuntimeError(f"Duplicate rule {doc['id']}")
            seen.add(doc["id"])
            docs.append(doc)
    if combined != DIGEST:
        print("SHA-256 of pages:", combined)
    batch = dict(state="ga", kind="appellate", official=True, site=SITE, terms=TERMS,
                 reuse="approved",
                 credit="Court of Appeals of Georgia \u00b7 website snapshot \u00b7 verify against the official rules",
                 reviewed=DATE, documents=docs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ga-rules-a-appellate.json").write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print("appellate", len(docs))


if __name__ == "__main__":
    main()
