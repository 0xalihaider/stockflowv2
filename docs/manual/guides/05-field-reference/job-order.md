# Fields: Job order

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `job_order.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `party_id` | Client who wants the cloth woven | — | — | — | — | required |
| `quality_id` | Cloth quality (recipe) | — | — | — | — | required |
| `meters` | Cloth ordered, in meters | — | — | — | — | required |
| `rate` | Weaving fee agreed with the client | — | — | — | — | required; money; hiding it also hides `job_work_delivery.rate`, `job_work_delivery.amount` |
| `rate_basis` | Whether the fee is per pick or per meter | — | — | — | — | required |
| `wastage_pct` | Yarn wastage the client allows | — | — | — | — | required |
| `processing_allowed` | Whether we may print or pack this client's cloth | — | — | — | — | — |
| `closed` | Tick when the order is finished | — | — | — | — | — |
| `notes` | Any remark you want to keep | — | — | — | — | — |
