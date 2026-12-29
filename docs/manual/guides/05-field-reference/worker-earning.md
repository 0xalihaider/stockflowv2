# Fields: Worker earning

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `worker_earning.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `entry_date` | Date the money was earned | — | — | — | — | — |
| `employee_id` | Worker who earned it | — | — | — | — | — |
| `source` | Entry the earning came from | — | — | — | — | — |
| `quality_id` | Cloth quality of the work | — | — | — | — | — |
| `grade` | Grade of the than | — | — | — | — | — |
| `quantity` | Meters, beams or days paid for | — | — | — | — | needs `view_salaries` |
| `rate` | Rate used when it was earned | — | — | — | — | needs `view_salaries`; money |
| `amount` | Rupees earned or adjusted | Calc | — | Than meters × share × rate | — | needs `view_salaries`; money |
| `paid_on` | Payment that covered this earning, oldest earnings first | — | — | — | — | — |
