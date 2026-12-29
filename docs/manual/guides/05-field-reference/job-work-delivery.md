# Fields: Job work delivery

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `job_work_delivery.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `order_id` | Job Work Order this entry belongs to | — | — | — | — | required |
| `party_id` | Client receiving the cloth | — | — | — | — | — |
| `quality_id` | Cloth quality (recipe) | — | — | — | — | — |
| `than_id` | Than being delivered | — | — | — | — | required |
| `meters` | Meters delivered | — | — | — | — | required |
| `ppi` | Picks per inch used for the bill | — | — | — | — | — |
| `picks` | Picks charged | Calc | — | Meters × PPI (× 1.0936 if the rate is per yard) | — | — |
| `rate` | Weaving fee from the order | — | — | — | — | money; hiding it also hides `job_work_delivery.amount` |
| `rate_basis` | Whether the fee is per pick or per meter | — | — | — | — | — |
| `processing_charges` | Printing or packing charges added | — | — | — | — | money |
| `tax` | Sales tax on the conversion bill | — | — | — | — | money |
| `amount` | Conversion bill amount | Calc | — | From meters and the order's rate, on the order's basis | — | money |
| `credit_days` | Days the client has to pay | — | — | — | — | required; money |
| `due_date` | Last date to pay | Calc | — | Bill date plus credit days | — | money |
| `vehicle_no` | Number of the vehicle that carried the goods | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
| `gatepass_no` | Record of sold goods leaving the factory in a vehicle | — | — | — | — | — |
