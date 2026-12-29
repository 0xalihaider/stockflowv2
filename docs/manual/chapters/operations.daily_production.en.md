#### 1. Business Purpose
Records, per loom and shift, meters woven, weft yarn used and stoppages.

##### Real-world purpose
At the end of every shift someone writes down what each loom wove, how much weft it used and how long it stood. That
record drives loom efficiency, warp and weft consumption, wastage and weaver earnings.

##### When to use it, before you start and common mistakes

- **When to use it:** At the end of each shift.
- **Before you start:** A beam is loaded on the loom. The bana (weft) lot has stock.
- **Example (DEMO DATA):** Loom 5, day shift: 30 m, 6 Pounds of bana, 60 minutes stopped because of power.

Common mistakes:

- Typing more meters than the loom can make in the shift. The entry is refused.
- Overlooking rows that stay in the grid after **Save shift**. They were not saved, and each shows its reason.

#### 2. UI Overview
Two tabs. **Shift grid**: Date, Shift, one row per loaded beam not yet entered, **Save shift**. **Entries**: list and
single-entry form. An empty grid means no beam is loaded or all are entered for that date and shift. Users without add
permission see only Entries.

![Shift grid](screenshots/daily_production_data.png)
![Entries tab](screenshots/daily_production_entries.png)

##### Two ways to enter
| Way | Use |
|---|---|
| Shift grid | All loaded looms of one date and shift at once |
| Entries tab / single form | One loom; correcting or cancelling; pick counter |

