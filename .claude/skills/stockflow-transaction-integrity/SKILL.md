---
name: stockflow-transaction-integrity
description: Atomic posting, idempotency, reversals and invariants for StockFlow's four books (stock movements, party ledger, cash/bank, worker ledger). Use when writing or reviewing any save, edit, cancel, payment, allocation, cheque status change, contract earning, earning adjustment, advance, pay worker, stock check or posting function.
---

# StockFlow Transaction Integrity

Every Save in StockFlow can touch four books at once: **stock movements**, the **party ledger**, the **cash and bank book** and, since PRD v3, the **Worker Ledger (khata)** (PRD Part 3 §3.4). This skill makes sure a Save either writes everything it should or nothing, never twice, never leaves stock negative, and can be edited or cancelled without breaking the history.

## When to use

- Implementing or reviewing a posting service or PostgreSQL/SQLite function for any document: Bora Entry, Yarn Purchase Return, Sizing Input/Output, Direct Beam Receipt, Beam Loading / Transfer / Finished, Daily Production, Bana Issue, Doffing (with contract earnings), Send / Receive Processing, In-house Packing, Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock, Sales Invoice, Dispatch Gatepass, Sales Return, Job Work Delivery, Other Sale, Purchase Bill, debit note, Make/Receive Payment, cheque status, Account Transfer, Daily Expense, Salary Sheet, Contract Pay Sheet, Advance/Loan, Earning Adjustment, Pay Worker, manual ledger entry, Lock Month.
- Any edit, cancel or reversal flow.
- Any "Paid Now" / "Received Now" shortcut.
- Any duplicate-save bug, double payment, wrong balance or negative stock report.
- Concurrency: two users or two devices saving against the same lot, beam, than, bill or account.

Do not use for: UI layout (desktop-architect), RLS policy authoring (security-engineer), queue mechanics (offline-sync). Those must still obey this skill's invariants.

## Required reading

1. `INVENTORY_RULES.md` (INV-, movements per document, identities INV-R1..R9) and PRD v3 Part 18 (the Integrity Check equations, incl. processing, dispatch and worker balances).
2. `FINANCIAL_RULES.md` (FIN-, sign convention, allocation, cheques, FIN-E rules).
3. `references/document-effects-matrix.md`: the exact effects of each v3 document and of its reversal, with retired v2 rows marked.
4. `references/posting-patterns.md`: transaction, locking, idempotency and numbering patterns for PostgreSQL and SQLite.
5. `references/edit-cancel-reversal.md`: how edits, cancels and locked months work.
6. `stockflow-domain-expert` for any quantity or amount formula.
7. `BUSINESS_RULES.md` (per-screen blocks BR-20..BR-55), `PERMISSIONS_REFERENCE.md` (who may edit or cancel, PERM-05/06) and `OFFLINE_SYNC_RULES.md` (idempotent resend, SYNC-03/06).

## Mandatory rules

1. **One document = one transaction.** Header, lines, stock movements, ledger lines, allocations, cash/bank lines, worker ledger lines, gatepass, status changes, approval request, audit entry and outbox row commit together or not at all (INV-E1, FIN-E1, SYNC-01).
2. **Server-side posting.** On Supabase, each document posts through one PostgreSQL function (RPC). The client never inserts movements or ledger lines directly. The project brief's multi-request `create_purchase` pattern must not be used for production data.
3. **Append-only books.** No UPDATE or DELETE on movements, ledger lines, cash lines, worker ledger lines, allocations or audit rows. Corrections are reversing rows (INV-E3, FIN-E2). A contract earning is never edited: changes after posting are earning adjustments (CC-17, CC-20).
4. **Never delete entries** (BR-06). Edit = reverse old effects + write new effects, both versions audited. Cancel = reverse all effects, status Cancelled, reason required.
5. **Idempotency key on every document** (`client_doc_id` UUID created when the form opens; UNIQUE on the server). A repeated submit returns the first result (FIN-E6, SYNC-03). Disable the Save button while posting, but do not rely on it.
6. **Check-then-write inside the transaction under lock.** Negative-stock checks (INV-05), duplicate checks (lot no., beam no., loom/date/shift, than already sold), allocation ≤ balance, and credit checks run inside the posting transaction after locking the rows they read (INV-E2, FIN-E5).
7. **Derived numbers are derived.** Stock balances, bill Paid/Balance/Status, party balances, account balances are computed from the books or kept as same-transaction projections that can be rebuilt (INV-E4, FIN-E4). Never accept them from the client payload.
8. **Sign convention is fixed** (FINANCIAL_RULES §2). Debit = they owe us more / we paid them. Credit = we owe them more / they paid us.
9. **Paid Now / Received Now create real payment/receipt documents** inside the same transaction, allocated to the new bill/invoice (FIN-11).
10. **Cheques move money only on Cleared**; Bounced reverses the ledger effect (FIN-12). Each status change is its own dated record.
11. **Locked months reject writes in the database** (FIN-E8, BR-11).
12. **Exact decimals** for all quantities and money (INV-E5, FIN-E3).
13. **Owner segregation** is checked in the posting function (INV-04), not only in dropdowns.
14. **Worker balance is derived** (F-41): Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions; never stored as a typed number. Advances are recovered oldest first and are never an expense.
15. **Sold is not dispatched.** A Sales Invoice moves items to Sold awaiting dispatch; only the Dispatch Gatepass (or the switch-off / buyer-collects path) marks them dispatched (CC-40, F-49).
16. **Postings come from the core**, not from screens or feature packages, so a switched-off feature never leaves a book unbalanced (PRD Part 4 §4.3). Approval-pending documents (large expense, large advance, over-receipt, credit override) move no money or stock until approved (CC-71).
17. **Retired v2 postings** (gatepass at Bora / Sizing / Sale save, Waste Sale, production wages) stay behind a switch; existing documents keep their effects and remain cancellable (ADR-0004).

