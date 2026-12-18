from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from refdata.fixtures import DATA, build_batch
from refdata.review import release, review
from refdata.run import read_json, report_for, write_outputs


class ReferenceDataReviewTests(unittest.TestCase):
    def setUp(self):
        self.batch = read_json(DATA / "batch.json")
        self.approvals = read_json(DATA / "approvals.json")

    def test_fixtures_reproduce_from_public_identity_extract(self):
        self.assertEqual(build_batch(), self.batch)
        real = [r for r in self.batch["catalog"].values() if r["identity_source"].startswith("https://")]
        self.assertEqual(len(real), 10)
        self.assertEqual(len({row["identity"]["class_id"] for row in real}), 10)
        self.assertEqual(len({row["identity"]["series_id"] for row in real}), 3)

    def test_independently_written_expected_decisions(self):
        expected = read_json(DATA / "expectations.json")
        observed = {
            row["case_id"]: [row["status"], row["reason_code"]] for row in review(self.batch)
        }
        self.assertEqual(observed, expected)

    def test_share_class_collision_survives_ticker_but_fails_identity(self):
        result = review(self.batch)[2]
        a, b = result["observations"]
        self.assertEqual(a["identity"]["ticker"], b["identity"]["ticker"])
        self.assertEqual(a["identity"]["series_id"], b["identity"]["series_id"])
        self.assertNotEqual(a["identity"]["class_id"], b["identity"]["class_id"])
        self.assertTrue(result["ticker_only_accepts"])
        self.assertEqual(result["reason_code"], "IDENTITY_MISMATCH")

    def test_fund_model_uses_explicit_program_scope(self):
        self.assertEqual(review(self.batch)[11]["reason_code"], "PROGRAM_SCOPE")
        self.assertEqual(review(self.batch)[17]["request"]["program"], "UMA")

    def test_no_changes_publish_without_approval(self):
        changes, receipts = release(review(self.batch), [])
        self.assertEqual(changes, [])
        self.assertEqual(sum(row["decision"] == "approval_required" for row in receipts), 7)

    def test_release_rejects_same_reviewer_and_wrong_evidence(self):
        changes, receipts = release(review(self.batch), self.approvals)
        self.assertEqual([row["case_id"] for row in changes], ["01", "02", "06", "11", "15"])
        self.assertEqual(changes[2]["action"], "remove")
        by_case = {row["case_id"]: row["decision"] for row in receipts}
        self.assertEqual(by_case["14"], "independent_reviewer_required")
        self.assertEqual(by_case["18"], "approval_evidence_changed")
        self.assertEqual(by_case["05"], "evaluation_hold")

    def test_ready_after_source_change_still_needs_fresh_approval(self):
        for row in self.batch["observations"]["01"]:
            row["attributes"]["expense_bps"] += 1
        results = review(self.batch)
        self.assertEqual(results[0]["status"], "ready")
        _, receipts = release(results, self.approvals)
        self.assertEqual(receipts[0]["decision"], "approval_evidence_changed")

    def test_approval_cannot_override_failed_reference_check(self):
        results = review(self.batch)
        blocked = results[2]
        _, receipts = release(results, [{
            "case_id": blocked["case_id"], "reviewer": "catalog-checker",
            "evidence_sha256": blocked["evidence_sha256"],
        }])
        self.assertEqual(receipts[2]["decision"], "evaluation_hold")

    def test_evidence_is_stable_when_feed_order_changes(self):
        base = review(self.batch)
        for rows in self.batch["observations"].values():
            rows.reverse()
        self.assertEqual(review(self.batch), base)

    def test_duplicate_target_blocks_both_changes(self):
        duplicate = deepcopy(self.batch["proposals"][0])
        duplicate["case_id"] = "19"
        self.batch["proposals"].append(duplicate)
        result = review(self.batch)
        self.assertEqual(result[0]["reason_code"], "DUPLICATE_TARGET")
        self.assertEqual(result[-1]["reason_code"], "DUPLICATE_TARGET")

    def test_unknown_and_duplicate_approvals_fail_closed(self):
        results = review(self.batch)
        with self.assertRaisesRegex(ValueError, "unknown case"):
            release(results, [{"case_id": "99"}])
        with self.assertRaisesRegex(ValueError, "Duplicate approvals"):
            release(results, [self.approvals[0], self.approvals[0]])

    def test_feed_freshness_does_not_extend_when_input_reordered(self):
        stale = review(self.batch)[4]
        self.assertEqual(stale["reason_code"], "STALE_FEED")
        self.batch["observations"]["05"][1]["observed_on"] = "2026-12-15"
        self.assertEqual(review(self.batch)[4]["status"], "ready")

    def test_malformed_date_blocks_one_proposal(self):
        self.batch["observations"]["01"][0]["observed_on"] = "Dec 18"
        results = review(self.batch)
        self.assertEqual(results[0]["reason_code"], "INVALID_DATE")
        self.assertEqual(results[1]["status"], "ready")

    def test_ticker_renaming_requires_review(self):
        self.batch["observations"]["01"][0]["identity"]["ticker"] = "VOO-X"
        self.assertEqual(review(self.batch)[0]["reason_code"], "TICKER_CHANGE")

    def test_unknown_feed_or_catalog_does_not_pass(self):
        self.batch["observations"]["01"][0]["source"] = "unexpected-source"
        self.batch["proposals"][1]["profile_id"] = "unknown-profile"
        cases = review(self.batch)
        self.assertEqual(cases[0]["reason_code"], "UNEXPECTED_FEED")
        self.assertEqual(cases[1]["reason_code"], "UNKNOWN_PROFILE")

    def test_outputs_reconcile_and_demo_contains_each_case(self):
        result = report_for(self.batch, self.approvals)
        self.assertEqual(result["counts"], {"ready": 7, "review": 3, "blocked": 7, "deferred": 1})
        self.assertEqual(result["comparison"], {
            "ticker_only_candidates": 17, "ticker_only_candidates_held_by_policy": 10
        })
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            demo = out / "demo.html"
            write_outputs(result, out, demo)
            self.assertEqual(json.loads((out / "review.json").read_text()), result)
            with sqlite3.connect(out / "audit.sqlite") as db:
                self.assertEqual(db.execute("SELECT SUM(cases) FROM queue_summary").fetchone()[0], 18)
                self.assertEqual(db.execute(
                    "SELECT COUNT(*) FROM release_receipts WHERE outcome = 'published'"
                ).fetchone()[0], 5)
            self.assertEqual(demo.read_text().count("<details data-status"), 18)


if __name__ == "__main__":
    unittest.main()
