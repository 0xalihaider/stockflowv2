# Who uses StockFlow

## The ten modules

A **module** is a group of screens. The modules are the headings of the menu on the left of the window.

| Module | What it is for | Usually used by |
| --- | --- | --- |
| [Dashboard](../../dashboard/index.md) | The day at a glance, in cards | Everybody, with different cards |
| [Operations](../../operations/index.md) | Yarn received, sizing, beams, weaving, doffing, job work orders | Manager, store keeper |
| [Processing](../../processing/index.md) | Printing and packing, outside or in the factory | Manager |
| [Inventory](../../inventory/index.md) | What is in stock and where it is; corrections; opening stock | Manager, Owner |
| [Sales](../../sales/index.md) | Invoices, gatepasses, returns, job work bills | Manager |
| [Finance](../../finance/index.md) | Bills, payments, cheques, cash and bank, expenses, cost sheet | Accountant, Owner |
| [Workers and Payroll](../../payroll/index.md) | Attendance, earnings, advances, pay sheets, worker ledger | Accountant, Owner |
| [Masters](../../masters/index.md) | Lists that everything else uses: parties, qualities, looms, accounts | Owner, Manager, Accountant |
| [Reports](../../reports/index.md) | Printed and exported summaries | Everybody, as allowed |
| [Admin](../../admin/index.md) | Users, permissions, switches, settings, audit log | Owner |

## The four roles

A **role** decides which screens a person sees and what they may do there. There are four possible actions: View, Add,
Edit and Cancel.

| Role | In short, by default |
| --- | --- |
| **Owner** | Sees and does everything. The only one who opens stock, adjusts stock, approves requests and manages users. |
| **Manager** | Runs the factory. Views and adds in Operations, Processing and most of Sales. Does not edit or cancel saved entries. |
| **Accountant** | Runs the money. Works in Finance and Payroll, and views Operations, Processing and Sales. |
| **Viewer** | Looks only. Sees no payroll and no Admin. |

These are the starting settings. The Owner can change them, so your factory may differ. The full table is in
[Roles and permissions](../roles-permissions/index.md).

!!! tip "A screen described here is missing on your PC?"
    There are two usual reasons. Your role may not include it, or the Owner may have switched the feature off in
    [Feature Control](../../admin/12-4-feature-control.md). A missing screen is not a fault.

## Which part is yours

| Your work | Start with |
| --- | --- |
| Receiving yarn, sizing, beams | [Bora Entry](../../operations/4-1-bora-entry.md), then [Sizing Input](../../operations/4-3-sizing-input.md) |
| Weaving shed | [Beam Loading](../../operations/4-6-beam-loading.md), [Daily Production](../../operations/4-7-daily-production.md), [Doffing](../../operations/4-8-doffing.md) |
| Sales and dispatch | [Sales Invoice](../../sales/7-1-sales-invoice.md), [Dispatch Gatepass](../../sales/7-2-dispatch-gatepass.md) |
| Accounts | [Payables](../../finance/8-1-payables.md), [Receivables](../../finance/8-5-receivables.md), [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md) |
| Payroll | [Employees](../../payroll/9-1-employees.md), [Contract Earnings](../../payroll/9-4-contract-earnings.md), [Pay Worker](../../payroll/9-8-pay-worker.md) |
| Owning the factory | [Dashboard](../../dashboard/3-1-dashboard.md), then [Administration](../administration/index.md) |

## Source and verification

- **Verified** (source read): menu names in `src/stockflow/domain/menu.py`; default rights in
  `src/stockflow/domain/permissions.py`.
- **Inferred**: the "usually used by" column combines the default rights with ordinary factory practice.
