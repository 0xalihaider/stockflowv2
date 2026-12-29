# Balances and ledgers

## Debit and credit

A **debit** makes a party owe us more, or makes us owe them less. A **credit** does the opposite. You do not choose the
side, except in a Manual Ledger Entry. The program chooses it from the entry.

| Entry | Debit | Credit |
|---|---|---|
| Bora Entry, own yarn; sizing bill; processing bill; Direct Beam bill | | Bill total |
| Purchase bill; expense on credit | | Amount |
| Payment to a party | Amount | |
| Sales Invoice, Other Sales, job work bill | Invoice total | |
| Receipt from a party | | Amount |
| Sales Return | | Return total |
| Refund paid with a return | Refund | |
| Yarn Purchase Return, debit note (claim) | Amount | |
| Received cheque that bounces | Cheque amount, and the bounce charge | |
| Issued cheque that bounces | | Cheque amount |

## Party balance

**Formula:** balance = Σ debit − Σ credit (rule BR-03, formula F-25).

| Balance | Shown as | Words on screens |
|---|---|---|
| Above zero | Dr | Receivable: the party owes us |
| Below zero | Cr | Payable: we owe the party |
| Zero | blank | Settled |

**Example (DEMO DATA)**

| Date | Line | Debit | Credit | Running balance |
|---|---|---|---|---|
| 22-12-2026 | Sales invoice | 254,100 | | 254,100 Dr |
| 23-12-2026 | Payment received | | 100,000 | 154,100 Dr |

1. Σ debit = 254,100.
2. Σ credit = 100,000.
3. 254,100 − 100,000 = **154,100 Dr**. The buyer owes us 154,100.

**Net balance.** One party can be a buyer and a supplier. It has one ledger, so sales and purchases are netted. If the
party owes 50,000 for cloth and we owe 80,000 for yarn, the balance is 30,000 Cr. The bills are **not** netted: both stay
open until a payment or a receipt is set against them.

**Where:** [Party Ledger](../../finance/8-7-party-ledger.md), report *Party Balances*, the Dashboard cards *Receivables*
and *Payables*. **Check:** add the debit column, subtract the credit column.

## Opening and closing balance

- **Opening balance of a party** is typed on the party, with a side ("they owe" or "we owe") and a date. It is a line of
  the ledger and not a bill. So it is in the party balance, but not on *Receivables*, *Payables* or in aging.
- **Opening of a period** in the ledger is the sum of all lines before the From date.
- **Closing** = opening + debits of the period − credits of the period. The closing of one period is the opening of the
  next.

Example (DEMO DATA): opening 50,000 + invoice 50,000 − receipt 70,000 = closing **30,000 Dr**.

Because the opening is not a bill, money received for it stays in the ledger as an unused advance, and it is used on the
next invoice. If you want to follow old unpaid bills one by one, this matters. See
[Opening Stock](../../inventory/6-9-opening-stock.md), tab for parties and bills.

## Cash and bank account balance

**Formula:** balance = opening + Σ in − Σ out (BR-04, F-29).

Example (DEMO DATA): 550,000 + 100,000 − 200,000 = **450,000**.

| Money moves | When the account changes |
|---|---|
| Cash or bank transfer, in or out | At save |
| Cheque, received or issued | Only when it is marked **Cleared** |
| Account transfer | Out of one account and into the other, in one save |
| Cash closing (counted cash) | **Never.** It only records the difference; correct the reason with the right entry |

A payment that would take an account below zero gives a warning, not a refusal.

**Where:** [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md), report *Cash and Bank*.

## Worker balance

**Formula:** balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions (F-41). A write-off adds.

Example: 10,000 − 500 − 2,000 − 5,000 − 300 = **2,200**. We owe the worker 2,200.

| Balance | Words |
|---|---|
| Above zero | Payable to worker |
| Below zero | Receivable from worker |

**Where:** [Worker Ledger](../../payroll/9-9-worker-ledger.md). More in [Worker pay](5-worker-pay.md).

## Manual ledger entry

A Manual Ledger Entry adds one debit or one credit with a reason. It makes no bill and moves no cash. Use it to correct a
ledger, not to record a sale, a purchase or a payment. By default the Owner may add, edit and cancel it, and the
Accountant may add it.

## Source and verification

- `services/books.py`: `party_balance`, `account_balance`, `worker_balance`; `services/posting.py`;
  `services/ops/finance.py`; `services/ops/finance_queries.py`: `party_ledger`, `cash_book`; `domain/permissions.py`.
- **Verified:** the buyer, opening, account and worker examples were run. The netting example of 50,000 and 80,000 is
  plain arithmetic on the verified rule.
