"""Build the public executive opinion catalog and citation links from DOJ and IA."""
import argparse
import json
import re
from difflib import SequenceMatcher
from statistics import median
from datetime import datetime
from pathlib import Path

import pymupdf
from build_state_materials import case_map, REPORTER
from executive_sources import BASE, CACHE, get, volumes
from word_spacing import close_gaps

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/data"
OUT = ROOT / "site-data/executive"
REVIEW = ROOT / "data/executive"
IA = "https://archive.org/download/op-atty-gen/"
pymupdf.TOOLS.mupdf_display_errors(False)


def pages(key):
    dest = CACHE / (key + ".json")
    if not dest.exists():
        with pymupdf.open(CACHE / (key + ".pdf")) as doc:
            rows = [page.get_text() for page in doc]
        dest.write_text(json.dumps(rows), encoding="utf8")
    return json.loads(dest.read_text(encoding="utf8"))


def layout(key):
    # Body page offset, exclusive end of table of contents, first printed page.
    if key == "supp":
        return 16, 14, 1
    return ({"1":12, "2":14, "3":14, "4A":14, "4B":14, "5":12, "6":12, "13":12, "20":12}.get(key, 10),
            {"1":11, "2":13, "3":13, "4A":12, "4B":12, "5":10, "6":10, "13":9, "20":9}.get(key, 8),
            335 if key == "4B" else 1)


def toc(key, book):
    offset, end, start = layout(key)
    records = []
    for page in book[10 if key == "supp" else 6:end]:
        if "...." not in page:
            continue
        page = re.sub(r"(?im)^\s*(?:[ivx]{1,4}|(?:N\s*um\s*ber\s*)?Contents|Page|(?:Memorandum )?Opinions? of (?:the Attorney General|the Office of Legal Counsel).*|Memorandum Opinions in This Volume)\s*$", "", page)
        page = re.sub(r"[\xad-]\s*\n\s*(?=[a-z])", "", page)
        page = " ".join(page.split())
        prev = 0
        for match in re.finditer(r"\(\s*([A-Za-z.\- ]{3,15}?\s*\d{1,2}\s*,\s*[12][\d ]{3,7}?)\s*\)\s*[.·…\s]*\s(\d{1,3})(?=\s|$)", page):
            title = re.sub(r"^(?:7[789]-\d+\s+)?", "", page[prev:match.start()].strip()).rstrip(". ")
            prev = match.end()
            pg = int(match[2])
            num = pg - start + offset + 1
            if num <= offset or num > len(book) or (key == '4A' and pg >= 335):
                continue
            date = re.sub(r"\s+", "", match[1]).replace(".", "")
            try:
                when = datetime.strptime(date, "%B%d,%Y").date().isoformat()
            except ValueError:
                continue
            if 5 <= len(title) <= 230 and "..." not in title:
                records.append((num, pg, title, when))
    return records


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


def clean(text):
    text = re.sub(r"(?<=[a-z])[-\xad]\s*\n\s*(?=[a-z])", "", text)
    return close_gaps(re.sub(r" +([,.;:])", r"\1", " ".join(text.split())))   # "o f the P ocket V eto C lause"


TOPIC = re.compile(r"constitut(?:ion|ional)|amendment|appointments? clause|executive privilege|pardon|separation of powers|war powers|recess appointment|impeach|commander.in.chief|presidential (?:power|authority)|removal of|power of the president", re.I)
USC = re.compile(r"\b(\d{1,2})\s+U\.?\s*S\.?\s*C\.?\s*§+\s*(\d+[a-zA-Z]*(?:[-–]\d+[a-zA-Z]*)*)")
CLAUSE = re.compile(r"\bArt(?:icle|\.)\s+([IVX]+),?\s*§\s*(\d+),?\s*cl\.\s*(\d+)", re.I)
NAMED = {"Appointments Clause":"a2s2c2", "Recess Appointments Clause":"a2s2c3",
         "Commerce Clause":"a1s8c3", "Necessary and Proper Clause":"a1s8c18",
         "Take Care Clause":"a2s3c1", "Presentment Clause":"a1s7c2",
         "Supremacy Clause":"a6c2", "First Amendment":"am1", "Second Amendment":"am2",
         "Fourth Amendment":"am4", "Fifth Amendment":"am5", "Tenth Amendment":"am10"}


