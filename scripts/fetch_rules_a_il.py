"""Illinois Supreme Court Rules: evidence, civil, criminal and appellate.

The Supreme Court of Illinois adopts the Supreme Court Rules; the Administrative
Office of the Illinois Courts posts each rule as one signed PDF, reached through
the court's own /resources/<uuid>/file redirect. This adapter stages four sets,
one JSON per kind under data/raw/state-materials/il-rules-a-<kind>.json:

  evidence   = the Illinois Rules of Evidence index (unchanged; imported Dec 22,
               2026 and already on the site -- do not change its output or pin)
  civil      = Article II  (Rules on Civil Proceedings in the Trial Court)
  criminal   = Articles IV + V (criminal trial-court and traffic/misdemeanor rules)
  appellate  = Articles III + VI (civil appeals; criminal, post-conviction and
               juvenile appeals)

Only the promulgated rule text and its heading are copied, under the government
edicts doctrine (U.S. Copyright Office Compendium s. 313.6(C)(2)). Dropped: the
committee comments and commentary, the amendment/adoption history line, the
Reporter of Decisions digital-signature block, the "Accompanying Supreme Court
Forms" links, page numbers and site navigation. Reserved and repealed entries the
court lists are kept as labelled entries.

Source (checked Dec 24, 2026): illinoiscourts.gov robots.txt sets User-agent: *
to Allow: / and disallows only /antilles/, /App_Code/, /Bin/, so /rules/ and
/resources/ are allowed. The rules page links no terms, copyright, privacy or
policies page in its footer that limits reuse (only an administrative "Judicial
Branch Policies & Standards" list and the state portal's accessibility page) and
carries no "all rights reserved" line; a text search of the page found no
commercial, permission, consent, reproduce, republish, redistribute, copyright or
license limit on the rule text. Requests use a generic nameless user agent, one
at least every 3 seconds, and every file is cached under data/raw so nothing is
fetched twice.

  python3.12 scripts/fetch_rules_a_il.py

Recheck the index and PDFs before refreshing the pinned digests.
"""
from hashlib import sha256
import datetime
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import urlopen, Request
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-a/il"
OUT = ROOT / "data/raw/state-materials"
SITE = "https://www.illinoiscourts.gov"
# A generic, nameless user agent (no name or email), as the project requires.
UA = "Mozilla/5.0 (compatible)"
DELAY = 3.2            # at least 3 seconds between requests


# ---------------------------------------------------------------------------
# Evidence (unchanged from the Dec 22, 2026 import; do not alter its output).
# ---------------------------------------------------------------------------
EV_INDEX = SITE + "/courts-supreme-court-illinois-rules-of-evidence/"
BLOB = "https://ilcourtsaudio.blob.core.windows.net/antilles-resources"
EV_DATE = "2026-12-22"
EV_PIN = "cd7041edc7416c0182e2d9b1fb9ca1ee14947f9b519b395a0f07994d3720cd4e"


def ev_fetch(url, name):
    path = RAW / name
    if not path.exists():
        policy = RobotFileParser(SITE + "/robots.txt")
        with urlopen(policy.url, timeout=30) as response:
            policy.parse(response.read().decode().splitlines())
        if not policy.can_fetch("*", url):
            raise ValueError(f"Robots exclusion: {url}")
        time.sleep(1.2)
        with urlopen(url, timeout=45) as response:
            if url == EV_INDEX:
                if response.url != EV_INDEX:
                    raise ValueError(response.url)
            elif not response.url.startswith(BLOB + url[len(SITE):-4]):
                raise ValueError(response.url)
            data = response.read()
        if url != EV_INDEX and not data.startswith(b"%PDF"):
            raise ValueError(url)
        path.write_bytes(data)
    return path.read_bytes()


def ev_extract(key, title, data):
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        pages = []
        for page in pdf:
            content = page.get_text().split("Digitally", 1)[0].strip()
            if page.number:
                content = content.removeprefix(f"-{page.number+1}-")
            pages.append(content)
        raw = "\n".join(pages)
    text = " ".join(raw.split())
    heading = f"Rule {key}. {title}"
    heading = heading.replace('"Relevant Evidence"', '\u201cRelevant Evidence\u201d')
    heading = heading.replace("Witness'", "Witness\u2019")
    if not text.casefold().startswith(heading.casefold()):
        raise ValueError((key, title, text[:130]))
    body, sep, _ = text[len(heading):].partition("Adopted ")
    body = body.strip()
    if not sep or not body.endswith(".") or "Digitally signed" in body:
        raise ValueError((key, body[-150:]))
    return re.sub(r"(?<=[.:;\]]) (?=\([a-zA-Z0-9]{1,2}\) [A-Z])", "\n", body.replace("- ", "-"))


