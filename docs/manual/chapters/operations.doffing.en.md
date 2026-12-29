#### 1. Business Purpose
Takes woven cloth off the loom as a **than** (roll), puts it into grey cloth stock and records who earns for it.

##### Real-world purpose
Doffing is the moment cloth becomes a countable thing. Before it, the factory has meters on a loom; after it, a
numbered roll with a grade, an owner and the workers who made it. Sales, processing and wages all start from this
record.

##### When to use it, before you start and common mistakes

- **When to use it:** A roll of cloth is cut off the loom.
- **Before you start:** The beam is loaded. With contract pay on, the rate card has a rate for the job.
- **Example (DEMO DATA):** 40 m, grade A, come off Loom 5 as TH-0001. The weaver earns the meters at the rate of the rate card.

Common mistakes:

- Doffing more meters than Daily Production has. StockFlow warns before it saves.
- Choosing grade A for faulty cloth. The grade decides the stock group.

#### 2. UI Overview
List and form; a saved than adds **Print label**.

![With data](screenshots/doffing_data.png)
![Detail View](screenshots/doffing_detail.png)
![Dropdown](screenshots/doffing_dropdown.png)

##### The screen in parts
List of thans; form with loom, meters, grade, weight and split; share grid (Manual % only); **Print label**.

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the beam was loaded |
| Loom; Beam (two-beam loom) | Dropdown | Loom has a beam |
| Previous beam (than crosses a beam change) | Optional | The beam just before; same quality, owner, order |
| Meters from previous beam | With previous beam | Above 0 and below Meters |
| Meters | Manual | Above 0 |
| Grade | List, default A | |
| Fault Notes | Text | |
| Weight (kg) | Optional | Gives Measured GSM (switch `than_weight_check`) |
| Split Method | By shift meters / Equal / Manual % | |
| Reason for a 0 share | Manual % only | |
| Shares: Worker, Share % | Manual % only | |

