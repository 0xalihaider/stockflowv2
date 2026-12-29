# Fields: Final settlement

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `final_settlement.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `employee_id` | Worker who is leaving | — | — | — | — | required |
| `paid_from` | Account the money is paid from or received into | — | — | — | — | — |
| `notes` | Note on the settlement | — | — | — | — | — |
| `month` | Salary month settled | — | — | — | — | — |
| `working_days` | Working days of a month | — | — | — | — | — |
| `days_present` | Days worked up to the leaving date | — | — | — | — | — |
| `ot_hours` | Overtime hours not yet paid | — | — | — | — | — |
| `deduction_reason` | Why money is deducted | — | — | — | — | — |
| `write_off` | Owner writes off what is still receivable from the worker | — | — | — | — | money |
| `write_off_reason` | Why it is written off | — | — | — | — | — |
| `monthly_salary` | Salary of a full month | — | — | — | — | needs `view_salaries`; money |
| `earned_salary` | Salary up to the leaving date | — | — | — | — | needs `view_salaries`; money |
| `ot_amount` | Money for the overtime | — | — | — | — | needs `view_salaries`; money |
| `bonus` | Extra money given on leaving | — | — | — | — | needs `view_salaries`; money |
| `gross` | Salary, overtime and bonus together | — | — | — | — | needs `view_salaries`; money |
| `other_deduction` | Money taken off, with a reason | — | — | — | — | needs `view_salaries`; money |
| `balance_before` | Ledger balance before this entry; minus = receivable from worker | — | — | — | — | needs `view_salaries`; money |
| `advance_outstanding` | Advances not yet recovered | — | — | — | — | needs `view_salaries`; money |
| `amount` | Money paid to the worker now | — | — | — | — | needs `view_salaries`; money |
| `received` | Cash the worker pays back | — | — | — | — | needs `view_salaries`; money |
| `written_off_amount` | Money forgiven | — | — | — | — | needs `view_salaries`; money |
| `expense_head` | Expense head that carries a write-off | — | — | — | — | needs `view_salaries` |
| `balance_after` | Balance left after settling; 0 = closed | — | — | — | — | needs `view_salaries`; money |
