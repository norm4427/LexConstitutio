"""Build CFR outlines and part text from GovInfo's eCFR bulk XML."""
import argparse
import json
import re
import shutil
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/cfr"
OUT = ROOT / "docs/data/usc/cfr"


def tag(node):
    return node.tag.split("}")[-1].upper()


def clean(s):
    return " ".join((s or "").split())


def text(node):
    return clean("".join(node.itertext()))


def blocks(node):
    """Keep document order, including headings, authority, notes and appendices."""
    if tag(node) in ("GPH", "GRAPHIC", "IMG", "MATH"):
        yield ["note", "[See the eCFR for this figure or formula.]"]
    elif tag(node) in ("HEAD", "HD", "HED"):
        yield ["h", text(node)]
    elif tag(node) in ("ROW", "TR"):
        yield ["row", [text(c) for c in node]]
    elif len(node) and all(tag(c) in ("E", "I", "B", "A", "SU", "SUP", "SUB", "FP", "FTREF", "SPAN") for c in node):
        yield ["p", text(node)]
    else:
        if clean(node.text):
            yield ["p", clean(node.text)]
        for child in node:
            yield from blocks(child)
            if clean(child.tail):
                yield ["p", clean(child.tail)]


def write(path, name, key, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(f"window.{name}=window.{name}||{{}};window.{name}[{json.dumps(key)}]={json.dumps(value, separators=(',', ':'))};", encoding="utf-8")
    tmp.replace(path)


def build(path, title, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        staging = Path(folder)
        count = parse(path, title, staging)
        (out / title).mkdir(exist_ok=True)
        for part in (staging / title).iterdir():
            part.replace(out / title / part.name)
        index = staging / f"t{title}.js"
        index.replace(out / index.name)
        return count


def parse(path, title, out):
    date = ""
    parts = {}
    # GovInfo wraps the divisions in DLPSTEXTCLASS/TEXT/BODY. Clear each
    # finished part so even large titles can be read without a full DOM.
    for _, node in ET.iterparse(path):
        if tag(node) == "AMDDATE":
            date = text(node)
        kind = node.get("TYPE", "").upper()
        if kind == "TITLE" and node.get("N") != title:
            raise ValueError(f"Unexpected title in {path}")
        if kind != "PART" or not tag(node).startswith("DIV"):
            continue
        number = clean(node.get("N"))
        if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]*", number) or number in parts:
            raise ValueError(f"Check title {title}, duplicate or unsupported part {number!r}")
        heading = next((text(c) for c in node if tag(c) == "HEAD"), f"Part {number}")
        body = list(blocks(node))
        if body and body[0] == ["h", heading]:
            body.pop(0)
        parts[number] = heading
        write(out / title / f"p{number}.js", "CFR_BODY", f"{title}/{number}", body)
        node.clear()
    if not parts:
        raise ValueError(f"No parts in {path}")
    write(out / f"t{title}.js", "CFR_INDEX", title, {"date": date, "parts": list(parts.items())})
    return len(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("titles", nargs="*", type=int, help="default: all non-reserved titles")
    parser.add_argument("--download", action="store_true", help="fetch missing bulk XML from GovInfo")
    args = parser.parse_args()
    for n in args.titles or [i for i in range(1, 51) if i != 35]:
        if not 1 <= n <= 50:
            parser.error("Expected a title from 1 to 50")
        path = RAW / f"ECFR-title{n}.xml"
        if args.download and not path.exists():
            RAW.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".partial")
            with urllib.request.urlopen(f"https://www.govinfo.gov/bulkdata/ECFR/title-{n}/{path.name}", timeout=180) as response, tmp.open("wb") as f:
                shutil.copyfileobj(response, f)
            count = build(tmp, str(n))
            tmp.replace(path)
        else:
            count = build(path, str(n))
        print(f"Title {n}: {count} parts")


if __name__ == "__main__":
    main()
