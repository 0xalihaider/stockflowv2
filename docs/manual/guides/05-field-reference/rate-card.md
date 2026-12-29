# Fields: Rate card

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `rate_card.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `job` | Kind of work the rate is for | — | — | — | — | required |
| `basis` | Paid per meter, piece, beam or day | — | — | — | — | required |
| `quality_id` | Cloth quality the rate is for; blank means all | — | — | — | — | — |
| `grade` | Cloth grade the rate is for; blank means all | — | — | — | — | — |
| `loom_type` | Loom type the rate is for; blank means all | — | — | — | — | — |
| `rate` | Rupees for one meter, piece, beam or day | — | — | — | — | required; needs `view_salaries`; money |
| `effective_from` | First day the rate applies | — | — | — | — | required |
| `effective_to` | Last day the rate applies; blank means no end | — | — | — | — | — |
| `notes` | Any remark about this rate | — | — | — | — | — |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
