# Built-in roles

StockFlow ships with four roles. This page describes their **shipped defaults**. The Owner can change every role except Owner, so your factory may differ. The exact table is on the [Permission matrix](matrix.md).

## Overview

| Role | Meant for | In one line |
| --- | --- | --- |
| Owner | The factory owner | Everything, always. The Owner role cannot be reduced. |
| Manager | The person who runs the floor | Enters daily work. Does not edit or cancel. Sees no salaries. |
| Accountant | The person who keeps the books | Records bills, payments and pay. Reads operations. |
| Viewer | A partner, auditor or guest | Looks only. Changes nothing. |

## Owner

The Owner has view, add, edit and cancel wherever they exist, and every flag. Some work is reserved for the Owner by name. No custom role can receive it:

- Users, roles, Field Visibility, Feature Control, Field Help and Settings changes.
- Sync Conflicts, and the queue of approval requests.
- Opening Stock.
- Approving cloth received above the processor allowance.
- Writing off an advance, or what is left of a final settlement.
- A personal pay rate that differs from the Rate Card.
- Doffing far above the beam length.
- Cancelling a cheque status. Decision PD-97 waits for the client's confirmation.
- Taking back a "Left Gate" tick on a Dispatch Gatepass.
- Locking a month.
- The PC code.

## Manager

- **Can** view and add in Operations, Processing, Sales, Than Tools, Yarn Use Change, Waste Disposal, Daily Expenses and Payment Invoices.
- **Can** view and add Parties, Qualities, Looms and Process Types, but not credit limits.
- **Cannot** edit or cancel. One setting changes this: **Manager can edit own entries the same day**. It is off by default. It covers only entries that the Manager made today.
- **Cannot** see Contract Earnings, Advances, Pay Sheets, Pay Worker or the Worker Ledger, and has no `view_salaries` flag.
- **Cannot** open Stock Adjustment, Opening Stock, the Cash and Bank Book or the Cost Sheet.
- **Decided by the Owner at first setup** (all off): payments and receipts, payables and receivables, finance reports, money cards, and viewing pay screens.

!!! note "A Manager sees money amounts"

    Ordinary money amounts on entries, such as a bill total, are not hidden from a Manager today. This is a temporary rule. See [Field Visibility](field-visibility.md).

## Accountant

- **Can** add and edit payments, receipts, cheques, expenses, purchase bills, payment invoices, advances and pay entries.
- **Can** cancel only in the Cash and Bank Book and in Purchase Bill. Other entries, such as payments and expenses, need the Owner to cancel them.
- **Can** view operations, processing, inventory and sales, and all reports.
- **Can** read the Audit Log and the Integrity Check.
- **Has** the flags `view_costs_profit` and `view_salaries`.
- **Cannot** approve large expenses or advances, override a credit limit, or lock a month.
- **Cannot** open Attendance. It is Owner only by default.

## Viewer

- Views Operations, Processing, Inventory views, Waste, Sales, Cheque Register, Daily Expenses, Masters and the four production-type reports.
- Has no access to payments, purchase bills, employees, pay, cost, profit or Admin.
- Cannot add anything.

## First setup questions

The first time an Owner signs in online, StockFlow shows **Choose what each role may do**. It asks eight questions. Every box starts empty, and an empty box means "no".

| Question | Role | What a tick gives |
| --- | --- | --- |
| May record payments and receipts | Manager | View and add |
| May see payables, receivables and the party ledger | Manager | View |
| May see payables, receivables and the party ledger | Viewer | View |
| May see the money cards on the Dashboard | Manager | View |
| May see worker earnings, advances, pay sheets and ledgers | Manager | View |
| May see the money cards on the Dashboard | Viewer | View |
| May see finance reports | Manager | View |
| May see finance reports | Viewer | View |

!!! warning "Pay screens need a flag too"

    Ticking the Manager's pay question gives the screens but not the `view_salaries` flag. Pay entries stay closed without the flag. Tick **both** in [Roles](../administration/roles-screen.md) if the Manager must see pay.

You can change every answer later in Admin.

## Source and verification

- **Verified** by reading: `domain/permissions.py`, `ui/setup_dialog.py`, `ui/controller.py`, `services/ops/service.py`, `services/ops/sales.py`, `services/ops/finance.py`.
- Owner-only rules on the server: migrations 20270134, 20270135, 20270148, 20270151, 20270155, 20270170, 20270171, 20270172, 20270192.
