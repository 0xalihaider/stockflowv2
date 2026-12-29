# Fields: Waste sale

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `waste_sale.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Buyer of the waste | — | — | — | — | required |
| `weight` | Waste sold, in Pounds | — | — | — | — | required |
| `rate` | Price of one Pound of waste | — | — | — | — | required; money; hiding it also hides `waste_sale.amount` |
| `credit_days` | Days the buyer has to pay | — | — | — | — | required; money |
| `received_now` | Money received at the time of sale | — | — | — | — | required; money |
| `received_into` | Cash or bank account that got the money | — | — | — | — | — |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
| `amount` | Sale amount | Calc | — | Weight × Rate per Pound | — | money |
| `due_date` | Last date to pay | Calc | — | Bill date plus credit days | — | money |
| `gatepass_no` | Record of sold goods leaving the factory in a vehicle | — | — | — | — | — |
