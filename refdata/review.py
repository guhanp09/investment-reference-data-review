"""Review one dated release cut and produce an approval-gated change file."""

from collections import Counter
from datetime import date
from hashlib import sha256
import json

REQUIRED = {
    "Mutual fund": ("expense_bps",),
    "ETF": ("expense_bps",),
    "Closed-end fund": ("expense_bps",),
    "Market-linked investment": ("terms_id", "maturity_on"),
    "Retirement product": ("plan_code", "expense_bps"),
    "Managed strategy": ("manager_code", "benchmark"),
}

REASONS = {
    "AGREES": "Both sources support the requested change. A second person must approve release.",
    "UNKNOWN_PROFILE": "The catalog has no verified identity for this reference.",
    "DUPLICATE_TARGET": "More than one change targets the same profile and program in this cut.",
    "IDENTITY_MISMATCH": "A source supplied a different immutable fund or share-class identity.",
    "PROFILE_INVALID": "A source is missing a required field or supplies an invalid value.",
    "TICKER_CHANGE": "The immutable identity agrees. Verify the revised display ticker before release.",
    "FIELD_CONFLICT": "The sources disagree on lifecycle or a required attribute.",
    "STALE_FEED": "At least one observation is older than the configured freshness window.",
    "MISSING_FEED": "The release requires exactly one observation from each configured source.",
    "DUPLICATE_FEED": "A configured source supplied more than one observation for this change.",
    "UNEXPECTED_FEED": "A source outside the configured feed list supplied an observation.",
    "FUTURE_SNAPSHOT": "A source observation is dated after the release cut.",
    "FUTURE_EFFECTIVE": "The proposed effective date has not arrived.",
    "PROGRAM_SCOPE": "The catalog policy does not allow this product in the requested program.",
    "LIFECYCLE_MISMATCH": "The existing listing or source lifecycle does not support this action.",
    "INVALID_DATE": "An effective date or source timestamp could not be parsed as YYYY-MM-DD.",
}

OWNERS = {
    "UNKNOWN_PROFILE": "Reference Data",
    "DUPLICATE_TARGET": "Product Operations",
    "IDENTITY_MISMATCH": "Reference Data",
    "PROFILE_INVALID": "Vendor Operations",
    "TICKER_CHANGE": "Reference Data",
    "FIELD_CONFLICT": "Vendor Operations",
    "STALE_FEED": "Vendor Operations",
    "MISSING_FEED": "Vendor Operations",
    "DUPLICATE_FEED": "Vendor Operations",
    "UNEXPECTED_FEED": "Vendor Operations",
    "FUTURE_SNAPSHOT": "Vendor Operations",
    "FUTURE_EFFECTIVE": "Product Operations",
    "PROGRAM_SCOPE": "Advisory Product",
    "LIFECYCLE_MISMATCH": "Advisory Product",
    "INVALID_DATE": "Product Operations",
    "AGREES": "Release Reviewer",
}


def fingerprint(payload):
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256(canonical.encode("utf-8")).hexdigest()


def valid_attributes(product_type, attributes, cut, action):
    for key in REQUIRED[product_type]:
        value = attributes.get(key)
        if key == "expense_bps":
            if type(value) is not int or not 0 <= value <= 10_000:
                return False
        elif key == "maturity_on":
            try:
                maturity = date.fromisoformat(value)
                if maturity.isoformat() != value or (action != "remove" and maturity <= cut):
                    return False
            except (TypeError, ValueError):
                return False
        elif not isinstance(value, str) or not value.strip():
            return False
    return True


def iso_date(text):
    value = date.fromisoformat(text)
    if value.isoformat() != text:
        raise ValueError("Expected YYYY-MM-DD")
    return value


