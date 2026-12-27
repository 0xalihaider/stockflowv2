**Evidence tags:** [R] run on a throw-away database (`tools/docs_processing.py`), [S] read in source code,
[U] seen on screen, [NV] Needs Verification.

#### Module overview
Processing turns grey cloth into printed or packed cloth, at an outside processor or in the factory.

```mermaid
flowchart LR
  G[Grey thans] --> PI[Send for Processing] --> PR[Receive from Processing] --> PL[Printed or packed lots]
  G --> IP[In-house Packing] --> PK[Packed lots and fents]
  PL --> IP
  PK --> UP[Unpack / Re-process]
  PI -.still out.-> SP[Stock at Processors]
```

Saving, editing, cancelling and sync work as described under Operations. Switch `processing` hides the module;
`in_house_packing` hides In-house Packing. [S]

<!-- module-extension -->

#### Submodules of this module
| Submodule | Purpose | Gets from | Gives to |
|---|---|---|---|
| Send for Processing | Cloth to printer or packer | Cloth Stock | Receive, Stock at Processors |
| Receive from Processing | Lots back, loss, bill, claim | Send for Processing | Cloth Stock, payables |
| In-house Packing | Pack into pieces in the factory | Cloth Stock | Packed lots, wages |
| Unpack / Re-process | Open packed goods | Packed lots | Cloth Stock |
| Stock at Processors | What each processor holds | Send and Receive | Statement |

#### Who can do what (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Applies to every submenu of this module (`domain/permissions.py`) [S]. The Owner may change these. Only the Owner screens were run [R].

#### Defect register (27-12-2026)

Open defects. No application code was changed.

##### unpack

**Defect P1: internal ID shown instead of a processed lot number**

| Item | Detail |
|---|---|
| Actual behaviour | Summary row *Packed Lot* shows an ID such as `b249d548-ce64-49ff-9cee-a65906ff8f24`; the Lines tab column *Sources* shows `packed_lot_id: <ID>`. |
| Expected outcome (wanted result, not a confirmed business rule) | The packed lot number, for example PK-0001, in both places. |
| Steps to reproduce | 1. Unpack / Re-process: open a packed lot and save. 2. Click the entry in the list. 3. Read Summary and Lines. |
| Affected views | Unpack Detail View: Summary and Lines. |
| User impact | The user cannot read which lot was opened from those places. The Summary also has a *Lot no* row with the number. Print / PDF: not checked. |
| Technical cause | `services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`). |
| Source evidence | `_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in `migrations/0055_opening_stock.sql`. |
| Database relationship | The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to `processed_lot.id`; the number is `processed_lot.lot_no`. |
| Code change required | Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file was changed. The line-tab key names would remain. |
| Verification status | [R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S] |

![P1](screenshots/unpack_detail.png)

##### inhouse_packing

**Defect P1: internal ID shown instead of a processed lot number**

| Item | Detail |
|---|---|
| Actual behaviour | Lines tab column *Sources* shows `printed_lot_id: <ID> · meters: 200`. |
| Expected outcome (wanted result, not a confirmed business rule) | The printed lot number, for example PL-0001, with a readable label. |
| Steps to reproduce | 1. In-house Packing: pack a printed lot and save. 2. Click the entry. 3. Open the Lines tab. |
| Affected views | In-house Packing Detail View: Lines. |
| User impact | The source lot of a packed lot cannot be read from that column. Print / PDF: not checked. |
| Technical cause | `services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`). |
| Source evidence | `_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in `migrations/0055_opening_stock.sql`. |
| Database relationship | The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to `processed_lot.id`; the number is `processed_lot.lot_no`. |
| Code change required | Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file was changed. The line-tab key names would remain. |
| Verification status | [R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S] |

**Also observed outside the documented modules [R]:** Sales Invoice, Lines, *Item* shows `grey|<ID>`; Dispatch Gatepass, Lines, *Item Waiting* shows `<ID>|packed_lot_id|<ID>`. Cause not investigated. Sales is not documented yet.
