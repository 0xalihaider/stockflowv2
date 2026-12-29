# Fields: Client yarn return

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `client_yarn_return.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `order_id` | Job Work Order the yarn came in for | — | — | — | — | required |
| `party_id` | Client the yarn goes back to | — | — | — | — | — |
| `lot_id` | Client yarn lot that is being returned | — | — | — | — | required |
| `lbs` | Weight returned in pounds | — | — | — | — | required |
| `return_reason` | Why the yarn goes back | — | — | — | — | required |
| `vehicle_no` | Vehicle that carries the yarn | — | — | — | — | — |
