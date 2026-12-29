# Fields: Pay worker

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `pay_worker.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `employee_id` | Worker being paid | — | — | — | — | required |
| `paid_from` | Cash or bank account the money leaves | — | — | — | — | required |
| `notes` | Anything to remember about this payment | — | — | — | — | — |
| `deduction_reason` | Why it is deducted | — | — | — | — | — |
| `sheet_id` | Pay sheet paid first, if any | — | — | — | — | — |
| `amount` | Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance | — | — | — | — | needs `view_salaries`; money |
| `other_deduction` | Taken off before paying, with a reason | — | — | — | — | needs `view_salaries`; money |
| `unpaid` | Earned and not yet paid, before advances are taken off | — | — | — | — | needs `view_salaries`; money |
| `advance_outstanding` | Advances and loans not yet recovered | — | — | — | — | needs `view_salaries`; money |
| `net_payable` | Payable to the worker now; nothing if receivable | — | — | — | — | needs `view_salaries`; money |
| `advance_recovered` | Advances this payment takes back, oldest first | — | — | — | — | needs `view_salaries`; money |
| `new_advance` | Paid above what was unpaid: becomes a new advance | — | — | — | — | needs `view_salaries`; money |
| `balance_after` | Worker's balance after this payment; minus = receivable from the worker | — | — | — | — | needs `view_salaries`; money |
