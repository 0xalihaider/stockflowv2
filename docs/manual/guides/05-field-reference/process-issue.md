# Fields: Process issue

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `process_issue.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `process_type_id` | Process the cloth is sent for, such as printing | — | — | — | — | required |
| `party_id` | Printer or packer the cloth goes to | — | — | — | — | required |
| `design_id` | Design or print number to print | — | — | — | — | — |
| `colour_way` | Colour way of the design | — | — | — | — | — |
| `packing_spec_id` | Piece length and packing asked for | — | — | — | — | — |
| `item_id` | Than or printed lot sent | — | — | — | — | required |
| `meters` | Meters sent; blank sends all that is in stock | — | — | — | — | required |
| `owner` | Whose cloth this is: our own or a job-work client's | — | — | — | — | — |
| `item_no` | Number of the than or lot | — | — | — | — | — |
| `stage` | Grey or printed cloth | — | — | — | — | — |
| `quality_id` | Cloth quality | — | — | — | — | — |
| `grade` | Grade of the cloth | — | — | — | — | — |
| `cost` | Cost of this than or lot, when known | — | — | — | — | money; hiding it also hides `process_issue.cost_sent` |
| `than_count` | Number of thans sent | Calc | — | count of thans | — | — |
| `lot_count` | Number of printed lots sent | Calc | — | count of lots | — | — |
| `cost_sent` | Cost of all the cloth sent; blank until every item has a cost | Calc | — | sum of item costs | — | money; hiding it also hides `process_issue.cost` |
| `rate` | Processing rate agreed | — | — | — | — | money; hiding it also hides `process_issue.expected_low`, `process_issue.expected_bill` |
| `rate_basis` | What the rate is charged per | — | — | — | — | required |
| `expected_low` | Lowest charge to expect, at the allowed loss | Calc | — | rate x quantity after allowed loss | — | money |
| `expected_bill` | Highest charge to expect, with no loss | Calc | — | rate x quantity | — | money |
| `expected_back` | Date the cloth should come back | — | — | — | — | — |
| `vehicle_no` | Vehicle that carries the cloth | — | — | — | — | — |
| `driver_name` | Driver of the vehicle | — | — | — | — | — |
| `notes` | Any note about this entry | — | — | — | — | — |
