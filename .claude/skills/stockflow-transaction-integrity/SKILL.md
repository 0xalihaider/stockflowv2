---
name: stockflow-transaction-integrity
description: Atomic posting, idempotency, reversals and invariants for StockFlow's three books (stock movements, party ledger, cash/bank). Use when writing or reviewing any save, edit, cancel, payment, allocation, cheque status change, stock check or posting function.
---

# StockFlow Transaction Integrity

Every Save in StockFlow can touch three books at once: **stock movements**, the **party ledger** and the **cash and bank book** (PRD Part 3 §3.4). This skill makes sure a Save either writes everything it should or nothing, never twice, never leaves stock negative, and can be edited or cancelled without breaking the history.

## When to use

- Implementing or reviewing a posting service or PostgreSQL/SQLite function for any document: Bora Entry, Sizing Input/Output, Beam Loading, Beam Finished, Daily Production, Doffing, Sales Invoice, Sales Return, Job Work Delivery, Waste Sale, Stock Adjustment, Purchase Bill, Make/Receive Payment, cheque status, Account Transfer, Daily Expense, salary/wage sheet posting, Advance, manual ledger entry, Lock Month.
- Any edit, cancel or reversal flow.
- Any "Paid Now" / "Received Now" shortcut.
- Any duplicate-save bug, double payment, wrong balance or negative stock report.
- Concurrency: two users or two devices saving against the same lot, beam, than, bill or account.

Do not use for: UI layout (desktop-architect), RLS policy authoring (security-engineer), queue mechanics (offline-sync). Those must still obey this skill's invariants.

## Required reading

1. `INVENTORY_RULES.md` (INV-, movements per document, identities INV-R1..R9).
2. `FINANCIAL_RULES.md` (FIN-, sign convention, allocation, cheques, FIN-E rules).
3. `references/document-effects-matrix.md`: the exact effects of each document and of its reversal.
4. `references/posting-patterns.md`: transaction, locking, idempotency and numbering patterns for PostgreSQL and SQLite.
5. `references/edit-cancel-reversal.md`: how edits, cancels and locked months work.
6. `stockflow-domain-expert` for any quantity or amount formula.
7. `BUSINESS_RULES.md` (per-screen blocks BR-20..BR-55), `PERMISSIONS_REFERENCE.md` (who may edit or cancel, PERM-05/06) and `OFFLINE_SYNC_RULES.md` (idempotent resend, SYNC-03/06).

## Mandatory rules

1. **One document = one transaction.** Header, lines, stock movements, ledger lines, allocations, cash/bank lines, gatepass, status changes, audit entry and outbox row commit together or not at all (INV-E1, FIN-E1, SYNC-01).
2. **Server-side posting.** On Supabase, each document posts through one PostgreSQL function (RPC). The client never inserts movements or ledger lines directly. The project brief's multi-request `create_purchase` pattern must not be used for production data.
3. **Append-only books.** No UPDATE or DELETE on movements, ledger lines, cash lines, allocations or audit rows. Corrections are reversing rows (INV-E3, FIN-E2).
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

## Procedure: implementing a posting function

1. Look up the document in `references/document-effects-matrix.md`; list every row it must write and every check (block vs warn) from the PRD.
2. Define the payload: header, lines, `client_doc_id`, user-chosen business date. Exclude every derived value.
3. Start the transaction (`BEGIN` in a plpgsql function; `BEGIN IMMEDIATE` in SQLite).
4. Idempotency: `INSERT … ON CONFLICT (client_doc_id) DO NOTHING RETURNING id`; if nothing returned, return the existing document result and stop.
5. Permission check from `auth.uid()` (security skill) and month-lock check for the business date.
6. Lock rows in a fixed order to avoid deadlocks: party → account → lots/beams/thans sorted by id → bills sorted by id.
7. Run blocking checks against locked data; collect warnings separately (warnings never block; Save-anyway requires explicit user confirmation recorded in the payload).
8. Allocate the document number from the series in the same transaction (or per EQ-02 when offline).
9. Insert header, lines, movements, ledger lines, allocations, cash lines, gatepass, status transitions, audit row.
10. Verify the document's own invariants before commit (e.g. Sizing Output: sent = in beams + returned + wastage; payment: allocated + advance = amount). Raise on failure.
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

## Definition of Done

- Posting function exists per document, is atomic, idempotent, locked, append-only, audited and permission-checked; reversal path exists; invariants and concurrency tests pass; no PRD rule or open question was changed.

## PRD references

Part 3 §3.4 (three books), Part 5 (After Submit and Checks of §2.1–2.8), Part 6 §3.5–3.7, Part 7 §4.1–4.3, Part 8 §8.0, §5.1–5.12, Part 12 §9.2 (editing and cancelling), §9.3 (audit), Part 13 (balance checks).
