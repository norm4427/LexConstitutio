"""Fetch public federal opinion volumes. Cache only, no publication."""
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

BASE = "https://www.justice.gov"
CACHE = Path(__file__).resolve().parents[1] / "data/raw/executive"
UA = "LexConstitutio/1.0 (static site build)"
robots = {}
last = {}


def get(url, name):
    CACHE.mkdir(exist_ok=True, parents=True)
    dest = CACHE / name
    if dest.exists():
        return dest.read_bytes()
    host = urlsplit(url).netloc
    if host not in robots:
        policy = RobotFileParser()
        raw = urlopen(Request(f"https://{host}/robots.txt", headers={"User-Agent": UA}), timeout=35).read()
        policy.parse(raw.decode().splitlines())
        robots[host] = policy
    if not robots[host].can_fetch(UA, url):
        raise ValueError(f"Disallowed: {url}")
    time.sleep(max(0, last.get(host, 0) + (robots[host].crawl_delay(UA) or 1.6) - time.time()))
    try:
        with urlopen(Request(url, headers={"User-Agent": UA}), timeout=100) as r:
            data = r.read()
        if name.endswith(".pdf") and not data.startswith(b"%PDF"):
            raise ValueError(f"Not a PDF: {url}")
        dest.write_bytes(data)
        return data
    finally:
        last[host] = time.time()


def volumes():
    soup = BeautifulSoup(get(BASE + "/olc/opinions-volume", "vol"), "html.parser")
    urls = {}
    for a in soup.select("a[href]"):
        match = re.fullmatch(r"Volume (\d+[AB]?)", a.get_text(strip=True))
        if not match:
            continue
        key = match[1]
        if key == "1" and key in urls:
            key = "supp"
        if key in urls:
            raise ValueError(key)
        urls[key] = urljoin(BASE, a["href"])
    if not {str(i) for i in range(1, 36) if i != 4}.union({"4A", "4B", "supp"}) <= urls.keys():
        raise ValueError("Check DOJ volume links")
    return urls


if __name__ == "__main__":
    for key, url in volumes().items():
        print(key, len(get(url, f"olc-{key}.pdf")), flush=True)
