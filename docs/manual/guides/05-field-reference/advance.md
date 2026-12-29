# Fields: Advance

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `advance.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `employee_id` | Worker who receives the money | — | — | — | — | required |
| `advance_type` | Advance against coming pay, or a larger loan repaid in instalments | — | — | — | — | required |
| `amount` | Money given | — | — | — | — | required; money |
| `paid_from` | Cash or bank account the money leaves | — | — | — | — | required |
| `recovery_plan` | How the money is taken back from pay | — | — | — | — | required |
| `instalment` | Amount taken back at each pay | — | — | — | — | money |
| `notes` | Why the money was given | — | — | — | — | — |
| `recovered` | Already taken back from pay | — | — | — | — | money |
| `outstanding` | Still receivable from the worker | — | — | — | — | money |
