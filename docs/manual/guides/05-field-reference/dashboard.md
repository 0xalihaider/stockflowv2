# Fields: Dashboard

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `dashboard.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `they_owe` | Total receivable | — | — | — | — | money |
| `we_owe` | Total payable to parties | — | — | — | — | money |
| `due_this_week` | Bills to pay in 7 days | — | — | — | — | money |
| `overdue_buyers` | Invoices past their due date | — | — | — | — | money |
| `cash_in_hand` | Money in cash accounts | — | — | — | — | money |
| `bank_balance` | Money in banks and wallets | — | — | — | — | money |
| `pending_cheques` | Received cheques not cleared | — | — | — | — | — |
| `over_limit` | Buyers above their credit limit | — | — | — | — | money |
| `sales_month` | Sales less returns this month | — | — | — | — | money |
| `expenses_month` | Expenses, salaries and contract earnings | — | — | — | — | needs `view_salaries`; money |
| `meters_month` | Meters doffed this month | — | — | — | — | — |
| `cost_per_meter` | Rough cost of one meter so far | — | — | — | — | needs `view_costs_profit`; money |
| `where_is` | Cloth at each stage | — | — | — | — | — |
| `too_long` | Cloth at processors beyond the alert days | — | — | — | — | — |
| `owed_workers` | Net payable to workers | — | — | — | — | needs `view_salaries`; money |
| `advances_out` | Total receivable from workers | — | — | — | — | needs `view_salaries`; money |
| `pending_boras` | Yarn lots with stock | — | — | — | — | — |
| `pending_sizings` | Sizing orders not fully back | — | — | — | — | — |
| `looms` | Looms by status | — | — | — | — | — |
| `unsold` | Cloth older than the set days | — | — | — | — | — |
| `awaiting_dispatch` | Sold and not yet left | — | — | — | — | — |
| `pending_exits` | Gatepasses not yet left | — | — | — | — | — |
| `integrity_alerts` | Balances that do not add up | — | — | — | — | — |
| `approvals` | Requests waiting for approval | — | — | — | — | — |
