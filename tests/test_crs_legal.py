import unittest
from scripts.crs_legal import newest, references, load


class TestLegal(unittest.TestCase):
    def test_latest(self):
        old = dict(number="R12345", latestHTML="test", latestPubDate="2011-11-11", title="War Powers")
        new = dict(old, latestPubDate="2024-10-09")
        self.assertEqual(newest([new, old, dict(new, number="LSB55555")]), [new])
        self.assertEqual(newest([old, dict(new, latestHTML="")]), [])

    def test_links(self):
        clauses, code = references("Art. I, § 8, cl. 3. Fourth Amendment. 47 U.S.C. § 230(c); "
                                  "29 U.S.C. §§ 151-169; 42 U.S.C. § 2000e-2. 60 U.S.C. § 6.",
                                  {"am4", "a1s8c3"})
        self.assertEqual(clauses, ["a1s8c3", "am4"])
        self.assertEqual(code, ["29/151", "42/2000e-2", "47/230"])

    def test_snapshot(self):
        data = load("crs-legal")
        docs = data["reports"]
        self.assertEqual(len({r["id"] for r in docs}), len(docs))
        self.assertEqual(docs, sorted(docs, key=lambda r:(r['date'],r['id']), reverse=True))
        for r in docs:
            self.assertIn("_" + r["id"] + "_", r["path"])
            self.assertTrue(set(r["d"]) <= data["doctrines"].keys())
            self.assertTrue(set(r["c"]) <= data["clauses"].keys())
        sample = next(r for r in docs if r["id"] == "R48852")
        self.assertIn("18/2703", sample["u"])
        self.assertIn("am4", sample["c"])
        self.assertIn("fourth-amendment", sample["d"])