## Procedure: implementing a posting function

1. Look up the document in `references/document-effects-matrix.md`; list every row it must write and every check (block vs warn) from the PRD.
2. Define the payload: header, lines, `client_doc_id`, user-chosen business date. Exclude every derived value.
3. Start the transaction (`BEGIN` in a plpgsql function; `BEGIN IMMEDIATE` in SQLite).
4. Idempotency: `INSERT … ON CONFLICT (client_doc_id) DO NOTHING RETURNING id`; if nothing returned, return the existing document result and stop.
5. Permission check from `auth.uid()` (security skill) and month-lock check for the business date.
6. Lock rows in a fixed order to avoid deadlocks: party → account → lots/beams/thans sorted by id → bills sorted by id.
7. Run blocking checks against locked data; collect warnings separately (warnings never block; Save-anyway requires explicit user confirmation recorded in the payload).
8. Allocate the document number from the series in the same transaction (or per EQ-02 when offline).
9. Insert header, lines, movements, ledger lines, allocations, cash lines, worker ledger lines, gatepass, status transitions, approval request, audit row.
10. Verify the document's own invariants before commit (e.g. Sizing Output: sent = in beams + returned + wastage; payment: allocated + advance = amount; doffing: earnings = meters × rate with shares totalling 100%; processing close: sent = all buckets + loss). Raise on failure.
11. Commit; return the server id, number, warnings and the new derived balances for display.
12. Write tests: happy path, each block, each warning, duplicate submit, concurrent submit, cancel, edit, locked month (QA skill).

## Procedure: reviewing a change

Ask, in order: Is it one transaction? Is there an idempotency key? Are checks inside the lock? Are books append-only? Does cancel net to zero? Are derived values recomputed server-side? Is Owner checked? Are decimals exact? Does the audit row exist? Any "no" blocks the change.

## Validation checklist

- [ ] Killing the process at any statement leaves either the full document or nothing.
- [ ] Submitting the same payload twice yields one document.
- [ ] Two concurrent sales of the same than: exactly one succeeds.
- [ ] Two concurrent payments against one bill cannot make Paid > Total.
- [ ] Bana issue that would make a lot negative is blocked even when the UI check was bypassed.
- [ ] Cancel nets every book to zero for that document; edit nets to the new version.
- [ ] Party ledger, bill allocations and cash book agree after every test (FIN-E4).
- [ ] Worker ledger balance equals F-41 and every advance is recovered, outstanding or written off.
- [ ] A paid than edited or cancelled writes an earning adjustment, never touches the payment.
- [ ] Audit row present for create/edit/cancel/override/adjustment, with reason where required.

## Failure prevention

| Anti-pattern | Why it fails | Do instead |
| --- | --- | --- |
| Several `table().insert()` calls from Python | network drop leaves half a document | one RPC per document |
| `SELECT balance` then insert, no lock | two users both pass the check | lock, then check, in one transaction |
| `UPDATE stock SET qty = qty - x` as the truth | stock becomes typed | movements are truth; projection only |
| Deleting a wrong payment | history and cash book break | cancel with reversal |
| Storing `bill.paid` from the client | drift | derive from allocations |
| Retrying a timed-out save without a key | duplicate bill | idempotency key |
| Float arithmetic | 0.1 + 0.2 errors in ledgers | Decimal / numeric |
| Updating an earning after the pay sheet | paid amount no longer matches the ledger | earning adjustment line (CC-20) |
| Removing stock at invoice save | goods "vanish" before they leave the gate | Sold awaiting dispatch until the gatepass (CC-40) |
| Posting from a feature screen | switch-off leaves orphan effects | core posting helpers only |

## Definition of Done

- Posting function exists per document, is atomic, idempotent, locked, append-only, audited and permission-checked; reversal path exists; invariants and concurrency tests pass; no PRD rule or open question was changed.

## PRD references

PRD v3: Part 3 §3.4 (four books), Part 4 §4.3 (switch off-behaviour), §4.6 (never deleted), Part 6 (After Submit and Checks of §2.1–2.10), Part 7 §3.1–3.4, Part 8 §4.5–4.9, Part 9 §5.1–5.6, Part 10 §6.1–6.9, Part 11 §7.4–7.8, Part 14 §10.2 (approvals, editing), §10.6 (audit), Part 15 (golden chain), Part 17 (corner cases), Part 18 (balances). v2 → v3 changes: `docs/prd/V3_DELTA.md`.