def gate(proposal, profile, rows, cut, sources, max_age_days, duplicate_target):
    if profile is None:
        return "blocked", "UNKNOWN_PROFILE"
    if duplicate_target:
        return "blocked", "DUPLICATE_TARGET"
    program = proposal["program"]
    if program not in profile["eligible_programs"]:
        return "blocked", "PROGRAM_SCOPE"

    action = proposal["action"]
    exists = program in profile["listed_programs"]
    if action not in {"add", "update", "remove"} or exists == (action == "add"):
        return "blocked", "LIFECYCLE_MISMATCH"

    counts = Counter(row["source"] for row in rows)
    if set(counts) - sources:
        return "blocked", "UNEXPECTED_FEED"
    if any(count > 1 for count in counts.values()):
        return "blocked", "DUPLICATE_FEED"
    if set(counts) != sources:
        return "review", "MISSING_FEED"

    identity = profile["identity"]
    immutable_keys = set(identity) - {"ticker"}
    if any(any(row["identity"].get(key) != identity[key] for key in immutable_keys) for row in rows):
        return "blocked", "IDENTITY_MISMATCH"

    try:
        effective = iso_date(proposal["effective_on"])
        observed = [iso_date(row["observed_on"]) for row in rows]
    except (TypeError, ValueError):
        return "blocked", "INVALID_DATE"
    if any(day > cut for day in observed):
        return "blocked", "FUTURE_SNAPSHOT"
    if any((cut - day).days > max_age_days for day in observed):
        return "review", "STALE_FEED"
    if any(row["identity"].get("ticker") != identity["ticker"] for row in rows):
        return "review", "TICKER_CHANGE"

    kind = profile["product_type"]
    if any(not valid_attributes(kind, row["attributes"], cut, action) for row in rows):
        return "blocked", "PROFILE_INVALID"
    signatures = {
        (row["lifecycle"], *(row["attributes"][key] for key in REQUIRED[kind])) for row in rows
    }
    if len(signatures) != 1:
        return "review", "FIELD_CONFLICT"
    lifecycle = "retired" if action == "remove" else "active"
    if any(row["lifecycle"] != lifecycle for row in rows):
        return "blocked", "LIFECYCLE_MISMATCH"
    if effective > cut:
        return "deferred", "FUTURE_EFFECTIVE"
    return "ready", "AGREES"


def review(batch):
    cut = iso_date(batch["cut"])
    configured_sources = batch["sources"]
    sources = set(configured_sources)
    if len(sources) != len(configured_sources) or len(sources) < 2:
        raise ValueError("Configure at least two distinct sources.")
    max_age_days = batch["max_age_days"]
    if type(max_age_days) is not int or max_age_days < 0:
        raise ValueError("Set a nonnegative freshness window in days.")
    proposals = batch["proposals"]
    case_ids = {proposal["case_id"] for proposal in proposals}
    if len(case_ids) != len(proposals) or set(batch["observations"]) - case_ids:
        raise ValueError("Case IDs must be unique and observations must reference a proposal.")
    targets = Counter((proposal["profile_id"], proposal["program"]) for proposal in proposals)
    results = []
    for proposal in proposals:
        case_id = proposal["case_id"]
        key = proposal["profile_id"], proposal["program"]
        profile = batch["catalog"].get(proposal["profile_id"])
        rows = sorted(
            batch["observations"].get(case_id, []), key=lambda row: (row["source"], fingerprint(row))
        )
        status, code = gate(proposal, profile, rows, cut, sources, max_age_days, targets[key] > 1)
        material = {
            "cut": batch["cut"], "max_age_days": max_age_days, "sources": sorted(sources),
            "request": proposal, "profile": profile, "observations": rows,
        }
        results.append({
            **material, "case_id": case_id, "status": status, "reason_code": code,
            "reason": REASONS[code], "owner": OWNERS[code], "evidence_sha256": fingerprint(material),
            "ticker_only_accepts": bool(profile and rows and
                any(row["identity"].get("ticker") == profile["identity"]["ticker"] for row in rows)
                and proposal["effective_on"] <= batch["cut"]),
        })
    return results


def release(results, approvals):
    published = []
    receipt = []
    approvals_by_case = {approval["case_id"]: approval for approval in approvals}
    if len(approvals_by_case) != len(approvals):
        raise ValueError("Duplicate approvals for the same case.")
    if set(approvals_by_case) - {result["case_id"] for result in results}:
        raise ValueError("An approval references an unknown case.")

    for row in results:
        request = row["request"]
        approval = approvals_by_case.get(row["case_id"], {})
        approver = approval.get("reviewer")
        if row["status"] != "ready":
            outcome = "evaluation_hold"
        elif not isinstance(approver, str) or not approver.strip():
            outcome = "approval_required"
        elif approver.strip().casefold() == request["maker"].strip().casefold():
            outcome = "independent_reviewer_required"
        elif approval.get("evidence_sha256") != row["evidence_sha256"]:
            outcome = "approval_evidence_changed"
        else:
            outcome = "published"
            published.append({
                "case_id": row["case_id"], "program": request["program"], "action": request["action"],
                "effective_on": request["effective_on"], "profile_id": request["profile_id"],
                "identity": row["profile"]["identity"], "attributes": row["observations"][0]["attributes"],
                "evidence_sha256": row["evidence_sha256"], "reviewed_by": approver,
            })
        receipt.append({
            "case_id": row["case_id"], "decision": outcome, "reason_code": row["reason_code"],
            "maker": request["maker"], "reviewer": approver,
            "evidence_sha256": row["evidence_sha256"],
        })
    return published, receipt
