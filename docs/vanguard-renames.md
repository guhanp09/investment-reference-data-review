# Which fund records should change on July 29?

**Recommendation for the catalog owner**

Update the fund and benchmark labels for **10 existing series covering 42 share classes**. Keep the other nine classes unchanged. Preserve the old names for search and historical statements. If an advisor searches for VTSAX under either name, the same Admiral share class should appear once, with its history intact.

This is an independent, AI-assisted retrospective using public filings. It proposes an advisory catalog decision. The separate [18-case simulation](evaluation.md) uses fictional feeds and approvals.

## The evidence

| Question | Finding | Product decision |
| --- | --- | --- |
| When should the new names appear? | Vanguard announced the change on April 29. Its prospectus supplement sets July 29, 2026 as the effective date. | Prepare aliases in advance. Switch the current label on the effective date and retain the earlier label for earlier dates. |
| Does the rename create new securities? | All 51 combinations of registrant, series and class ID appear on both sides of the comparison. The tickers and class labels also agree. | Preserve those keys. Require separate evidence for any new class or identifier change. |
| Which values can change? | The supplement lists ten fund names, ten corresponding ETF names and ten index labels. The objectives and strategies are unchanged. | Update the named fields, leave fees, eligibility and trading rules alone and send any other differences to review. |
| What might break? | A name-based match would miss the 42 renamed rows. A series-only match would group distinct classes together. | Match on all three SEC identifiers. Check tickers separately. Map a separate ETF display label for each renamed ETF class. |

[Inspect the 51-row comparison](rename_audit.csv) · [Comparison code](../refdata/renames.py) · [Acceptance tests](../tests/test_renames.py)

## A specific advisor search

Vanguard Total Stock Market Index Fund became Vanguard Morningstar Total Stock Market Index Fund. Series **S000002848** still contains six classes. Among them, **VTSAX** retains C000007806, **VTSMX** retains C000007805 and **VTI** retains C000007808. The ETF display name follows its own line in the notice. Aliases for the earlier fund name should resolve within the correct class. A search by the whole fund name may legitimately surface multiple classes.

The publicly indexed [Morningstar VTSAX strategy page](https://www.morningstar.com/funds/xnas/vtsax/strategy) and [VTSMX view](https://www.morningstar.com/funds/xnas/vtsmx/strategy) showed all six tickers under the renamed fund family. The VTSAX heading used the newer label while the strategy narrative still referenced CRSP. The filing names the index as Morningstar US Total Market Index from July 29. That difference warrants a question about the text’s effective date. It provides no evidence that the fund changed strategy, or that a licensed vendor feed was wrong. Public pages are mutable and may require JavaScript or access rights. This spot check used indexed public content on December 18, 2026.

**Follow-up for product operations**

Keep the approved name change separate from the prose review. Ask the data owner for the source document, as-of date, intended historical wording and next refresh for the strategy text. Record the field, source and effective date in the issue. Close after confirming historical intent or comparing refreshed text and checking the affected advisor views. This is a proposed handoff. No vendor was contacted.

## Rollout criteria

1. Reconcile all 51 keys, all ten notices and the two unchanged comparison series. Pause on a missing or repeated class, an unexpected ticker change or a name that lacks notice coverage.
2. Test July 28 and July 29. The first pass defers 42 updates. The second proposes 42 with nine retained on both dates. No subscriber account or entitlement should change.
3. Before production, test search, saved holdings, historical reporting and downstream data exports. Track duplicate instrument IDs, missing historical aliases and unresolved field exceptions by age. Any identity break should stop publication. A rollback would restore the prior version of the display mapping.

## Sources and boundaries

- [April 30 SEC filing headers](https://www.sec.gov/Archives/edgar/data/36405/000003640526000229/0000036405-26-000229-index-headers.html) provide the earlier names and keys in [april_classes.csv](../data/april_classes.csv).
- [Vanguard announcement](https://corporate.vanguard.com/content/corporatesite/us/en/corp/who-we-are/pressroom/press-release-vanguard-to-update-names-of-us-equity-index-funds-tracking-morningstar-indexes-042926.html) and the [July 29 prospectus supplement](https://www.sec.gov/Archives/edgar/data/36405/000003640526000386/f45788d1.htm) supply timing and the [rename mapping](../data/rename_notice.csv).
- [August 27 filing A](https://www.sec.gov/Archives/edgar/data/36405/000110465926102230/0001104659-26-102230-index-headers.html) and [filing B](https://www.sec.gov/Archives/edgar/data/36405/000110465926102240/0001104659-26-102240-index-headers.html) supply [august_classes.csv](../data/august_classes.csv). These reports cover a June period. Their later filing headers corroborate the new labels. The supplement establishes timing.
- The comparison uses extracted public facts. It can be rerun offline. It tests this event only and has no live feed, platform data, deployment or measured client outcome. The historical run uses later filings for verification, so it cannot demonstrate what a live system knew on July 29.
