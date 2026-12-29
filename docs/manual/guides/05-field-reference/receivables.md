# Fields: Receivables

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `receivables.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `bill_no` | Invoice number | — | — | — | — | — |
| `party_name` | Party | — | — | — | — | — |
| `bill_date` | Date of the invoice | — | — | — | — | — |
| `due_date` | Last day to pay | — | — | — | — | money |
| `total` | Invoice total | — | — | — | — | money; hiding it also hides `receivables.balance` |
| `received` | Money received | — | — | — | — | money |
| `balance` | Still unpaid | — | — | — | — | money |
| `days_overdue` | Days past the due date | — | — | — | — | — |
| `status` | Paid, partly paid or unpaid | — | — | — | — | — |
| `credit_limit` | Highest receivable allowed | — | — | — | — | money |
| `limit_used` | Share of the limit used | — | — | — | — | money |
