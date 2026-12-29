# Fields: Production

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `production.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `shift` | Shift of this entry | — | — | — | — | required |
| `loom_id` | Loom number | — | — | — | — | required |
| `beam_id` | Roller holding sized tana | — | — | — | — | — |
| `weaver_id` | Weaver who ran the loom in this shift | — | — | — | — | — |
| `pick_counter` | Reading of the loom's pick counter | — | — | — | — | — |
| `meters` | Cloth woven in this shift, in meters | — | — | — | — | required |
| `bana_lot_id` | Bana yarn lot given to the loom | — | — | — | — | — |
| `bana_lbs` | Bana yarn given to the loom, in Pounds | — | — | — | — | — |
| `stop_min` | Minutes the loom was stopped | — | — | — | — | — |
| `stop_reason` | Why the loom stopped | — | — | — | — | — |
| `max_meters` | Most the loom can weave in this shift | Calc | — | RPM × 60 ÷ (PPI × 39.37) × shift hours | — | — |
| `efficiency` | Real meters ÷ possible meters | Calc | — | Real meters ÷ possible meters | — | — |
| `running_efficiency` | Efficiency counting only the running time | Calc | — | Meters ÷ (RPM × (shift minutes − stop minutes) ÷ (PPI × 39.37)) × 100 | — | — |
| `bana_expected` | Bana these meters should use | Calc | — | Meters × bana Pounds per meter | — | — |
| `picks` | Picks woven | Calc | — | Meters × PPI (× 1.0936 if the pick rate is per yard) | — | — |
| `tana_used` | Tana used from the beam | Calc | — | Meters × (1 + Tana Crimp) | — | — |
| `loom_no` | Number of the loom | — | — | — | — | — |
| `beam_no` | Roller holding sized tana | — | — | — | — | — |