def build_evidence():
    RAW.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(ev_fetch(EV_INDEX, "index.html"), "html.parser", from_encoding="utf8")
    rows = []
    digest = sha256()
    for number in soup.select('span[id*="lblRuleNum"]'):
        key = number.get_text(strip=True).split()[1]
        row = number.find_parent("tr")
        link = row.select_one("a[href]")
        if key == "407" and not link and "Reserved" in row.get_text():
            continue
        href = "".join(link["href"].split()) if link else ""
        if not re.fullmatch(r"/resources/[\da-f-]{36}/file", href):
            raise ValueError(key)
        title = " ".join(link.get_text().split())
        url = SITE + href
        data = ev_fetch(url, f"ev-{key}.pdf")
        digest.update(f"{key}|{url}|{title}|{sha256(data).hexdigest()}\n".encode())
        rows.append(dict(id=key, number="Rule " + key, title=title, date=EV_DATE,
                         url=url, text=ev_extract(key, title, data)))
    if len(rows) != 61 or digest.hexdigest() != EV_PIN:
        raise ValueError(f"Review Illinois sources: {len(rows)} rules, {digest.hexdigest()}")
    return dict(state="il", kind="evidence", site=SITE, terms=EV_INDEX, official=True,
                reviewed=EV_DATE, reuse="approved", documents=rows,
                credit="Illinois Supreme Court \u00b7 Illinois Rules of Evidence \u00b7 PDF snapshot")


# ---------------------------------------------------------------------------
# Civil, criminal and appellate (new).
# ---------------------------------------------------------------------------
INDEX = SITE + "/rules/supreme-court-rules"
DATE = "2026-12-24"    # review snapshot / edition date for rules with no stated effective date
PIN = "9d1b52f985e4e57b8d734cac3d440cfe66496e5b82e2c382d6da1cb2bd33aa4f"  # index rows + rule PDFs, Dec 28, 2026

# Rules whose index label differs from the promulgated PDF heading (printed as a
# note so a reviewer can confirm each one; the PDF heading is used).
TITLE_DIVERGENCES = []

# kind -> the Article letters that make up the set, and the expected linked and
# reserved/placeholder row counts (checked Dec 24, 2026).
SETS = {
    "civil": (["ii"], 93, 16),
    "criminal": (["iv", "v"], 51, 20),
    "appellate": (["iii", "vi"], 75, 15),
}

HREF = re.compile(r"/resources/[\da-f-]{36}/file")
# "Rule 101", "Rule 102.1", "Rule 303A", "Rules 4-5", "Rules 506 to 525".
NUMRE = re.compile(
    r"Rules?\s+(\d+(?:\.\d+)?[A-Za-z]?)(?:\s*(?:-|\u2013|to)\s*(\d+(?:\.\d+)?[A-Za-z]?))?$")
# The Reporter of Decisions digital-signature overlay, wherever it lands.
SIGNATURE = re.compile(
    r"Digitally signed\s+by\s+.{0,60}?Reporter of\s+Decisions.*?\d{2}'00'", re.S)
# The committee comments / commentary block; everything from it on is dropped.
COMMENTS = re.compile(
    r"\n[ \t]*(?:Committee Comment|Comments? of the|Administrative Office Comment"
    r"|Historical and Practice Notes|Commentary\b"
    r"|Comments?[ \t]*(?:\r?\n|\())", re.I)
# A trailing adoption/amendment history paragraph.
HISTORY = re.compile(
    r"^(?:Adopted|Amended|Added|Corrected|Revised|Promulgated|Suspended|Repealed"
    r"|Rescinded|Formerly|Renumbered|Deleted|Abrogated|Order\b|Effective)\b"
    r".*(?:eff\.|effective|immediately|repealed|rescinded|abrogated|deleted)",
    re.I | re.S)
# A line that opens the history block.
HISTVERB = re.compile(
    r"^(?:Adopted|Amended|Added|Corrected|Revised|Promulgated|Suspended|Repealed"
    r"|Rescinded|Formerly|Renumbered|Deleted|Abrogated|Order|Effective)\b", re.I)


