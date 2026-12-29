# Fields: Loom

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `loom.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `loom_no` | Number of the loom | — | — | — | — | required |
| `loom_type` | Kind of loom | — | — | — | — | required |
| `width_in` | Widest cloth the loom can weave, in inches | — | — | — | — | required |
| `double_beam` | Tick if the loom runs two beams | — | — | — | — | hiding it also hides `loom.double_beam_text` |
| `double_beam_text` | Whether the loom runs two beams | — | — | — | — | — |
| `rpm` | Picks the loom throws per minute | — | — | — | — | — |
| `hall` | Hall or shed where the loom stands | — | — | — | — | — |
| `weavers` | Usual weaver of each shift | — | — | — | — | hiding it also hides `loom.weaver_names` |
| `weaver_names` | Names of the usual weavers | — | — | — | — | — |
| `default_weaver_id` | Old single weaver setting; use Weavers by Shift | — | — | — | — | — |
| `efficiency_target` | Efficiency we aim for on this loom | — | — | — | — | — |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
