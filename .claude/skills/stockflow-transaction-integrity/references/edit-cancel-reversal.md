# Edit, Cancel and Reversal

Source: PRD v3 Part 4 §4.6 (entries are never deleted), Part 14 §10.2 (who may edit or cancel), §10.6 Audit Log, Part 10 §6.9 Lock Month, Part 17 CC-17, CC-20, CC-48, CC-62, CC-66, CC-69, CC-74.

## Who may do what

| Action | Allowed | Notes |
| --- | --- | --- |
| Edit | Owner; Accountant for finance entries | Manager only if "Manager can edit own entries same day" = On, own entry, same day |
| Cancel | Owner (and roles with C in the permission table) | reason required |
| Unlock month | Owner | before any edit in a locked month |

## Edit algorithm

1. Load the current version (v_n) under lock.
2. Permission and month-lock check for **both** the old business date and the new one.
3. Write reversal rows for every effect of v_n (movements, ledger, cash, allocations, status) with `reverses_version = n`.
4. Run the normal posting checks for v_n+1 as if it were new (stock, duplicates, credit, allocations).
5. Write v_n+1 effects with `version = n+1`.
6. Audit: action Edited, old value → new value per changed field, reason.
7. Commit. If any check fails, nothing changes.

Cascade rules: editing a document that later documents depend on (e.g. a Bora lot already sent to sizing, a than already sold, a bill already paid) must be blocked with a message naming the dependants, unless the edit does not change the consumed quantities. The PRD does not define automatic cascades; do not invent them.

## Cancel algorithm

Same as edit steps 1 to 3, then mark the header Cancelled with reason, write the audit row and commit. The document stays visible in lists and history with a Cancelled tag. Same dependant-blocking rule.

## Special cases

| Case | Rule |
| --- | --- |
| Payment with cheque already Cleared | cancel = reverse allocations, ledger Debit and the cleared cash line |
| Receipt whose cheque Bounced | the bounce already reversed the ledger; cancel must not reverse twice: check status |
| Sales Invoice with Received Now | cancel the receipt first (or together in the same transaction), then the invoice |
| Bora Entry with Paid Now | same: payment and bill reversed together |
| Dispatch Gatepass before Left Gate | cancel returns its items to Sold awaiting dispatch (CC-43) |
| Dispatch Gatepass after Left Gate | Owner only, with reason; items back to awaiting dispatch |
| Sales Invoice whose items are on a gatepass | cancel blocked; make a Sales Return (CC-48) |
| Than or entry used by a later entry | edit/cancel blocked, naming the later entry ("TH-0501 cannot be cancelled: it is on Sales Invoice SA-0033"; PRD Part 4 §4.6, PD-38) |
| Doffing / regrade after its earning was paid | write an earning adjustment in the Worker Ledger; the earning and the payment are never edited (CC-17, CC-20) |
| Pay Worker typed wrongly | cancel with reason (money back in) and re-enter; never edit (CC-62) |
| Second user edits the same entry | refused with "changed by X at time"; reload and retry (CC-69) |
| Retired v2 documents (inward/returnable gatepass, Waste Sale WS-) | stay readable and cancellable behind their switch (ADR-0004) |
| Locked month | DB rejects until Owner unlocks (FIN-E8) |
| Offline edit/cancel | queued like any document with its own key; server re-checks (SYNC-12) |
