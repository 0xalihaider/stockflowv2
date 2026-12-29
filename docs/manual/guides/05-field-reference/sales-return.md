# Fields: Sales return

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `sales_return.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `return_reason` | Why it came back | — | — | — | — | required |
| `item` | What is sold or moved | — | — | — | — | required |
| `quantity` | How much; empty means all of it | — | — | — | — | — |
| `return_grade` | Grade as it came back | — | — | — | — | — |
| `amount` | Quantity times rate | — | — | — | — | money |
| `settle` | Keep as advance or pay back | — | — | — | — | — |
| `account_id` | Account the refund comes from | — | — | — | — | — |
| `invoice_no` | Invoice number | — | — | — | — | — |
| `total` | Receivable from the buyer | — | — | — | — | money |
| `refund` | Money paid back | — | — | — | — | money |
| `notes` | Notes | — | — | — | — | — |
| `party_id` | Who buys | — | — | — | — | — |
