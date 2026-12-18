"""Reconcile the specific July 2026 Vanguard name change, without live requests."""

import argparse
import csv
from collections import Counter
from datetime import date
from pathlib import Path

from .fixtures import DATA

BEFORE = "0000036405-26-000229"
AFTER = {"0001104659-26-102230", "0001104659-26-102240"}
EFFECTIVE = date(2026, 7, 29)


def read_rows(filename):
    with (DATA / filename).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def index_classes(rows, sources):
    """The composite key survives a display-name change. Never guess a missing ID."""
    result, names = {}, {}
    for row in rows:
        key = tuple(row[k] for k in ("registrant_cik", "series_id", "class_id"))
        if not all(key) or not row["ticker"] or not row["class_name"] or not row["series_name"]:
            raise ValueError(f"Incomplete identity for {key}")
        if row["accession"] not in sources or key[0] != "0000036405":
            raise ValueError(f"Unexpected filing or registrant for {key}")
        if key in result:
            raise ValueError(f"Duplicate class {key}")
        if names.setdefault(key[:2], row["series_name"]) != row["series_name"]:
            raise ValueError(f"Multiple names for series {key[1]}")
        result[key] = row
    if not result:
        raise ValueError("Empty class snapshot")
    return result


def compare(before, after, notices, as_of):
    """Produce a proposed label diff. Unexpected changes stop this rename-only batch."""
    left = index_classes(before, {BEFORE})
    right = index_classes(after, AFTER)
    if left.keys() != right.keys():
        raise ValueError(f"Unmatched classes {sorted(left.keys() ^ right.keys())}")
    by_name = {}
    for notice in notices:
        if date.fromisoformat(notice["effective_on"]) != EFFECTIVE or not all(notice.values()):
            raise ValueError("Incomplete notice or unexpected effective date")
        old = notice["old_series"]
        if old in by_name or notice["new_series"] == old:
            raise ValueError(f"Ambiguous notice for {old}")
        by_name[old] = notice
    rows, seen = [], set()
    for key, old in sorted(left.items()):
        new = right[key]
        if any(old[k] != new[k] for k in ("class_name", "ticker")):
            raise ValueError(f"Ticker or class label changed for {key}")
        change = by_name.get(old["series_name"])
        expected = change["new_series"] if change else old["series_name"]
        if expected != new["series_name"]:
            raise ValueError(f"Series name inconsistent with notice for {key}")
        if change:
            seen.add(old["series_name"])
        disposition = ("update" if as_of >= EFFECTIVE else "defer") if change else "retain"
        rows.append({
            "registrant_cik": key[0], "series_id": key[1], "class_id": key[2],
            "ticker": old["ticker"], "class_name": old["class_name"],
            "disposition": disposition, "old_series": old["series_name"],
            "new_series": new["series_name"],
            "effective_on": change["effective_on"] if change else "",
            "old_index": change["old_index"] if change else "",
            "new_index": change["new_index"] if change else "",
            "etf_display": change["etf_display"] if change and old["class_name"] == "ETF Shares" else "",
            "before_source": old["accession"], "after_source": new["accession"],
        })
    if seen != by_name.keys():
        raise ValueError("Notice without a corresponding series")
    return rows


def run(as_of):
    return compare(read_rows("april_classes.csv"), read_rows("august_classes.csv"),
                   read_rows("rename_notice.csv"), as_of)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, default=EFFECTIVE)
    parser.add_argument("--out", type=Path, default=Path("build/rename_audit.csv"))
    args = parser.parse_args()
    rows = run(args.as_of)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Series: {len({row['series_id'] for row in rows})}, classes: {len(rows)}")
    print(dict(Counter(row["disposition"] for row in rows)))


if __name__ == "__main__":
    main()
