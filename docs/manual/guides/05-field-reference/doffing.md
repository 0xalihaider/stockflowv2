# Fields: Doffing

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `doffing.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `loom_id` | Loom number | — | — | — | — | required |
| `beam_id` | Roller holding sized tana | — | — | — | — | — |
| `prev_beam_id` | Earlier beam, if this than began on it | — | — | — | — | — |
| `prev_meters` | Meters of this than woven from the earlier beam | — | — | — | — | — |
| `meters` | Measured length of the than, in meters | — | — | — | — | required |
| `grade` | Quality grade of the cloth | — | — | — | — | required |
| `fault_notes` | Faults seen in the cloth | — | — | — | — | — |
| `weight_kg` | Weight of the than in kg | — | — | — | — | — |
| `measured_gsm` | Grams per square meter | Calc | — | — | — | — |
| `cost` | Cost of this than | Calc | — | From the monthly cost sheet | — | money |
| `split_method` | How the than is shared between weavers | Calc | — | By shift meters since the last doff, equal, or typed % | — | — |
| `shares` | Each worker's share of this than, in percent | Calc | — | Must add up to 100% | — | money |
| `split_text` | Shares used for this than | — | — | — | — | — |
| `split_reason` | Why a worker's share is 0 | — | — | — | — | — |
| `employee_id` | Worker who shares in this than | — | — | — | — | — |
| `pct` | Share of the than, in percent | — | — | — | — | — |