def references(body, cases, units):
    links = {f"{v} U.S. {p}": "#/case/" + cases[v, p]
             for v, p in REPORTER.findall(body) if (v, p) in cases}
    for t, s in USC.findall(body):
        if 1 <= int(t) <= 54:
            links[f"{t} U.S.C. § {s}"] = f"#/code/{t}/" + s.replace("–", "-")
    found = {i for n, i in NAMED.items() if re.search(
        (r"(?<!Recess )" if n == "Appointments Clause" else "") + r"\b" + n + r"\b", body, re.I)}
    articles = ["I", "II", "III", "IV", "V", "VI", "VII"]
    for a, s, c in CLAUSE.findall(body):
        if a.upper() in articles:
            found.add(f"a{articles.index(a.upper())+1}s{s}c{c}")
    for i in sorted(found & units.keys()):
        links[units[i]] = "#/corner/constitution?c=" + i
    return links


# Volumes 1–3 have numbered memoranda. Repeated blocks in volumes 4B–6
# shift the PDF page numbers relative to the printed contents.
REVIEWED_VOLUMES = {"1", "2", "3", "4A", "4B", "5", "6"}


# Bookmark IDs predate these page corrections. Keep links from the original
# catalog even when the scan's running head was mistaken for the opening.
BOOKMARKS = {
    ("6", 524): 513, ("20", 14): 15, ("20", 320): 321,
    ("20", 322): 323, ("20", 414): 415, ("24", 232): 233,
}


def opening_id(key, pdf):
    return f"olc-{key}-{BOOKMARKS.get((key, pdf), pdf)}"


def compact(text):
    return re.sub("[^a-z0-9]", "", text.lower())


def reviewed_openings(key, url, book):
    rows = json.loads((REVIEW / f"olc-{key}.json").read_text(encoding="utf8"))
    previous = 0
    for printed, pdf, date, title in rows:
        if pdf <= previous or pdf > len(book):
            raise ValueError(f"Check order in OLC {key}, page {printed}")
        previous = pdf
        text = book[pdf-1]
        # The water-rights memorandum starts with an editorial introduction.
        dated = book[pdf] if (key, printed) == ("6", 328) else text
        # The summary on printed page 11 refers to the dated text on 233.
        if (key, printed) == ("4A", 11):
            dated = book[246]
        when = datetime.fromisoformat(date).strftime("%B %d, %Y").replace(" 0", " ")
        # Part I's subtitle follows the editorial introduction.
        heading = compact(title.split(": Part I—")[0])
        if key in {"1", "2", "3"}:
            # In the early volumes the date, addressee and memo number
            # frequently precede the title. Match against the opening only.
            start = compact(text[:720])
            score = sum(m.size for m in SequenceMatcher(
                None, heading, start, autojunk=False).get_matching_blocks()) / len(heading)
            # 78-53 is dated in the contents only. The scanned 78-60 date
            # reads November 16, 1978, misrecognized as "November IS".
            if key == "2" and printed in (211, 259):
                dated = " ".join(book[6:13]) + " " + dated
        else:
            start = compact(text[:400])[:len(heading)]
            score = SequenceMatcher(None, heading, start).ratio()
        # Three headings in volume 5 have heavy OCR damage.
        minimum = .75 if key == "5" and printed in (264, 350, 444) else .90
        if compact(when) not in compact(dated) or score < minimum:
            raise ValueError(f"Check opening in OLC {key}, page {printed}")
        # Missing or misrecognized footers, checked against adjacent pages.
        unreadable = {"1": {7}, "2": {162, 189, 370}, "3": {111}, "4A": {1}, "4B": set(), "5": {1, 444}, "6": {1}}
        if printed not in unreadable[key] and not text.endswith(" " + str(printed)):
            raise ValueError(f"Check page number in OLC {key}, page {printed}")
        kind = "Summary (full opinion on PDF page 247)" if (key, printed) == ("4A", 11) else "Opening page"
        yield opening_id(key, pdf), title, date, url + f"#page={pdf}", [text], kind


