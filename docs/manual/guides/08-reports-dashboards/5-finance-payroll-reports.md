# Finance and payroll reports

## Finance reports

By default only the Owner and the Accountant see them.

| Report | Date | Calculation | Comes from |
|---|---|---|---|
| Party Balances | As of | Σ debit − Σ credit for each party. Above zero = Receivable, below zero = Payable. % of limit = balance ÷ credit limit | Party ledger |
| Receivable Aging | As of | Unpaid part of each receivable bill, by age | Bills and allocations |
| Payable Aging | As of | The same for bills to pay | Bills and allocations |
| Cheques | Period, by cheque date | One row for each cheque, received or issued, with its status | Receipts, payments, cheque status |
| Cash and Bank | Period | Opening + In − Out = Closing for each account | Cash and bank book |
| Expenses by Head | Period, by For Month | Σ expenses and purchase bills by head | Daily Expenses, purchase bills. **No salaries** |
| Debit Notes | Period | One row for each claim | Debit notes made by Bora Entry, sizing and processing |

### Aging

Choose **Age from invoice date** or **Age from due date**. With the due date, bills that are not due yet are in the
column *Not yet due*. With the invoice date this column is always 0. A bill of 30 days or less is in 0-30; 31 to 60 days
in 31-60; 61 to 90 in 61-90; more in 90+.

The total of an aging report is the total of **unpaid bills**. It is not the party balance, because opening balances,
advances and manual ledger entries are not bills.

### Cash and Bank with a cancelled entry

A cancelled receipt is not removed. It shows as money in, and its reversal as money out on the same date. In the demo a
receipt of 70,000 was cancelled: **In** showed 70,000 and **Out** was 70,000 higher. The closing balance was right.

## Payroll reports

All need *See Salaries* as well.

| Report | Date | Calculation | Comes from |
|---|---|---|---|
| Worker Balances | As of | Σ lines of each worker. Above zero = we owe the worker | Worker ledger |
| Contract Earnings by Worker, Quality, Grade | Period | Quantity and amount earned | Worker ledger and the entries that made the earnings. Needs Contract Pay |
| Salary Register | Period | Days, gross, advance, other deduction and net from each sheet | Salary Sheets |
| Advances Outstanding and Ageing | As of | Each advance − recovered − written off | Advances, sheets, payments |
| Pay Register | Period | What was paid, a signature column, and the balance **now** | Pay Worker, Final Settlement |
| Minimum Wage Check | Period | Whole months in which a contract worker earned less than the setting | Worker ledger. Needs Contract Pay and Minimum Wage Check |

Example (DEMO DATA): a worker got an advance of 5,000 on 05-12-2026.

| Moment | Ledger balance | Card *Advances Outstanding* | Report *Advances Outstanding and Ageing* |
|---|---|---|---|
| After the advance | −5,000 | 5,000 | 5,000 |
| After a salary sheet that takes the advance back | 36,375 | 0 | no row |
| After paying 20,000 | 16,375 | 0 | no row |
| After paying 20,000 more, which is 3,625 too much | −3,625 | 3,625 | 3,625 (a new advance) |

## Which report proves which ledger

| Report | Compare with |
|---|---|
| Party Balances | [Party Ledger](../../finance/8-7-party-ledger.md), closing balance on the same date |
| Receivable Aging | [Receivables](../../finance/8-5-receivables.md), total owed |
| Payable Aging | [Payables](../../finance/8-1-payables.md), total before the debit note lines |
| Cash and Bank | [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md) |
| Worker Balances | [Worker Ledger](../../payroll/9-9-worker-ledger.md) |

## Source and verification

- `services/reports/finance.py`, `services/reports/payroll.py`; `services/books.py`: `bill_state`;
  `services/ops/worker_advances.py`: `outstanding`.
- **Verified:** all reports were run; the worker table and the cancelled receipt are output of the demo run. *Minimum
  Wage Check*, *Debit Notes* and *Expenses by Head* ran without demo rows; their rules were read in the source.
