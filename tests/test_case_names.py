"""State case names out of capitals (scripts/case_names.py)."""
import unittest

from scripts.case_names import Names

SEEN = ["Joel v. State", "Rene v. State", "Pool v. Doe", "White v. State", "Smith v. City of Chamblee", "Ford v. KPMG Peat Marwick", "Lee v. DeKalb County", "Hill v. Or. Dept. of Revenue",
        "Doe v. SCDC", "Bank of New York Mellon v. Lakeview Board", "Bobby V. Summers v. Fitz", "Dunn v. Louisiana School District", "Judge v. Walters"]


class StateNames(unittest.TestCase):
    def test_names(self):
        N = Names(SEEN)
        for old, new in {
            "WHITE v. CITY OF CHAMBLEE": "White v. City of Chamblee", "DEKALB COUNTY v. KPMG": "DeKalb County v. KPMG",
            "Carpenter v. SCDC": "Carpenter v. SCDC", "BOBBY SUMMERS VS. STATE": "Bobby Summers v. State",
            "Bobby V. Summers v. Fitz": "Bobby V. Summers v. Fitz", "Cole v. STATE THROUGH OR. DEPT. OF REVENUE": "Cole v. State through Or. Dept. of Revenue",
            "Moe v. 48TH DISTRICT JUDGE": "Moe v. 48th District Judge", "McCULLOUGH v. THE STATE": "McCullough v. The State",
            "Lee v. JOEL W. WALTERS, Respondent": "Lee v. Joel W. Walters, Respondent", "HARPER, BRANDON E., PEOPLE v": "People v. Harper, Brandon E.",
            "RENE GUTIERREZ vs STATE": "Rene Gutierrez v. State", "DOE v. SFR POOL, LLC": "Doe v. SFR Pool, LLC", "Weaver v. DOE": "Weaver v. DOE",
            "TEXAS A & M UNIVERSITY v. HOLLAND": "Texas A & M University v. Holland",
            "In Re ESTATE OF HOLLAND": "In re Estate of Holland", "Doe Ex Rel. Smith v. Board Of Education": "Doe ex rel. Smith v. Board of Education",
            "Kentucky Commission v. FERC": "Kentucky Commission v. FERC", "Mills v. EPA (PUBLIC AMENDED OPINION)": "Mills v. EPA", "State Of Iowa Vs. Lane": "State of Iowa v. Lane",
        }.items():
            self.assertEqual(N.fix(old), new)


if __name__ == '__main__':
    unittest.main()
