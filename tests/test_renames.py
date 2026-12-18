import unittest
from collections import Counter
from datetime import date

from refdata.renames import EFFECTIVE, compare, read_rows, run


class RenameReview(unittest.TestCase):
    def setUp(self):
        self.before = read_rows("april_classes.csv")
        self.after = read_rows("august_classes.csv")
        self.notice = read_rows("rename_notice.csv")

    def evaluate(self):
        return compare(self.before, self.after, self.notice, EFFECTIVE)

    def test_notice_coverage_and_unchanged_controls(self):
        rows = self.evaluate()
        self.assertEqual(Counter(r["disposition"] for r in rows), {"update": 42, "retain": 9})
        self.assertEqual(len({r["series_id"] for r in rows}), 12)
        self.assertEqual(len({r["series_id"] for r in rows if r["disposition"] == "update"}), 10)
        self.assertEqual({r["series_id"] for r in rows if r["disposition"] == "retain"},
                         {"S000002839", "S000002841"})
        self.assertEqual(sum(bool(r["etf_display"]) for r in rows), 10)

    def test_total_stock_market_including_etf(self):
        market = {r["ticker"]: r for r in self.evaluate() if r["series_id"] == "S000002848"}
        self.assertEqual(set(market), {"VTSAX", "VTSMX", "VTI", "VITSX", "VSMPX", "VSTSX"})
        self.assertEqual(market["VTSAX"]["class_id"], "C000007806")
        self.assertEqual(market["VTSMX"]["class_id"], "C000007805")
        self.assertEqual(market["VTI"]["etf_display"], "Vanguard Morningstar Total Stock Market ETF")
        self.assertEqual(market["VTSAX"]["new_index"], "Morningstar US Total Market Index")
        self.assertFalse(market["VTSAX"]["etf_display"])

    def test_no_early_update(self):
        self.assertEqual(Counter(r["disposition"] for r in run(date(2026, 7, 28))),
                         {"defer": 42, "retain": 9})
        self.assertEqual(run(EFFECTIVE), run(date(2026, 8, 27)))

    def test_duplicate_and_missing_records(self):
        for altered in (self.after + self.after[:1], self.after[1:], []):
            with self.assertRaises(ValueError):
                compare(self.before, altered, self.notice, EFFECTIVE)

    def test_field_drift_stops_release(self):
        for field in ("class_id", "series_id", "ticker", "class_name", "series_name", "accession"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(self.before, [{**self.after[0], field: "unexpected"}] + self.after[1:],
                        self.notice, EFFECTIVE)

    def test_missing_or_ambiguous_notice(self):
        for modified in (self.notice[1:], self.notice + self.notice[:1],
                         [{**self.notice[0], "effective_on": "2026-04-29"}] + self.notice[1:]):
            with self.assertRaises(ValueError):
                compare(self.before, self.after, modified, EFFECTIVE)

    def test_order_invariant(self):
        self.assertEqual(self.evaluate(), compare(self.before[::-1], self.after[::-1],
                                                  self.notice[::-1], EFFECTIVE))
