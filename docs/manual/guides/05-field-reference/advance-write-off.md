# Fields: Advance write off

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `advance_write_off.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `advance_id` | Advance that will not be recovered | — | — | — | — | required |
| `write_off_reason` | Why it is written off | — | — | — | — | required |
| `advance_no` | Number of the advance | — | — | — | — | — |
| `employee_id` | Worker it was receivable from | — | — | — | — | — |
| `amount` | Money written off | — | — | — | — | money |
| `expense_head` | Expense head the loss goes to | — | — | — | — | — |
