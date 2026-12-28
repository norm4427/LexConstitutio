"""Offline checks for the executive catalog and the separate lower-court links."""
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / "docs/data"


def read(name):
    base = DATA.parents[1] / "site-data" if name.startswith("executive/") else DATA
    raw = (base / (name + ".js")).read_text(encoding="utf8")
    n = 2 if name.startswith("executive/") else 1
    return json.loads(raw.split("=", n)[n].strip().rstrip(";"))


class Readers(unittest.TestCase):
    def test_executive_supplement(self):
        source = DATA.parents[1] / "data/executive"
        posted = json.loads((source / "posted.json").read_text(encoding="utf8"))
        entries = read("executive/recent")
        rows = {r["id"]: r for r in read("executive/index")["rows"] if r["book"] == "recent"}
        self.assertEqual(set(entries), set(rows))
        self.assertEqual(len(entries), len(posted))
        for path, date, title in posted:
            key = "recent-" + (Path(path).stem if path.endswith(".pdf") else path.split("/")[-2])
            self.assertEqual(entries[key]["url"], "https://www.justice.gov" + path)
            self.assertEqual((rows[key]["date"], rows[key]["title"]), (date, title))
            self.assertTrue(all(entries[key]["text"]))
        self.assertIn("#/corner/constitution?c=a2s2c2", entries["recent-1385406"]["links"].values())
        # DOJ's attachment filename says February, but the opinion is dated January.
        era = "recent-2022-02-26-era"
        self.assertEqual(rows[era]["date"], "2022-01-26")
        self.assertIn("January 26, 2022", entries[era]["text"][0])
        volume = read("executive/ag-1")
        reviewed = {
            "486828": 228, "837575": 377, "899830": 403, "1068307": 474,
            "1086536": 481, "1439052": 630, "1556439": 680, "1592371": 695,
        }
        for suffix, page in reviewed.items():
            key = "ag-1-" + suffix
            entry = volume[key]
            self.assertEqual(entry["kind"], "Opinion")
            self.assertTrue(entry["url"].endswith(f"001.pdf#page={page}"))
            self.assertEqual("\n\n".join(entry["text"]), (source / (key + ".txt")).read_text(encoding="utf8").strip())
            if suffix == "1556439":
                self.assertIn("WM. WIRT", entry["text"][-2])
                self.assertTrue(entry["text"][-1].startswith("JOSEPH ANDERSON"))
            else:
                self.assertIn("WM. WIRT", entry["text"][-1])

    def test_reviewed_volume_openings(self):
        source = DATA.parents[1] / "data/executive"
        catalog = {r["id"]: r for r in read("executive/index")["rows"]}
        counts = {"1": 73, "2": 99, "3": 91, "4A": 36, "4B": 73, "5": 67, "6": 80}
        for volume, count in counts.items():
            name = "olc-" + volume
            entries = read("executive/" + name)
            rows = json.loads((source / (name + ".json")).read_text(encoding="utf8"))
            self.assertEqual(len(entries), count)
            self.assertEqual(len(rows), count)
            by_page = {int(e["url"].split("#page=")[1]): k for k, e in entries.items()}
            self.assertEqual(len(by_page), count)
            for _, page, date, title in rows:
                record = catalog[by_page[page]]
                self.assertEqual((record["date"], record["title"]), (date, title))
        # The old link must open the real swearing-in opinion, not PDF page 513.
        self.assertTrue(read("executive/olc-6")["olc-6-513"]["url"].endswith("#page=524"))
        self.assertTrue(read("executive/olc-24")["olc-24-233"]["url"].endswith("#page=232"))
        self.assertEqual(len(catalog), len({(r["book"], r["title"], r["date"]) for r in catalog.values()}))
        for volume, _, page, date, title in json.loads((source / "olc-additions.json").read_text(encoding="utf8")):
            entries = read("executive/olc-" + volume)
            ids = [k for k, e in entries.items() if e["url"].endswith(f"#page={page}")]
            self.assertEqual(len(ids), 1)
            record = catalog[ids[0]]
            self.assertEqual((record["date"], record["title"]), (date, title))

    def test_second_ag_volume(self):
        source = DATA.parents[1] / "data/executive"
        entries = read("executive/ag-2")
        for suffix, page in (("459641", 200), ("785503", 340), ("793277", 344)):
            key = "ag-2-" + suffix
            row = entries[key]
            self.assertEqual(row["kind"], "Opinion")
            self.assertTrue(row["url"].endswith(f"002.pdf#page={page}"))
            self.assertEqual("\n\n".join(row["text"]), (source / (key + ".txt")).read_text(encoding="utf8").strip())
            self.assertIn("WIRT" if page == 200 else "BERRIEN", row["text"][-1])

    def test_third_ag_volume(self):
        source = DATA.parents[1] / "data/executive"
        entries = read("executive/ag-3")
        catalog = {r["id"]: r for r in read("executive/index")["rows"]}
        for suffix, page, signer in (("590431", 268, "BUTLER"), ("708093", 320, "BUTLER"), ("941665", 422, "GRUNDY"),
                                     ("961316", 431, "GRUNDY"), ("1435542", 635, "GILPIN")):
            key = "ag-3-" + suffix
            row = entries[key]
            self.assertEqual(row["kind"], "Opinion")
            self.assertTrue(row["url"].endswith(f"003.pdf#page={page}"))
            self.assertEqual("\n\n".join(row["text"]), (source / (key + ".txt")).read_text(encoding="utf8").strip())
            self.assertIn(signer, row["text"][-1])
            dated = [p for p in row["text"] if p.startswith("ATTORNEY GENERAL'S OFFICE")]
            self.assertEqual(len(dated), 1)
            self.assertIn(catalog[key]["date"][:4], dated[0])

    def test_fourth_ag_volume(self):
        entry = read("executive/ag-4")["ag-4-758536"]
        self.assertTrue(entry["url"].endswith("004.pdf#page=334"))
        self.assertEqual(entry["kind"], "Opinion")
        self.assertIn("May 3, 1844", entry["text"][1])
        self.assertTrue(entry["text"][-1].endswith("Secretary of State."))

    def test_reviewed_decisions_match_reader(self):
        from scripts.decision_below import canon, reviewed

        links = read("sc-below")
        cases = {c["id"]: c for c in read("scotus")["cases"]}
        expected = list(reviewed())
        self.assertEqual(len(links), len(expected))
        for us, court, cites, party in expected:
            with self.subTest(us=us):
                matches = [key for key in links
                           if canon(cases[key].get("cit") or "") == canon(us)
                           and canon(party) in canon(cases[key]["n"])]
                self.assertEqual(len(matches), 1)
                self.assertEqual(links[matches[0]][:2], [court, cites[0]])

    def test_lower(self):
        from scripts.decision_below import state_routes

        routes = state_routes()
        self.assertTrue(routes)
        links = read("sc-below")
        self.assertFalse(links.keys() & read("sc-lower")["c"].keys())
        self.assertEqual(links["2006/05-746"][2:], [2352187, None])
        self.assertEqual(links["1965/759"][2], 1297557)
        self.assertEqual(links["1962/155"][2], 4968043)
        self.assertEqual(links["1983/83-712"][3], "#/state-court/nj/1983/7386217")   # 2372587 is its second copy
        self.assertEqual(links["2004/03-923"][3], "#/state-court/il/2003/3134982")
        self.assertEqual(links["2013/12-536"], ["D.D.C.", "893 F. Supp. 2d 133", 2661728, None])
        for court, citation, cluster, local in links.values():
            self.assertTrue(court and citation)
            self.assertTrue(cluster is None or isinstance(cluster, int) and cluster > 0)
            self.assertEqual(local, routes.get(str(cluster)))

    def test_catalog(self):
        data = read("executive/index")
        rows = data["rows"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertEqual(set(data["books"]), {r["book"] for r in rows})
        self.assertEqual(sum(k.startswith("ag-") for k in data["books"]), 43)
        for k in data["books"]:
            entries = read("executive/" + k)
            for r in (r for r in rows if r["book"] == k):
                entry = entries[r["id"]]
                self.assertTrue(entry["url"].startswith("https://"))
                self.assertTrue(any(entry["text"]), r["id"])
                if k.startswith("ag-"):
                    self.assertTrue("1789" <= r["date"] < "1975")
                if k.startswith("olc-"):
                    n = int(entry["url"].split("#page=")[1])-1
                    chunk = read(f"executive/{k}-pages-{n//32}")
                    self.assertEqual(entry["text"][0], chunk["pages"][n%32]["text"])
            if k.startswith("olc-"):
                total = read(f"executive/{k}-pages-0")["total"]
                for start in range(0, total, 32):
                    chunk = read(f"executive/{k}-pages-{start//32}")
                    self.assertEqual(len(chunk["pages"]), min(32, total-start))
