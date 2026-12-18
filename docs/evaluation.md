# Reproducible evaluation

The 18 authored labels sit in **data/expectations.json**. The suite evaluates five product types plus managed strategies and covers correct adds, updates and removals as well as identity, coverage, freshness, field, program and timing errors. It also tests wrong actor, stale evidence, ordering, duplicate targets, and JSON and SQLite output parity.

| Release-cut result | Count |
| --- | ---: |
| Ready | 7 |
| Needs more evidence | 3 |
| Blocked | 7 |
| Deferred | 1 |
| Approved changes in the offline change file | 5 |

The ticker-only comparison approves a case for candidacy if any observation matches the catalog ticker and the change is effective by the cut. Of its 17 candidates, 10 require a hold under the authored control policy. This model comparison shows what the controls escalate on the fixture set. Vendor error rates, reviewer time savings, client risk and production performance require separate evaluation. The labels were authored for this implementation and are suitable for reproducible acceptance checks.

Five ready cases carry fresh approvals by a separate fixture reviewer. One ready case has the same maker and reviewer, and one has an approval fingerprint for different evidence. Both remain absent from the change file. The SQLite queue and the review JSON preserve the distinction between policy and approval outcomes.

To challenge the design, increase the freshness window, remove one source observation, or change a fee consistently across both observations. The last case stays ready after source agreement and requires a fresh approval. This demonstrates why the digest binds the approval to the specific review evidence and release cutoff.