def read_robots():
    robots = RobotFileParser(SITE + "/robots.txt")
    with urlopen(Request(robots.url, headers={"User-Agent": UA}), timeout=30) as r:
        robots.parse(r.read().decode("utf-8", "replace").splitlines())
    return robots


def fetch(url, name, robots, expect_pdf):
    path = RAW / name
    if not path.exists():
        if not robots.can_fetch("*", url):
            raise ValueError(f"Robots exclusion: {url}")
        RAW.mkdir(parents=True, exist_ok=True)
        time.sleep(DELAY)
        with urlopen(Request(url, headers={"User-Agent": UA}), timeout=90) as r:
            data = r.read()
            if expect_pdf and not r.geturl().lower().endswith(".pdf"):
                raise ValueError(f"Review redirect: {url} -> {r.geturl()}")
        if expect_pdf and not data.startswith(b"%PDF"):
            raise ValueError(f"Not a PDF: {url}")
        path.write_bytes(data)
    return path.read_bytes()


def repair_hyphens(text):
    # A line-end hyphen between two lowercase letters joins a split word; an
    # initial-cap compound keeps its hyphen. Illinois PDFs rarely split words.
    # A hyphen between digits ("section 6-\n10") is a split number, rejoined
    # without a space so a statute citation reads correctly.
    def rep(m):
        left, right = m.group(1), m.group(2)
        if left.islower() or (left[0].isupper() and left[1:].islower()):
            return left + right
        return m.group(0)
    text = re.sub(r"\b([A-Za-z]{2,})-\n([a-z]{2,})\b", rep, text)
    # A statute/section token split at a line end ("5/124A-\n20", "6-\n10")
    # keeps its hyphen and rejoins without a space.
    text = re.sub(r"(\d[A-Za-z]?)-\n(\d)", r"\1-\2", text)
    return text


