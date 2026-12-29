# Fields: Sizing input

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `sizing_input.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Sizing factory that receives the yarn | — | — | — | — | required |
| `quality_id` | Cloth quality (recipe) | — | — | — | — | required |
| `ends` | Tana threads; per inch | — | — | — | — | required |
| `beam_length` | Tana length wanted on each beam, in meters | — | — | — | — | required |
| `beams` | Number of beams to be made | — | — | — | — | required |
| `rate` | Sizing charge per beam or per Pound | — | — | — | — | required; money; hiding it also hides `sizing_input.expected_bill`, `sizing_output.expected_bill`, `sizing_output.bill` |
| `rate_basis` | Whether the rate is per beam or per Pound | — | — | — | — | required |
| `order_id` | Job Work Order this entry belongs to | — | — | — | — | — |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `driver_name` | Name of the vehicle driver | — | — | — | — | — |
| `count` | Yarn thickness; higher = finer | — | — | — | — | — |
| `yarn_type` | Material of the yarn | — | — | — | — | — |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | — |
| `bags` | Yarn bag, usually 100 Pounds | — | — | — | — | — |
| `weight` | Yarn sent, in Pounds | — | — | — | — | required |
| `yarn_needed` | Yarn the ordered beams need | Calc | — | Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams | — | — |
| `spare` | Yarn sent above the need; minus means short | Calc | — | Weight sent − Yarn needed | — | — |
| `expected_cloth` | Cloth one beam should give | Calc | — | Beam Length ÷ (1 + Tana Crimp) | — | — |
| `expected_bill` | Sizing charge expected | Calc | — | Rate × number of beams, or Rate × Pounds sent | — | money |
| `gatepass_no` | Gatepass number from the old gatepass system; blank when it is switched off | — | — | — | — | — |
| `lot_id` | One batch of yarn from one bill | — | — | — | — | required |
