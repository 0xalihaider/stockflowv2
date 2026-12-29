# Fields: Beam finish

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `beam_finish.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `load_id` | Beam loading that is being finished | — | — | — | — | required |
| `meters_left` | Tana left on the beam, in meters | — | — | — | — | — |
| `beam_end` | What to do with the left yarn: waste or reuse | — | — | — | — | — |
| `last_than_crosses` | The last than will be cut together with the next beam | — | — | — | — | — |