def additional_openings(key, url, book, rows):
    # For badly damaged OCR headings, check the title in the contents and
    # independently require the printed page number and date on the scan.
    contents = compact(" ".join(book[6:9]))
    for printed, pdf, date, title in rows:
        text = book[pdf-1]
        when = datetime.fromisoformat(date).strftime("%B %d, %Y").replace(" 0", " ")
        if (key, printed) == ("14", 13):
            when = "Febrary 5, 1990"  # as printed in the text layer
        # Volume 23, PDF page 121 prints 111. The text layer reads “Ill”.
        footer = "Ill" if (key, printed, pdf) == ("23", 111, 121) else str(printed)
        if (compact(title) not in contents or compact(when) not in compact(text)
                or not (text.endswith(" " + footer) or text.startswith(str(printed) + " "))):
            raise ValueError(f"Recheck additional OLC opening {key}, page {printed}")
        yield opening_id(key, pdf), title, date, url + f"#page={pdf}", [text], "Opening page"


def olc(key, url, additions):
    get(url, f"olc-{key}.pdf")
    book = pages("olc-" + key)
    if key in REVIEWED_VOLUMES:
        yield from reviewed_openings(key, url, list(map(clean, book)))
        return
    rows = sorted(toc(key, book))
    reviewed_pages = {printed for printed, _, _, _ in additions}
    seen = {pdf for _, pdf, _, _ in additions}
    seen.update(old for (volume, _), old in BOOKMARKS.items() if volume == key)
    if additions:
        yield from additional_openings(key, url, list(map(clean, book)), additions)
    for n, pg, title, date in rows:
        if pg in reviewed_pages:
            continue
        words = set(re.findall("[a-z]{4,}", title.lower()))
        def score(page):
            head = clean(book[page-1][:550]).lower()
            return sum(w in head for w in words) / max(1, len(words))
        best = max(sorted(range(max(1, n-3), min(len(book), n+3)+1), key=lambda x: abs(x-n)), key=score)
        if score(best) < .75 or best in seen or not re.match(r"[A-Z0-9“\"]", title):
            continue
        seen.add(best)
        # Use only the verified opening page. Missing TOC rows make inferred ends unsafe.
        yield f"olc-{key}-{best}", re.sub(r"- +(?=[A-Z])", "-", title), date, url + f"#page={best}", [clean(book[best-1])], "Opening page"


def recent():
    # The landing page rotates. Pin each reviewed DOJ posting independently.
    for path, date, title in json.loads((REVIEW / "posted.json").read_text(encoding="utf8")):
        url = BASE + path
        key = "recent-" + (Path(path).stem if path.endswith(".pdf") else path.split("/")[-2])
        get(url, key + ".pdf")
        body = list(map(clean, pages(key)))
        printed_date = datetime.fromisoformat(date).strftime("%B %d, %Y").replace(" 0", " ")
        if not body or printed_date not in body[0]:
            raise ValueError(f"Check first page and date: {url}")
        yield key, title, date, url, body, "Posted opinion"


# Reviewed against the scan. Keep the introduction IDs for existing bookmarks.
TRANSCRIPTS = {
    "ag-1-486828": (228, "The Power to Cause an Arrest"),
    "ag-1-837575": (377, "Redemptions of Lands Sold for Taxes"),
    "ag-1-899830": (403, "Removal of Prisoners"),
    "ag-1-1068307": (474, "Removal of Intruders on Public Lands"),
    "ag-1-1086536": (481, "Conditional Pardons"),
    "ag-1-1439052": (630, "Executive Authority to Fill Vacancies"),
    "ag-1-1556439": (680, "The Judiciary and the Executive"),
    "ag-2-459641": (200, "Power of the President to Refund Moneys"),
    "ag-2-785503": (340, "Pardons and Remissions of Forfeitures"),
    "ag-2-793277": (344, "Navy Agents—Appointment during Recess"),
    "ag-1-1592371": (695, "Tenure of the Office of a Judge in Michigan"),
    "ag-3-590431": (268, "Power of the President to Expel Intruders from Indian Lands"),
    "ag-3-708093": (320, "Existence of War with the Seminoles"),
    "ag-3-941665": (422, "Territorial Judges not Liable to Impeachment"),
    "ag-3-961316": (431, "Reprieves and Pardons"),
    "ag-3-1435542": (635, "Respecting the Pardoning Power"),
    "ag-4-742301": (326, "Power of the President to Remit Fines for Contempt"),
    "ag-4-758536": (334, "Pardon of David Babe"),
    "ag-4-705185": (309, "Removal of Causes from State to Federal Courts"),
    "ag-9-1009066": (491, "Effect of Pardon"),
    "ag-12-176450": (102, "President’s Pardon"),
    "ag-14-58909": (37, "Applications for Pardon"),
    "ag-20-1628558": (723, "President’s Pardoning Power—Amnesty"),
}


