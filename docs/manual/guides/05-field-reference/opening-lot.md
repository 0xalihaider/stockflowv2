# Fields: Opening lot

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `opening_lot.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `owner` | Own stock or a client's | — | — | — | — | required |
| `party_id` | The client, for their stock | — | — | — | — | — |
| `quality_id` | Cloth quality | — | — | — | — | required |
| `kind` | Printed, packed or fent | — | — | — | — | required |
| `piece_length_m` | Meters in one piece, for packed goods that may be opened later | — | — | — | — | — |
| `lot_no` | Lot number | — | — | — | — | — |
| `quantity` | Quantity in stock | — | — | — | — | — |
| `colour_way` | Colour way | — | — | — | — | — |
| `grade` | Grade | — | — | — | — | — |
| `cost_per_unit` | Cost of one unit | — | — | — | — | money |
