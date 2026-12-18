"""West Virginia court-promulgated rule text. Review the terms before a new snapshot."""
from pathlib import Path
import json
import re
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-z"
OUTPUT = ROOT / "data/raw/state-materials"
DATE = "2026-12-18"
SITE = "https://www.courtswv.gov"
PATHS = {"civil": ("civil-procedure-contents", 96), "criminal": ("criminal-procedure-contents", 69),
         "appellate": ("appellate-procedure", 46), "evidence": ("evidence-contents", 64)}


def source(url, name):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        robots = RobotFileParser("/".join(url.split("/")[:3]) + "/robots.txt")
        with urlopen(robots.url, timeout=30) as r:
            robots.parse(r.read().decode().splitlines())
        if not robots.can_fetch("*", url):
            raise ValueError(f"Robots exclusion: {url}")
        with urlopen(url, timeout=60) as r:
            if r.url != url:
                raise ValueError(f"Review redirect: {r.url}")
            path.write_bytes(r.read())
    return path


def save(state, kind, site, terms, credit, docs):
    if len(set(d["id"] for d in docs)) != len(docs):
        raise ValueError(f"Duplicate rules in {kind}")
    batch = dict(state=state, kind=kind, site=site, terms=terms, official=True, reviewed=DATE,
                 credit=credit, reuse="approved", documents=docs)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / f"{state}-rules-z-{kind}.json").write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
    print(state, kind, len(docs))


def extract(path, url, kind):
    soup = BeautifulSoup(path.read_bytes(), "html.parser", from_encoding="utf-8")
    start = soup.select_one("#definitions" if kind == "appellate" else "#rule1,#rule101")
    docs = []
    row = None
    for el in [start, *start.find_next_siblings()]:
        for br in el.select("br"):
            br.replace_with("\n")
        value = "\n".join(" ".join(line.split()) for line in el.get_text().splitlines()).strip()
        if el.name in ("h4", "h5", "h6"):
            row = None
            m = re.fullmatch(r"Rule (\d+(?:\.\d+)?[AB]?)\.? (.+)", value, re.S)
            if m or el.get("id") == "definitions":
                number, heading = m.groups() if m else ("definitions", "Definitions")
                target = url + ("#" + el["id"] if el.get("id") else "")
                row = dict(id=number.lower(), title=heading, number="Rule " + number if m else "Definitions",
                           date=DATE, url=target, text="")
                docs.append(row)
        elif value.startswith("COMMENT"):
            row = None
        elif row and value and value != "Back to Top":
            if el.name == "figure":
                value = "\n".join(" | ".join(" ".join(c.text.split()) for c in tr.select("td,th"))
                                  for tr in el.select("tr"))
            elif el.name == "ul":
                value = "\n".join(x.text for x in el.select("li"))
            elif el.name != "p":
                raise ValueError(f"Inspect {el.name} in {row['number']}")
            row["text"] = (row["text"] + "\n\n" + value).strip()
    for doc in docs:
        if not doc["text"]:
            if not re.search("reserved|abrogated|repealed|transferred|deleted|omitted", doc["title"], re.I):
                raise ValueError(f"Empty rule {doc}")
            doc["text"] = doc["title"]
    return docs


if __name__ == "__main__":
    for kind, (slug, expected) in PATHS.items():
        url = SITE + "/legal-community/court-rules/rules-" + slug
        docs = extract(source(url, "wv" + kind[:3]), url, kind)
        if len(docs) != expected:
            raise ValueError(f"Review changed {kind} count {len(docs)}")
        save("wv", kind, SITE, SITE + "/terms-use",
             "West Virginia Judiciary · website snapshot · verify against the official print edition", docs)