def extract(data, key, title):
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        pages = []
        for page in pdf:
            content = SIGNATURE.sub("", page.get_text())
            content = re.sub(r"(?m)^\s*-\s*\d+\s*-\s*$", "", content)
            # Blank lines at a page's edges are not paragraph breaks.
            pages.append(re.sub(r"^\s*\n|\n\s*$", "", content))
        raw = "\n".join(pages)
    # Cut the commentary block (committee comments and the like).
    m = COMMENTS.search(raw)
    body = raw[:m.start()] if m else raw
    # Repair words split at a line end before we lose the newlines.
    body = repair_hyphens(body)
    all_lines = [ln.strip() for ln in body.split("\n")]
    start = next((i for i, ln in enumerate(all_lines) if ln), None)
    if start is None:
        raise ValueError(f"No rule text for {key}")
    # The heading "zone" is the run of non-blank lines before the first blank
    # line. The title is the court-promulgated heading; the body is everything
    # after it. Three layouts occur in these PDFs:
    #   1. Title on one or more lines, then a blank line, then the body
    #      (Rule 101; a wrapped title such as Rule 110 "...Petition to\nTerminate").
    #   2. Title on one line with the body's first subdivision "(a)" on the very
    #      next line, no blank between (Rule 139).
    #   3. Title and body share the first line, divided by the title's own
    #      period-and-space before a capital (Rule 342 "Appendix to the Brief.
    #      The appellant's brief ...").
    zone_end = start
    while zone_end < len(all_lines) and all_lines[zone_end]:
        zone_end += 1
    zone = all_lines[start:zone_end]
    rest_after_zone = all_lines[zone_end:]
    SUBMARK = re.compile(r"\([a-zA-Z0-9]{1,4}\)(?:\s|$|\()")
    # Layout 2: a subdivision marker opens a zone line -> title is the lines
    # before it, body begins at that line.
    sub_at = next((j for j, z in enumerate(zone) if SUBMARK.match(z)), None)
    if sub_at is not None:
        heading = re.sub(r"\s+", " ", " ".join(zone[:sub_at])).strip()
        body_lines = zone[sub_at:] + rest_after_zone
    else:
        heading = re.sub(r"\s+", " ", " ".join(zone)).strip()
        body_lines = rest_after_zone
    hm = re.match(rf"Rules?\s+{re.escape(key)}\s*[.:]?\s*(.*)$", heading, re.I)
    if not hm:
        raise ValueError(f"Heading does not open with Rule {key}: {heading[:80]!r}")
    pdf_title = re.sub(r"\s+", " ", hm.group(1)).strip()
    # Layout 3: the title runs into the body on the same line. Split at the
    # title's own sentence-ending period before a capital letter, keeping the
    # remainder as the first body paragraph. Only applies when a long clause
    # follows the period, so a title that merely ends in a period is not cut.
    sp = re.match(r"(.+?[a-z])\.\s+([A-Z].{40,})$", pdf_title)
    if sub_at is None and sp:
        pdf_title = sp.group(1).strip()
        body_lines = [sp.group(2).strip()] + body_lines
    pdf_title = pdf_title.strip().rstrip(".").strip()
    # The PDF heading opens with "Rule <key>." (checked above), so the right
    # rule loaded for this row. The index label and the PDF heading sometimes
    # differ (a retitling the index did not pick up, or quote/dash style); the
    # promulgated PDF heading is authoritative where present, else the index
    # label. Any divergence is recorded.
    def norm(s):
        s = s.translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"'})
        return re.sub(r"[\s\u2010-\u2015-]+", " ", s).strip().casefold()
    if not pdf_title:
        pdf_title = title  # the PDF omitted the title; use the court's index label
    elif norm(pdf_title) != norm(title):
        TITLE_DIVERGENCES.append((key, title, pdf_title))
    title = pdf_title  # the promulgated PDF heading is authoritative
    # Reconstruct paragraphs. A line that begins with a subdivision label
    # ("(a)", "(1)", "(A)", "(i)"), a numbered list item ("1.") after a finished
    # clause, or a history verb ("Adopted"/"Amended"/...) starts a new
    # paragraph, and so does a capitalised line after a blank one; every other line
    # is a wrapped continuation joined with a space.
    paras = []
    cur = ""
    blank = False
    for ln in body_lines:
        if not ln:
            blank = True
            continue
        starts_sub = bool(re.match(r"\((?:[a-zA-Z]|\d{1,2}|[ivxlc]+)\)(?:\s|$|\()", ln)) \
            or bool(re.match(r"\d{1,2}\.\s+[A-Z]", ln))
        starts_hist = bool(HISTVERB.match(ln))
        ends_clause = not cur or re.search(r"[.:;)\]\u201d\u2019\"']$|; and$|; or$", cur.strip())
        starts_para = blank and bool(re.match(r"[\"\u201c]?[A-Z\u2022]", ln))
        blank = False
        if (starts_sub or starts_hist or starts_para) and ends_clause:
            if cur.strip():
                paras.append(cur.strip())
            cur = ln
        else:
            cur = (cur + " " + ln).strip() if cur else ln
    if cur.strip():
        paras.append(cur.strip())
    # A separate opinion printed after the history ("M.R. 3140 IN THE SUPREME
    # COURT ...", Rule 402) is not part of the rule.
    opinion = next((i for i, p in enumerate(paras) if re.match(r"M\.\s?R\. \d+", p)), None)
    if opinion is not None:
        paras = paras[:opinion]
    # Drop trailing adoption/amendment history paragraph(s).
    while paras and (HISTORY.match(re.sub(r"\s+", " ", paras[-1]))
                     or re.fullmatch(r"(?:Renumbered|Effective) [A-Z][a-z]+ \d{1,2}, \d{4}\.", paras[-1])):
        paras.pop()
    out = "\n".join(re.sub(r"\s{2,}", " ", p).strip() for p in paras if p.strip())
    if not out:
        raise ValueError(f"Empty rule body for {key}")
    return title, out


def status_date(status):
    """The latest effective date the index gives for a rule, else the edition date."""
    if not status:
        return DATE
    months = ("January February March April May June July August September October "
              "November December Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec").split()
    mon = "|".join(months)
    found = re.findall(rf"eff\.?\s+((?:{mon})\.?\s+\d{{1,2}},?\s+\d{{4}})", status, re.I)
    if not found:
        return DATE
    raw = re.sub(r"[.,]", "", found[-1])
    short = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April",
             "Jun": "June", "Jul": "July", "Aug": "August", "Sep": "September",
             "Sept": "September", "Oct": "October", "Nov": "November", "Dec": "December"}
    parts = raw.split()
    parts[0] = short.get(parts[0], parts[0])
    try:
        return datetime.datetime.strptime(" ".join(parts), "%B %d %Y").date().isoformat()
    except ValueError:
        return DATE


