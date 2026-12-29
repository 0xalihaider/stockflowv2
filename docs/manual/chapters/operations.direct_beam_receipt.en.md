#### 1. Business Purpose
Records ready beams that did not come from our own Sizing Input: beams bought ready, or a job-work client's beams.

##### Real-world purpose
Not every beam comes from our own sizing order. A factory may buy a ready beam, or a client may send their own warp
to be woven. Both must appear in Beam Stock so that they can be loaded, and only bought beams create a debt.

##### When to use it, before you start and common mistakes

- **When to use it:** A ready beam arrives that was not made from your own Sizing Input.
- **Before you start:** The party and the quality exist. For a client, the Job Work Order.
- **Example (DEMO DATA):** Demo Beam Supplier sells one beam of 900 m. It appears in Beam Stock as ready, and the price is a bill.

Common mistakes:

- Entering beams of your own sizing order here. Use Sizing Output, otherwise the yarn stays At sizing.

#### 2. UI Overview
![With data](screenshots/direct_beam_receipt_data.png)
![Detail View](screenshots/direct_beam_receipt_detail.png)
![Dropdown](screenshots/direct_beam_receipt_dropdown.png)

##### The screen in parts
Header (party, owner, order, quality, money, transport), beam grid with its own count per beam, saved-entry list.

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual | A date | Stock, bill |
| From Party | Dropdown | Supplier, Sizing Unit or Job Work Client | Bill, owner |
| Owner | Own (bought) / Client (job work); default by party role | Must match the role | Ownership |
| Job Work Order | Optional | Open, same client | Job work |
| Quality | Dropdown | Required | Ends, count |
| Rate per beam | Manual | 0 or more; not for client | Bill |
| Amount | Manual; blank = rate × beams | Not for client | Bill |
| Vehicle No, Driver | Manual | Text | Record |
| Beam lines incl. Count | Line grid | Unique beam number; count per beam | Beam stock |

