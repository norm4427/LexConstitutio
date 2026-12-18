"""Maine Judicial Branch, rules-only editions. Review new editions before updating pins."""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.robotparser import RobotFileParser
from urllib.request import urlopen

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/raw/rules-a"
OUT = ROOT / "data/raw/state-materials"
SITE = "https://www.courts.maine.gov/rules/"
EDICTS = "https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37"
# Official filename, first body page (one-based), edition, number of numbered rules, SHA-256
EDITIONS = {
    "civil": ("mr_civ_p_only_2026-06-01.pdf", 13, "2026-06-01", 163, "263f9b45c296db9ad9f3dbafabefcd6106373baedddce38e326ecde5387584d0"),
    "criminal": ("mru_crim_p_only_2026-10-01.pdf", 17, "2026-10-01", 97, "6fb0543cc184f90a3b8cb66b21f51355845533fe22359d76019609be0ae4daba"),
    "evidence": ("mr_evid_only_2018-06-29.pdf", 7, "2018-08-01", 76, "96c0386cbc126c4f4e0b25b50b9d471993851e82e147b450436d25d795bac087"),
    "appellate": ("mr_app_p_only_2024-11-01.pdf", 4, "2024-11-01", 31, "6afb63e36343dcce8f002ecde5075d7823954f3edace568a6bea55c1762634bc"),
}
BOUNDARY = re.compile(r"^(?:RULE (\d+[A-Z]*)\. |RULES \d|(?:ARTICLE )?[IVX]+(?:-A)?\. )", re.M)


def extract(raw, start, date, count, url):
    pages = []
    with pymupdf.open(stream=raw, filetype="pdf") as book:
        for i in range(start - 1, len(book)):
            text = book[i].get_text()
            header = re.match(r"^\s*(\d+)\s*\n", text)
            if not header or int(header[1]) != i + (2 - start if start == 13 else 1):
                raise ValueError(f"Unexpected page header on page {i+1}")
            pages.append(text[header.end():].strip())
    body = "\n".join(pages)
    matches = list(BOUNDARY.finditer(body))
    docs = []
    for i, m in enumerate(matches):
        if not m[1]:  # section headings and reserved ranges
            continue
        end = matches[i+1].start() if i+1 < len(matches) else len(body)
        block = body[m.end():end].strip()
        lines = block.splitlines()
        title = [lines.pop(0).strip()]
        while lines and lines[0].isupper() and lines[0].strip():
            title.append(lines.pop(0).strip())
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(line.strip() for line in lines)).strip()
        if not text and "[" not in block and block != "RESERVED.":
            raise ValueError(f"Empty rule {m[1]}: {block}")
        docs.append(dict(id=m[1].lower(), number="Rule " + m[1], title=" ".join(title),
                         text=text or block, date=date, url=url))
    if len(docs) != count or len({row["id"] for row in docs}) != count:
        raise ValueError(f"Unexpected rule count in {url}")
    return docs


def main():
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    robots = None
    for kind, (name, first, date, count, digest) in EDITIONS.items():
        file = CACHE / name
        url = SITE + "text/" + name
        if not file.exists():
            if not robots:
                robots = RobotFileParser("https://www.courts.maine.gov/robots.txt")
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
        batch = dict(state="me", kind=kind, official=True, site=SITE, terms=EDICTS,
                     reuse="approved", credit="Maine Judicial Branch", reviewed="2026-12-18",
                     documents=extract(raw, first, date, count, url))
        (OUT / f"me-rules-a-{kind}.json").write_text(json.dumps(batch), encoding="utf8")
        print(kind, len(batch["documents"]))


if __name__ == "__main__":
    main()
