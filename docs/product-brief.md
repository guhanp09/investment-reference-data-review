# Advisory catalog release brief

A reference data analyst needs to identify changes that are safe to send to an advisory platform, with enough evidence for a product lead to decide what gets released. A ticker can look right while the class, issuer or effective date is wrong. A product record carries the fund identity and attributes. A program placement separately represents whether that product is available on a particular shelf.

## Workflow and ownership

| Step | Owner | Acceptance criterion |
| --- | --- | --- |
| Intake and compare | Reference Data | Resolve registered fund identity at registrant, series and class level. One observation per configured source and case. |
| Review by product type | Vendor Operations | Check dated lifecycle and attributes required for that product. Surface conflicting expense ratios, missing terms and missing or stale observations. |
| Check advisory program | Advisory Product | Validate program and effective date independently of instrument identity, then record a specific owner for each exception. |
| Approve release | Release Reviewer | Independent reviewer matches the current evidence fingerprint. Same-person or outdated approvals stay outside the change file. |
| Reconcile the cut | Product Operations | Every proposal has a decision, an evidence digest and an approval outcome. The change file reconciles to published receipts. |

The fictional catalog maps ETF and mutual-fund classes, closed-end fund listings, market-linked note terms, retirement plan profiles and managed strategy records. A Personalized Managed Account (PMA) and a Unified Managed Account (UMA) are modeled as program assignments. The underlying fund or strategy and the program relationship can change on different schedules. Reviewers use different data for fund fees, note maturity and terms, plan codes, and strategy managers and benchmarks.

## Release decision

Start with two-source agreement, exact identity and independent approval. The baseline accepts matching ticker observations when the effective date has arrived. The governed workflow costs additional review time, especially if a legitimate feed is late. Use cause and case age to prioritise vendor follow-up. Future policy work should test whether designated authoritative fields can use one verified source with a second review and as-of rules.

## Proposed pilot

Run a read-only parallel cut with operations. Set the numerator and denominator before starting. Track the rate of materially incorrect changes among proposed releases reviewed by a qualified analyst, the age of unresolved exceptions, and approved changes as a share of scheduled changes. Review results by product type and source. Start rollout decisions with both coverage and quality. Ask operations and vendors to agree the change SLA, ownership and escalation for missing evidence before any production integration.

## Example vendor issue

Case 03 targets VTSAX with an effective date of 18 December. One mock row identifies Admiral Shares as C000007806, and the other supplies the sibling C000007805 under the same ticker and series. Preserve both snapshots and request the vendor record identifier, effective change notice, and corrected mapping. Reference Data replays the amended case, and a different reviewer rechecks the new evidence fingerprint before release.
