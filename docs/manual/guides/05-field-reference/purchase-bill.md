# Fields: Purchase bill

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `purchase_bill.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Supplier of the bill | — | — | — | — | required |
| `for_month` | Month whose cost this belongs to | — | — | — | — | — |
| `supplier_invoice_no` | Supplier's own bill number | — | — | — | — | — |
| `head_id` | Expense head | — | — | — | — | required |
| `description` | What was bought | — | — | — | — | — |
| `amount` | Money of this entry | — | — | — | — | required; money |
| `credit_days` | Days allowed to pay | — | — | — | — | required; money |
| `due_date` | Date plus credit days | — | — | — | — | money |
