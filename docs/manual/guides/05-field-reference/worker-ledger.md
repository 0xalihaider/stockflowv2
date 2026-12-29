# Fields: Worker ledger

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `worker_ledger.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `date` | Date of the line | — | — | — | — | — |
| `type` | Earned, advance, paid and so on | — | — | — | — | — |
| `reference` | Number of the entry; click to open it | — | — | — | — | — |
| `description` | What the line is for | — | — | — | — | — |
| `earned` | Money added for the worker | — | — | — | — | needs `view_salaries`; money |
| `paid` | Money given to or taken from the worker | — | — | — | — | needs `view_salaries`; money |
| `balance` | Running balance | — | — | — | — | needs `view_salaries`; money |
| `dr_cr` | Receivable or payable | — | — | — | — | needs `view_salaries` |
