#### 1. Business Purpose
A factory already has yarn, beams and cloth on the day it starts using the software. Opening Stock enters them, so
that later entries can take from them. Only the Owner does this.

#### 2. UI Overview
![Yarn](screenshots/inv_opening_stock.png)
![Beams](screenshots/inv_opening_stock_2__beams.png)
![Grey cloth](screenshots/inv_opening_stock_3__grey_cloth.png)
![Printed, packed, fents](screenshots/inv_opening_stock_3__printed__packed__fents.png)
![Waste](screenshots/inv_opening_stock_4__waste.png)
![Parties](screenshots/inv_opening_stock_5__parties_and_bills.png)
![Cash and bank](screenshots/inv_opening_stock_6__cash_and_bank.png)
![Workers](screenshots/inv_opening_stock_7__workers.png)

#### 3. Field-by-Field Explanation
| Tab | Header | Line columns |
|---|---|---|
| Yarn | Date, Owner, Client | Lot No, Yarn Type, Count, Tana / Bana, Pounds, Cost / Pound |
| Beams | Date, Owner, Client, Quality | Beam No, Ends, Meters Left, Weight, Count |
| Grey Cloth | Date, Owner, Client, Quality | Than No, Meters, Grade, Cost / m |
| Printed, Packed, Fents | Date, Owner, Client, Quality, Kind, Piece Length | Lot No, Quantity, Colour Way, Grade, Cost / Unit |
| Waste | Date, Owner, Client, Waste Source, Quantity | none |

#### 4. Buttons and Actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
**What you are trying to do:** enter the position of one chosen day, once.

**Before you start:** choose the start date. Count and weigh everything. Have lot, beam and than numbers, grades
and costs. Add the clients, parties and qualities in Masters first.

**Common to every tab:** **Date**; **Owner** Own or Client (then choose the **Client**). Each tab saves its own
entry, numbered OPN-001 and so on.

**1. Yarn** — press **Add line** for each lot: *Lot No* (new, not used before), *Yarn Type*, *Count*,
*Tana / Bana*, *Pounds*, *Cost / Pound* (0 if unknown). Save: each lot is created and its weight enters its store.

**2. Beams** — choose **Quality** once, then one line per beam: *Beam No*, *Ends*, *Meters Left*, *Weight*,
*Count*. Save: each beam is Ready. A beam already on a loom is entered here and then loaded by Beam Loading.

**3. Grey Cloth** — choose **Quality**, then one line per than: *Than No*, *Meters*, *Grade*, *Cost / m*.

**3. Printed, Packed, Fents** — choose **Quality** and **Kind**, then one line per lot: *Lot No*, *Quantity*
(meters, or pieces for packed), *Colour Way*, *Grade* (fents are always "Fent"), *Cost / Unit*. For packed goods,
**Piece Length (m)** lets the pieces be unpacked later.

**4. Waste** — **Waste Source** (Sizing, Bana, Beam ends) and **Quantity (Pounds)**. No lines.

**5, 6, 7** — these tabs only explain where to type money openings: on the party, on the cash or bank account, on
the employee. Open bills are entered with their own dates in Finance.

**When you finish:** switch **opening stock closed** on in Settings. It also closes by itself once a month is
locked [S].

**Practical examples** [R]: yarn OP-T1 200 Pounds Tana at 300 → OPN-001; beam OP-BM1 900 m → OPN-002; than OP-TH1
80 m → OPN-003; packed lot OP-PK1 20 pcs, piece 2.5 m → OPN-004; bana waste 15 Pounds → OPN-005.

**Exceptions** [R]
- *"lines: add at least one line"*
- *"lot_no: OP-T1 is already used"*
- Manager: *"Your role cannot add Opening Yarn"*
- After closing: *"opening stock is closed"* [S]

**Cancel:** cancelling the unused opening yarn entry was accepted [R].

**Where it goes:** movements with source "Opening" and ordinary lots, beams and thans, usable by every module.

#### 6. Business Logic
No bill, ledger or cash entry is made. A cost of 0 means "cost not known"; such stock is not counted in value.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Who | `Only the Owner enters opening stock` |
| When | No month locked and `opening_stock_closed` off |
| Numbers | Lot, beam and than numbers must be unused |
| Lines | `add at least one line` |
| Cost 0 | Means unknown; not valued |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `opening_yarn` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_beams` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_than` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_lot` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_waste` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`OpeningStockPage`; `services/ops/opening.py` (`OpeningYarn`, `OpeningBeams`, `OpeningThans`, `OpeningLots`,
`OpeningWaste`); server `private.doc_opening`. Permission `inventory.opening_stock`.

