# Investigate a mismatch

A mismatch is two figures that you expect to be equal and are not. Most often both are right and they answer different
questions. This page gives a fixed way to find out.

## The method

```mermaid
flowchart TD
    A[Two figures differ] --> B{Same date, party, owner and PC state?}
    B -- No --> C[Make them the same and compare again]
    B -- Yes --> D[Write down what each figure adds up]
    D --> E[List the lines behind each figure]
    E --> F{Lines found that are in only one?}
    F -- Yes --> G[Normal difference: write the reason down]
    F -- No --> H[Run the Integrity Check]
    H --> I{Finding?}
    I -- Yes --> J[Open the record it names and tell the Owner]
    I -- No --> K[Compare with another synced PC]
```

1. **Make the question equal.** Same date, same party, same owner (own or client). Finish the sync on both PCs.
2. **Say what each figure is**, with the tables in this guide.
3. **List the lines.** Double-click the row or open the ledger.
4. **Find the line that is in only one list.** That line is the reason.
5. **Run the [Integrity Check](../../admin/12-7-integrity-check.md)** if you find no reason.
6. **Never** make a manual ledger entry or a Stock Adjustment only to make two figures equal. Find the reason first.

## Worked example 1: Receivables, card against screen

DEMO DATA. The Dashboard card *Receivables* shows **Rs 31,000**. The total on the *Receivables* screen shows **Rs 0**.

**What each adds up.** The card adds party balances from the ledger. The screen adds the unpaid part of invoices.

**The party ledger of DEMO Buyer:**

| Line | Debit | Credit | Balance |
|---|---|---|---|
| Opening | 50,000 | | 50,000 Dr |
| Sales invoice | 50,000 | | 100,000 Dr |
| Payment received | | 70,000 | 30,000 Dr |
| Manual entry | 1,000 | | 31,000 Dr |

**The invoice:** total 50,000, paid 50,000, balance 0. Of the 70,000 received, 50,000 went to the invoice and 20,000 is
an advance.

**The bridge:**

| Step | Rs |
|---|---|
| Unpaid invoices (screen) | 0 |
| + Opening balance, which is not an invoice | 50,000 |
| + Manual debit, which is not an invoice | 1,000 |
| − Money received and not set against an invoice | −20,000 |
| = Party balance (card) | **31,000** |

**Result:** no error. Both figures are right.

Bridge to remember:

`party balance = unpaid invoices + opening + manual debits − manual credits − unused advances`

A bounce charge is also a debit without an invoice, so it belongs with the manual debits.

## Worked example 2: Due This Week against Payables

The card *Due This Week* shows 325,000. The *Payables* screen shows "due in 7 days" 0 and "overdue" 325,000. The card has
no lower date, so it includes overdue bills. The rule is: card = due in 7 days + overdue, before debit note lines.

## Worked example 3: Stock Value, card against report

The card on Stock Summary shows 130,650 and the report 228,652.45. The report also counts woven grey cloth at the locked
cost (58,801.47) and goods sold but not dispatched (39,200.98). See [Stock and gate reports](4-stock-reports.md).

## Other known pairs

| Pair | Normal reason |
|---|---|
| Advances Outstanding: card and report | The card is the net ledger balance; the report lists each advance |
| Profit by Month and Profit by Sale Type | Unknown cost, returns and other income |
| Meters This Month and the Cost Sheet meters | The card includes client cloth; the Cost Sheet has own cloth only |
| Daily Production and Doffing meters | Cloth still on the loom |
| Expenses This Month and Expenses by Head | The card includes salaries and earnings |
| Bank Balance and the bank statement | Cheques count when marked Cleared; the bank's own charges must be entered as expenses |
| Cash and Bank "In" and the receipts list | A cancelled receipt stays in In and appears again in Out |
| Yarn Stock columns and the Balance column | Supplier returns, client returns and yarn sales change the balance but have no column of their own |
| Loss % on a receipt and in the report | Divided by sent, or by received |

## When it is a real error

Tell the Owner and write down the entry numbers if:

- the balance of a ledger is not the sum of its lines;
- stock is below zero;
- the Integrity Check names a record. One finding is known to be a false alarm: see
  [Integrity checks](../inventory/5-integrity-checks.md);
- two PCs that finished their sync still show different figures.

## Source and verification

- `services/dashboard.py`: `_balances`, `_bills`; `services/ops/finance_queries.py`: `receivables`, `party_ledger`;
  `services/ops/queries.py`: `payables`; `services/inventory/stock.py`; `services/reports/`.
- **Verified:** examples 1 to 3 were produced on demo databases by the real functions.
