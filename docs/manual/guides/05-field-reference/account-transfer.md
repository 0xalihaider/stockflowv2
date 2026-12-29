# Fields: Account transfer

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `account_transfer.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `account_id` | Account the money leaves | — | — | — | — | required |
| `to_account_id` | Account the money enters | — | — | — | — | required |
| `amount` | Money of this entry | — | — | — | — | required; money |
| `notes` | Notes | — | — | — | — | — |
