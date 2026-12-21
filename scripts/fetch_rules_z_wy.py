"""Wyoming evidence rules. Recheck the court's amendment index before refreshing."""
from hashlib import sha256
import json
import re
from unicodedata import normalize

import pymupdf
from fetch_rules_z_wv import OUTPUT, source

SITE = "https://www.wyocourts.gov"
TERMS = SITE + "/court-rules/wyoming-rules-of-evidence/"
PDF = SITE + "/app/uploads/2025/01/WYOMING-RULES-OF-EVIDENCE-1.pdf?v=1778425081"
PIN = "ccba0e8dc9240cfc5a4a8709d66cbaeadad15480b0b48b6c9578e95af70e005b"
DATE = "2026-12-21"
REVISED = {"701", "702", "703", "704", "705", "803", "902"}


def join_lines(lines):
    text = "\n".join(lines)
    text = re.sub(r"(?<!cross)-\n", "", text).replace("-\n", "-")
    return re.sub(r"\n(?!\([a-zA-Z0-9]+\) |§)", " ", text)


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != PIN:
        raise ValueError("Review changed Wyoming PDF before import")
    rows = []
    with pymupdf.open(path) as pdf:
        for page in pdf:
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    first = line["spans"][0]
                    size = round(first["size"])
                    text = normalize("NFKC", "".join(s["text"] for s in line["spans"])).strip()
                    # 8pt contents and annotations, 10pt roman running heads
                    # and 12pt article titles are outside the rules.
                    if size == 10 and first["font"].endswith("-Bold"):
                        if text.startswith("Rule "):
                            rows.append((page.number + 1, [], []))
                        rows[-1][1].append(text)
                    elif size == 9:
                        rows[-1][2].append(text)

    docs = {}
    expired, revised = set(), set()
    for page, title, lines in rows:
        heading = join_lines(title)
        key, name = heading.removeprefix("Rule ").split(". ", 1)
        if name.endswith("(Effective until August 1, 2019.)"):
            expired.add(key)
            continue
        if name.endswith("(Effective August 1, 2019.)"):
            revised.add(key)
            name = name.removesuffix(" (Effective August 1, 2019.)")
        body = re.sub(r"\s*\(Amended .*?\)$", "", join_lines(lines), flags=re.S)
        if key in docs or not body or "Effective until" in name:
            raise ValueError(heading)
        docs[key] = dict(id=key, number="Rule " + key, title=name, text=body,
                         date=DATE, url=f"{PDF}#page={page}")
    expected = [str(100*i+j) for i, count in enumerate((6, 1, 3, 11, 1, 15, 6, 6, 3, 8, 4), 1)
                for j in range(1, count+1)]
    if list(docs) != expected or expired != REVISED or revised != REVISED:
        raise ValueError("Check Wyoming rule sequence and editions")
    return list(docs.values())


if __name__ == "__main__":
    documents = extract(source(PDF, "wyevi.pdf"))
    batch = dict(state="wy", kind="evidence", site=SITE, terms=TERMS, official=True,
                 reviewed=DATE, reuse="approved", documents=documents,
                 credit="Wyoming Judicial Branch · Rules of Evidence · court PDF snapshot")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "wy-rules-z-evidence.json").write_text(json.dumps(batch), encoding="utf8")
    print("wy evidence", len(documents))
