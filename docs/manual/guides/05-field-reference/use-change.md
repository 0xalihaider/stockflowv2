# Fields: Use change

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `use_change.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `lot_id` | Yarn lot | — | — | — | — | required |
| `to_use` | Store it goes to | — | — | — | — | required |
| `lbs` | Weight moved | — | — | — | — | required |
| `change_reason` | Why | — | — | — | — | required |
| `from_use` | Store it comes from | — | — | — | — | — |
