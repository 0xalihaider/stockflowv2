# Fields: Bora entry

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `bora_entry.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Supplier or job-work client who sent the yarn | — | — | — | — | required |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | required |
| `order_id` | Job Work Order this entry belongs to | — | — | — | — | — |
| `invoice_no` | Supplier's own bill or challan number | — | — | — | — | — |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `driver_name` | Name of the vehicle driver | — | — | — | — | — |
| `driver_phone` | Driver's phone number | — | — | — | — | — |
| `credit_days` | Days allowed to pay this bill | — | — | — | — | required; money |
| `paid_now` | Money paid at the time of entry | — | — | — | — | required; money |
| `paid_from` | Cash or bank account that paid | — | — | — | — | — |
| `claim_supplier` | Claim the short weight from the supplier | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
| `total_bags` | Bags in all lines | Calc | — | Sum of bags of all lines | — | — |
| `total_lbs` | Weight that goes into stock | Calc | — | Sum of weighed Pounds of all lines | — | — |
| `short_excess_lbs` | Difference from the billed weight; minus means short | Calc | — | Weighed Pounds − Bill Pounds | — | — |
| `bill_total` | Amount of the supplier's bill | Calc | — | Sum of line amounts | — | money; hiding it also hides `yarn_stock.value` |
| `claim_amount` | Value of the short weight claimed | Calc | — | Short Pounds ÷ 10 × Rate per 10 Pounds | — | money |
| `debit_note_no` | Number of the debit note made for the claim | — | — | — | — | — |
| `due_date` | Last date to pay | Calc | — | Bill date plus credit days | — | money |
| `gatepass_no` | Gatepass number from the old gatepass system; blank when it is switched off | — | — | — | — | — |
| `yarn_type` | Material of the yarn | — | — | — | — | required |
| `count` | Yarn thickness; higher = finer | — | — | — | — | required |
| `use` | Whether the yarn is for tana or bana | — | — | — | — | required |
| `lot_no` | One batch of yarn from one bill | — | — | — | — | required |
| `bags` | Yarn bag, usually 100 Pounds | — | — | — | — | required |
| `lbs_per_bag` | Weight of one bag in Pounds | — | — | — | — | required |
| `bill_lbs` | Weight the supplier charges for | Calc | — | Bags × Pounds per bag | — | — |
| `weighed_lbs` | Weight found on our scale | — | — | — | — | — |
| `rate_per_10` | Price of 10 Pounds of yarn | — | — | — | — | required; money; hiding it also hides `bora_entry.rate_per_bag`, `bora_entry.rate_per_lb`, `bora_entry.cost_per_lb`, `bora_entry.amount`, `bora_entry.bill_total`, `bora_entry.claim_amount`, `yarn_stock.rate_per_lb`, `yarn_stock.value`, `yarn_return.rate_per_lb`, `yarn_return.amount` |
| `rate_per_lb` | Price of one Pound | Calc | — | Rate per 10 Pounds ÷ 10 | — | money |
| `cost_per_lb` | Cost of one Pound in stock | Calc | — | Amount ÷ Weighed Pounds | — | money; hiding it also hides `yarn_stock.rate_per_lb`, `yarn_stock.value` |
| `amount` | Amount of this line | Calc | — | Bill Pounds ÷ 10 × Rate per 10 Pounds | — | money; hiding it also hides `bora_entry.rate_per_bag`, `bora_entry.bill_total`, `bora_entry.cost_per_lb` |
| `rate_per_bag` | Price of one bag | Calc | — | Amount ÷ Bags | — | money |
