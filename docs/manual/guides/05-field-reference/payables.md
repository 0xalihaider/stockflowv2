# Fields: Payables

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `payables.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `bill_no` | Payable / receivable | — | — | — | — | — |
| `party_name` | Name of the party | — | — | — | — | — |
| `bill_date` | Date of the bill | — | — | — | — | — |
| `due_date` | Last date to pay | Calc | — | Bill date plus credit days | — | money |
| `total` | Amount of the bill | — | — | — | — | money; hiding it also hides `payables.balance` |
| `paid` | Already paid on this bill | — | — | — | — | money |
| `balance` | Still to pay | Calc | — | Bill total − payments set against it | — | money |
| `days_overdue` | Days past the due date | — | — | — | — | — |
| `status` | Whether the bill is unpaid, partly paid or paid | — | — | — | — | — |
