# Fields: Party

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `party.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `party_name` | Name of the party | — | — | — | — | required |
| `party_type` | Company or person | — | — | — | — | required |
| `roles` | What we do with them: supplier, buyer, sizing and so on | — | — | — | — | required |
| `contact_person` | Person to talk to | — | — | — | — | — |
| `phone` | Phone number | — | — | — | — | — |
| `address` | Postal address | — | — | — | — | — |
| `city` | City | — | — | — | — | — |
| `ntn` | National Tax Number | — | — | — | — | — |
| `strn` | Sales Tax Registration Number | — | — | — | — | — |
| `cnic` | National identity card number | — | — | — | — | — |
| `opening_balance` | Receivable or payable when the party was added | — | — | — | — | money |
| `opening_side` | Receivable or payable | — | — | — | — | — |
| `opening_date` | Date the opening balance is as of | — | — | — | — | — |
| `opening_reason` | Why the opening balance was changed | — | — | — | — | — |
| `credit_limit` | Highest receivable or payable; days to pay | — | — | — | — | money |
| `credit_days` | Highest receivable or payable; days to pay | — | — | — | — | money |
| `over_limit_action` | Warn or block when the credit limit is crossed | — | — | — | — | money |
| `overdue_block_days` | Block new sales if a bill is overdue more than this many days | — | — | — | — | money |
| `default_rate` | Usual sizing rate per beam with this party | — | — | — | — | money |
| `rate_grey_m` | Usual sale rate of one meter of grey cloth | — | — | — | — | money |
| `rate_printed_m` | Usual sale rate of one meter of printed cloth | — | — | — | — | money |
| `rate_packed_m` | Usual sale rate of one meter of packed cloth | — | — | — | — | money |
| `rate_printing_m` | Usual printing charge per meter | — | — | — | — | money |
| `rate_packing_pc` | Usual packing charge per piece | — | — | — | — | money |
| `rate_conversion_pick` | Usual job-work fee per pick | — | — | — | — | money |
| `delivery_addresses` | Places where this party takes delivery, one address per line | — | — | — | — | — |
| `cloth_held` | Meters of cloth now lying with this processor | Calc | — | Sum of stock movements at this processor | — | — |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
