# Fields: Waste disposal

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `waste_disposal.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `waste_source` | Kind of waste | — | — | — | — | required |
| `owner` | Our waste or a client's | — | — | — | — | required |
| `lbs` | Weight disposed of | — | — | — | — | required |
| `action` | What is done with it | — | — | — | — | required |
| `party_id` | Who receives it | — | — | — | — | — |
| `rate` | Price per Pound when the waste is sold | — | — | — | — | money |
| `reuse_lot_id` | Bana lot it goes into | — | — | — | — | — |
| `disposal_reason` | Why | — | — | — | — | — |
| `notes` | Any note about this entry | — | — | — | — | — |
