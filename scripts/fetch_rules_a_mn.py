"""Minnesota court rules from the official Revisor PDFs, without comments or forms."""
import hashlib
import json
import re
import time
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

import pymupdf

from fetch_rules_a_me import CACHE, OUT, EDICTS

SITE = "https://www.revisor.mn.gov"
# Edition dates printed on page 2 of each set, followed by expected heading count.
SETS = {
    "cp": ("civil", "2025-07-01", 87, "29f1294255a1467f64706321e2f5f013fc3457f7ba564c261fd5de5746fe116d"),
    "cr": ("criminal", "2026-07-01", 37, "741f6cb6a91f7eb926784da9589f48fd878b6949434a95cbfe01ae9b9eedabc3"),
    "ap": ("appellate", "2025-04-01", 47, "67aae009f43977901c6fa107c7a53ea74096bc39478aeea8be391e9e4fbe200c"),
    "ev": ("evidence", "2019-07-01", 64, "2f7ec235596331b0a8d8c0b795cea40227edce0348f20056611bcfe329706494"),
}


def content(raw):
    started = False
    with pymupdf.open(stream=raw, filetype="pdf") as book:
        for page in book:
            for block in page.get_text("dict", flags=0)["blocks"]:
                for line in block.get("lines", []):
                    spans = line["spans"]
                    if not spans or spans[0]["size"] < 11.8:
                        continue
                    text = "".join(s["text"] for s in spans).replace("\u200b", "").strip()
                    if text == "TEXT OF RULES":
                        started = True
                    elif started and text:
                        yield spans[0]["font"].split("PS")[-1], text, page.number + 1


def extract(raw, code, date, count, url):
    current = None
    rules = {}
    skip = True
    for font, line, page in content(raw):
        bold = font == "-BoldMT"
        if bold and line in {"APPENDICES", "APPENDIX OF FORMS", "Minnesota Rules of Civil Appellate Procedure"}:
            break
        if code == "cr" and line == "Comment - Rule 37":
            break
        if code == "ap" and bold and line == "Rule 110.01 The Record on Appeal":
            # The body goes straight to .01. The heading is in the table of contents.
            current = "110"
            rules[current] = ["The Record on Appeal", page, []]
            skip = False
        match = re.match(r"Rule (\d+[A-Z]?)\. (.+)", line) if bold else None
        if match:
            current = match[1]
            if current in rules:
                raise ValueError(f"Unexpected duplicate rule {current}")
            rules[current] = [match[2], page, []]
            skip = False
            continue
        if bold and re.match(r"^(?:APPENDIX |[IVX]+\. |TITLE [IVX]+\. |ARTICLE \d+\. )", line):
            current = None
        if not current:
            continue
        if font == "-BoldItal" and "Comment" in line:
            skip = True
        if skip and bold and re.match(r"(?:Rule )?" + re.escape(current) + r"\.\d+", line):
            skip = False
        if skip:
            continue
        title, _, body = rules[current]
        if not body and bold and not re.match(r"(?:Rule |[0-9]|Subd|Subdivision|\()", line):
            rules[current][0] = title + " " + line
        else:
            body.append(line)
    if len(rules) != count:
        raise ValueError((code, len(rules)))
    docs = []
    for number, (title, page, body) in rules.items():
        if not body and not re.search("Reserved|Abrogated|Deleted|Repealed", title, re.I):
            raise ValueError((number, title))
        docs.append(dict(id=number.lower(), number="Rule " + number, title=title,
                         text="\n".join(body) or title, date=date, url=f"{url}#page={page}"))
    return docs


def main():
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    robots = None
    for code, (kind, date, count, digest) in SETS.items():
        url = f"{SITE}/court_rules/{code}/pdf/"
        file = CACHE / f"mn{code}.pdf"
        if not file.exists():
            if not robots:
                robots = RobotFileParser(SITE + "/robots.txt")
                robots.read()
            if not robots.can_fetch("*", url):
                raise RuntimeError("Access disallowed")
            time.sleep(1)
            with urlopen(url, timeout=50) as response:
                if response.url != url:
                    raise RuntimeError("Review redirect before proceeding")
                raw = response.read()
        else:
            raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Review updated edition at {url}")
        if not file.exists():
            file.write_bytes(raw)
        batch = dict(state="mn", kind=kind, official=True, site=SITE, terms=EDICTS,
                     reuse="approved", credit="Minnesota Office of the Revisor of Statutes",
                     reviewed="2026-12-18", documents=extract(raw, code, date, count, url))
        (OUT / f"mn-rules-a-{kind}.json").write_text(json.dumps(batch), encoding="utf8")
        print(kind, len(batch["documents"]))


if __name__ == "__main__":
    main()
