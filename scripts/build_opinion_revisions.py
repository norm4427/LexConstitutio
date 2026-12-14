"""Build case-level change logs from reviewed Supreme Court sources."""
from pathlib import Path
import json
import re
import urllib.request
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/data"
CACHE = ROOT / "data/raw/opinion-revisions"
BASE = "https://www.supremecourt.gov/opinions/"
# Pin reviewed files and number of page/line locations. Recheck any changed edition.
PRINTS = {
    "2025/24-109": ("25pdf/608us1r29_n648.pdf", 4),
    "2025/24-1287": ("25pdf/607us2r12_8nj9.pdf", 4),
    "2025/24-440": ("25pdf/607us1r10_5hek.pdf", 4),
    "2023/22-6389": ("23pdf/602us1r25_p86b.pdf", 9),
}
# Date from the Revisions link in the Court's October Term 2026 table.
REDLINES = {"2026/25-459": ("26pdf/25-459diff_k5fm.pdf", "2026-12-10")}


def locations(text):
    text = re.sub(r"\xad\s*\n", "", text).replace("Page Proof Pending Publication", "")
    text = " ".join(text.split())
    if "Reporter’s Note" not in text or "additional edits were made:" not in text:
        raise ValueError("Missing Reporter's Note")
    tail = text.split("additional edits were made:", 1)[1].strip()
    # The print PDF omits the fl ligature at this location.
    tail = tail.replace("“refected” is replaced with “refect”", "“reflected” is replaced with “reflect”")
    rows = re.split(r" (?=p\. \d+, )", tail)
    if any(not re.match(r"p\. \d+, .+?: .+", row) for row in rows):
        raise ValueError(tail)
    return rows


def main():
    cases = json.loads((DATA / "scotus.js").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))["cases"]
    by_id = {c["id"]: c for c in cases}
    CACHE.mkdir(parents=True, exist_ok=True)
    result = {}
    for key, (source, expected) in PRINTS.items():
        url = BASE + source
        if by_id[key]["pdf"] != url:
            raise ValueError(f"Review changed edition for {key}")
        path = CACHE / source.split("/")[-1]
        if not path.exists():
            with urllib.request.urlopen(url, timeout=60) as response:
                raw = response.read()
            with pymupdf.open(stream=raw, filetype="pdf") as pdf:
                locations(pdf[-1].get_text())
            path.write_bytes(raw)
        with pymupdf.open(path) as pdf:
            edits = locations(pdf[-1].get_text())
            if len(edits) != expected:
                raise ValueError(f"Check {key} edits")
            result[key] = dict(url=f"{url}#page={len(pdf)}", edits=edits)
    for key, (source, date) in REDLINES.items():
        case = by_id[key]
        if not source.startswith(key[2:4] + "pdf/" + case["d"] + "diff_") or date < case["dec"]:
            raise ValueError(key)
        result[key] = dict(url=BASE + source, date=date)
    (DATA / "opinion-revisions.js").write_text("window.OPINION_REVISIONS=" + json.dumps(
        result, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf8")


if __name__ == "__main__":
    main()
