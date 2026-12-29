# Fields: Yarn return

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `yarn_return.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Supplier the yarn goes back to | — | — | — | — | required |
| `entry_id` | Bora Entry the yarn came in on | — | — | — | — | required |
| `lot_id` | Lot that is being returned | — | — | — | — | required |
| `bags` | Number of bags returned | — | — | — | — | — |
| `lbs` | Weight returned in pounds | Calc | — | Bags × Pounds per bag of the lot | — | required |
| `rate_per_lb` | Rate of the lot per pound | — | — | — | — | money; hiding it also hides `yarn_return.amount` |
| `amount` | Value of the yarn returned; the payable to the supplier goes down by this much | Calc | — | Pounds × rate per Pound | — | money; hiding it also hides `yarn_return.rate_per_lb` |
| `return_reason` | Why the yarn goes back | — | — | — | — | required |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `driver_name` | Name of the vehicle driver | — | — | — | — | — |
