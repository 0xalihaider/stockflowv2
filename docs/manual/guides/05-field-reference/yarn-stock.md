# Fields: Yarn stock

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `yarn_stock.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `lot_no` | One batch of yarn from one bill | — | — | — | — | — |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | — |
| `yarn_type` | Material of the yarn | — | — | — | — | — |
| `count` | Yarn thickness; higher = finer | — | — | — | — | — |
| `use` | Whether the yarn is for tana or bana | — | — | — | — | — |
| `opening` | Pounds brought in by Opening Stock | — | — | — | — | — |
| `received` | Pounds received into this lot | — | — | — | — | — |
| `sent` | Pounds sent to sizing | — | — | — | — | — |
| `returned` | Pounds sizing sent back | — | — | — | — | — |
| `issued` | Pounds given to looms | — | — | — | — | — |
| `purchase_return` | Yarn returned to the supplier or client, Pounds | — | — | — | — | — |
| `use_change` | Pounds moved between Tana and Bana | — | — | — | — | — |
| `adjusted` | Quantity changed by stock adjustments | — | — | — | — | — |
| `balance` | Pounds now in stock | Calc | — | Sum of stock movements | — | — |
| `rate_per_lb` | Cost of one Pound of this lot | — | — | — | — | money; hiding it also hides `yarn_stock.value` |
| `value` | Value of the balance | Calc | — | Balance Pounds × rate per Pound | — | money |
| `days` | Days it has been in stock | — | — | — | — | — |
