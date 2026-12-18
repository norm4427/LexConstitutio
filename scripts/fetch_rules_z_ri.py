"""Rhode Island Judiciary, excluding commentary, forms and chapter headings."""
import re
import pymupdf
from fetch_rules_z_wv import source, save, DATE

SITE = "https://www.courts.ri.gov"
FILES = {
    "civil": ("riciv.pdf", "/Courts/superiorcourt/Documents/SuperiorCourtRulesOfCivilProcedure.pdf", 85),
    "criminal": ("ricri.pdf", "/Courts/superiorcourt/Documents/SuperiorCourtRulesOfCriminalProcedure.pdf", 67),
    "appellate": ("riapp.pdf", "/Courts/SupremeCourt/Documents/Supreme-Rules-Article1.pdf", 41),
    "evidence": ("rir.pdf", "/Legal-Resources/Documents/RulesOfEvidence.pdf", 67),
}


def extract(path, url, kind):
    with pymupdf.open(path) as pdf:
        pages = [re.sub(r"^Page \d+ of \d+\s+(?:February 2024|Revised February 17, 2026)\s*", "", p.get_text())
                 for p in pdf]
    text = "\f\n".join(pages)
    text = re.split(r"(?im)^appendix of forms *$", text)[0]
    prefix = "Rule " if kind in ("appellate", "evidence") else r"(?:Rule (?=26\.1\.))?"
    regex = r"^" + prefix + r"(\d{1,3}[A-Z]?(?:\.\d+)?|100[1-8])\. +(?!When the answers|Nothing in this rule)(?=\S)"
    matches = list(re.finditer(regex, text, re.M))
    docs = []
    for i, m in enumerate(matches):
        n = m[1]
        chunk = text[m.end():matches[i+1].start() if i+1 < len(matches) else None]
        chunk = re.split(r"(?m)^(?:[IVX]+\. [A-Z]|ARTICLE [IVX]+|73 –- 76\.)", chunk)[0].strip()
        if kind == "appellate":
            title, body = chunk.split("\n", 1)
            while not title.strip().endswith("."):
                next_line, body = body.split("\n", 1)
                title = title.rstrip() + " " + next_line
        elif kind == "criminal" and n == "26.3":
            title, body = chunk.rsplit("—", 1)
        elif chunk.startswith("[Reserved.]"):
            title = body = "[Reserved.]"
        elif (kind == "criminal" and n == "38") or (kind == "evidence" and n in ("105", "903")):
            title, body = chunk.split("\n", 1)
        else:
            title, body = chunk.split("—", 1)
        title = " ".join(title.split())
        if not body.strip() or len(title) > 200 or "Introductory Notes" in body:
            raise ValueError(f"Check {kind} {n}")
        page = text[:m.start()].count("\f") + 1
        docs.append(dict(id=n.lower(), title=title, number="Rule " + n, date=DATE,
                         text=re.sub(r" *\n", "\n", body.strip().replace("\f", "")),
                         url=url + "#page=" + str(page)))
    return docs


if __name__ == "__main__":
    for kind, (name, suffix, expected) in FILES.items():
        url = SITE + suffix
        docs = extract(source(url, name), url, kind)
        if len(docs) != expected:
            raise ValueError(f"Review {kind} boundaries ({len(docs)})")
        series = {"civil": "Superior Court", "criminal": "Superior Court",
                  "appellate": "Supreme Court · revised February 17, 2026", "evidence": "Rules of Evidence"}[kind]
        if kind != "appellate":
            series += " · February 2024 edition"
        save("ri", kind, SITE, SITE + "/Legal-Resources/Pages/court-rules.aspx",
             "Rhode Island Judiciary · " + series + " · verify later amendments", docs)