![Entries](screenshots/daily_production_entries.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Default working date | Not before the beam was loaded |
| Shift | List | One entry per loom, date and shift (per beam on double-beam) |
| Loom, Beam | Automatic in grid; chosen on the form | Loom must have a beam |
| Weaver | Filled from the load | Editable |
| Pick Counter | Optional, form only | Converts to meters when switch `pick_counter` is on |
| Meters | Manual | Not above loom capacity for the shift |
| Bana Lot | Dropdown | Bana lot with the beam's count and owner |
| Bana Issued (Pounds) / Bana Pounds | Manual | Not above lot balance |
| Stop Minutes / Stop Min | Manual | Not above shift length |
| Stop Reason | List | Needed when stop minutes are entered |
| Max Meters, Efficiency %, Running Efficiency %, Bana Expected (Pounds), Picks, Tana Used (m) | Calculated | |

##### Fields that need care
- **Shift** must be right: one entry per loom, date and shift.
- **Meters** is cloth woven in this shift only, not a running total.
- **Bana Issued (Pounds)** is weft taken from the store to the loom now, with its **Bana Lot**.
- **Stop Minutes** with a **Stop Reason** separates running efficiency from shift efficiency.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Loom and shift | Filled by the app, can be changed | Date | Date of the entry |
| **Shift** | Loom and shift | Yes | Choose from the list: Morning (12 h), Night (12 h) | Shift of this entry |
| **Loom** | Loom and shift | Yes | Choose from the list | Loom number |
| **Beam (two-beam loom)** | Loom and shift | No | Choose from the list | Roller holding sized tana |
| **Weaver** | Loom and shift | Filled by the app, can be changed | Choose from the list | Weaver who ran the loom in this shift |
| **Pick Counter** | Output | Only or Meters | Number | Reading of the loom's pick counter |
| **Meters** | Output | Filled by the app, can be changed | Number | Cloth woven in this shift, in meters |
| **Bana Lot** | Bana and stoppage | Only with Bana | Choose from the list | Bana yarn lot given to the loom |
| **Bana Issued (Pounds)** | Bana and stoppage | No | Number | Bana yarn given to the loom, in Pounds |
| **Stop Minutes** | Bana and stoppage | No | Number | Minutes the loom was stopped |
| **Stop Reason** | Bana and stoppage | No | Choose from the list: Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other | Why the loom stopped |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
The grid has no Add line: rows come from loaded looms. [S]

| Control | Result |
|---|---|
| Save shift | Each row with meters is saved as its own entry; rows with errors stay with the reason |
| Save (single form) | One entry |
| Cancel entry | Meters, weft and earnings reversed |

The grid has no Add line: its rows are the looms that hold a beam.

#### 5. Step-by-Step Workflow
Open Daily Production, set Date and Shift, type meters (and bana, stops) in each row, press Save shift. Rows without
meters are skipped. Each row is saved as its own entry; failed rows stay with their reason.

##### Walk-through [R]
1. Open Daily Production; set Date and Shift.
2. For each loom type Meters (30), Bana (6 Pounds), Stop Min (60) and the reason.
3. **Save shift**. Read any row that stayed and fix it.
4. Result for that row: max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 6. Business Logic
- Max meters from RPM, PPI and shift hours. Efficiency % on the whole shift; running efficiency excludes stop time.
- Tana used = meters × (1 + crimp), taken from On loom. Bana moves from Bana store to On loom bana.
- Contract earnings are settled when contract pay is on.
- Warnings: more meters than the beam has left; (`weaving_checks`) stopped whole shift with meters, loom in Repair,
  weft yarn type differs, pick counter differs.

Runtime [R]: 30 m, 6 Pounds bana, 60 stop min → max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Meters from pick counter | Pick counter ÷ (PPI × 39.37) |
| Max meters | RPM × 60 ÷ (PPI × 39.37) × shift hours |
| Efficiency % | Meters ÷ Max meters × 100 |
| Running efficiency % | Same, over shift minutes − stop minutes |
| Tana used | Meters × (1 + tana crimp) |
| Bana expected | Meters × bana Pounds per meter of the quality |
| Picks | Meters × PPI (× 1.0936 when the pick rate is per yard) |

##### All checks (source: `Production.build`)
| Check | Message |
|---|---|
| Loom has a beam | `loom_id: there is no beam on this loom` |
| One per shift | `shift: <loom> already has an entry for this date and shift` |
| Within capacity | `meters: the loom cannot make more than <n> meters in this shift` |
| Stop time | `stop_min: is longer than the shift` |
| Weft lot | bana yarn, beam's count, beam's owner, within balance |
| Warnings | more meters than the beam has left; whole shift stopped with meters; loom in Repair; pick counter differs; weft yarn type differs |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `production` | `private.doc_production` `supabase/migrations/20270155000000_settlement_ledger_checks.sql:383` | `worker_line` (via `settle_earnings`) |

Tana: On loom −. Weft: Bana store −, On loom bana +. Waste rows when weft wastage is set to be taken at entry. Weaver
earnings (day rate, and meter rate where the pay event is production). View `production_row`.

#### 9. Technical Mapping
`ui/pages/production.py` (`ProductionPage`, `save_all`), `SPECS["production"]`; `services/ops/weaving.py`
(`Production`); server `private.doc_production`; view `production_row`. Permission `operations.daily_production`;
switch `daily_production`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `production` | Date | `date` | - | Confirmed from source |
| `production` | Shift | `shift` | `production_row.shift` | Confirmed from source |
| `production` | Loom | `loom_id` | `production_row.loom_id` | Confirmed from source |
| `production` | Beam (two-beam loom) | `beam_id` | `production_row.beam_id` | Confirmed from source |
| `production` | Weaver | `weaver_id` | `production_row.weaver_id` | Confirmed from source |
| `production` | Pick Counter | `pick_counter` | - | Confirmed from source |
| `production` | Meters | `meters` | `production_row.meters` | Confirmed from source |
| `production` | Bana Lot | `bana_lot_id` | `production_row.bana_lot_id`, `bana_issued.lot_id` | Confirmed from source |
| `production` | Bana Issued (Pounds) | `bana_lbs` | `production_row.bana_lbs`, `bana_issued.lbs` | Confirmed from source |
| `production` | Stop Minutes | `stop_min` | `production_row.stop_min` | Confirmed from source |
| `production` | Stop Reason | `stop_reason` | `production_row.stop_reason` | Confirmed from source |

#### 10. Module Dependencies
Gets load (Beam Loading), Quality, Loom, bana lots, weavers. Gives meters to Doffing checks, stock, payroll, reports.

#### 11. Error Handling
| Case | Result |
|---|---|
| Same loom, date, shift | `L-07 already has an entry for this date and shift` |
| Above capacity | `the loom cannot make more than 37.65 meters in this shift` |
| Bana above lot | `bana_lbs: more than the lot balance (444.00 lbs)` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Row without meters | Skipped | [S] |
| Double-beam loom | One entry per beam | [S] |
| Edit that changes the weaver or date | The old worker's day is covered again | [S] |
| Stopped whole shift | No running efficiency | [S] |

#### 13. Testing Scenarios
Save two looms in one go; enter same shift twice (refused); above capacity (refused); edit meters and check stock.

#### 14. Known Issues
No defect was found. With the `daily_production` switch off, weft is recorded by Bana Issue instead.

#### 15. Change-Impact Analysis
Changing tana or bana calculation affects On loom stock, Beam Finished waste, Doffing and cost figures.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Grid Save shift with rows at runtime (only the single-entry service was run); contract earnings values; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Single entry figures [R] |
| Grid partial-failure on screen, earnings amounts, server | Not verified |
| Fully Verified | **No** |
