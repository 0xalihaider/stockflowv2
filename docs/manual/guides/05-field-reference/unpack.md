# Fields: Unpack

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `unpack.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `lot_id` | Packed lot to open | — | — | — | — | required |
| `units` | How many pieces or packs to open | — | — | — | — | required |
| `unpack_reason` | Why the goods are opened | — | — | — | — | required |
| `repack` | Pack the cloth again in this entry | — | — | — | — | — |
| `piece_length_m` | Length of one new piece in meters | — | — | — | — | — |
| `pieces` | Pieces packed again | — | — | — | — | — |
| `fents` | Short leftover lengths, in meters | — | — | — | — | — |
| `material_cost` | Poly bags, cartons and labels | — | — | — | — | money |
| `employee_id` | Worker who packed, and how many pieces | — | — | — | — | — |
| `notes` | Any note about this entry | — | — | — | — | — |
| `lot_no` | Number of the lot opened | — | — | — | — | — |
| `unit` | Unit of the lot | — | — | — | — | — |
| `meters` | Cloth in the units opened | — | — | — | — | — |
| `quality_id` | Cloth quality | — | — | — | — | — |
| `owner` | Own or client cloth | — | — | — | — | — |
| `loss` | Cloth lost in repacking | — | — | — | — | — |
| `cost_per_unit` | Cost of one new piece | — | — | — | — | money; hiding it also hides `unpack.cost_per_meter` |
| `cost_per_meter` | Cost of one meter | — | — | — | — | money; hiding it also hides `unpack.cost_per_unit` |
