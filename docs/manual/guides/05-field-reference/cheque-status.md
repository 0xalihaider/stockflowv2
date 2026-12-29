# Fields: Cheque status

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `cheque_status.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | What happened to the cheque | — | — | — | — | required |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `cheque_id` | The cheque | — | — | — | — | required |
| `account_id` | Account it was deposited to | — | — | — | — | — |
| `bounce_charge` | Charge for a bounced cheque | — | — | — | — | money |
| `notes` | Notes | — | — | — | — | — |
| `cheque_no` | Cheque number | — | — | — | — | — |
| `amount` | Cheque amount | — | — | — | — | money |
| `party_id` | Party of the cheque | — | — | — | — | — |
