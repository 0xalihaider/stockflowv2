# Payment authorization, username sign-in, WebP

Added 2026-12-28. Not in PRD v3: see PD-100 in `OPEN_QUESTIONS.md`.

## Audit

| Area | Found |
| --- | --- |
| Sign-in | `services/auth_service.py`, `infrastructure/supabase_gateway.py`. A name without `@` goes to the `name-sign-in` Edge Function, so the PC never learns the email. No OS-specific code in this path. |
| Payments | Entry types `payment`, `expense`, `advance`, `pay_worker`, `final_settlement`, posted through `services/ops/service.py` and `sf_save_document`. |
| Images | Already one service, `infrastructure/images.py`: WebP quality 80, longest side 1600 px, PDF kept. Only the factory logo was stored as PNG. |
| Uploads | Queued in `attachment`, uploaded by `sync/uploads.py`. The app could not download a file. |
| Approvals | `services/approvals.py` posts a pending entry on approval. It does not separate approval from payment, so it was not reused. |

### Username sign-in on Linux and Windows

The cause of any difference is **not confirmed**: no Windows PC was available. Check on the failing PC:

1. The server address and publishable key (`stockflow --paths`, then `config.toml`; a release build ships `release.toml`).
2. `name-sign-in` is deployed with `--no-verify-jwt`. Without it the app used to say "Wrong user name or password"; it now says name sign-in is not set up.
3. The user has a `user_name` in `public.app_user`.
4. A Windows system proxy: the HTTP client reads it, and it can block the function URL.

## Workflow

```
Save --> Pending Verification   (or Draft, kept with the preparer)
Pending Verification --print--> Awaiting Signed Invoice --upload and submit--> Awaiting Approval
Awaiting Approval --approve signed invoice--> Approved (Owner Signature)
Pending Verification, Awaiting Signed Invoice, Awaiting Approval --Approve Payment--> Approved (Direct Digital Approval)
any of those three --reject--> Rejected --new signed copy--> Awaiting Approval
Awaiting Approval --request new copy--> Awaiting Signed Invoice
Approved --matching payment entry saved--> Paid --entry cancelled--> Approved
Any state but Paid --cancel with reason--> Cancelled
```

* Turn on **Feature Control > Payment authorization**. It is off by default, and nothing is enforced until then.
* Decisions need internet. Nothing is shown as approved before the server says so.
* Both approvals need the Payment Approval permission. An accountant, or a role copied from Accountant, cannot
  approve directly or decide their own invoice. Anyone else with the permission may approve their own.
* An approved invoice cannot be edited. To change anything, cancel it and make a new one.
* No emergency override exists.

## Where money leaves the company

| Entry | Gated | Invoice category and match |
| --- | --- | --- |
| Make Payment (all parties: yarn, cloth, sizing, processing, packing, job work, contractors, transporters) | Yes | Supplier payment, Contractor payment or Other; same party |
| Paid Now on a purchase or other entry (makes a payment) | Yes | as Make Payment |
| Daily Expenses paid from an account | Yes | Expense or Reimbursement; amount only |
| Advances and Loans | Yes | Advance; same employee |
| Pay Worker, Final Settlement (amount paid above 0) | Yes | Salary; same employee |
| Sales Return with a refund | Yes | Refund; same party |
| Expense on credit | No | the later Make Payment is gated |
| Cheque status | No | it executes an already gated payment |
| Account transfer, cash closing | No | money stays in the company |
| Receive Payment and every receipt | No | money coming in |

## Permissions (defaults)

| Right | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Payment Invoices | view, add, edit, cancel | view, add | view, add, edit | none |
| Payment Approval (edit = decide) | view, decide | none | none | none |

Employee invoices also need View Salaries, except for the preparer. Nobody but the Owner decides an invoice they prepared.

## Migrations (not applied anywhere)

* Local `0057_payment_invoice.sql` runs at app start, after the automatic backup.
* Local `0058_approval_method.sql`.
* Server `20270197000000_payment_authorization.sql`, then `20270198000000_pounds_messages.sql`, after 20270193 to
  20270196. 20270197 was changed in place on 2026-12-28; it must not have been applied anywhere before that.

Before applying to the development project: back up with `tools/server_backup.sh`; check the pending list with `supabase db push --dry-run`; run `tools/test_server_sql.sh`. Then `supabase db push`. Apply the server migration before installing the new app build.

## Known limits

* Salary and Contract Pay Sheets move no money; their payment goes through Pay Worker.
* Two offline PCs can use one approval; the server refuses the second, which lands in Sync Conflicts.
* Field Visibility rules do not apply to invoices.
* The approval screen is under Finance, not a dashboard card.
* "View signed copy" opens the file in the system viewer; save a copy from there.
* The uploaded evidence is the WebP copy. The original file is kept only on the PC that attached it
  (`attachments/originals`).
* Screens and printing have not been checked by eye, and nothing was run on Windows.
