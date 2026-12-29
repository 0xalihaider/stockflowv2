# Verification report

Date: 29 December 2026. The pages were written and checked against the code on this PC, which holds changes that are not yet committed.

!!! warning "This documentation is not finished in every detail"

    Read "Not verified" and "Still open" before you rely on a page for a go-live decision.

## How to read the labels

- **Verified**: run, or read in the code, as the page says.
- **Inferred**: worked out from the code, not run.
- **Not verified**: needs a server, a clean PC, a person or a printer.

Each guide ends with "Source and verification", which names the files it rests on.

## What was checked

| Area | Evidence |
| --- | --- |
| Demo training | `tools/docs_demo.py` entered the course through the real forms on a throwaway database: 65 figures, 0 wrong; Integrity Check 21 checks, no differences |
| Screen chapters | All 74 screens built offscreen; no box, column, button or tab name was missing. This proves names, not meanings |
| Permissions, fields, settings, sign-in, approvals | 813 tests passed, 99 skipped |
| Business process | 370 posting tests passed, 1 skipped |
| Offline and sync | 129 tests passed against a fake server |
| Reports, accounting, inventory | Examples run through the real functions; every report except Sales Tax, the default cards and all 21 integrity checks run on throwaway databases |
| Backup and restore | `--backup`, `--check-books`, `--restore` run from source in a temporary folder |

The full test suite was not run for this documentation work. Application code was not changed.

## Not verified

- Anything on a real server: sign-in, adding users, upload, approvals, server backup, nightly job, `supabase db push`. SQL was read, not run.
- Installer build, clean Windows PC, Linux, uninstall questions, restore on a second PC.
- Printing, and the look of most screens by eye.
- The demo course's PowerShell start and reset lines, as typed by a person.
- Opening Stock, manual ledger entry, Beam Transfer, Bana Issue, credit-limit override and payment authorization are not in the demo course.

## Still open in the documentation

- New guides are in English only. The Hinglish manual lacks the screen corrections listed in the [screen chapter audit](screen-chapter-audit.md).
- 534 database-mapping cells and some field cells in the screen chapters say "Needs Verification".
- Most screen chapter pictures show the older form layout. The client name in their menu was painted over with "DEMO FACTORY". The manual's title page still names the client.
- The field reference shows field keys. The on-screen labels are in the screen chapters.
- `tools/gen_docs.py` must not be run: it would overwrite the corrected manual.

## Suspected application defects

Found while documenting. None was fixed. "Confirmed" means the code was read a second time.

| Severity | Finding | Where | State |
| --- | --- | --- | --- |
| High | Sizing Input on an Opening Stock yarn lot fails with `TypeError`, even with the weight typed | `services/ops/sizing.py` line 61, `services/ops/opening.py` | Confirmed by reading; reproduced by the writer |
| High | First-month profit is overstated: Cost of goods sold stays 0.00 even after Lock month | `services/ops/finance.py`, `services/reports/cost.py` | Seen in the demo run |
| High | Pay Worker with a blank amount takes back the whole loan instead of one instalment | Pay Worker | Seen in the demo run |
| Medium | A sales return lowers sales but not cost of goods | reports | Seen on a throwaway database |
| Medium | Integrity check `moves_net` gives a false finding after Waste Disposal, Sell | `services/reconciliation.py` | Seen on a throwaway database |
| Medium | Printed and packed lots from woven cloth have no stored cost on the PC, so Stock Value omits them | stock reports | Seen on a throwaway database |
| Medium | A payment invoice from an inactive author cannot be approved in Sync Conflicts | `sf_approve_entry` | Read only |
| Medium | A role copied from Accountant sees Approve Payment, which the server refuses | roles | Read only |
| Low | Advances Outstanding shows 0.00 while part of a loan is open | `services/dashboard.py` | Seen in the demo run |
| Low | Sales Return saves an empty required Reason as "Other" | `services/ops/sales.py` | Seen in the demo run |
| Low | Beam Finished always uses today's date | `services/ops/weaving.py` | Seen in the demo run |
| Low | Cheque Status shows cheque number 0051 as `51.00` | cheque views | Seen in the demo run |
| Low | Lines of one entry come in random order in ledger and cash book | books | Seen in the demo run |
| Low | Payment Invoices and Send for Processing both number as `PI-` | `domain/settings.py`, `services/payment_auth.py` | Read only |
| Low | A failed photo upload shows its reason nowhere | sync | Read only |

## Older documents that disagree with the code

The guides follow the code. These files were not changed:

- `docs/plan/STATUS.md`: approvals, the approvals dashboard card, offline password limit, stock value, printable documents.
- `CLAUDE.md`: pull sync, image upload and Sync Conflicts exist; CI only builds the Windows installer; there is no repository layer; kg entry for yarn is not built.
- `README.md`, `docs/DEPLOYMENT.md`, `docs/ROLLBACK.md`, `supabase/README.md`: `supabase db push` flags, the test-installer command, the restore message, the removed CI job.
- `PERMISSIONS_REFERENCE.md`, `docs/PAYMENT_AUTHORIZATION.md`, `OFFLINE_SYNC_RULES.md`, `OPEN_QUESTIONS.md`: `lock_month`, self-approval, photo deletion, cost update at month lock.

## Source and verification

- Writer results of 29 December 2026, the [coverage matrix](coverage.md), and `docs-site/check.py`.
