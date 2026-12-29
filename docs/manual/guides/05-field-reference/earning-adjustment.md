# Fields: Earning adjustment

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `earning_adjustment.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `employee_id` | Worker whose earnings are corrected | — | — | — | — | required |
| `amount` | Rupees added (+) or taken back (−) | — | — | — | — | required; money |
| `adjust_reason` | Why the earning is adjusted | — | — | — | — | required |
| `linked_id` | Entry this adjustment is about, if any | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
