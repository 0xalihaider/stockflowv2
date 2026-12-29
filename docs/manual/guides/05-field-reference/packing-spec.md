# Fields: Packing spec

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `packing_spec.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `name` | Name of this way of packing | — | — | — | — | required |
| `piece_length_m` | Length of one packed piece in meters | — | — | — | — | required |
| `pieces_per_pack` | Pieces in one pack | — | — | — | — | required |
| `packs_per_carton` | Packs in one carton | — | — | — | — | — |
| `material_cost_per_piece` | Cost of packing material used on one piece | — | — | — | — | money |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
