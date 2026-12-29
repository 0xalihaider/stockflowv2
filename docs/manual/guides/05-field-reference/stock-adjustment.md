# Fields: Stock adjustment

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `stock_adjustment.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `place` | Store or stage where the stock was counted | — | — | — | — | required |
| `lot_id` | One batch of yarn from one bill | — | — | — | — | — |
| `than_id` | Roll of grey cloth | — | — | — | — | — |
| `waste_source` | Kind of waste counted | — | — | — | — | — |
| `processed_lot_id` | Printed, packed or fent lot | — | — | — | — | — |
| `issue_id` | Issue the cloth is out on | — | — | — | — | — |
| `item_id` | Than or lot on that issue | — | — | — | — | — |
| `counted` | Quantity found by counting | — | — | — | — | required |
| `adjust_reason` | Why the count differs | — | — | — | — | required |
| `system` | Quantity the app shows now | Calc | — | Sum of stock movements | — | — |
| `difference` | Gain or loss to be posted | Calc | — | Counted − System | — | — |