def transcription(key):
    page, title = TRANSCRIPTS[key]
    text = (REVIEW / (key + ".txt")).read_text(encoding="utf8").strip()
    volume = int(key.split("-")[1])
    return title, IA + f"{volume:03}.pdf#page={page}", text.split("\n\n")


def historical(i):
    url = IA + f"{i:03}.pdf"
    if i in (1, 43):
        get(url, f"ag-{i}.pdf")
        book = pages(f"ag-{i}")
        if i == 1:
            p = book[75].split("ASSURANCE OF PARDON .")[1].split("CONSULAR PRIVILEGES .")[0]
            yield "ag-1-pardon", "Assurance of Pardon", "1797-11-18", url+"#page=76", [clean(p)], "Opinion"
            p = book[211].split("POWER OF THE PRESIDENT CONCERNING BAIL .")[1]
            q = book[212].split("The Saline Bank of Virginia .")[1].split("THE SALINE BANK OF VIRGINIA .")[0]
            yield "ag-1-bail", "Power of the President Concerning Bail", "1818-06-23", url+"#page=212", [clean(p+q)], "Opinion"
        else:
            yield "ag-43-papers", "Title to Presidential Papers — Subpoenas", "1974-09-06", url+"#page=28", list(map(clean, book[27:36])), "Opinion"
            return
    raw = get(IA + f"{i:03}_djvu.txt", f"ag-{i}.txt").decode("utf8")
    # Select a heading followed by a dated introduction. Only show the opening
    # through the date, since the printed volumes often change opinions midpage.
    heading = re.compile(r"(?m)^([A-Z][A-Z0-9 ,’'—.–\-]{6,100}(?: *\n[A-Z][A-Z0-9 ,’'—.–\-]{2,100}){0,3}) *\n *\n")
    dates = re.compile(r"\b((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}\s*,\s*1[789]\d\d)\b", re.I)
    entries = []
    for m in heading.finditer(raw):
        name = clean(m[1].replace("- \n", "")).rstrip(". ")
        if name in {"ASSURANCE OF PARDON", "POWER OF THE PRESIDENT CONCERNING BAIL"} or name.startswith(("REMOVAL OF SUIT", "REMOVAL OF CAPITAL")):
            continue
        if len(name) < 9 or name.startswith(("TO ", "HON", "OFFICE ", "THE PRESIDENT", "DEPARTMENT ", "TITLE TO PRESIDENTIAL PAPERS", "OPINIONS ", "ATTORNEY GENERAL")):
            continue
        intro = raw[m.end():m.end()+2400]
        d = next((match for match in dates.finditer(intro)
                  if not intro[:match.start()].split("\n")[-1].strip() or
                  re.search(r"(?i)(?:office|washington|justice|philadelphia)[,. ]+$", intro[:match.start()])), None)
        if not d or len(intro[:d.start()].strip()) < 40 or heading.search(intro[:d.start()]):
            continue
        if re.search(r"INDEX|IN DEX|\d{3,}|RAMSEY CLARK|A YAU|HARRY M. DAUGHERTY|HOMER CUMMINGS|REVERDY JOHNSON|FELIX GRUNDY|J\. 8\. BLACK", name):
            continue
        if i < 35 and not re.search(r"(?i)(?:justice|justioe|attorney general[’'s ]*|office|washington|philadelphia)[,.\s]*$", intro[:d.start()]):
            continue
        if not TOPIC.search(name + " " + intro[:d.start()]):
            continue
        try:
            date = datetime.strptime(re.sub(r"\s+", "", d[1]), "%B%d,%Y").date().isoformat()
        except ValueError:
            continue
        if "1789" <= date < "1975":
            entries.append((f"ag-{i}-{m.start()}", name.title().replace("’S", "’s"), date, url, [clean(intro[:d.end()])], "Printed introduction"))
    if entries:
        middle = median(int(row[2][:4]) for row in entries)
        for row in entries:
            if abs(int(row[2][:4])-middle) <= (18 if i in (1, 43) else 6):
                yield row


