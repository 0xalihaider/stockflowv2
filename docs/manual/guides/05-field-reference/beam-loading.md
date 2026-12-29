# Fields: Beam loading

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `beam_loading.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `loom_id` | Loom number | — | — | — | — | required |
| `beam_id` | Roller holding sized tana | — | — | — | — | required |
| `fitter_id` | Fitter who knotted the beam on the loom | — | — | — | — | — |
| `weavers` | Weaver of each shift for this beam | — | — | — | — | — |
| `expected_finish` | Date the beam is expected to finish | — | — | — | — | — |
