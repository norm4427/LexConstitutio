"""Texas civil and appellate rules from the Judicial Branch's reviewed PDFs."""
import hashlib
import json
import re

import pymupdf

from fetch_rules_z_wv import OUTPUT, source

SITE = "https://www.txcourts.gov"
SETS = {
    "civil": ("txcivil", "/media/1463426/texas-rules-of-civil-procedure.pdf",
              "2026-10-01", 19, 369, 636,
              "bd9d874a40e3fdd9a25a675daad31de2fa3db30acea44d80d3e3362c9d4e178a"),
    "appellate": ("txapp", "/media/1463134/texas-rules-of-appellate-procedure-02062026.pdf",
                  "2026-02-06", 15, 113, 81,
                  "28d0d6236d84e1740c07ceb7a369602588c89787aed8d24a513700f369ebcf51"),
}
HEADER = re.compile(r"Rule (\d+(?:\.\d+)?[a-z]?)\.?(?:\s+|$)(.*)", re.I)


def lines(raw, first, last):
    # The appellate PDF stores columns in reading order. Geometric sorting interleaves them.
    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        for page in range(first, last + 1):
            for block in pdf[page-1].get_text("dict", flags=0)["blocks"]:
                for line in block["lines"]:
                    spans = line["spans"]
                    s = "".join(t["text"] for t in spans).strip()
                    if not s or re.fullmatch(r"Page \d+", s) or (line["bbox"][1] > 730 and s.isdigit()):
                        continue
                    yield page, "Bold" in spans[0]["font"], s


def split(rows, date, url):
    docs = []
    active = None
    for page, bold, s in rows:
        # The official heading omits the word RULE here.
        if page == 156 and s.startswith("195a. DISCOVERY"):
            s = "RULE " + s
        m = HEADER.fullmatch(s) if bold else None
        if m:
            number, title = m.groups()
            # Justice court headings are containers. Their decimal rules have the text.
            if number in {str(i) for i in range(500, 511)}:
                active = None
                continue
            comment = False
            active = dict(id=number.lower(), number="Rule " + number, title=title,
                          date=date, url=f"{url}#page={page}", text=[])
            docs.append(active)
        elif (s == "Reference" or re.match(r"^\[RULES? ", s, re.I)
              or bold and re.match(r"^(?:PART |SECTION |Section \d|[A-K]\.  )", s)):
            active = None
        elif active:
            # Notes can interrupt a rule before its next numbered subdivision.
            if s == "Notes and Comments" or re.match(r"Comment(?:-| (?:to|on) \d)", s):
                comment = True
            if comment:
                if not bold or not re.match(re.escape(number) + r"\.\d+", s):
                    continue
                comment = False
            if not active["text"] and bold and re.match(r"^[A-Za-z]", s):
                active["title"] = (active["title"] + " " + s).strip()
            else:
                active["text"].append(s)
    for doc in docs:
        doc["text"] = "\n".join(doc["text"])
        if not doc["text"] and re.search("repealed|abolished|reserved", doc["title"], re.I):
            doc["text"] = doc["title"]
        if not doc["text"] or not doc["title"]:
            raise ValueError(f"Check rule {doc['id']} ({doc['title']})")
    return docs


def main():
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for kind, (key, path, date, first, last, count, digest) in SETS.items():
        url = SITE + path
        raw = source(url, key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Review changed edition of {url}")
        docs = split(lines(raw, first, last), date, url)
        if len(docs) != count or len({d["id"] for d in docs}) != count:
            raise ValueError(f"Check {kind} rule boundaries")
        batch = dict(state="tx", kind=kind, site=SITE, terms=SITE + "/site-policies/",
                     official=True, reuse="approved", reviewed="2026-12-20",
                     credit="Texas Judicial Branch · Check the original PDF for formatting and amendments",
                     documents=docs)
        (OUTPUT / f"tx-rules-{kind}.json").write_text(json.dumps(batch), encoding="utf8")
        print(kind, len(docs))


if __name__ == "__main__":
    main()
