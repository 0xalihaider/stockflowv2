# Fields: Attendance

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `attendance.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `employee_id` | Worker whose attendance this is | — | — | — | — | required |
| `attendance_status` | Present, absent, leave, half day or holiday | — | — | — | — | required |
| `in_time` | Time the worker came in (optional) | — | — | — | — | — |
| `out_time` | Time the worker left (optional) | — | — | — | — | — |
| `ot_hours` | Overtime hours worked that day | — | — | — | — | — |
