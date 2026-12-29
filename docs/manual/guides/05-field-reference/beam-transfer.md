# Fields: Beam transfer

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `beam_transfer.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `loom_id` | Loom the beam is on now | — | — | — | — | required |
| `beam_id` | Which beam, on a two-beam loom | — | — | — | — | — |
| `to_loom_id` | Loom the beam moves to | — | — | — | — | required |
| `meters_left` | Tana left on the beam when moved | — | — | — | — | — |
| `move_reason` | Why the beam is moved | — | — | — | — | required |
