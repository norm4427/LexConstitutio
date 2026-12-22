"""Wyoming appellate rules. Check the amendment index before changing the PDF pin."""
from hashlib import sha256
import json
import re

import pymupdf
from fetch_rules_z_wv import OUTPUT, source
from fetch_rules_z_wy import SITE, DATE

TERMS = SITE + "/court-rules/wyoming-rules-of-appellate-procedure/"
PDF = SITE + "/app/uploads/2025/01/WRAP-eff-Dec-1.pdf?v=1778425080"
PIN = "ad75efc446f5956b7b94edda881b67fa6a5b0b1a55195fcc5c8e264c6e156874"


def join(lines):
    text = re.sub(r"(?<!clerk-of)-\n", "", "\n".join(lines)).replace("-\n", "-")
    text = re.sub(r"\n(?!\([a-zA-Z0-9]+\) )", " ", text)
    return text.replace("8½9 x 119", "8½″ x 11″").replace("theWyoming", "the Wyoming")


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != PIN:
        raise ValueError("Review changed Wyoming appellate rules")
    rows = []
    with pymupdf.open(path) as pdf:
        for page in pdf.pages(3, 103):
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    spans = line["spans"]
                    # The reporter notes and history are 8pt. Chapter titles are 12pt.
                    if round(spans[0]["size"]) != 10:
                        continue
                    text = "".join(s["text"] for s in spans).strip()
                    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl")
                    if text.startswith(("These appendices are not", "by the Wyoming Supreme Court as a part")):
                        continue
                    if spans[0]["font"].endswith("-Bold"):
                        if text.startswith("Rule "):
                            rows.append((page.number + 1, [], []))
                        if rows:
                            rows[-1][1].append(text)
                    elif rows and not re.fullmatch(r"\d+|Rule \d+(?:\.\d+)?", text):
                        rows[-1][2].append(text)
    docs = {}
    expired, revised = set(), set()
    for page, title, lines in rows:
        key, name = join(title).removeprefix("Rule ").split(". ", 1)
        if key in ("10.07", "11.07", "22 through 26"):
            continue
        if name.endswith("[Effective until January 19, 2026]"):
            expired.add(key)
            continue
        if name.endswith("[Effective January 19, 2026]"):
            revised.add(key)
            name = name.removesuffix(" [Effective January 19, 2026]")
        body = join(lines)
        if not body or key in docs or "[Effective" in name:
            raise ValueError(key)
        docs[key] = dict(id=key, number="Rule " + key, title=name, text=body,
                         date=DATE, url=f"{PDF}#page={page}")
    counts = (7, 9, 9, 5, 1, 1, 13, 2, 11, 6, 6, 12, 9, 5, 0, 0, 3, 0, 3, 0, 0)
    expected = [f"{i}.{j:02}" if count else str(i) for i, count in enumerate(counts, 1)
                for j in range(1, (count or 1)+1)] + ["27", "28", "29"]
    if list(docs) != expected or not expired == revised == {"3.02", "3.09"}:
        raise ValueError("Check Wyoming rule sequence and editions", set(docs) ^ set(expected))
    return list(docs.values())


if __name__ == "__main__":
    documents = extract(source(PDF, "wyapp.pdf"))
    batch = dict(state="wy", kind="appellate", site=SITE, terms=TERMS, official=True,
                 reviewed=DATE, reuse="approved", documents=documents,
                 credit="Wyoming Judicial Branch · Rules of Appellate Procedure · court PDF snapshot")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "wy-rules-z-appellate.json").write_text(json.dumps(batch), encoding="utf8")
    print("wy appellate", len(documents))
