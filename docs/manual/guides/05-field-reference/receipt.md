# Fields: Receipt

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `receipt.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Party who pays | — | — | — | — | required |
| `amount` | Money of this entry | — | — | — | — | required; money |
| `account_id` | Account the money goes into | — | — | — | — | required |
| `mode` | Cash, bank transfer, cheque or online | — | — | — | — | required |
| `cheque_no` | Number printed on the cheque | — | — | — | — | — |
| `cheque_date` | Date written on the cheque | — | — | — | — | — |
| `cheque_bank` | Bank of the cheque | — | — | — | — | — |
| `reference` | Bank or slip reference | — | — | — | — | — |
| `notes` | Notes | — | — | — | — | — |
| `allocated` | Part set against this invoice | — | — | — | — | — |
| `advance` | Money kept as advance | — | — | — | — | money |
| `bill_no` | Invoice number | — | — | — | — | — |
| `bill_date` | Date of the invoice | — | — | — | — | — |
| `balance` | Still unpaid | — | — | — | — | money |