##### Fields that need care
- **Meters**: the measured length of the roll, including any part woven from the previous beam.
- **Grade** decides price and, with contract pay, the rate.
- **Previous beam / Meters from previous beam**: only when the roll started on the beam that ran out.
- **Split Method**: *By shift meters* (each weaver's share of logged meters since the last doff), *Equal*, or
  *Manual %*. A weaver given 0% needs a reason.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Than | Filled by the app, can be changed | Date | Date of the entry |
| **Loom** | Than | Yes | Choose from the list | Loom number |
| **Beam (two-beam loom)** | Than | No | Choose from the list | Roller holding sized tana |
| **Previous beam (than crosses a beam change)** | Than that crosses a beam change (closed at first) | No | Choose from the list | Earlier beam, if this than began on it |
| **Meters from previous beam** | Than that crosses a beam change (closed at first) | No | Number | Meters of this than woven from the earlier beam |
| **Meters** | Than | Yes | Number | Measured length of the than, in meters |
| **Grade** | Than | Filled by the app, can be changed | Choose from the list: A, B, Rag, Fent | Quality grade of the cloth |
| **Fault Notes** | Than | No | Text | Faults seen in the cloth |
| **Weight (kg)** | Than | No | Number | Weight of the than in kg |
| **Split Method** | Weaver shares | Filled by the app, can be changed | Choose from the list: By shift meters, Equal, Manual % | How the than is shared between weavers. Formula: By shift meters since the last doff, equal, or typed % |
| **Reason for a 0 share** | Weaver shares | Only for a 0 share | Text | Why a worker's share is 0 |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Worker** | Choose from the list | Worker who shares in this than |
| **Share %** | Number | Share of the than, in percent |

The group **Than that crosses a beam change** is closed at first. Open it only when a than began on the old beam and ended on the
new one.

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
The share grid appears only for Manual %. Each line is a worker and a percentage, stored with the than.

| Control | Result |
|---|---|
| Save | Creates the than, posts stock and earnings |
| Print label | Label for the saved than |
| Add line / Remove line | Manual % shares only |
| Cancel entry | Removes the than; refused when it was used later |

#### 5. Step-by-Step Workflow
Choose Loom, enter Meters and Grade, check the share split, Save, Print label.

##### Walk-through [R]
1. Choose the loom. 2. Type the measured meters (25). 3. Choose grade A. 4. Read the shares (Akram 100%). 5. Save and
print the label.

After saving: Grey cloth +25 m as TH-…; weft on the loom −4.88 Pounds.

#### 6. Business Logic
- Cloth goes to Grey cloth stock (than, quality, grade). Its bana leaves On loom bana.
- Tana is posted by Daily Production; Doffing posts only what was not already posted.
- More than the cloth left on the beam (plus tolerance) is refused; only the Owner may confirm it.
- Warnings: doffed above Daily Production meters; GSM off by more than `gsm_alert_pct`; no weaver recorded.
- Contract earnings are created from the split (contract pay on, rate card required).

Runtime [R]: 25 m grade A → Grey cloth +25 m, On loom bana −4.88 Pounds, split `Akram 100%`.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Measured GSM | Weight kg × 1000 ÷ (meters × width in inches × 0.0254) |
| Bana leaving the loom | Meters of the current beam × bana Pounds per meter |
| Current beam meters | Meters − meters from previous beam |
| Each share | By shift meters, equal, or typed percent (total 100) |

##### All checks (source: `Doffing.build`, `_crossed_from`, `_tana`)
| Check | Message |
|---|---|
| Previous meters smaller | `prev_meters: must be less than the than's meters` |
| Previous beam is the one before | `is not the beam this loom ran just before` |
| Same quality, owner, order | `has a different quality, owner or order: doff it as its own than` |
| New beam has no than yet | `the new beam already has a than, so this one does not cross` |
| Not more than the beam holds | only the Owner can confirm it |
| Warnings | doffed above Daily Production; GSM off by more than `gsm_alert_pct`; `no weaver is recorded for this loom: nobody earns for this than` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `doffing` | `private.doc_doffing` `supabase/migrations/20270150000000_contract_earnings.sql:246` | `worker_line` (via `settle_earnings`) |

Than (view `than`), Grey cloth +, On loom − (only what production did not post), On loom bana −, weft waste if set to
be taken at doffing, weaver earnings.

#### 9. Technical Mapping
`SPECS["doffing"]`, `DoffingPage`, `ui/label.py`; `services/ops/weaving.py` (`Doffing`, `_tana`),
`services/ops/earnings.py`; server `private.doc_doffing`; view `than`. Permission `operations.doffing`.

Full path from screen cell to table for the line fields: `Technical_Mapping.md` section 2a.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `doffing` | Date | `date` | - | Confirmed from source |
| `doffing` | Loom | `loom_id` | `than.loom_id` | Confirmed from source |
| `doffing` | Beam (two-beam loom) | `beam_id` | `than.beam_id` | Confirmed from source |
| `doffing` | Previous beam (than crosses a beam change) | `prev_beam_id` | `than.prev_beam_id` | Confirmed from source |
| `doffing` | Meters from previous beam | `prev_meters` | - | Confirmed from source |
| `doffing` | Meters | `meters` | `than.meters` | Confirmed from source |
| `doffing` | Grade | `grade` | `than.grade`, `than.grade` | Confirmed from source |
| `doffing` | Fault Notes | `fault_notes` | - | Confirmed from source |
| `doffing` | Weight (kg) | `weight_kg` | `than.weight_kg` | Confirmed from source |
| `doffing` | Split Method | `split_method` | - | Confirmed from source |
| `doffing` | Reason for a 0 share | `split_reason` | - | Confirmed from source |
| `doffing` | Worker (line) | `employee_id` | `worker_line.employee_id` | UI and local DB: runtime-confirmed. Server: source only, not run |
| `doffing` | Share % (line) | `pct` | `document.data` only; sets `worker_line.quantity` and `amount` | UI and local DB: runtime-confirmed. Server: source only, not run |

#### 10. Module Dependencies
Gets load, Daily Production meters, weavers, rate card. Gives thans to Cloth Stock, Sales, Processing; earnings to
Payroll.

#### 11. Error Handling
| Case | Result |
|---|---|
| Above Daily Production [R] | Popup `75.00 m doffed from beam BM-0101, but Daily Production has only 30.00 m` |
| Above beam, not Owner [S] | `more than the cloth left on beam ... only the Owner can confirm it` |
| Previous meters too big [S] | `must be less than the than's meters` |
| Cancel a than used later [R] | `cannot change: already used by BT-001` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Roll across two beams | Meters split between the two loads | [S] |
| Weight check switched off | Old recorded weights are kept | [S] |
| Production switched off | Doffing alone posts the warp used | [S] |
| Meters already paid through production | Only the unpaid meters are paid | [S] |

#### 13. Testing Scenarios
Doff 25 m: stock +25. Above production: popup. Manual % split totalling 100. Than across two beams.

#### 14. Known Issues
No defect was found; the tests in `test_doffing_v3.py` pass (29-12-2026). Than cost stays empty until the Cost Sheet (PD-04).

#### 15. Change-Impact Analysis
Than keys feed cloth stock, sales, processing, gatepass, label and contract pay. Changing the split changes wages.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Label print on a label printer; crossed-beam and manual split at runtime; earning amounts; server upload. Three
`test_doffing_v3.py` tests failed on 27-12-2026 because of the new weaving warnings.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Single-weaver doff, warning, cancel refusal [R] |
| Crossed beam, manual split, label printer, server | Not verified |
| Fully Verified | **No** |
