"""Extract operative Ohio rules and the Texas Rules of Evidence from court PDFs."""
import re
import pymupdf
from fetch_rules_z_wv import source, save, DATE

OH = "https://www.supremecourt.ohio.gov"
TX = "https://www.txcourts.gov"
OH_FILES = {
    "civil": "civil/CivilProcedure.pdf",
    "criminal": "criminal/CriminalProcedure.pdf",
    "appellate": "appellate/AppellateProcedure.pdf",
    "evidence": "evidence/evidence.pdf",
}
TX_FILE = "/media/1463074/texas-rules-of-evidence-updated-with-amendments-effective-07022026.pdf"


def extract(state, kind, url):
    path = source(url, state + kind[:3])
    with pymupdf.open(path, filetype="pdf") as pdf:
        pages = [p.get_text() for p in pdf]
    text = "\f".join(pages)
    if state == "tx":
        start = text.rindex("Rule 101. \n")
        header = r"^Rule (\d+)\. *$"
    else:
        start = text.index("RULE 101." if kind == "evidence" else "RULE 1.")
        header = r"^(?:RULES? |Rule (?=26\.\s+Application for Reconsideration))(\d+(?:\.\d+)?(?: TO 80|-33|-40)?)\.? *"
    pages_before = text[:start].count("\f")
    text = text[start:].split("APPENDIX OF FORMS")[0]
    headings = list(re.finditer(header, text, re.M))
    docs = []
    for i, m in enumerate(headings):
        n = m[1]
        chunk = text[m.end():headings[i + 1].start() if i+1 < len(headings) else None]
        chunk = re.split(r"(?im)^(?:staff notes?\b|notes and comments|\d{4} comment:|comment to |TITLE [IVX]+\.|ARTICLE [IVX]+\.|RULES \d+-\d+)", chunk)[0]
        lines = [s.strip() for s in chunk.splitlines() if s.strip()]
        if state == "tx":
            lines = [line for line in lines if not line.isdigit()]
        heading = lines.pop(0)
        if ((state == "oh" and not heading.endswith((".", "]", "”")) and not lines[0].startswith("("))
                or (state == "tx" and n in {"204", "512", "705", "803", "804"})):
            heading += " " + lines.pop(0)
        n = n.replace(" TO ", "-")
        body = "\n".join(lines) or heading
        page = 1 + pages_before + text[:m.start()].count("\f")
        docs.append(dict(id=n, title=heading, number="Rule " + n, date=DATE, text=body,
                         url=url + "#page=" + str(page)))
    return docs


if __name__ == "__main__":
    for kind, suffix in OH_FILES.items():
        docs = extract("oh", kind, OH + "/docs/LegalResources/Rules/" + suffix)
        if len(docs) != dict(civil=124, criminal=69, evidence=64, appellate=37)[kind]:
            raise ValueError(f"Check {kind} rule boundaries")
        save("oh", kind, OH, OH + "/laws-rules/ohio-rules-of-court/",
             "Supreme Court of Ohio Â· PDF snapshot Â· verify layout and amendments in the source", docs)
    docs = extract("tx", "evidence", TX + TX_FILE)
    if len(docs) != 75:
        raise ValueError("Check Texas evidence boundaries")
    save("tx", "evidence", TX, TX + "/site-policies/",
         "Texas Judicial Branch Â· PDF snapshot Â· Rules of Evidence effective July 2, 2026", docs)

