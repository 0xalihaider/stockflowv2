#### 1. Business Purpose
Opens packed pieces again, to sell them loose or pack them to a different length.

##### Real-world purpose
A customer wants another piece length, or loose cloth. Packed pieces are opened. The stock must move back from
"pieces" to meters, or into a new packed lot, without losing the trace to the original rolls.

##### When to use it, before you start and common mistakes

- **When to use it:** Packed goods must be opened, because of a new order, damage or another pack size.
- **Before you start:** A packed lot with stock.
- **Example (DEMO DATA):** 8 pieces of 2.5 m are opened. Packed stock falls by 8 and printed stock rises by 20 m.

Common mistakes:

- Forgetting **Pack again now** when the goods are repacked at once.

#### 2. UI Overview
![With data](screenshots/unpack_data.png)
![Detail View](screenshots/unpack_detail.png)
![Dropdown](screenshots/unpack_dropdown.png)

##### The screen in parts
List; form with lot, count and reason; repack fields that matter only when **Pack again now** is ticked; packer
lines.

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the lot was made |
| Packed Lot | Dropdown | Required |
| Pieces / Packs to Open | Manual | Whole, not above stock |
| Reason | Manual | Required |
| Pack again now | Checkbox | |
| New Piece Length (m), New Pieces Packed, Fents (m), Packing Material Cost | When repacking | Cannot need more meters than opened |
| Notes; Packer, Pieces (repack only) | Manual | |

Calculated: Meters Opened, Loss, Lot Cost per Meter and per Piece.

##### Fields that need care
- **Pieces / Packs to Open** is in the unit of the lot.
- **Reason** is compulsory and shows in history.
- **New Piece Length** and **New Pieces Packed** must fit within the meters opened.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Unpack | Filled by the app, can be changed | Date | Date of the entry |
| **Packed Lot** | Unpack | Yes | Choose from the list | Packed lot to open |
| **Pieces / Packs to Open** | Unpack | Yes | Number | How many pieces or packs to open |
| **Reason** | Unpack | Yes | Text | Why the goods are opened |
| **Pack again now** | Unpack | No | Tick box | Pack the cloth again in this entry |
| **New Piece Length (m)** | Repacking | Only if repacking | Number | Length of one new piece in meters |
| **New Pieces Packed** | Repacking | Only if repacking | Number | Pieces packed again |
| **Fents (m)** | Repacking | No | Number | Short leftover lengths, in meters |
| **Packing Material Cost** | Repacking | No | Number | Poly bags, cartons and labels |
| **Notes** | Repacking | No | Text | Any note about this entry |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Packer (repack only)** | Choose from the list | Worker who packed, and how many pieces |
| **Pieces** | Number | Pieces packed again |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Packer lines only, used when repacking.

| Button | Result |
|---|---|
| Pack again now | Enables the repack fields |
| Add line / Remove line | Packers of the repack |
| Save | Opens (and repacks) |
| Cancel entry | Original lot restored, unless the new stock was used |

![Cancel entry reason prompt](screenshots/unpack_cancel_prompt.png)

#### 5. Step-by-Step Workflow
Choose the lot, number to open and reason; optionally tick Pack again now and enter the new pieces; Save.

##### Walk-through [R]
**Open only:** choose lot → 8 pieces → reason → Save. Packed −8, Printed +20 m as PL-0004.

**Open and repack:** also tick Pack again now → length 2 m, pieces 9, fents 1 → Save. Loss 1 m.

#### 6. Business Logic
- Without repack: processed cloth becomes a new printed lot; cloth packed straight from grey goes back to its thans.
- With repack: new packed lot and fents; the difference is loss.
- Packers earn again when contract pay is on.

Runtime [R]: open 8 of PK-0001 → Packed −8, Printed +20 m (PL-0004). Open 8 and repack as 9 × 2 m, 1 m fents →
Packed −8, +9, Fents +1, loss 1 m.

Runtime [R], cloth packed straight from grey: opening 8 pieces → Packed −8, Grey cloth +20 m back to the than.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Meters Opened | Units × meters per unit of the lot |
| Loss | Meters opened − (new pieces × new length + fents) |
| New lot cost | (Cost of opened cloth + material) ÷ meters out |

##### All checks (source: `Unpack.build`)
| Check | Message |
|---|---|
| Lot | `lot_id: choose a packed lot`; `date: is before <no> was made` |
| Count | `units: whole numbers only`; `<no> has only <n> <unit>` |
| Reason | `unpack_reason: required` |
| Repack | `pieces: enter the pieces packed or the fents`; `the pieces and fents need more than the <n> m opened` |
| Back to thans | `a than of this lot is no longer there`; `more meters than the lot took from its thans` |
| Lot number | `lot <no> is already used` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `unpack` | `private.doc_unpack` `supabase/migrations/20270163000000_unpack.sql:48` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Packed −. Then either a printed lot, a return to the source thans, or a new packed lot plus fents and a loss movement.
Earnings when repacked and contract pay is on.

#### 9. Technical Mapping
`SPECS["unpack"]`, `UnpackPage`; `services/ops/unpack.py` (`Unpack`); server `private.doc_unpack`; view
`processed_lot`. Permission `processing.unpack`.

Full path from screen cell to table for the line fields: `Technical_Mapping.md` section 2a.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `unpack` | Date | `date` | - | Confirmed from source |
| `unpack` | Packed Lot | `lot_id` | - | Confirmed from source |
| `unpack` | Pieces / Packs to Open | `units` | - | Confirmed from source |
| `unpack` | Reason | `unpack_reason` | - | Confirmed from source |
| `unpack` | Pack again now | `repack` | - | Confirmed from source |
| `unpack` | New Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `unpack` | New Pieces Packed | `pieces` | - | Confirmed from source |
| `unpack` | Fents (m) | `fents` | - | Confirmed from source |
| `unpack` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `unpack` | Notes | `notes` | - | Confirmed from source |
| `unpack` | Packer (repack only) (line) | `employee_id` | `worker_line.employee_id` | UI and local DB: runtime-confirmed. Server: source only, not run |
| `unpack` | Pieces (line) | `pieces` | - | Confirmed from source |

#### 10. Module Dependencies
Gets packed lots. Returns cloth to Grey or Printed stock, or makes new packed lots.

#### 11. Error Handling
| Case | Message |
|---|---|
| No reason [R] | `unpack_reason: required` |
| Too many [R] | `units: PK-0001 has only 78.00 pcs` |
| Repack needs too much [S] | `the pieces and fents need more than the 20 m opened` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Lot packed straight from grey | Cloth returns to its thans | [R] |
| Source than already used elsewhere | Refused | [S] |
| Client-owned lot | Stays the client's | [S] |

#### 13. Testing Scenarios
Open loose; repack shorter; open more than stock; cancel and check the original lot returns.

#### 14. Known Issues
Defect P1 is fixed, see below. Not verified: client-owned lots.

**Fixed in version 0.2.0 (P1)** [R]: older versions showed an internal ID in the Detail View where the number of a printed,
packed or fent lot belongs. The number is now shown.

![Detail View before the fix of P1](screenshots/unpack_detail.png)

#### 15. Change-Impact Analysis
Affects lot tracing (`source_thans`), stock and wages.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Client-owned lots; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Open, repack, grey return, refusals [R] |
| Client lots, server | Not verified |
| Fully Verified | **No** |
