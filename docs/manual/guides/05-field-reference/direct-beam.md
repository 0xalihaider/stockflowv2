# Fields: Direct beam

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `direct_beam.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Client who sent the beams, or who sold them | — | — | — | — | required |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | required |
| `order_id` | Job Work Order this entry belongs to | — | — | — | — | — |
| `quality_id` | Cloth quality (recipe) | — | — | — | — | required |
| `rate` | Price of one bought beam | — | — | — | — | money; hiding it also hides `direct_beam.amount` |
| `amount` | Supplier bill for bought beams | Calc | — | Rate per beam × number of beams | — | money; hiding it also hides `direct_beam.rate` |
| `due_date` | Date the bill must be paid | Calc | — | Date + credit days | — | money |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `driver_name` | Name of the vehicle driver | — | — | — | — | — |
| `beam_no` | Roller holding sized tana | — | — | — | — | required |
| `ends` | Tana threads; per inch | — | — | — | — | required |
| `length` | Tana length on the beam, in meters | — | — | — | — | required |
| `weight` | Weight of sized yarn on the beam, in Pounds | — | — | — | — | — |
| `yarn_lbs` | Raw yarn in the beam, without size | Calc | — | Ends × Beam Length × 1.0936 ÷ (840 × Count) | — | — |
| `pickup_pct` | Weight added by size | Calc | — | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 | — | — |
| `count` | Yarn thickness; higher = finer | — | — | — | — | required |
