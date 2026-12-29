# Module by module

This page explains what the rights mean inside each module. For the ticks of each built-in role, see the [Permission matrix](matrix.md).

In every module:

- **View** opens the list, the entry, its print and its export.
- **Add** makes a new entry.
- **Edit** and **Cancel** ask for a reason. They are refused when the month is locked, when a later entry already uses this one, or when the entry waits in Sync Conflicts.

The message names the later entries, so you know what to cancel first.

## Dashboard

There is only View. The cards have extra lines:

| Cards | Needs |
| --- | --- |
| Operations cards | View on Dashboard |
| Money cards | `dashboard.money_cards` |
| Cost cards | `dashboard.cost_cards` |
| Pay cards | `dashboard.cost_cards` and `view_salaries` |
| Integrity Alerts, Approvals | The Owner role |

A card is also left out when its field is hidden, or when its own screen is closed to the role. See [Dashboard](../../dashboard/3-1-dashboard.md).

## Operations

Each screen has its own line, so you can let one person enter doffing and nothing else.

| Work | Special rule |
| --- | --- |
| [Bora Entry](../../operations/4-1-bora-entry.md) | "Paid Now" needs the payment right |
| [Doffing](../../operations/4-8-doffing.md) | More meters than the beam plus its allowance: Owner only |
| Sharing a than's earning between weavers | Follows the split method in Settings |
| [Loom Status Board](../../operations/4-9-loom-status-board.md) | View shows the board. Add records a status. |

## Processing

| Work | Special rule |
| --- | --- |
| [Send for processing](../../processing/5-1-send-for-processing.md) | Needs the `processing` feature |
| [Receive from processing](../../processing/5-2-receive-from-processing.md) | Receiving more than the allowance waits for the **Owner** |
| [In-house packing](../../processing/5-3-in-house-packing.md) | Needs the `in_house_packing` feature too |

## Inventory

The stock lists have View only. They are calculated, so nobody edits them.

| Work | Special rule |
| --- | --- |
| [Than Tools](../../inventory/6-6-than-tools.md) and [Yarn Use Change](../../inventory/6-7-yarn-use-change.md) | A Manager may add |
| [Stock Adjustment](../../inventory/6-8-stock-adjustment.md) | Owner only by default. It changes stock without goods moving, so give it with care. |
| [Opening Stock](../../inventory/6-9-opening-stock.md) | The Owner role only, on the PC and on the server, whatever the grid says. It stops when it is closed in Settings or its month is locked. |

## Sales

| Work | Special rule |
| --- | --- |
| [Sales Invoice](../../sales/7-1-sales-invoice.md) | A blocked party needs `override_credit_limit` or an approval |
| [Dispatch Gatepass](../../sales/7-2-dispatch-gatepass.md) | Taking back "Left Gate" is for the Owner only |
| [Gatepass Register](../../sales/7-3-gatepass-register.md) | View only. Owner only by default. |
| [Sales Return](../../sales/7-4-sales-return.md) | A refund is a payment, so payment authorization applies when it is on |

## Finance

| Work | Line on the Roles screen | Special rule |
| --- | --- | --- |
| Lists of [Payables](../../finance/8-1-payables.md) and [Receivables](../../finance/8-5-receivables.md) | `finance.payables`, `finance.receivables` | View |
| Purchase Bill | `finance.payables` | Add, edit, cancel. Same line as the Payables list. |
| [Make Payment](../../finance/8-4-make-payment.md), [Receive Payment](../../finance/8-6-receive-payment.md) | `finance.make_payment`, `finance.receive_payment` | — |
| [Payment Invoices](../../finance/8-2-payment-invoices.md) | `finance.payment_invoices` | You may always edit or cancel your own unsigned draft |
| [Payment Approval](../../finance/8-3-payment-approval.md) | `finance.payment_approval` | **Edit** means "may decide" |
| [Cheque Register](../../finance/8-8-cheque-register.md) | `finance.cheque_register` | Edit changes the status. Undoing a status is for the Owner only. |
| [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md) | `finance.cash_bank_book` | — |
| [Daily Expenses](../../finance/8-10-daily-expenses.md) | `finance.daily_expenses` | A large expense waits for approval |
| [Monthly Cost Sheet](../../finance/8-11-monthly-cost-sheet.md) | `finance.cost_sheet` | Locking a month also needs the Owner role |
| Manual ledger entry | `finance.manual_ledger` | Also covers party opening balances |

## Workers and payroll

Pay screens need their own line **and** `view_salaries`. Employees and Attendance open without the flag.

| Work | Special rule |
| --- | --- |
| [Employees](../../payroll/9-1-employees.md) | The line shows names, jobs and looms. Pay fields need `view_salaries`. |
| [Contract Rate Card](../../payroll/9-2-contract-rate-card.md) | Owner changes it by default |
| [Attendance](../../payroll/9-3-attendance.md) | Owner only by default |
| [Contract Earnings](../../payroll/9-4-contract-earnings.md) | An earning adjustment is for the Owner or the Accountant role **by name**. A copied role cannot make one. |
| [Advances and Loans](../../payroll/9-5-advances-and-loans.md) | A large advance waits for approval. Writing one off is for the Owner only. |
| [Pay Worker](../../payroll/9-8-pay-worker.md) | A new advance given here follows the same approval limit |

## Masters

| Work | Special rule |
| --- | --- |
| [Parties](../../masters/10-1-parties.md) | Credit limit needs `masters.credit_limits`. Opening balance needs `finance.manual_ledger`. |
| [Quality Master](../../masters/10-2-quality-master.md), [Looms](../../masters/10-3-looms.md) | A Manager may add but not edit |
| [Process Types and Designs](../../masters/10-4-process-types-and-designs.md) | Both use one line |
| [Expense Heads](../../masters/10-5-expense-heads.md), [Accounts](../../masters/10-6-cash-and-bank-accounts.md) | Owner and Accountant |
| [Lists](../../masters/10-7-lists.md) | Owner only by default |

Masters have no Cancel. You make a record inactive with Edit.

## Reports

Each report group has one View line: production, stock, wastage, processing, finance, payroll, cost and profit. Hidden fields are also hidden in reports.

## Admin

| Screen | Who can really use it |
| --- | --- |
| Users, Roles | A custom role with View can open the page, but the server refuses every request. In practice: Owner. |
| Field Visibility, Feature Control, Field Help | The menu line appears for the Owner only, whatever the grid says |
| Settings | A custom role with View can read it. Only the Owner can save. |
| Audit Log, Integrity Check | Any role with View. By default: Owner and Accountant. |

See [Administration](../administration/index.md).

## Source and verification

- **Verified** by reading: `domain/permissions.py`, `domain/menu.py`, `ui/main_window.py`, `services/dashboard.py` (`cards`), `services/ops/*.py`, `services/payment_auth.py`, `services/masters.py`.
- Server copies of the rules: migrations 20270134, 20270135, 20270140, 20270150, 20270151, 20270170, 20270171, 20270172, 20270192, 20270197.
