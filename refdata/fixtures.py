"""Create the authored release batch from public identities and synthetic inputs."""

import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
CUT = "2026-12-18"
MAKER = "catalog-maker"
EXPECTED_FEEDS = ["feed-a", "feed-b"]


def build_batch(data=DATA):
    with (data / "edgar_identity.csv").open(newline="", encoding="utf-8") as handle:
        filings = {row["profile_id"]: row for row in csv.DictReader(handle)}
    catalog = {}
    observations = {}
    proposals = []

    def add(number, profile_id, title, product_type, program, action="add", **fields):
        case_id = f"{number:02}"
        record = filings.get(profile_id)
        identity = {
            field: record[field] for field in ("registrant_cik", "series_id", "class_id", "ticker")
        } if record else {"product_key": profile_id, "ticker": profile_id}
        catalog[profile_id] = {
            "name": f"{record['series_name']} / {record['class_name']}" if record else title,
            "product_type": product_type,
            "identity": identity,
            "identity_source": record["source"] if record else "synthetic catalog",
            "eligible_programs": {
                "ETF": ["UMA", "PMA"],
                "Mutual fund": ["UMA", "PMA"],
                "Closed-end fund": ["UMA"],
                "Market-linked investment": ["Brokerage", "UMA"],
                "Retirement product": ["Retirement"],
                "Managed strategy": ["PMA", "UMA"],
            }[product_type],
            "listed_programs": [] if action == "add" else [program],
        }
        proposals.append({
            "case_id": case_id, "profile_id": profile_id, "title": title, "program": program,
            "action": action, "effective_on": CUT, "maker": MAKER
        })
        observations[case_id] = [
            {
                "source": source,
                "observed_on": CUT,
                "identity": dict(identity),
                "lifecycle": "retired" if action == "remove" else "active",
                "attributes": dict(fields),
            }
            for source in EXPECTED_FEEDS
        ]
        return proposals[-1], observations[case_id]

    add(1, "VOO", "Confirm ETF listing", "ETF", "UMA", expense_bps=17)
    add(2, "VFIAX", "Refresh mutual-fund profile", "Mutual fund", "PMA", "update", expense_bps=22)
    _, rows = add(3, "VTSAX", "Same ticker attached to a sibling share class", "Mutual fund", "UMA", "update", expense_bps=21)
    rows[1]["identity"]["class_id"] = filings["VTSMX"]["class_id"]
    _, rows = add(4, "VTI", "Expense ratios disagree", "ETF", "UMA", "update", expense_bps=14)
    rows[1]["attributes"]["expense_bps"] = 32
    _, rows = add(5, "BND", "Bond ETF feed missed the freshness window", "ETF", "UMA", "update", expense_bps=19)
    rows[1]["observed_on"] = "2026-12-12"
    add(6, "VBTLX", "Remove a retiring test shelf entry", "Mutual fund", "PMA", "remove", expense_bps=23)
    _, rows = add(7, "VTSMX", "Only one vendor sends the profile", "Mutual fund", "UMA", expense_bps=27)
    rows.pop()
    _, rows = add(8, "VFFSX", "Duplicate delivery from one vendor", "Mutual fund", "UMA", expense_bps=16)
    rows.append(dict(rows[1]))
    _, rows = add(9, "VFINX", "Ticker and class agree but registrant does not", "Mutual fund", "UMA", expense_bps=18)
    rows[1]["identity"]["registrant_cik"] = filings["BND"]["registrant_cik"]
    proposal, _ = add(10, "VBTIX", "Bond fund update has a future effective date", "Mutual fund", "PMA", "update", expense_bps=29)
    proposal["effective_on"] = "2026-12-22"
    add(11, "DEMO-CEF-1", "Add a fictional closed-end fund", "Closed-end fund", "UMA", expense_bps=64)
    add(12, "DEMO-CEF-2", "Closed-end fund requested for the wrong program", "Closed-end fund", "PMA", expense_bps=62)
    _, rows = add(13, "DEMO-MLI-1", "Market-linked note is missing a maturity", "Market-linked investment", "Brokerage", terms_id="terms-fixture-1", maturity_on="2029-03-18")
    del rows[1]["attributes"]["maturity_on"]
    add(14, "DEMO-MLI-2", "Review a complete fictional note profile", "Market-linked investment", "Brokerage", terms_id="terms-fixture-2", maturity_on="2029-12-18")
    add(15, "DEMO-RET-1", "Approve a fictional retirement product listing", "Retirement product", "Retirement", plan_code="fixture-plan-1", expense_bps=28)
    _, rows = add(16, "DEMO-RET-2", "Retirement removal disagrees with lifecycle evidence", "Retirement product", "Retirement", "remove", plan_code="fixture-plan-2", expense_bps=27)
    for row in rows:
        row["lifecycle"] = "active"
    _, rows = add(17, "DEMO-STRAT-1", "Managed-account strategy has future-dated evidence", "Managed strategy", "PMA", "update", manager_code="fixture-manager-1", benchmark="fixture-index-1")
    rows[1]["observed_on"] = "2026-12-19"
    add(18, "DEMO-STRAT-2", "Managed-account strategy agrees across both feeds", "Managed strategy", "UMA", "update", manager_code="fixture-manager-2", benchmark="fixture-index-2")

    return {
        "cut": CUT, "max_age_days": 3, "sources": EXPECTED_FEEDS,
        "catalog": catalog, "proposals": proposals, "observations": observations
    }


if __name__ == "__main__":
    (DATA / "batch.json").write_text(json.dumps(build_batch(), indent=2) + "\n", encoding="utf-8")
