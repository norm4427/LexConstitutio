"""Extract Wyoming's reviewed district civil and criminal procedure compilations."""
from hashlib import sha256
import json
import re

import pymupdf
from fetch_rules_z_wv import OUTPUT, source
from fetch_rules_z_wy import SITE, DATE

PDF = {
    "civil": SITE + "/app/uploads/2025/01/WY-Rules-of-Civ.-Procedure-Eff.-9-21-26.pdf?v=1786719300",
    "criminal": SITE + "/app/uploads/2026/06/Wyo-Rules-of-Criminal-Procedure-eff-9.22.26.pdf?v=1796399130",
}
PIN = {
    "civil": "a22efdb9680278b9c4fb388eefaf65fb7136cf2e8a95347c9811d32d4bd42adb",
    "criminal": "5533f96e1070f718c6f85420819ce59b48050dcf672186d9e6de57422ffa1535",
}
SKIP = {"civil": {"3.1"}, "criminal": {"7", "19", "22", "27", "37", "40", "46.5"}}
DECIMALS = {
    "civil": "3.2 5.1 5.2 12.1 23.1 23.2 30.1 39.1 39.2 39.3 39.4 40.1 56.1 62.1 65.1 71.1",
    "criminal": "3.1 5.1 12.1 12.2 12.3 17.1 21.1 24.1 24.2 24.3 26.1 26.2 29.1 32.1 42.1 43.1 46.1 46.2 46.3 46.4 46.5",
}


def join(lines):
    text = re.sub(r"(?<!cross)(?<!third)(?<!information)-\n", "", "\n".join(lines))
    return re.sub(r"\n(?!\([a-zA-Z0-9]+\) |7-\d+-\d+)", " ", text.replace("-\n", "-"))


def extract(kind, path):
    if sha256(path.read_bytes()).hexdigest() != PIN[kind]:
        raise ValueError("Review changed Wyoming procedure PDF")
    rows = []
    with pymupdf.open(path) as pdf:
        # The criminal bail schedule and forms follow Rule 61 on PDF page 142.
        for page in pdf.pages(0, 142 if kind == "criminal" else 228):
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    spans = line["spans"]
                    # Contents, history and annotations are 8pt. Page numbers and
                    # running rule labels occupy the top margin above 48pt.
                    if round(spans[0]["size"]) != 10 or line["bbox"][1] < 48:
                        continue
                    text = "".join(s["text"] for s in spans).strip()
                    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl")
                    if spans[0]["font"].endswith("-Bold"):
                        if text.startswith("Rule "):
                            rows.append((page.number + 1, [], []))
                        rows[-1][1].append(text)
                    elif rows:
                        rows[-1][2].append(text)
    docs = {}
    expired, revised, skipped = set(), set(), set()
    for page, title, lines in rows:
        key, name = join(title).removeprefix("Rule ").split(". ", 1)
        if re.search(r"\[(Repealed|Deleted|Abrogated|Reserved|Renumbered)\]", name):
            skipped.add(key)
            continue
        if name.endswith("[Effective until September 21, 2026]"):
            expired.add(key)
            continue
        if name.endswith("[Effective September 21, 2026]"):
            revised.add(key)
            name = name.removesuffix(" [Effective September 21, 2026]")
        body = join(lines)
        if not body or key in docs or "[Effective" in name:
            raise ValueError(key)
        docs[key] = dict(id=key, number="Rule " + key, title=name, text=body,
                         date=DATE, url=f"{PDF[kind]}#page={page}")
    integers = set(range(1, 87)) - set(range(72, 77)) if kind == "civil" else set(range(1, 62))
    expected = (set(map(str, integers)) | set(DECIMALS[kind].split())) - SKIP[kind]
    amended = {"4", "41"} if kind == "civil" else set()
    if set(docs) != expected or skipped != SKIP[kind] or not expired == revised == amended:
        raise ValueError("Check rule sequence and editions", set(docs) ^ expected)
    return list(docs.values())


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for kind, url in PDF.items():
        documents = extract(kind, source(url, f"wy{kind}.pdf"))
        terms = f"{SITE}/court-rules/wyoming-rules-of-{kind}-procedure/"
        batch = dict(state="wy", kind=kind, site=SITE, terms=terms, official=True,
                     reviewed=DATE, reuse="approved", documents=documents,
                     credit=f"Wyoming Judicial Branch · Rules of {kind.title()} Procedure · court PDF snapshot")
        (OUTPUT / f"wy-rules-z-{kind}.json").write_text(json.dumps(batch), encoding="utf8")
        print("wy", kind, len(documents))
