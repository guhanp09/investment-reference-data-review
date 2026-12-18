# Investment Reference Data Review

An independent, AI-assisted work sample for reviewing changes to an advisory product catalog. The reviewer can follow each proposal from source evidence through exception routing and a second-person approval.

**[Open the review queue](https://guhanp09.github.io/investment-reference-data-review/)** · [Product brief](docs/product-brief.md) · [Evaluation](docs/evaluation.md) · [Data provenance](docs/data-provenance.md)

## A real fund rename

[Read the Vanguard change decision](docs/vanguard-renames.md) · [Inspect all 51 class records](docs/rename_audit.csv)

On July 29, 2026, ten Vanguard funds changed names. Comparing SEC headers before and after the event shows 42 share classes attached to the renamed series and nine unaffected classes. The decision memo separates aliases, benchmark text and class identity. It includes a manual check against a public Morningstar profile.

## What the simulated replay shows

| Check | Reproduced result |
| --- | ---: |
| Authored release scenarios | 18 |
| Decisions matching the written expectations | 18 |
| Ready for a second-person review | 7 |
| Needs evidence / blocked / deferred | 3 / 7 / 1 |
| Released in the simulated change file | 5 |
| Accepted by ticker-only matching that the policy held | 10 of 17 |

Open the sibling-share-class case first. Both feeds present VTSAX, yet one sends the SEC class ID for VTSMX. The release stays blocked and the case shows both identifiers. Then open the managed-account case where the inputs agree but the approval names a different version of the evidence. It stays out of the change file.

The simulation uses **10 public fund identities from three SEC series** and **synthetic** feed rows, fees, dates, program rules and approvals. The fixtures cover mutual funds, ETFs, closed-end funds, market-linked investments, retirement products and managed strategies. The PMA and UMA program rules illustrate a fictional catalog policy. The source and test data are included.

## Run locally

Use Python 3.10 or newer. The application uses the standard library.

    python3 -m unittest discover -s tests -v
    python3 -m refdata.run --out build --demo build/index.html
    python3 -m refdata.renames --out build/rename_audit.csv
    python3 -m refdata.renames --as-of 2026-07-28 --out build/before_rename.csv

The first rename run should produce 42 updates and nine unchanged rows. The earlier date should defer all 42 updates. The two CSVs use only the stored SEC facts, with no network calls. See the [source trail and limits](docs/vanguard-renames.md#sources-and-boundaries).

Open **build/index.html** in a browser. The report in **build/review.json** contains decisions, sources, approval receipts and the simulated change file. **build/audit.sqlite** exposes the same outcome in tables and a **queue_summary** view. You can also inspect the SQLite copy with Python.

    python3 -c 'import sqlite3; db = sqlite3.connect("build/audit.sqlite"); print(*db.execute("select * from queue_summary order by owner, status"), sep="\n")'

The CLI accepts separate batch and approval files. **data/batch.json** can be regenerated with **python3 -m refdata.fixtures**. Changing any part of a ready case's evidence invalidates the previous approval unless it is recorded against the new digest.

## Scope

The release is an offline proposal and change-file replay. Production rollout would require vendor entitlements and feed contracts, institutional identity mapping, authenticated reviewer roles, signed or server-side approval records, current product rules, a scheduled release system and testing with advisory operations. Deployment metrics and live vendor experience are outside this sample's evidence.

The implementation and documentation were created with substantial AI assistance. The repository includes the experiment definition and fixture assumptions so a reviewer can rerun and question the result.
