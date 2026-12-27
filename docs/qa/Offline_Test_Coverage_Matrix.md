# Offline test coverage

Date: 28-12-2026.

**Rig** (what "Runtime Verified" means below): the app's real services, `SyncWorker`, engine, download streams and
`SupabaseGateway` error handling, two local SQLite PCs, one real PostgreSQL with all server migrations. Only the HTTP
transport is replaced. It is **not** the Supabase project.

## All-module run

The repo's parity scenario (274 queued entries, **53 document types**, masters, settings, switches) was run twice:
uploading as it went, and **saved fully offline, restarted, uploaded together**. Both times: 0 refused, and every
stock, ledger, cash, bill, allocation, worker and gatepass line matched on the author PC, the server and a second PC
that downloaded from empty.

## By module

"Create" = saved offline and uploaded. "Edit/Cancel" = that action was also uploaded and accepted in the run.

| Module | Document types | Create | Edit synced | Cancel synced |
|---|---|---|---|---|
| Operations | bora_entry, yarn_return, sizing_input, sizing_output, direct_beam, client_beams, beam_loading, beam_transfer, bana_issue, beam_finish, production, doffing, loom_state, job_order, client_yarn_return | All | Most; not sizing_input, direct_beam, client_beams, beam_loading, beam_transfer, beam_finish, loom_state, client_yarn_return | Most; not sizing_output, client_beams, beam_loading, production, doffing, loom_state, job_order |
| Processing | process_issue, process_receipt, inhouse_packing | All | All | All |
| Inventory | stock_adjustment, use_change, than_tool, unpack, waste_disposal, waste_sale, opening_* (5) | All | stock_adjustment, than_tool, waste_sale | than_tool, unpack, waste_disposal, waste_sale |
| Sales | sales_invoice, dispatch_gatepass, sales_return, job_work_delivery, other_sale, gate_left | All | sales_invoice, other_sale | All |
| Finance | payment, receipt, purchase_bill, debit_note, expense, account_transfer, cheque_status, ledger_entry, cash_closing, month_lock | All | payment, receipt, purchase_bill, debit_note, expense, account_transfer | All except month_lock |
| Payroll | attendance, advance, advance_write_off, earning_adjustment, salary_sheet, contract_sheet, pay_worker, final_settlement | All | None | advance, pay_worker |
| Masters | party, quality, loom, employee, account and the others | All | Party conflict tested | Not applicable (deactivate only) |

"Not synced in the run" is **Not Tested** through sync, not "unsupported". Some types cannot be edited by design.

| Area | Offline behaviour | Status |
|---|---|---|
| Reports, lists, Detail Views | Read the local database; show what this PC has | Source Code Verified, unit tests |
| Sign-in | Offline only after an online sign-in on that PC, for a limited number of days | Unit tests; not tried in the installed app |
| User administration, password change, server audit log, server Integrity Check | Online only | Source Code Verified |
| Photos and PDFs | Queued, uploaded after the entry | Unit tests; **not tested** against Storage |
| Approvals | Decision queued offline | Unit tests only |

## Scenarios

| Scenario | Result | Status |
|---|---|---|
| Offline create, restart, reconnect | Uploaded once, Synced | Runtime Verified |
| Server commits, reply lost | Retried, `duplicate`, one copy | Runtime Verified |
| App dies after commit, before local mark | One copy | Runtime Verified |
| Process killed while saving, 8 times | Every acknowledged entry on disk with its queue row; database ok; books agree | Local Database Verified |
| Second PC downloads from empty | Identical | Runtime Verified |
| Same master edited on two PCs | Second is `conflict`; server copy kept beside it | Runtime Verified |
| Edit on A, cancel on B | B's cancel `conflict`; balances agree | Runtime Verified |
| Same lot, loom or entry number on two PCs | Second `rejected`; downloads continue | Runtime Verified |
| Same bill paid on two PCs | Second `rejected` | Runtime Verified |
| Cancel a purchase whose yarn another PC used | `rejected` | Runtime Verified |
| Two stock counts of one lot on two PCs | Both accepted; **second PC's stock wrong** (SYNC-02) | Known Defect, now flagged |
| One supplier advance used on two PCs | Both accepted; **second PC's allocation wrong** (SYNC-03) | Known Defect, now flagged |
| Sign-in expires with entries waiting | Kept; uploads after sign-in | Runtime Verified (simulated) |
| Database unavailable (`PGRST000`-`003`) | Was marked rejected; now retried (SYNC-01) | Fixed, Runtime Verified |
| Other server errors (`XX000`, `PGRST202`, `42501`) | Marked rejected | Known Defect / by design |
| Parent refused | Child stays waiting; neither reaches the server | Runtime Verified |
| 450 entries queued | 3 runs of up to 200; identical | Runtime Verified |
| One download function fails | All later downloads stop (SYNC-07) | Known Defect |

## Not tested

Uploading to the development project; photo upload to Storage; a real network cut in the installed app; offline
sign-in in the installed app; Manager, Accountant and Viewer sync with hidden fields; two real Windows PCs; months of
data; disk full.
