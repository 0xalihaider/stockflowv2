# 05. Finance and accounting

## F.1 Double entry [STD] M23

Accounting equation: Assets = Liabilities + Equity (+ Revenue − Expenses within the period). Every entry has ≥ 1 debit and ≥ 1 credit with equal totals.

| Account type | Increase | Decrease | Normal balance |
| --- | --- | --- | --- |
| Asset (cash, bank, receivable, inventory, WIP) | Debit | Credit | Debit |
| Liability (payable, GRNI, customer advance, tax payable) | Credit | Debit | Credit |
| Equity | Credit | Debit | Credit |
| Revenue | Credit | Debit | Credit |
| Expense (COGS, wages, power) | Debit | Credit | Debit |

## F.2 Chart of accounts [PAT]

Tree: Assets (Current: Cash, Bank, AR, Inventory RM/FG/WIP/Scrap, Supplier advances, Input tax), Liabilities (AP, GRNI, Customer advances, Output tax, Wages payable), Equity (Capital, Retained earnings, Opening balance equity), Income (Sales, Processing income, Scrap sales, Other income), Expenses (COGS, Purchase price variance, Inventory adjustment, Production variances, Wages, Overheads, Selling, Admin, Finance). Group vs ledger accounts; only ledger accounts post. Map defaults through item category, warehouse and party type. [REC]

## F.3 Journals, ledgers, books

- Journal entry: manual or system-generated; system entries reference their source voucher.
- General ledger: per account, running balance. Sub-ledgers: AP/AR per party, stock ledger per item. Sub-ledger totals = control account balances [PAT].
- Cash book and bank book: views of cash/bank accounts; bank reconciliation matches bank statement lines to postings; cheques have states (issued/received → cleared/bounced) and money moves only on clearing if that is the policy [POL].

## F.4 AP, AR, payments, advances

- AR balance = opening + invoices + debit notes − receipts − credit notes − write-offs (EF-17). AP mirror (EF-18).
- Payment allocation: one payment ↔ many invoices and one invoice ↔ many payments via an allocation table (payment_id, invoice_id, amount). Unallocated remainder = advance (customer advance is a liability; supplier advance is an asset) [PAT].
- Example: receipt 70,000 against invoices INV-1 (50,000) and INV-2 (40,000): allocate 50,000 + 20,000 → INV-1 closed, INV-2 outstanding 20,000. Journal Dr Bank 70,000 / Cr AR 70,000.
- Partial payments update invoice status Unpaid → Partly paid → Paid; overdue from due date [PAT].

## F.5 Expenses and cost centres

Expenses post Dr Expense (cost centre dimension) / Cr Cash/Bank/AP. Production cost centres collect overhead that is absorbed into WIP at a predetermined rate based on **normal capacity** (IAS 2 ¶13) [STD] M24; unabsorbed overhead is expensed in the period.

## F.6 Perpetual inventory journal set (end-to-end example; all balance — checked by `scripts/erp_calc.py`)

| # | Event | Debit | Credit | Amount |
| --- | --- | --- | --- | --- |
| 1 | GRN 500 kg @ 56 | Inventory RM | GRNI | 28,000 |
| 2 | Bill @ 57 | GRNI 28,000; Price difference 500 | AP | 28,500 |
| 3 | Pay supplier | AP | Bank | 28,500 |
| 4 | Issue to order | WIP | Inventory RM/PK | 12,550 |
| 5 | Labour and overhead absorbed | WIP | Wages absorbed 3,200; OH absorbed 4,000 | 7,200 |
| 6 | Scrap to stock | Scrap inventory | WIP | 60 |
| 7 | FG receipt 96 pcs | FG inventory | WIP | 19,690 |
| 8 | Deliver 80 pcs | COGS | FG inventory | 16,408.33 |
| 9 | Invoice 80 × 300 | AR | Sales | 24,000 |
| 10 | Receipt for two invoices | Bank | AR | 70,000 |
| 11 | Count loss 5 kg × 55 | Inventory adjustment | Inventory | 275 |

ERPNext evidence for rows 1, 2, 8, 9, 10, 11 [PROD] M8; Odoo posts bills to stock valuation and COGS at sale under perpetual (Anglo-Saxon) [PROD] M2; D365 moves WIP to FG at report-as-finished when WIP accounting is used [PROD] M18.

## F.7 Five terms that are often confused

| Term | Definition | From example |
| --- | --- | --- |
| Manufacturing (production) cost | Cost of goods produced in the period | 19,690 for 96 pcs |
| Inventory valuation | Cost (or NRV if lower) of goods on hand | 16 FG × 205.10 + RM etc. |
| COGS | Cost of goods sold | 16,408.33 |
| Revenue | Net sales invoiced | 24,000 |
| Gross profit | Revenue − COGS | 7,591.67 (31.6 %) |
| Net profit | Gross profit − operating expenses − finance costs + other income | 4,291.67 (with 3,000 opex, 500 finance, 200 other income) |

## F.8 Profit and loss vs balance sheet

P&L (period): revenue, COGS, gross profit, operating expenses, other income, net profit. Balance sheet (point in time): assets (incl. inventory and AR), liabilities (incl. AP, GRNI), equity (incl. current profit). Inventory sits on the balance sheet until sold; then it becomes COGS. [STD]

## F.9 Period close [PAT]

Post all documents; run negative-stock and GRNI aging checks; reconcile stock ledger to inventory accounts; reconcile AR/AP sub-ledgers; accrue unbilled receipts; revalue/NRV; post variances; lock the period.
