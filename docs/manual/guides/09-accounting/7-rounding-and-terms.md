# Rounding and words with two meanings

## Rounding

StockFlow uses exact decimal numbers. It never uses the computer's approximate numbers for money or quantities.

| Step | Rule |
|---|---|
| Typing | Commas are allowed: "1,234.50" is 1234.50. Text that is not a number, and numbers of 10^18 or more, are refused |
| Storing | Up to 6 decimals, rounded half up |
| Showing | Money 2, Pounds 2, meters 1, pieces 0. The Owner can change this in Settings (0 to 6) |

**Half up** means that 5 goes away from zero.

| Stored | Decimals shown | Shown |
|---|---|---|
| 2.345 | 2 | 2.35 |
| 2.344 | 2 | 2.34 |
| −2.345 | 2 | −2.35 |
| 99.95 | 1 | 100.0 |
| 77.5 | 0 | 78 |
| 1234567.5 | 2 | 1,234,567.50 |

**A total can differ from the lines you see by a small amount.** Three lines of 33.333333 are each shown as 33.33, but the
total is shown as 100.00 and not 99.99. The total is right: it adds the stored values.

The decimals from Settings are used in lists, totals, exports and prints. Forms, Detail Views and challans can still show 2
decimals (project status note; not checked by eye here).

## One word, more than one meaning

| Word | Meaning 1 | Meaning 2 |
|---|---|---|
| Balance, plus | Party: they owe us | Worker: we owe the worker |
| Receivable | Ledger balance above zero (Dashboard, Party Balances) | Unpaid invoices (Receivables screen, aging) |
| Payable | Ledger balance below zero (Dashboard, Party Balances) | Unpaid bills (Payables screen, aging) |
| Advance | Party: payment not set against a bill | Worker: money given before it is earned |
| Advances Outstanding | Dashboard: workers with a balance below zero | Report: each advance not yet recovered |
| Opening | Party, worker or account: a balance typed at the start | Ledger period: the sum of all earlier lines |
| Paid | Bill: allocated, also by a return or a debit note | Worker: money handed over |
| Deduction | Other deduction: a ledger line | Advance deduction: no ledger line |
| Meters | Doffing: cloth cut | Daily Production: cloth woven. Beam: tana meters |
| Cost | Yarn: cost per Pound of the lot | Grey: cost per meter of the month. Packed: cost per piece |
| Stock Value (Own) | Card on Stock Summary | Report. They count different stock |
| Loss % | Receipt: ÷ sent | Loss report: ÷ received |
| Wastage % | Sizing: ÷ sent. Bana: ÷ issued | Job work: ÷ (received − held) |
| Sales | Reports: after discount, without freight and tax | Ledger: the invoice total with freight and tax |
| Expenses | Dashboard: with salaries and earnings | Report *Expenses by Head*: without them |
| Efficiency | Of the whole shift | Running: without the stop minutes |
| Closed | Sizing Input or processing issue: finished, loss taken | Cash closing: cash counted, nothing posted |
| Cancelled | Entry: reversed | Cheque: taken back |

## Quick index of formulas

| No | Page |
|---|---|
| F-01 to F-19, F-36, F-44, F-45, F-47 to F-50 | [Cloth and production formulas](4-cloth-and-production-formulas.md) |
| F-21, F-22, F-26, F-27, F-35 | [Sales, credit, returns and cheques](3-sales-credit-returns-cheques.md) |
| F-23, F-24, F-28, F-37 | [Bills, payments and allocation](2-bills-payments-allocation.md) |
| F-25, F-29, F-41 | [Balances and ledgers](1-balances-and-ledgers.md) |
| F-30, F-31, F-38 to F-43 | [Worker pay](5-worker-pay.md) |
| F-32, F-33, F-46 | [Cost and profit](6-cost-and-profit.md) |
| F-34 (aging) | [Finance and payroll reports](../reports-dashboards/5-finance-payroll-reports.md) |

## Source and verification

- `domain/money.py`: `to_decimal`, `display`, `places_of`; `services/ops/base.py`: `q6`, `s`; `domain/settings.py`.
- **Verified:** all rows of the rounding table and the 100.00 example were run through `display`.
