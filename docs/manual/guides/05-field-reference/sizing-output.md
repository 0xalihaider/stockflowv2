# Fields: Sizing output

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `sizing_output.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `input_id` | Sizing Input these beams came from | — | — | — | — | required |
| `returned` | Yarn the sizing factory sent back, in Pounds | — | — | — | — | required |
| `close` | Tick when nothing more will come back | — | — | — | — | — |
| `claim_unreturned` | Claim the missing yarn from the sizing factory | — | — | — | — | — |
| `claim_amount` | Amount claimed for missing yarn | — | — | — | — | money; hiding it also hides `debit_note.amount` |
| `claim_expected` | Value of the unreturned yarn | Calc | — | Unreturned Pounds × lot cost per Pound | — | money; hiding it also hides `sizing_output.claim_amount` |
| `bill` | Sizing factory's bill amount | — | — | — | — | money; hiding it also hides `sizing_output.expected_bill` |
| `due_date` | Last date to pay | Calc | — | Bill date plus credit days | — | money |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `wastage` | Yarn lost in sizing, found when the order is closed | Calc | — | Sent − yarn in all beams − all returned | — | — |
| `wastage_pct` | Sizing wastage as a percentage | Calc | — | Wastage ÷ Sent × 100 | — | — |
| `expected_bill` | Sizing charge expected | Calc | — | Rate × number of beams, or Rate × Pounds charged | — | money; hiding it also hides `sizing_output.bill` |
| `debit_note_no` | Number of the debit note made for the claim | — | — | — | — | — |
| `gatepass_no` | Gatepass number from the old gatepass system; blank when it is switched off | — | — | — | — | — |
| `beam_no` | Roller holding sized tana | — | — | — | — | required |
| `ends` | Tana threads; per inch | — | — | — | — | required |
| `length` | Tana length on the beam, in meters | — | — | — | — | required |
| `weight` | Weight of sized yarn on the beam, in Pounds | — | — | — | — | — |
| `yarn_lbs` | Raw yarn in the beam, without size | Calc | — | Ends × Beam Length × 1.0936 ÷ (840 × Count) | — | — |
| `pickup_pct` | Weight added by size | Calc | — | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 | — | — |