##### Fields that need care
- **From Party** decides the default **Owner**: a Job Work Client with job work on gives Client, otherwise Own.
- **Quality** gives the default ends and count of the beams.
- **Rate per beam** or **Amount**: give one for a bought beam. Leave both empty for client beams.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Receipt | Filled by the app, can be changed | Date | Date of the entry |
| **From Party** | Receipt | Yes | Choose from the list | Client who sent the beams, or who sold them |
| **Owner** | Receipt | Filled by the app, can be changed | Choose from the list: Own (bought), Client (job work) | Whose goods these are: our own or a job-work client's |
| **Job Work Order** | Receipt | No | Choose from the list | Job Work Order this entry belongs to |
| **Quality** | Receipt | Yes | Choose from the list | Cloth quality (recipe) |
| **Rate per beam** | Price and transport | No | Number | Price of one bought beam |
| **Amount** | Price and transport | Filled by the app, can be changed | Number | Supplier bill for bought beams. Formula: Rate per beam × number of beams |
| **Vehicle No** | Price and transport | No | Text | Number of the vehicle that carried the goods |
| **Driver** | Price and transport | No | Text | Name of the vehicle driver |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Beam No** | Text | Roller holding sized tana |
| **Ends** | Number | Tana threads; per inch |
| **Length (m)** | Number | Tana length on the beam, in meters |
| **Count** | Number | Yarn thickness; higher = finer |
| **Weight (Pounds)** | Number | Weight of sized yarn on the beam, in Pounds |
| **Yarn in Beam** | Calculated or linked, read only | Raw yarn in the beam, without size. Formula: Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| **Pick-up %** | Calculated or linked, read only | Weight added by size. Formula: (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
One line per beam in `document.data.beams_in[]`. At least one is required.

| Control | Result |
|---|---|
| Add line / Remove line | One row per beam |
| Save | Beams enter Beams ready; bill when there is an amount |
| Cancel entry | Beams and bill reversed; refused if a beam was loaded |
| New | Empty form |

#### 5. Step-by-Step Workflow
Choose From Party and Quality, add one line per beam, enter rate or amount for bought beams, Save.

##### Walk-through [R]
**Goal:** record one bought beam at 25,000.

1. **New**; choose the supplier and quality. Owner shows Own.
2. **Add line**: beam number DB-1, ends, length, weight, count.
3. Type 25000 as rate per beam. Amount follows.
4. **Save**.

After saving: Beams ready +1, supplier credit 25,000 due after the party's credit days.

**Client beams:** choose the client, leave money empty, Save: stock only.

#### 6. Business Logic
Each beam adds 1 to Beams ready. Bought beams with an amount make a supplier bill, ledger credit, and use earlier
advances; due date = date + party credit days. No rate or amount: warning, no bill. Amount different from rate ×
beams: warning.

Runtime [R]: one beam at 25,000 → Beams ready +1, ledger credit 25,000.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Amount (blank) | Rate per beam × number of beams |
| Due Date | Date + party credit days |

##### All checks (source: `DirectBeam.build`)
| Check | Message |
|---|---|
| Client owner needs a client party | `owner: the party is not a Job Work Client` |
| Own beams need a seller | `party_id: choose a Supplier or Sizing Unit to buy beams from` |
| At least one beam | `beams_in: add a beam` |
| Client beams have no money | `amount: a client's beams have no supplier bill` |
| Beam number unused | `beam_no: beam <no> is already used: add a suffix, such as <free>` |
| Warnings | `no rate or amount: no supplier bill is made`; `the amount is not the rate times the number of beams`; weaving checks |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `direct_beam` | `private.doc_direct_beam` `supabase/migrations/20270157000000_direct_beam.sql:87` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

One movement per beam (source `beam_receipt`); for bought beams a `bill` of type purchase, a ledger credit and use
of advances. View `beam`.

#### 9. Technical Mapping
`SPECS["direct_beam"]`, `DirectBeamPage`; `services/ops/direct_beam.py`; server `private.doc_direct_beam`; tables
`document`, `stock_movement`, `bill`, `ledger_line`. Permission `operations.direct_beam_receipt`; switch
`direct_beam_receipt`.

Full path from screen cell to table for the line fields: `Technical_Mapping.md` section 2a.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `direct_beam` | Date | `date` | - | Confirmed from source |
| `direct_beam` | From Party | `party_id` | - | Confirmed from source |
| `direct_beam` | Owner | `owner` | `beam.owner` | Confirmed from source |
| `direct_beam` | Job Work Order | `order_id` | `beam.order_id` | Confirmed from source |
| `direct_beam` | Quality | `quality_id` | `beam.quality_id` | Confirmed from source |
| `direct_beam` | Rate per beam | `rate` | - | Confirmed from source |
| `direct_beam` | Amount | `amount` | - | Confirmed from source |
| `direct_beam` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `direct_beam` | Driver | `driver_name` | - | Confirmed from source |
| `direct_beam` | Beam No (line) | `beam_no` | `beam.beam_no` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `direct_beam` | Ends (line) | `ends` | `beam.ends` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `direct_beam` | Length (m) (line) | `length` | `beam.length` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `direct_beam` | Count (line) | `count` | `beam.count` | Confirmed from source |
| `direct_beam` | Weight (Pounds) (line) | `weight` | `beam.weight` (view) | UI and local DB: runtime-confirmed. Server: source only, not run |
| `direct_beam` | Yarn in Beam (line) | `yarn_lbs` | `beam.yarn_lbs` (view); calculated, not typed | UI and local DB: runtime-confirmed. Server: source only, not run |
| `direct_beam` | Pick-up % (line) | `pickup_pct` | `document.data` only; calculated, not typed | UI and local DB: runtime-confirmed. Server: source only, not run |

#### 10. Module Dependencies
Gets Parties, Quality, Job Work Orders. Gives beams to Beam Loading; bill to Payables.

#### 11. Error Handling
| Case | Result |
|---|---|
| Duplicate number [R] | `beam DB-1 is already used: add a suffix, such as DB-1-2` |
| No beam [S] | `beams_in: add a beam` |
| Client beams with amount [S] | `a client's beams have no supplier bill` |
| Wrong role [S] | `the party is not a Job Work Client` / `choose a Supplier or Sizing Unit` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Amount typed different from rate × beams | Saved after warning | [S] |
| Party is both client and supplier | Owner defaults to Client; change it for a purchase | [S] |
| Job work switched off | Owner defaults to Own | [S] |

#### 13. Testing Scenarios
Bought beam with rate: bill. Client beam: no bill. Duplicate number: refused. Cancel unloaded beam: removed from stock.

#### 14. Known Issues
Defect P2 is fixed, see below. Not verified: client-owned receipt at runtime.

**Fixed in version 0.2.0 (P2)** [R]: after a cancel, older versions showed internal IDs instead of lot and beam numbers in the
Effects tab. The numbers are now shown.

#### 15. Change-Impact Analysis
Same beam structure as Sizing Output, so a beam key change affects both and everything that reads view `beam`.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Client-owned receipt at runtime; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Bought beam and duplicate number [R] |
| Server, other roles | Not verified |
| Fully Verified | **No** |
