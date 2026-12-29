# PD-91: hidden money fields and incomplete books (29 December 2026)

No rule was changed. Source read and local tests only; no hosted project.

## What happens

When an Owner rule hides `amount`, `bill_total`, `bill` or `paid_now` of a document type, the server does not send
that user the bill, bill-void, allocation, ledger and cash lines of those entries (`private.money_blind`,
`private.source_blind`, migration 20270137). A hidden party opening balance also holds back the opening ledger line.
With no such rule, nothing is affected. The Owner is always sent everything.

**The books on the server stay correct.** The filter is on downloads only. Nothing is re-posted or deleted.
The affected user's PC holds a partial copy, and everything computed on that PC uses it.

## Calculations that become incomplete on that PC

| Calculation | Where | Kind |
| --- | --- | --- |
| Party balance (Σ debit − Σ credit) | Party master and Detail View, ledger, receivables, payables, Dashboard party cards, finance reports, payment header | Display |
| Cash and bank balance | Accounts, book, Dashboard cash and bank cards | Display |
| Bill balance, ageing, overdue, due this week | Payables, receivables, Dashboard, ageing report | Display |
| "Would go below zero" | Transfer, expense, payment, advance, pay worker, final settlement | Warning only |
| "More than the receivable / payable" | Receipt, payment | Warning only |
| Credit limit and overdue block | Sales Invoice (`ops/sales.py`) | **Decision** taken from partial data |
| Which bills a payment or receipt pays by default | `_allocations` in `ops/purchase.py`, `ops/finance.py` | **Saved** with the entry |

The server has no cash-balance check of its own, so a wrong "below zero" warning is not caught later. A payment
allocated on partial data is stored as entered; an over-allocation of a bill is refused by the server and goes to
Sync Conflicts.

## Where the user is warned

`books_warning` is shown on the finance, payables and payment screens only. It is **not** shown on the Dashboard, the
Reports, the Party and Account lists and Detail Views, or on the Sales Invoice. Those are UI changes.
Since 29 December it also covers a hidden opening balance (`field_service._BOOK_MONEY`).

## Options

| Option | Effect | Cost |
| --- | --- | --- |
| 1. No money-hiding rules for Manager and Accountant at delivery | Books complete for everyone. No code | The figures stay visible to them. **Safest for tomorrow** |
| 2. Keep the hold-back, show the warning on every balance, export and print | Honest, still partial | UI work |
| 3. Send totals computed on the server, without the lines | Balances correct online; offline they are stale | New functions, a migration, hosted tests |
| 4. Send the lines, hide the figure on screen only | Books complete | The figure is on that PC's disk; weakens PERM-02 |

Recommendation: option 1 now (a setting the Owner controls), option 2 next, option 3 if the Owner needs both secrecy
and correct balances. Option 4 changes a security rule and needs the Owner's written choice.

## Decision and what was built (29 December 2026)

The owner approved option 1 as a temporary policy: see `PERMISSIONS_REFERENCE.md` §7. Code: `domain/fields.py`,
`services/field_service.py`, `services/field_scrub.py`, `ui/pages/field_visibility.py`, migration 20270203.
Tests: `tests/test_money_visible.py`, `supabase/tests/zz_money_visible_test.sql`. Local only; no hosted project.

**Still not covered, needs a separate decision** (the permission model was not changed):

- A custom role copied from Manager or Accountant is not covered by the policy.
- The permission table still applies. A Manager does not download the party ledger by default, so an offline credit
  check on a Manager's PC has no balances. The server does not re-check the credit limit (not verified).
- Cost and pay values hidden by a role's shipped defaults are still not sent to that role.
