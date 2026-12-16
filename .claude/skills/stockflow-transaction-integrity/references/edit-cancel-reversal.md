# Edit, Cancel and Reversal

Source: PRD Part 12 §9.2 "Editing and cancelling saved entries", §9.3 Audit Log, Part 8 §5.12 Lock Month.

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
| Gatepass after guard marked Left Gate | stays as gate history; cancellation reason recorded |
| Locked month | DB rejects until Owner unlocks (FIN-E8) |
| Offline edit/cancel | queued like any document with its own key; server re-checks (SYNC-12) |
