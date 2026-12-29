# Fields: Sales invoice

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `sales_invoice.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Who buys | — | — | — | — | required |
| `delivery_address` | Where the goods go | — | — | — | — | — |
| `item` | What is sold or moved | — | — | — | — | required |
| `quantity` | How much; empty means all of it | — | — | — | — | — |
| `rate` | Price of one unit | — | — | — | — | required; money |
| `amount` | Quantity times rate | — | — | — | — | money |
| `subtotal` | Sum of the lines | — | — | — | — | money |
| `discount` | Taken off the amount | — | — | — | — | money |
| `freight` | Freight charged | — | — | — | — | money |
| `other_charges` | Other charges | — | — | — | — | money |
| `tax` | Sales tax | — | — | — | — | money |
| `total` | Receivable from the buyer | — | — | — | — | money |
| `received_now` | Money received with this sale | — | — | — | — | money |
| `received_into` | Account the money goes into | — | — | — | — | — |
| `credit_days` | Days to pay | — | — | — | — | money |
| `due_date` | Pay by | — | — | — | — | money |
| `override_reason` | Why the credit limit is passed | — | — | — | — | — |
| `cost_of_goods` | What the goods cost us | — | — | — | — | needs `view_costs_profit`; money |
| `gross_profit` | Amount less discount and cost | — | — | — | — | needs `view_costs_profit`; money |
| `cost_note` | Whether the cost is final or still provisional | — | — | — | — | needs `view_costs_profit` |
| `vehicle_no` | Vehicle number | — | — | — | — | — |
| `driver_name` | Driver | — | — | — | — | — |
| `notes` | Notes | — | — | — | — | — |
