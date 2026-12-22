"""Illinois Supreme Court Rules of Evidence, reviewed snapshot."""
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rules-a/il"
SITE = "https://www.illinoiscourts.gov"
INDEX = SITE + "/courts-supreme-court-illinois-rules-of-evidence/"
BLOB = "https://ilcourtsaudio.blob.core.windows.net/antilles-resources"
DATE = "2026-12-22"
PIN = "cd7041edc7416c0182e2d9b1fb9ca1ee14947f9b519b395a0f07994d3720cd4e"


def fetch(url, name):
    path = RAW / name
    if not path.exists():
        policy = RobotFileParser(SITE + "/robots.txt")
        with urlopen(policy.url, timeout=30) as response:
            policy.parse(response.read().decode().splitlines())
        if not policy.can_fetch("*", url):
            raise ValueError(f"Robots exclusion: {url}")
        time.sleep(1.2)
        with urlopen(url, timeout=45) as response:
            if url == INDEX:
                if response.url != INDEX:
                    raise ValueError(response.url)
            elif not response.url.startswith(BLOB + url[len(SITE):-4]):
                raise ValueError(response.url)
            data = response.read()
        if url != INDEX and not data.startswith(b"%PDF"):
            raise ValueError(url)
        path.write_bytes(data)
    return path.read_bytes()


def extract(key, title, data):
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        pages = []
        for page in pdf:
            content = page.get_text().split("Digitally", 1)[0].strip()
            if page.number:
                content = content.removeprefix(f"-{page.number+1}-")
            pages.append(content)
        raw = "\n".join(pages)
    text = " ".join(raw.split())
    heading = f"Rule {key}. {title}"
    heading = heading.replace('"Relevant Evidence"', '“Relevant Evidence”')
    heading = heading.replace("Witness'", "Witness’")
    if not text.casefold().startswith(heading.casefold()):
        raise ValueError((key, title, text[:130]))
    body, sep, _ = text[len(heading):].partition("Adopted ")
    body = body.strip()
    if not sep or not body.endswith(".") or "Digitally signed" in body:
        raise ValueError((key, body[-150:]))
    return re.sub(r"(?<=[.:;\]]) (?=\([a-zA-Z0-9]{1,2}\) [A-Z])", "\n", body.replace("- ", "-"))


def build():
    RAW.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(fetch(INDEX, "index.html"), "html.parser", from_encoding="utf8")
    rows = []
    digest = sha256()
    for number in soup.select('span[id*="lblRuleNum"]'):
        key = number.get_text(strip=True).split()[1]
        row = number.find_parent("tr")
        link = row.select_one("a[href]")
        if key == "407" and not link and "Reserved" in row.get_text():
            continue
        # Rule 611 has a hard line break in its official href.
        href = "".join(link["href"].split()) if link else ""
        if not re.fullmatch(r"/resources/[\da-f-]{36}/file", href):
            raise ValueError(key)
        title = " ".join(link.get_text().split())
        url = SITE + href
        data = fetch(url, f"{key}.pdf")
        digest.update(f"{key}|{url}|{title}|{sha256(data).hexdigest()}\n".encode())
        rows.append(dict(id=key, number="Rule " + key, title=title, date=DATE,
                         url=url, text=extract(key, title, data)))
    if len(rows) != 61 or digest.hexdigest() != PIN:
        raise ValueError(f"Review Illinois sources: {len(rows)} rules, {digest.hexdigest()}")
    return dict(state="il", kind="evidence", site=SITE, terms=INDEX, official=True,
                reviewed=DATE, reuse="approved", documents=rows,
                credit="Illinois Supreme Court Â· Illinois Rules of Evidence Â· PDF snapshot")


if __name__ == "__main__":
    batch = build()
    dest = ROOT / "data/raw/state-materials/il-rules-a-evidence.json"
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(json.dumps(batch), encoding="utf8")
    print("il evidence", len(batch["documents"]))