def rows_for(article, robots, digest):
    url = f"{INDEX}?a={article}"
    html = fetch(url, f"index-{article}.html", robots, expect_pdf=False)
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf8")
    table = soup.select_one("table#ctl04_gvRules")
    if table is None:
        raise ValueError(f"No rule table on {url}")
    linked, placeholders = [], []
    for tr in table.find_all("tr"):
        numspan = tr.select_one('span[id*="lblRuleNum"]')
        if not numspan:
            continue
        numtext = " ".join(numspan.get_text().split())
        if re.fullmatch(r"Rules \d+", numtext):   # the index's slip for Rule 452
            numtext = "Rule " + numtext[6:]
        m = NUMRE.match(numtext)
        if not m:
            raise ValueError(f"Unreadable rule number {numtext!r} in {article}")
        cells = tr.find_all("td")
        title_cell = cells[2] if len(cells) >= 3 else None
        link = title_cell.select_one("a[href]") if title_cell else None
        statspan = tr.select_one('span[id*="lblRuleStatus"]')
        status = " ".join(statspan.get_text().split()) if statspan else ""
        lo, hi = m.group(1), m.group(2)
        key = lo.lower() + ("-" + hi.lower() if hi else "")
        if link:
            href = "".join(link["href"].split())
            if not HREF.fullmatch(href):
                raise ValueError(f"Unexpected href for rule {numtext}: {href!r}")
            title = " ".join(link.get_text().split())
            linked.append((key, numtext, title, SITE + href, status))
        else:
            label = " ".join(title_cell.get_text().split()) if title_cell else "Reserved"
            placeholders.append((key, numtext, label))
        # The page's own HTML changes with every visit (form state), so the pin
        # covers what each row says, not the page's bytes.
        digest.update(f"{numtext}|{title_cell.get_text(' ', strip=True) if title_cell else ''}|{status}\n".encode())
    return linked, placeholders


def build_set(kind, articles, exp_linked, exp_place, robots, digest):
    docs = {}
    n_linked = n_place = 0
    for article in articles:
        linked, placeholders = rows_for(article, robots, digest)
        n_linked += len(linked)
        n_place += len(placeholders)
        for key, numtext, title, url, status in linked:
            data = fetch(url, f"{key}.pdf", robots, expect_pdf=True)
            digest.update(f"{key}:{url}:{title}:".encode())
            digest.update(sha256(data).digest())
            pdf_title, text = extract(data, numtext.split(None, 1)[1], title)
            if not text:
                raise ValueError(f"Empty rule text for {kind} {numtext}")
            if key in docs:
                raise ValueError(f"Duplicate rule id {key} in {kind}")
            docs[key] = dict(id=key, number=numtext, title=pdf_title, text=text,
                             date=status_date(status), url=url)
        for key, numtext, label in placeholders:
            if key in docs:
                raise ValueError(f"Duplicate placeholder id {key} in {kind}")
            docs[key] = dict(id=key, number=numtext, title=label, text=label,
                             date=DATE, url=f"{INDEX}?a={article}")
    if n_linked != exp_linked or n_place != exp_place:
        raise ValueError(f"Review changed {kind} counts: linked {n_linked} "
                         f"(expected {exp_linked}), placeholders {n_place} "
                         f"(expected {exp_place})")
    return list(docs.values())


def build_sets():
    robots = read_robots()
    digest = sha256()
    batches = {}
    for kind, (articles, exp_linked, exp_place) in SETS.items():
        batches[kind] = build_set(kind, articles, exp_linked, exp_place, robots, digest)
    combined = digest.hexdigest()
    if PIN is not None and combined != PIN:
        raise ValueError(f"Review changed Illinois sources before import ({combined})")
    out = {}
    for kind, docs in batches.items():
        out[kind] = dict(state="il", kind=kind, site=SITE, terms=INDEX, official=True,
                         reviewed=DATE, reuse="approved", documents=docs,
                         credit="Illinois Supreme Court \u00b7 Supreme Court Rules \u00b7 "
                                "PDF snapshot \u00b7 verify against the official rules")
    return out, combined


def write(batch):
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"il-rules-a-{batch['kind']}.json"
    dest.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print("il", batch["kind"], len(batch["documents"]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    # Evidence is already on the site; its staged batch is produced here only
    # when its cached inputs are present, so this machine (without them) builds
    # only the civil, criminal and appellate sets and leaves il-evidence alone.
    if (RAW / "index.html").exists():
        write(build_evidence())
    sets, sha = build_sets()
    for b in sets.values():
        write(b)
    if TITLE_DIVERGENCES:
        print("title divergences (index label vs PDF heading), PDF kept:")
        for key, idx, pdf in TITLE_DIVERGENCES:
            print(f"  {key}: index {idx!r} -> pdf {pdf!r}")
    if PIN is None:
        print("digest", sha)
