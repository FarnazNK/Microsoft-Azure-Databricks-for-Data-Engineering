import csv
import tempfile
import unittest
from pathlib import Path
from src.quality_rules import reconcile

ROOT = Path(__file__).resolve().parents[1]

class QualityTests(unittest.TestCase):
    def test_checked_in_fixture(self):
        self.assertEqual(reconcile(ROOT / "data"), {
            "bronze": 198, "duplicates_removed": 1, "quarantined": 6,
            "silver": 191, "gold": 191})

    def test_conflicts_and_invalid_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "instruments.csv").write_text("symbol,sector,currency\nSYN_A,Tech,USD\n")
            (p / "prices.csv").write_text(
                "trade_date,symbol,close,volume,source\n"
                "2025-01-01,SYN_A,10,5,test\n"
                "2025-01-01,SYN_A,10,5,test\n"
                "2025-01-01,SYN_A,11,5,test\n"
                "2025-01-02,SYN_A,12,5,test\n"
                "2025-01-03,SYN_A,NaN,5,test\n"
                "bad,SYN_A,10,5,test\n")
            self.assertEqual(reconcile(p), {"bronze": 6, "duplicates_removed": 1,
                "quarantined": 4, "silver": 1, "gold": 1})

if __name__ == "__main__":
    unittest.main()