Full path from screen cell to table for the line fields: `Technical_Mapping.md` section 2a.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `opening_yarn` | Date | `date` | - | Confirmed from source |
| `opening_yarn` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `opening_yarn` | Client | `party_id` | - | Confirmed from source |
| `opening_yarn` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `opening_yarn` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `opening_yarn` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `opening_yarn` | Tana / Bana (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `opening_yarn` | Pounds (line) | `total_lbs` | `yarn_lot.total_lbs` | Confirmed from source |
| `opening_yarn` | Cost / Pound (line) | `cost_per_lb` | `yarn_lot.cost_per_lb` | Confirmed from source |
| `opening_beams` | Date | `date` | - | Confirmed from source |
| `opening_beams` | Owner | `owner` | `beam.owner` | Confirmed from source |
| `opening_beams` | Client | `party_id` | - | Confirmed from source |
| `opening_beams` | Quality | `quality_id` | `beam.quality_id` | Confirmed from source |
| `opening_beams` | Beam No (line) | `beam_no` | `beam.beam_no` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `opening_beams` | Ends (line) | `ends` | `beam.ends` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `opening_beams` | Meters Left (line) | `length` | `beam.length` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `opening_beams` | Weight (line) | `weight` | `beam.weight` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `opening_beams` | Count (line) | `count` | `beam.count` | Confirmed from source |
| `opening_than` | Date | `date` | - | Confirmed from source |
| `opening_than` | Owner | `owner` | `than.owner` | Confirmed from source |
| `opening_than` | Client | `party_id` | - | Confirmed from source |
| `opening_than` | Quality | `quality_id` | `than.quality_id` | Confirmed from source |
| `opening_than` | Than No (line) | `than_no` | - | Confirmed from source |
| `opening_than` | Meters (line) | `meters` | `than.meters` | Confirmed from source |
| `opening_than` | Grade (line) | `grade` | `than.grade`, `than.grade` | Confirmed from source |
| `opening_than` | Cost / m (line) | `cost_per_m` | - | Confirmed from source |
| `opening_lot` | Date | `date` | - | Confirmed from source |
| `opening_lot` | Owner | `owner` | `processed_lot.owner` | Confirmed from source |
| `opening_lot` | Client | `party_id` | - | Confirmed from source |
| `opening_lot` | Quality | `quality_id` | `processed_lot.quality_id` | Confirmed from source |
| `opening_lot` | Kind | `kind` | `processed_lot.kind` | Confirmed from source |
| `opening_lot` | Piece Length (m), packed | `piece_length_m` | - | Confirmed from source |
| `opening_lot` | Lot No (line) | `lot_no` | `processed_lot.lot_no` | Confirmed from source |
| `opening_lot` | Quantity (line) | `quantity` | `processed_lot.quantity` | Confirmed from source |
| `opening_lot` | Colour Way (line) | `colour_way` | `processed_lot.colour_way` | Confirmed from source |
| `opening_lot` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |
| `opening_lot` | Cost / Unit (line) | `cost_per_unit` | `processed_lot.cost_per_unit` | Confirmed from source |
| `opening_waste` | Date | `date` | - | Confirmed from source |
| `opening_waste` | Owner | `owner` | - | Confirmed from source |
| `opening_waste` | Client | `party_id` | - | Confirmed from source |
| `opening_waste` | Waste Source | `waste_source` | - | Confirmed from source |
| `opening_waste` | Quantity (Pounds) | `lbs` | - | Confirmed from source |

#### 10. Module Dependencies
Masters (quality, parties), Month Lock, Settings. An opening entry that has been used cannot be cancelled [NV].

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Opening waste with Owner = Client | Booked as Own (F6) | [R] |
| Beam already on a loom | Enter here, then Beam Loading | [S] |
| Wrong entry already used | Cancel expected to be refused | [NV] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
- **F6 [R][S]:** on the Waste tab, Owner = Client is accepted but the waste is booked as **Own**.
- **F3 [R]:** opening yarn has no column in Yarn Stock.
- **F7 [U]:** two tabs are numbered "3.".

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Opening Stock: save opening yarn or beams. 2. Cancel the entry. 3. Open it again, Effects tab. |
| Affected views | Cancelled Opening Yarn and Opening Beams Detail Views: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new field on lots, beams or thans | The matching opening tab and server function |
| Closing rules | Month Lock and Settings |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Cancel after use; opening beams and lots for clients; server upload; the closing setting on screen.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
