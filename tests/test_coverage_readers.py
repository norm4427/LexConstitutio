"""Offline checks for the executive catalog and the separate lower-court links."""
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / "docs/data"


def read(name):
    raw = (DATA / (name + ".js")).read_text(encoding="utf8")
    n = 2 if name.startswith("executive/") else 1
    return json.loads(raw.split("=", n)[n].strip().rstrip(";"))


class Readers(unittest.TestCase):
    def test_lower(self):
        links = read("sc-below")
        self.assertFalse(links.keys() & read("sc-lower")["c"].keys())
        self.assertEqual(links["1965/759"][2], 1297557)
        self.assertEqual(links["1962/155"][2], 4968043)
        for court, citation, cluster, local in links.values():
            self.assertTrue(court and citation)
            self.assertTrue(cluster is None or isinstance(cluster, int) and cluster > 0)
            self.assertTrue(local is None or local.startswith("#/state-court/"))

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
