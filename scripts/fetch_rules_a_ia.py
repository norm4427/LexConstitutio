"""Extract numbered rules from the official November 2026 Iowa Court Rules."""
import hashlib
import json
import re
import time
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

import pymupdf

from fetch_rules_a_me import CACHE, OUT

SITE = "https://www.legis.iowa.gov"
EDITION = "2026-11-30"
CHAPTERS = {
    1: ("civil", 10, "ae6ecf5e9a558a4f80cd0e63a5bc3229fb7681ecd5946a4ca8fbe1773f7c56b6"),
    2: ("criminal", 4, "5ff51e8dcaccd8c9a65efd980afdebdfd80ebc6060698d5f91da4c88bba63f29"),
    5: ("evidence", 4, "fd9ab75286749989b2736ed45d56af7227dbc0b564aa39ea3c0d45607427b54e"),
    6: ("appellate", 4, "8d3078cdc61be6ddb556a18c8dacf85f9126c6663ed4db7be2858419daf0e8b6"),
}


def extract(raw, chapter, start, url):
    lines = []
    with pymupdf.open(stream=raw, filetype="pdf") as book:
        toc = "\n".join(book[i].get_text() for i in range(start))
        for page in list(book)[start:]:
            for block in page.get_text("dict", flags=0)["blocks"]:
                for line in block.get("lines", []):
                    spans = line["spans"]
                    # Pinned PDFs use 10.4 or 10.7 pt for rules, smaller type
                    # for editorial history, comments and running headers.
                    if spans and spans[0]["size"] >= 10.2:
                        lines.append(" ".join("".join(s["text"] for s in spans).split()))
    text = "\n".join(lines)
    expected = re.findall(r"(?m)^Rule (\d+\.\d+)\s*$", toc)
    markers = list(re.finditer(rf"(?m)^Rule ({chapter}\.\d+)\s+(?!—)", text))
    docs = []
    seen = []
    for i, match in enumerate(markers):
        number = match[1]
        if number in seen and number == "6.1501":
            continue
        seen.append(number)
        end = markers[i+1].start() if i+1 < len(markers) else len(text)
        block = text[match.end():end].strip()
        block = re.split(r"(?m)^(?:Rule \d+\.\d+ — |Rules \d+\.\d+ to \d+\.\d+ Reserved\.|DIVISION [IVX]+$|SIMPLE MISDEMEANORS$|EXPUNGEMENT$)", block)[0].strip()
        if number in {"2.32", "2.36", "2.76", "2.86", "6.1401", "6.1501", "6.1601"} or block == "Reserved.":
            continue  # form, chart or timeline indexes and reserved numbers
        title, _, body = block.partition(".")
        if not body.strip() or len(title) > 250:
            raise ValueError((number, block[:150]))
        docs.append(dict(id=number, number="Rule " + number, title=" ".join(title.split()),
                         text=body.strip(), date=EDITION, url=url))
    if seen != expected:
        raise ValueError(f"Chapter {chapter} does not match its table of contents")
    return docs


def main():
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    robots = None
    for chapter, (kind, start, digest) in CHAPTERS.items():
        path = f"/docs/ACO/CR/LINC/11-30-2026.chapter.{chapter}.pdf"
        url = SITE + path
        file = CACHE / f"ia{chapter}"
        if not file.exists():
            if not robots:
                robots = RobotFileParser(SITE + "/robots.txt")
                robots.read()
            if not robots.can_fetch("*", url):
                raise RuntimeError("Access disallowed")
            time.sleep(1)
            with urlopen(url, timeout=50) as response:
                if response.url not in {url, SITE + f"/docs/ACO/CourtRulesChapter/11-30-2026.{chapter}.pdf"}:
                    raise RuntimeError("Review redirect before proceeding")
                raw = response.read()
        else:
            raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Review updated edition at {url}")
        if not file.exists():
            file.write_bytes(raw)
        batch = dict(state="ia", kind=kind, official=True, site=SITE, terms=SITE + "/law/disclaimer",
                     reuse="approved", credit="Iowa Supreme Court · Legislative Services Agency",
                     reviewed="2026-12-18", documents=extract(raw, chapter, start, url))
        (OUT / f"ia-rules-a-{kind}.json").write_text(json.dumps(batch), encoding="utf8")
        print(kind, len(batch["documents"]))


if __name__ == "__main__":
    main()
