#### 1. Business Purpose
Packs grey or printed cloth in the factory into pieces, and pays the packers per piece.

##### Real-world purpose
The factory's own packing hands cut cloth into pieces of a fixed length. The entry changes rolls measured in meters
into stock counted in pieces, and records each packer's output for wages.

#### 2. UI Overview
List; form with a cloth grid; packer lines.

![With data](screenshots/inhouse_packing_data.png)
![Detail View](screenshots/inhouse_packing_detail.png)
![Dropdown](screenshots/inhouse_packing_dropdown.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| Header | Date, packing spec, piece length, pieces, unit, fents, material |
| Cloth grid | Thans or printed lots taken |
| Packer grid | Who packed how many pieces |
| Calculated rows | Meters taken and used, loss, costs |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the cloth was made |
| Packing Spec | Optional | Fills piece length and pieces per pack |
| Piece Length (m), Pieces per Pack | Manual or from spec | Above 0 |
| Pieces Packed | Manual | Whole number |
| Count the Lot in | Pieces (default), packs, cartons, bales | Other than pieces needs switch `multi_unit_packed`; pieces must make whole units |
| Fents (m), Packing Material Cost, Carton / Bale Nos, Notes | Manual | |
| Than / Lot, Meters (blank = all) | Line | In stock; a grey than is packed whole |
| Packer, Pieces | Line | Each worker once; total not above pieces |

Calculated: Meters Taken, Meters Used, Loss, Cloth Cost, Lot Cost per Meter and per Piece.

##### Fields that need care
- **Piece Length** decides how much cloth the pieces need. A spec fills it.
- **Pieces Packed** is the total count of pieces, even when the lot is counted in cartons.
- **Fents** are the usable short ends; anything else missing becomes loss.
- **Packer lines** decide wages only; they do not change stock.

#### 4. Buttons and Actions
Cloth lines are `document.data.lines[]`; all must share quality, owner, design, colour way and order. Packer lines are
`packers[]` and only affect earnings.

| Button | Result |
|---|---|
| Add line / Remove line (cloth) | One cloth item per line |
| Add line / Remove line (packers) | One worker per line |
| Save | Cloth out, packed lot and fents in, earnings |
| Cancel entry | Everything reversed, unless the lot was used |

#### 5. Step-by-Step Workflow
Choose spec, add cloth lines, enter pieces and fents, add packers, Save.

##### Walk-through [R]
1. New; choose the packing spec (piece 2.5 m).
2. Add a cloth line with 200 m of a printed lot.
3. Pieces 78, fents 4.
4. Add packers and their pieces.
5. Save. Printed −200; Packed +78 pieces; Fents +4; loss 1 m.

#### 6. Business Logic
- Loss = meters taken − (pieces × piece length + fents). Never negative.
- Cost per meter = (cloth cost + material) ÷ (packed meters + fents).
- Creates lot `PK-` and `-F` for fents.
- Packer earning = pieces × piece rate (switch `contract_pay`; rate card needed for piece-basis workers).
- Warns when some pieces are given to no packer.

Runtime [R]: 200 m printed, 78 pieces of 2.5 m, 4 m fents → Printed −200, Packed +78 pcs, Fents +4, loss 1 m.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Meters Used | Pieces × piece length + fents |
| Loss | Meters taken − meters used |
| Lot cost per meter | (Cloth cost + material) ÷ meters used |
| Lot cost per piece | Lot cost per meter × piece length |
| Packer earning | Pieces × piece rate |

##### All checks (source: `InhousePacking.build`)
| Check | Message |
|---|---|
| Whole numbers | `pieces: whole numbers only`; `packers: whole numbers only` |
| Whole units | `do not make whole <unit>: <n> pieces each` |
| Something packed | `pieces: enter the pieces packed or the fents` |
| Enough cloth | `the pieces and fents need more than the <n> m taken` |
| Unit | `output_unit: choose pieces, packs, cartons or bales`; multi-unit off; spec must say packs per carton |
| Cloth lines | chosen, not twice, in stock, within balance, grey than whole, client permits, one quality, owner, design and colour way |
| Packers | `a worker is listed twice`; more pieces than packed; `no rate for <name> ... add a rate in Contract Rate Card` |
| Warning | `<n> pieces are not given to any packer` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `inhouse_packing` | `private.doc_inhouse_packing` `supabase/migrations/20270162000000_inhouse_packing.sql:37` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Cloth out of Grey or Printed, packed lot `PK-` and fents lot `-F` in, loss movement, packer earnings. No bill.

#### 9. Technical Mapping
`SPECS["inhouse_packing"]`, `InhousePackingPage`; `services/ops/packing.py` (`InhousePacking`),
`services/ops/earnings.py`; server `private.doc_inhouse_packing`; view `processed_lot`. Permission
`processing.inhouse_packing`; switch `in_house_packing`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `inhouse_packing` | Date | `date` | - | Confirmed from source |
| `inhouse_packing` | Packing Spec | `packing_spec_id` | - | Confirmed from source |
| `inhouse_packing` | Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `inhouse_packing` | Pieces per Pack | `pieces_per_pack` | - | Confirmed from source |
| `inhouse_packing` | Pieces Packed | `pieces` | - | Confirmed from source |
| `inhouse_packing` | Count the Lot in | `output_unit` | - | Confirmed from source |
| `inhouse_packing` | Fents (m) | `fents` | - | Confirmed from source |
| `inhouse_packing` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `inhouse_packing` | Carton / Bale Nos | `carton_nos` | - | Confirmed from source |
| `inhouse_packing` | Notes | `notes` | - | Confirmed from source |
| `inhouse_packing` | Than / Lot (line) | `item_id` | - | Confirmed from source |
| `inhouse_packing` | Meters (blank = all) (line) | `meters` | - | Confirmed from source |
| `inhouse_packing` | Stage (line) | `stage` | - | Confirmed from source |
| `inhouse_packing` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |

#### 10. Module Dependencies
Gets cloth lots, Packing Specs, Employees, Rate Card. Gives packed lots to Sales and Unpack; earnings to Payroll.

#### 11. Error Handling
| Case | Message |
|---|---|
| Pieces need too much | `the pieces and fents need more than the 10.00 m taken` |
| Nothing packed | `pieces: enter the pieces packed or the fents` |
| Packers above pieces | `the packers have 9 pieces, only 4 were packed` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Only fents, no pieces | Allowed | [S] |
| Contract pay off | No earnings, no rate needed | [S] |
| Salaried packer | No piece rate needed | [NV] |

#### 13. Testing Scenarios
Pack with fents; exceed meters; two qualities (refused); piece worker with no rate (refused); cancel and check stock.

#### 14. Known Issues
Defect P1 below was found later. Not verified: multi-unit packing and earning amounts at runtime.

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

#### 15. Change-Impact Analysis
Lot unit or cost rules affect Sales quantities, Unpack and stock value. Rate card changes affect wages.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Multi-unit packing; earning amounts; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Packing with fents, refusals [R] |
| Multi-unit, earnings amounts, server | Not verified |
| Fully Verified | **No** |
