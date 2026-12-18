"""Generate an auditable release report, queryable SQLite copy and demo."""

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import sqlite3

from .fixtures import DATA
from .review import release, review

STATUSES = ("ready", "review", "blocked", "deferred")
LABELS = {
    "ready": "Ready for review",
    "review": "Needs evidence",
    "blocked": "Blocked",
    "deferred": "Deferred",
}
ACTIONS = {
    "AGREES": "Check the evidence version and record a second-person decision.",
    "FIELD_CONFLICT": "Request an effective-date and field-level confirmation from both feeds.",
    "IDENTITY_MISMATCH": "Ask for the registrant, series and class identifiers before reopening this item.",
    "STALE_FEED": "Request a fresh snapshot and replay the same proposal.",
    "MISSING_FEED": "Request the missing feed row and replay the proposal.",
    "DUPLICATE_FEED": "Ask the source to identify the authoritative row and resend.",
    "PROGRAM_SCOPE": "Confirm the eligible program with the advisory product owner.",
    "PROFILE_INVALID": "Request the required attribute using the product-type field list.",
    "LIFECYCLE_MISMATCH": "Check the announced effective date and the shelf record with Product Operations.",
    "FUTURE_SNAPSHOT": "Check the source cutoff and recover a snapshot valid at this cut.",
    "FUTURE_EFFECTIVE": "Queue the same proposal for a cut on or after its effective date.",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def report_for(batch, approvals):
    decisions = review(batch)
    changes, receipts = release(decisions, approvals)
    counts = Counter(row["status"] for row in decisions)
    taken_by_baseline = [row for row in decisions if row["ticker_only_accepts"]]
    return {
        "cut": batch["cut"],
        "counts": {status: counts[status] for status in STATUSES},
        "comparison": {
            "ticker_only_candidates": len(taken_by_baseline),
            "ticker_only_candidates_held_by_policy": sum(
                row["status"] != "ready" for row in taken_by_baseline
            ),
        },
        "decisions": decisions,
        "changes": changes,
        "receipts": receipts,
    }


def write_audit_database(path, report):
    temporary = path.with_suffix(".tmp.sqlite")
    if temporary.exists():
        temporary.unlink()
    with sqlite3.connect(temporary) as db:
        db.executescript("""
          CREATE TABLE decisions (
            case_id TEXT PRIMARY KEY,
            profile_id TEXT NOT NULL,
            product_type TEXT NOT NULL,
            program TEXT NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL,
            reason_code TEXT NOT NULL,
            owner TEXT NOT NULL,
            evidence_sha256 TEXT NOT NULL
          );
          CREATE TABLE release_receipts (
            case_id TEXT PRIMARY KEY REFERENCES decisions(case_id),
            outcome TEXT NOT NULL,
            maker TEXT NOT NULL,
            reviewer TEXT
          );
          CREATE VIEW queue_summary AS
            SELECT owner, status, COUNT(*) AS cases
            FROM decisions GROUP BY owner, status;
        """)
        db.executemany(
            "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    row["case_id"], row["request"]["profile_id"],
                    (row["profile"] or {}).get("product_type", "Unknown"),
                    row["request"]["program"], row["request"]["action"],
                    row["status"], row["reason_code"], row["owner"], row["evidence_sha256"]
                )
                for row in report["decisions"]
            ],
        )
        db.executemany(
            "INSERT INTO release_receipts VALUES (?, ?, ?, ?)",
            [(row["case_id"], row["decision"], row["maker"], row["reviewer"]) for row in report["receipts"]],
        )
    temporary.replace(path)


def demo_card(row, receipt):
    profile = row["profile"] or {}
    proposal = row["request"]
    identity_source = profile.get("identity_source", "")
    identity = " / ".join(
        profile.get("identity", {}).get(key, "") for key in ("registrant_cik", "series_id", "class_id")
    ).strip(" /") or proposal["profile_id"]
    official_link = (
        f'<p><a href="{escape(identity_source, quote=True)}">SEC filing and share-class identifiers</a></p>'
        if identity_source.startswith("https://www.sec.gov/Archives/") else ""
    )
    cards = []
    for observation in row["observations"]:
        items = [
            ("Observed on", observation["observed_on"]),
            *observation["identity"].items(),
            ("Lifecycle", observation["lifecycle"]),
            *observation["attributes"].items(),
        ]
        cards.append(
            f'<div><h3>{escape(observation["source"])}</h3><dl>'
            + "".join(f"<dt>{escape(key.replace('_', ' '))}</dt><dd>{escape(str(value))}</dd>" for key, value in items)
            + "</dl></div>"
        )
    return f"""
    <details data-status="{row['status']}">
      <summary><span>{escape(proposal['title'])}</span><b class="{row['status']}">{LABELS[row['status']]}</b></summary>
      <div class="detail">
        <p class="muted">{escape(profile.get('product_type', 'Unknown'))} · {escape(proposal['program'])} ·
          {escape(proposal['action'].capitalize())} · effective {escape(proposal['effective_on'])}</p>
        <p><strong>{escape(profile.get('name', proposal['profile_id']))}</strong><br><span class="hash">{escape(identity)}</span></p>
        <p>{escape(row['reason'])}</p>
        <p><strong>{escape(row['owner'])}</strong> · {escape(ACTIONS.get(row['reason_code'], 'Review the source evidence before reopening.'))}</p>
        {official_link}
        <div class="feeds">{''.join(cards)}</div>
        <p class="muted">Release decision · {escape(receipt['decision'].replace('_', ' '))}</p>
        <p class="hash">Evidence SHA-256 · {row['evidence_sha256']}</p>
      </div>
    </details>"""


def render_demo(report):
    template = (Path(__file__).parent / "demo-template.html").read_text(encoding="utf-8")
    receipts = {row["case_id"]: row for row in report["receipts"]}
    cards = "".join(demo_card(row, receipts[row["case_id"]]) for row in report["decisions"])
    totals = "".join(
        f'<li><strong>{report["counts"][key]}</strong><span>{label}</span></li>'
        for key, label in LABELS.items()
    )
    return (template.replace("{{CUT}}", escape(report["cut"]))
            .replace("{{CARDS}}", cards).replace("{{TOTALS}}", totals)
            .replace("{{PUBLISHED}}", str(len(report["changes"]))))


def write_outputs(report, out, demo_path=None):
    out.mkdir(parents=True, exist_ok=True)
    write_audit_database(out / "audit.sqlite", report)
    temporary = out / "review.tmp"
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(out / "review.json")
    if demo_path:
        demo_path.parent.mkdir(parents=True, exist_ok=True)
        demo_path.write_text(render_demo(report), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, default=DATA / "batch.json")
    parser.add_argument("--approvals", type=Path, default=DATA / "approvals.json")
    parser.add_argument("--out", type=Path, default=Path("build"))
    parser.add_argument("--demo", type=Path)
    args = parser.parse_args()
    report = report_for(read_json(args.batch), read_json(args.approvals))
    write_outputs(report, args.out, args.demo)
    print(json.dumps({
        "counts": report["counts"], "published": len(report["changes"]), **report["comparison"]
    }))


if __name__ == "__main__":
    main()
