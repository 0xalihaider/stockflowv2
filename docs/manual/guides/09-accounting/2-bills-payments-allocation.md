# Bills, payments and allocation

## Bill, total, paid, balance

A **bill** is one amount with a due date. It is made by the entry, not typed twice. **Payable** bills are to pay.
**Receivable** bills are to receive.

**Formula:** balance = total − Σ allocations (F-24).

| Status | Rule |
|---|---|
| Unpaid | Nothing allocated |
| Partly Paid | Something allocated and a balance left |
| Paid | Balance is zero |
| Overdue | Balance above zero **and** today is after the due date. It is an extra mark, not a separate status |
| Cancelled | The entry that made it was cancelled |

**Due date** = bill date + credit days (F-23). 22-12-2026 + 30 days = **21-01-2027**. The credit days come from the party
and can be changed on the entry.

## Allocation

An **allocation** says which bill a payment pays.

1. You may choose the bills and amounts yourself.
2. If you do not, the oldest bill date is paid first.
3. An allocation can never be more than the balance of the bill, and all allocations together never more than the
   payment.

**Allocation changes bills, not ledgers.** The ledger changes by the full payment in every case.

## Example: partial payments and an advance

DEMO DATA, one supplier. The yarn bill is 300,000 and 15,000 was returned.

| Step | Bill paid | Bill balance | Status | Party balance |
|---|---|---|---|---|
| Bora Entry, 300,000 | 0 | 300,000 | Unpaid | −300,000 |
| Yarn return, 50 Pounds × 300 = 15,000 | 15,000 | 285,000 | Partly Paid | −285,000 |
| Payment 100,000 | 115,000 | 185,000 | Partly Paid | −185,000 |
| Payment 200,000 | 300,000 | 0 | Paid | **+15,000** |
| New Bora Entry, 60,000 | 15,000 on the new bill | 45,000 | Partly Paid | −45,000 |

Step by step for the second payment:

1. The bill needs 185,000, so 185,000 is allocated.
2. 200,000 − 185,000 = **15,000** is left. This is the **advance** (F-28).
3. The party ledger shows 15,000 Dr: the supplier owes us goods or money.
4. The next bill takes the advance by itself: 60,000 − 15,000 = 45,000.

## Advance: money without a bill

**Formula:** advance = payment − Σ allocations (F-28).

| Kind | Made by |
|---|---|
| Advance to a supplier | Payment, debit note or yarn return above the open bills |
| Advance from a buyer | Receipt above the open invoices |

The next bill of the same direction uses it, oldest first. A cheque that bounced or was cancelled is not used.

## Debit note: a claim

A debit note is made by the entry that found the fault: short weight in a Bora Entry, sizing or processing. It is a debit
in the ledger, and it is set against the bill of that entry.

Example (DEMO DATA): 500 Pounds billed at 3,000 for 10 Pounds, 480 weighed.

1. Bill = 500 ÷ 10 × 3,000 = **150,000** (F-11, F-12). The bill uses the **billed** weight.
2. Short = 480 − 500 = **−20** Pounds (F-36).
3. Claim = 20 × 300 = **6,000**.
4. Stock goes up by the **weighed** 480 Pounds. Cost per Pound = 150,000 ÷ 480 = **312.50**.

!!! note "The claim does not lower the yarn cost"
    The lot keeps the cost 312.50. The claim of 6,000 is only in the ledger.

On *Payables*, a debit note is a separate line with a minus total. Its balance is only the part that no bill has taken.

## Edit and cancel

- A bill that another payment has paid cannot be edited or cancelled. The message is "the bill is already paid by another
  entry; cancel that first". Cancel the payment, change the bill, then enter the payment again.
- When a payment is cancelled, its allocations go and the bills open again.

## Where to check

| Question | Screen |
|---|---|
| What do we owe, bill by bill? | [Payables](../../finance/8-1-payables.md) |
| What is owed to us, invoice by invoice? | [Receivables](../../finance/8-5-receivables.md) |
| Which bills did a payment pay? | The Detail View of the payment |
| Is there an unused advance? | [Party Ledger](../../finance/8-7-party-ledger.md), figure "advance held" |

## Source and verification

- `services/books.py`: `bill_state`; `services/posting.py`: `allocate`, `reverse`; `services/ops/advances.py`: `apply`;
  `services/ops/purchase.py`; `services/ops/purchase_return.py`; `services/ops/debit_note.py`; `services/ops/queries.py`:
  `payables`.
- **Verified:** every step of the two examples was saved on a demo database. The refusal message was seen for a paid
  sales invoice.
