# Fields: Employee

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `employee.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `name` | Worker's name | — | — | — | — | required |
| `job` | Work the employee does | — | — | — | — | required |
| `default_looms` | Looms and shifts this worker runs, set on the Looms screen | — | — | — | — | — |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
| `pay_type` | Fixed salary or paid by work | — | — | — | — | required; needs `view_salaries` |
| `father_name` | Father's name | — | — | — | — | needs `view_salaries` |
| `cnic` | National identity card number | — | — | — | — | needs `view_salaries` |
| `phone` | Phone number | — | — | — | — | needs `view_salaries` |
| `address` | Postal address | — | — | — | — | needs `view_salaries` |
| `rate` | Monthly salary | — | — | — | — | needs `view_salaries`; money |
| `working_days` | Days in a full month of salary | — | — | — | — | needs `view_salaries` |
| `ot_factor` | Multiplier for overtime pay | — | — | — | — | needs `view_salaries` |
| `contract_basis` | What a contract worker is paid for | — | — | — | — | needs `view_salaries` |
| `rate_override` | A special rate for this worker instead of the rate card | — | — | — | — | needs `view_salaries`; money |
| `pay_cycle` | How often this worker is normally paid | — | — | — | — | needs `view_salaries` |
| `effective_date` | Date the new pay type or salary starts | — | — | — | — | needs `view_salaries` |
| `joining_date` | Date the employee joined | — | — | — | — | needs `view_salaries` |
| `leaving_date` | Date the employee left | — | — | — | — | needs `view_salaries` |
| `opening_balance` | Wages payable (+) or advance receivable (-) on go-live day | — | — | — | — | needs `view_salaries`; money |
| `opening_date` | Date of the opening balance | — | — | — | — | needs `view_salaries` |
| `opening_reason` | Why the opening balance was changed | — | — | — | — | needs `view_salaries` |
| `linked_user_id` | App login of this employee | — | — | — | — | needs `view_salaries` |
| `current_balance` | Payable to the worker now; below zero is receivable from the worker | — | — | — | — | needs `view_salaries`; money |
| `pay_history` | Every change of pay type or salary with its date | — | — | — | — | needs `view_salaries`; money |
