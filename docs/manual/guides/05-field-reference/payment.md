# Fields: Payment

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `payment.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Party being paid | — | — | — | — | required |
| `amount` | Money being paid | — | — | — | — | required; money |
| `account_id` | Cash or bank account that pays | — | — | — | — | required |
| `mode` | How it is paid: cash, bank transfer or cheque | — | — | — | — | required |
| `cheque_no` | Number printed on the cheque | — | — | — | — | — |
| `cheque_date` | Date written on the cheque | — | — | — | — | — |
| `reference` | Bank or slip reference | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
| `allocated` | Part of the payment set against this bill | — | — | — | — | — |
| `advance` | Money not set against any bill; used on later bills | Calc | — | Amount paid − amount allocated | — | money |
| `bill_no` | Payable / receivable | — | — | — | — | — |
| `bill_date` | Date of the bill | — | — | — | — | — |
| `balance` | Still unpaid on this bill | Calc | — | Bill total − payments set against it | — | money |
