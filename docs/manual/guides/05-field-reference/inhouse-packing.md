# Fields: Inhouse packing

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `inhouse_packing.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `item_id` | Printed lot or grey than to pack | — | — | — | — | required |
| `meters` | Meters taken from it | — | — | — | — | required |
| `packing_spec_id` | Piece length and pieces per pack | — | — | — | — | — |
| `piece_length_m` | Length of one piece in meters | — | — | — | — | required |
| `pieces_per_pack` | Pieces in one pack | — | — | — | — | required |
| `pieces` | Pieces packed | — | — | — | — | — |
| `output_unit` | Unit the lot is counted in | — | — | — | — | — |
| `pieces_per_unit` | Pieces in one unit of the lot | — | — | — | — | — |
| `fents` | Short leftover lengths, in meters | — | — | — | — | required |
| `material_cost` | Poly bags, cartons and labels | — | — | — | — | money |
| `employee_id` | Worker who packed, and how many pieces | — | — | — | — | — |
| `carton_nos` | Carton or bale numbers | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
| `item_no` | Number of the than or lot | — | — | — | — | — |
| `stage` | Grey or printed cloth | — | — | — | — | — |
| `quality_id` | Cloth quality (recipe) | — | — | — | — | — |
| `grade` | Quality grade of the cloth | — | — | — | — | — |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | — |
| `meters_used` | Meters used by the pieces | Calc | — | pieces x piece length | — | — |
| `loss` | Cloth lost in packing | Calc | — | meters taken - meters used - fents | — | — |
| `cost` | Cost of the cloth taken | — | — | — | — | money; hiding it also hides `inhouse_packing.cloth_cost` |
| `cloth_cost` | Cost of the cloth used | Calc | — | sum of source costs | — | money; hiding it also hides `inhouse_packing.cost_per_unit`, `inhouse_packing.cost_per_meter` |
| `cost_per_unit` | Cost of one piece | Calc | — | cost per meter x piece length | — | money; hiding it also hides `inhouse_packing.cloth_cost`, `inhouse_packing.cost_per_meter` |
| `cost_per_meter` | Cost of one meter packed | Calc | — | (cloth + material) / meters out | — | money; hiding it also hides `inhouse_packing.cloth_cost`, `inhouse_packing.cost_per_unit` |