def build(supplement=False):
    OUT.mkdir(exist_ok=True, parents=True)
    cases = case_map(load("caseindex.js")["n"])
    units = {x["id"]: x["label"] for x in load("constitution.js")["units"]}
    index, books = [], {}
    openings = json.loads((REVIEW / "ag-openings.json").read_text(encoding="utf8"))
    additions = {}
    for key, *row in json.loads((REVIEW / "olc-additions.json").read_text(encoding="utf8")):
        additions.setdefault(key, []).append(row)
    def add(book, url, rows, original=None):
        books[book] = url
        parts = {}
        for key, title, date, href, body, kind in rows:
            if key in parts:
                raise ValueError(f"Duplicate opinion: {key}")
            if key in TRANSCRIPTS:
                title, href, body = transcription(key)
                kind = "Opinion"
            elif key in openings:
                opening = openings[key]
                href = url + "#page=" + str(opening["page"])
                title = opening.get("title", title)
                date = opening.get("date", date)
                if "intro" in opening:
                    body = [opening["intro"]]
            full = title + " " + " ".join(body)
            parts[key] = dict(url=href, text=body, kind=kind, links=references(full, cases, units))
            index.append(dict(id=key, book=book, title=title, date=date, topic=bool(TOPIC.search(full))))
        if parts:
            save(book, {**(original or {}), **parts})
    def finish():
        missing = (TRANSCRIPTS.keys() | openings.keys()) - {r["id"] for r in index}
        if missing:
            raise ValueError(f"Missing reviewed AG entries: {missing}")
        index.sort(key=lambda x:(x["topic"], x["date"]), reverse=True)
        save("index", dict(books=books, rows=index))
        print(len(index), "entries")

    if supplement:
        # Rebuild only the reviewed additions without downloading 89 volumes.
        def existing(name):
            raw = (OUT / (name + ".js")).read_text(encoding="utf8")
            return json.loads(raw.split("=", 2)[2].strip().rstrip(";"))
        catalog = existing("index")
        books = catalog["books"]
        historical_books = sorted({key.rsplit("-", 1)[0] for key in TRANSCRIPTS.keys() | openings.keys()})
        refresh = {"recent", *historical_books, *("olc-" + k for k in REVIEWED_VOLUMES)}
        index = [r for r in catalog["rows"] if r["book"] not in refresh]
        add("recent", BASE+"/olc/opinions", recent())
        for name in historical_books:
            original = existing(name)
            add(name, books[name], (
                (r["id"], r["title"], r["date"], entry["url"], entry["text"], entry["kind"])
                for r in catalog["rows"] if r["book"] == name
                for entry in [original[r["id"]]]
            ))
        for key in sorted(REVIEWED_VOLUMES | additions.keys()):
            name = "olc-" + key
            total = existing(name + "-pages-0")["total"]
            book = [page["text"] for i in range((total + 31) // 32)
                    for page in existing(f"{name}-pages-{i}")["pages"]]
            if key in REVIEWED_VOLUMES:
                add(name, books[name], reviewed_openings(key, books[name], book))
            else:
                # Keep all pre-existing entries untouched when adding later openings.
                parts = existing(name)
                extra = list(additional_openings(key, books[name], book, additions[key]))
                ids = {row[0] for row in extra}
                index = [row for row in index if row["id"] not in ids]
                add(name, books[name], extra, parts)
        return finish()
    for k, url in volumes().items():
        add("olc-"+k, url, olc(k, url, additions.get(k, [])))
        book = pages("olc-"+k)
        for start in range(0, len(book), 32):
            chunk = []
            for page in book[start:start+32]:
                text = clean(page)
                chunk.append(dict(text=text, links=references(text, cases, units)))
            save(f"olc-{k}-pages-{start//32}", dict(total=len(book), pages=chunk))
    add("recent", BASE+"/olc/opinions", recent())
    for i in range(1,44):
        add(f"ag-{i}", IA+f"{i:03}.pdf", historical(i))
    finish()


def save(name, obj):
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    (OUT/(name+".js")).write_text(f'window.EXECUTIVE=window.EXECUTIVE||{{}};window.EXECUTIVE["{name}"]={payload};\n',encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplement", action="store_true", help="Refresh posted opinions, reviewed OLC indexes and transcriptions")
    build(parser.parse_args().supplement)
