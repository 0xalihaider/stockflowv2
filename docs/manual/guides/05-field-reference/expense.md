# Fields: Expense

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `expense.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `head_id` | Expense head | — | — | — | — | required |
| `for_month` | Month whose cost this belongs to | — | — | — | — | — |
| `description` | What it was for | — | — | — | — | — |
| `paid_to` | Who was paid | — | — | — | — | — |
| `amount` | Money of this entry | — | — | — | — | required; money |
| `paid_from` | Account that pays; blank means on credit | — | — | — | — | — |
| `party_id` | Party the amount is payable to, when on credit | — | — | — | — | — |
| `credit_days` | Days allowed to pay | — | — | — | — | required; money |
| `due_date` | Date plus credit days | — | — | — | — | money |
| `loom_id` | Loom the cost is for | — | — | — | — | — |
