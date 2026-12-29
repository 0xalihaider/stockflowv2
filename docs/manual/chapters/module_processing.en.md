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

**Fixed in version 0.2.0 (P1)** [R]: older versions showed an internal ID in the Detail View where the number of a printed,
packed or fent lot belongs. The number is now shown.

![Detail View before the fix of P1](screenshots/unpack_detail.png)

##### inhouse_packing

**Fixed in version 0.2.0 (P1)** [R]: older versions showed an internal ID in the Detail View where the number of a printed,
packed or fent lot belongs. The number is now shown.

**Also observed outside the documented modules [R]:** Sales Invoice, Lines, *Item* shows `grey|<ID>`; Dispatch Gatepass, Lines, *Item Waiting* shows `<ID>|packed_lot_id|<ID>`. Cause not investigated. Sales is not documented yet.
