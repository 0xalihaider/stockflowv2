# Fields: Account

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `account.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `name` | Name of the cash or bank account | — | — | — | — | required |
| `type` | Cash or bank | — | — | — | — | required |
| `bank` | Bank name | — | — | — | — | — |
| `account_no` | Bank account number | — | — | — | — | — |
| `iban` | International bank account number (IBAN) | — | — | — | — | — |
| `opening_balance` | Money in the account at the start | — | — | — | — | required; money |
| `opening_date` | Date the opening balance is as of | — | — | — | — | — |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
