# 6. Money

Most bills make themselves. A Bora Entry, Sizing Output, Direct Beam Receipt and Receive from Processing make bills that **we** must pay. A Sales
Invoice, Other Sale and Job Work Delivery make bills that **others** must pay.

```mermaid
flowchart LR
    P["Purchases"] -- "bill" --> AP["Payables<br/>we owe"]
    AP -- "Make Payment" --> CB["Cash and bank"]
    S["Sales"] -- "bill" --> AR["Receivables<br/>they owe"]
    AR -- "Receive Payment" --> CB
    CB -- "Expense, wages, advance" --> X["Money out"]
```

## Bills typed by hand

[Payables](../../finance/8-1-payables.md) also takes a bill for something that is not yarn, sizing or processing, such as spare parts.

| | |
| --- | --- |
| Input | Supplier, expense head, amount, bill date, due date |
| Save writes | `bill` (payable) and `ledger_line` (credit). No stock. |
| Edit or cancel | Blocked when another payment is allocated to it |
| Seen in | Payables, Expenses by Head, Monthly Cost Sheet |

## Make Payment and Receive Payment

| | |
| --- | --- |
| Problem | Who was paid, from which account, and for which bill? |
| Input | Party, amount, account, mode (Cash, Bank transfer, Cheque or Online), and the bills it is for |
| Save writes | Payment: `ledger_line` debit and `cash_line` out. Receipt: `ledger_line` credit and `cash_line` in. Both: `bill_allocation`. |
| Next | The bill becomes Partly Paid or Paid. |
| Edit or cancel | The bills are open again, the ledger and the account go back. |
| Seen in | Payables or Receivables, Party Ledger, Cash and Bank Book, ageing reports |

StockFlow suggests the oldest bills first. You can change that. Money that is not set against a bill is an advance, and is used for the party's next
bill.

Example (DEMO DATA): two bills are open, Rs 40,000 (older) and Rs 70,000. You pay Rs 60,000. The older bill becomes **Paid**. The other gets Rs 20,000
and is **Partly Paid** with a balance of Rs 50,000.

### Cheques

A cheque changes the party ledger at once, but the bank only when it is **cleared**.

```mermaid
flowchart LR
    A["Payment or receipt<br/>by cheque"] --> B["Ledger changes"]
    A --> C["Cheque: Pending"]
    C --> D["Cleared"] --> E["Bank changes"]
    C --> F["Bounced"] --> G["Ledger is reversed,<br/>bills are open again"]
```

The [Cheque Register](../../finance/8-8-cheque-register.md) holds the next step of each cheque. All allowed steps are in
[Record statuses](record-statuses.md).

## Expenses

| | |
| --- | --- |
| Problem | Electricity, diesel, tea and repairs must be known, or the cost of a metre is wrong. |
| Input | Expense head, amount, month it belongs to, account, or a party if it is on credit |
| Save writes | Paid now: `cash_line` out. On credit: `bill` (payable) and `ledger_line` (credit). |
| Edit or cancel | The money is back in the account, or the bill is void |
| Seen in | Daily Expenses, Cash and Bank Book, Expenses by Head, Monthly Cost Sheet |

An expense above the limit (it starts at Rs 50,000) waits for the Owner's approval. The Owner can change this to a warning only.

## Other money entries

| Entry | Use | Save writes |
| --- | --- | --- |
| Account Transfer | Cash taken to the bank | `cash_line`: out of one account, into the other |
| Cash Closing | Count the cash at the end of the day | Nothing in the books. The difference is kept in the entry only. |
| Manual ledger entry | An agreed correction with a party | One `ledger_line`, debit or credit, with a reason |
| Debit Note | A claim for short yarn, sizing or processing loss | `ledger_line` debit, set against the bill |

## Payment authorization (optional)

This feature is **switched off** at the start. When it is on, money cannot go out without an approved **payment invoice**: a paper that is
prepared, printed, signed and approved. See [Payment Invoices](../../finance/8-2-payment-invoices.md) and
[Payment Approval](../../finance/8-3-payment-approval.md).

Screens: [Make Payment](../../finance/8-4-make-payment.md), [Receive Payment](../../finance/8-6-receive-payment.md),
[Party Ledger](../../finance/8-7-party-ledger.md), [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md),
[Daily Expenses](../../finance/8-10-daily-expenses.md). More in the [Accounting guide](../accounting/index.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/finance.py`, `advances.py`, `debit_note.py`;
  `src/stockflow/services/books.py`, `posting.py`, `payment_auth.py`.
- **Verified** (run): the recorded lines of 14 payments, 11 receipts, 11 cheque steps, 10 expenses, 10 bills and 2 transfers. The payment example
  is arithmetic done by hand.
