#### 1. Business Purpose
A factory already has yarn, beams and cloth on the day it starts using the software. Opening Stock enters them, so
that later entries can take from them. Only the Owner does this.

##### When to use it, before you start and common mistakes

- **When to use it:** Once, before the first real entry.
- **Before you start:** Qualities, looms and parties exist. The stock was counted on one day.
- **Example (DEMO DATA):** 200 Pounds of Tana yarn at Rs 300 per Pound are entered as lot OP-T1.

Common mistakes:

- Entering the same goods again with a Bora Entry.
- Leaving Opening Stock open after the start.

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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

**Tab 1. Yarn**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Opening yarn | Filled by the app, can be changed | Date | Date of the entry |
| **Owner** | Opening yarn | No | Choose from the list: Own, Client | Own stock or a client's |
| **Client** | Opening yarn | Only for client yarn | Choose from the list | The client, for their stock |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Lot No** | Text | Lot number |
| **Yarn Type** | Text | Yarn type |
| **Count** | Number | Yarn count |
| **Tana / Bana** | Text | Tana or Bana |
| **Pounds** | Number | Weight in stock |
| **Cost / Pound** | Number | Cost of one Pound |

**Tab 2. Beams**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Opening beams | Filled by the app, can be changed | Date | Date of the entry |
| **Owner** | Opening beams | No | Choose from the list: Own, Client | Own stock or a client's |
| **Client** | Opening beams | Only for client beams | Choose from the list | The client, for their stock |
| **Quality** | Opening beams | Yes | Choose from the list | Cloth quality |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Beam No** | Text | Beam number |
| **Ends** | Number | Ends on the beam |
| **Meters Left** | Number | Meters left on the beam |
| **Weight** | Number | Beam weight |
| **Count** | Number | Yarn count |

**Tab 3a. Grey Cloth**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Opening grey cloth | Filled by the app, can be changed | Date | Date of the entry |
| **Owner** | Opening grey cloth | No | Choose from the list: Own, Client | Own stock or a client's |
| **Client** | Opening grey cloth | Only for client cloth | Choose from the list | The client, for their stock |
| **Quality** | Opening grey cloth | Yes | Choose from the list | Cloth quality |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Than No** | Text | Than number |
| **Meters** | Number | Meters on the than |
| **Grade** | Text | Grade |
| **Cost / m** | Number | Cost of one meter |

**Tab 3b. Printed, Packed, Fents**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Opening processed goods | Filled by the app, can be changed | Date | Date of the entry |
| **Owner** | Opening processed goods | No | Choose from the list: Own, Client | Own stock or a client's |
| **Client** | Opening processed goods | Only for client goods | Choose from the list | The client, for their stock |
| **Quality** | Opening processed goods | Yes | Choose from the list | Cloth quality |
| **Kind** | Opening processed goods | Yes | Choose from the list: Printed, Packed, Fents | Printed, packed or fent |
| **Piece Length (m), packed** | Opening processed goods | Only packed only | Number | Meters in one piece, for packed goods that may be opened later |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Lot No** | Text | Lot number |
| **Quantity** | Number | Quantity in stock |
| **Colour Way** | Text | Colour way |
| **Grade** | Text | Grade |
| **Cost / Unit** | Number | Cost of one unit |

**Tab 4. Waste**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Opening waste | Filled by the app, can be changed | Date | Date of the entry |
| **Owner** | Opening waste | No | Choose from the list: Own, Client | Own stock or a client's |
| **Client** | Opening waste | Only for client waste | Choose from the list | The client, for their stock |
| **Waste Source** | Opening waste | Yes | Choose from the list: Sizing, Bana, Beam ends | Kind of waste |
| **Quantity (Pounds)** | Opening waste | Yes | Number | Weight in stock |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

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

**3a. Grey Cloth** — choose **Quality**, then one line per than: *Than No*, *Meters*, *Grade*, *Cost / m*.

**3b. Printed, Packed, Fents** — choose **Quality** and **Kind**, then one line per lot: *Lot No*, *Quantity*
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
| Opening waste with Owner = Client | Refused: `opening waste can only be our own` | [S] |
| Beam already on a loom | Enter here, then Beam Loading | [S] |
| Wrong entry already used | Cancel expected to be refused | [NV] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
None open. Fixed in version 0.2.0: opening waste of a client is refused (F6), opening yarn has its own column
**Opening** in Yarn Stock (F3), and the two tabs with number 3 are now 3a and 3b (F7).

**Fixed in version 0.2.0 (P2)** [R]: after a cancel, older versions showed internal IDs instead of lot and beam numbers in the
Effects tab. The numbers are now shown.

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
