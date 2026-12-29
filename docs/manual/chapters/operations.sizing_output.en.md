#### 1. Business Purpose
Receives sized beams (and left-over yarn) back from the sizing unit, works out wastage, and records the sizing bill.

##### Real-world purpose
The sizing unit sends beams back, often in more than one lorry, with some yarn left over and a bill. The factory
needs to know which beams arrived, how much yarn disappeared (wastage), and what it owes. This entry settles the
order raised in Sizing Input.

##### When to use it, before you start and common mistakes

- **When to use it:** Sized beams or left-over yarn come back from the sizing unit. Use the tab **Client beams** when a client sends beams that are already sized.
- **Before you start:** An open Sizing Input. For client beams, the client and the quality.
- **Example (DEMO DATA):** 2 beams come back with 38 Pounds of yarn and a bill. After Close, the missing weight is shown as wastage.

Common mistakes:

- Ticking **Close Sizing Input?** while another lorry is still to come.
- Typing the weight of the beam with its pipe. Pick-up % then looks too high.

#### 2. UI Overview
List and form with a beam grid; old open orders are shown as alerts under the form.

![With data](screenshots/sizing_output_data.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| Sizing Input dropdown | Chooses the open order being received |
| Header | Returned yarn, close box, claim, bill and due date |
| Beam grid | One row per physical beam |
| Alerts under the form | Orders open too long |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Bill, stock |
| Sizing Input | Dropdown of open orders | Not Closed | Party, rate, lots |
| Returned Yarn (Pounds) | Manual | 0 or more | Back to Tana store |
| Close Sizing Input? | Checkbox; set automatically when all beams are in | | Wastage posting |
| Claim unreturned yarn | Checkbox | Needs wastage (closing) | Debit Note |
| Claim Amount | Manual; blank = yarn at lot cost | Above 0 | Debit Note |
| Sizing Bill | Manual; blank = expected | 0 or more | Payable |
| Due Date | Optional; blank = party credit days | A date | Payable |
| Vehicle No | Manual | Text | Record |
| Beam lines: beam number, ends, length, weight | Line grid | Number unused; ends and length above 0 | Beam stock |

Calculated: Wastage (Pounds), Wastage %, Expected Bill and other summary rows.

##### Fields that need care
- **Close Sizing Input?** When ticked, whatever is not in a beam or returned becomes wastage, and no more receipts
  are accepted. The app ticks it when the beams received reach the number ordered; change it if more yarn or beams
  are still to come.
- **Sizing Bill** is filled with the expected amount. Type the unit's actual figure; a difference is warned, not
  refused.
- **Claim unreturned yarn** only works on a closing receipt that has wastage.
- Beam **weight** and **length** drive the yarn-in-beam figure, so read them from the beam ticket.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

**Tab From sizing**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Receipt | Filled by the app, can be changed | Date | Date of the entry |
| **Sizing Input** | Receipt | Yes | Choose from the list | Sizing Input these beams came from |
| **Returned Yarn (Pounds)** | Receipt | No | Number | Yarn the sizing factory sent back, in Pounds |
| **Close Sizing Input?** | Receipt | Filled by the app, can be changed | Tick box | Tick when nothing more will come back |
| **Claim unreturned yarn** | Shortage and transport | No | Tick box | Claim the missing yarn from the sizing factory |
| **Claim Amount** | Shortage and transport | Filled by the app, can be changed | Number | Amount claimed for missing yarn |
| **Sizing Bill** | Bill | Filled by the app, can be changed | Number | Sizing factory's bill amount |
| **Due Date** | Bill | Filled by the app, can be changed | Date, may be empty | Last date to pay. Formula: Bill date plus credit days |
| **Vehicle No** | Shortage and transport | No | Text | Number of the vehicle that carried the goods |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Beam No** | Text | Roller holding sized tana |
| **Ends** | Number | Tana threads; per inch |
| **Length (m)** | Number | Tana length on the beam, in meters |
| **Weight (Pounds)** | Number | Weight of sized yarn on the beam, in Pounds |
| **Yarn in Beam** | Calculated or linked, read only | Raw yarn in the beam, without size. Formula: Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| **Pick-up %** | Calculated or linked, read only | Weight added by size. Formula: (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |

**Tab Client beams**

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Receipt | Filled by the app, can be changed | Date | Date of the entry |
| **Job Work Client** | Receipt | Yes | Choose from the list | Client who sent the beams |
| **Quality** | Receipt | Yes | Choose from the list | Cloth quality (recipe) |
| **Job Work Order** | Receipt | No | Choose from the list | Job Work Order this entry belongs to |
| **Vehicle No** | Receipt | No | Text | Number of the vehicle that carried the goods |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Beam No** | Text | Roller holding sized tana |
| **Ends** | Number | Tana threads; per inch |
| **Length (m)** | Number | Tana length on the beam, in meters |
| **Weight (Pounds)** | Number | Weight of sized yarn on the beam, in Pounds |
| **Yarn in Beam** | Calculated or linked, read only | Raw yarn in the beam, without size. Formula: Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| **Pick-up %** | Calculated or linked, read only | Weight added by size. Formula: (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |

The screen has two tabs: **From sizing** for your own orders and **Client beams** for beams that a job work client sent ready.

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Each line is a physical beam, stored in `document.data.beams_in[]`; view `beam` is built from it. A duplicate number is
refused with a suggested suffix (such as `BM-0101-2`).

| Control | Result |
|---|---|
| Add line / Remove line | One row per beam |
| Close box | Forces or prevents closing |
| Claim box and Claim Amount | Debit Note against the sizing unit |
| Save / New / Cancel entry | Cancel removes the beams and restores At sizing; refused if a beam is already used |

#### 5. Step-by-Step Workflow
Choose Sizing Input, add one line per beam received, enter returned yarn and the bill, tick Close when nothing more
will come, Save.

##### Walk-through [R]
**Goal:** receive both beams of the 500 Pounds order, with 38 Pounds of yarn returned.

1. **New**; choose the Sizing Input.
2. **Add line** twice: beam number, ends, length, weight.
3. Type 38 in Returned Yarn. The close box is on because 2 of 2 beams are in.
4. Check wastage (13.19 Pounds, 2.64%) and the bill (40,000).
5. **Save**.

After saving: At sizing −500; two beams Ready; Tana store +38; Waste +13.19 Pounds (sizing); the unit is owed 40,000.

**Part receipt:** receive one beam now and leave the box off. No wastage is posted until the closing receipt.

#### 6. Business Logic
- Yarn in a beam is calculated from ends, length and count; size pickup % from the typed weight.
- Order closes when beams received reach No. of Beams, unless the box is set by hand.
- Wastage (only on close) = sent − yarn in all beams − returned. Above `sizing_wastage_alert_pct` warns.
- Bill: per beam = beams received × rate; per Pound = Pounds (beams + returned + wastage) × rate. A different bill warns.
- Warnings also for an order older than `sizing_open_alert_days`, and (switch `weaving_checks`) ends different from the
  quality or a beam much heavier than its yarn.
- Stock: At sizing −, Beams ready +1 each, returned to Tana store, wastage to Waste (source sizing).

Runtime [R]: 2 beams, 38 Pounds returned, closed → At sizing −500, two beams ready, Tana +38, waste 13.19 Pounds (2.64%),
ledger credit 40,000.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Yarn in a beam | Ends × Length × 1.0936 ÷ (840 × Count) |
| Size pickup % | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |
| Wastage (on close) | Sent − yarn in all beams, this and earlier receipts − all returned |
| Wastage % | Wastage ÷ Sent × 100 |
| Charged quantity | Beams received (per beam), or beams yarn + returned + wastage (per Pound) |
| Expected bill | Rate × charged quantity |
| Claim amount (blank) | Unreturned Pounds × lot cost per Pound |

##### All checks (source: `SizingOutput.build`, `beam_rows`, `_claim`)
| Check | Message |
|---|---|
| Order open | `input_id: <no> is closed: everything has been received` |
| Beam or closing | `beams_in: add a beam, or close the order` |
| Not more than sent | `returned: yarn in beams and returned is more than was sent` |
| Beam number unused | `beam_no: beam <no> is already used: add a suffix, such as <free>` |
| Claim needs wastage | `claim_unreturned: there is no unreturned yarn to claim: close the order with wastage` |
| Claim needs an amount when cost is unknown | `claim_amount: type the amount to claim` |
| Warnings | wastage above `sizing_wastage_alert_pct`; bill differs from expected; order open longer than `sizing_open_alert_days`; weaving checks on beams |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `sizing_output` | `private.doc_sizing_output` `supabase/migrations/20270125000000_sizing_claim.sql:3` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Movements (source `sizing_out`): At sizing −, Beams ready +1 per beam, Tana store + (returned), Waste + (sizing).
Bill and supplier ledger credit; earlier advances are applied, keeping back the claim. Views `beam` and
`sizing_order`.

#### 9. Technical Mapping
`SPECS["sizing_output"]`, `SizingOutputPage`, `SizingOutputTabs`; `services/ops/sizing.py` (`SizingOutput`,
`beam_rows`, `_claim`); server `private.doc_sizing_output`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; views `beam`, `sizing_order`. Permission `operations.sizing_output`. A legacy Client Beams form exists
for old entries.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `sizing_output` | Date | `date` | - | Confirmed from source |
| `sizing_output` | Sizing Input | `input_id` | - | Confirmed from source |
| `sizing_output` | Returned Yarn (Pounds) | `returned` | - | Confirmed from source |
| `sizing_output` | Close Sizing Input? | `close` | - | Confirmed from source |
| `sizing_output` | Claim unreturned yarn | `claim_unreturned` | - | Confirmed from source |
| `sizing_output` | Claim Amount | `claim_amount` | - | Confirmed from source |
| `sizing_output` | Sizing Bill | `bill` | - | Confirmed from source |
| `sizing_output` | Due Date | `due_date` | - | Confirmed from source |
| `sizing_output` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `sizing_output` | Beam No (line) | `beam_no` | `beam.beam_no` | Confirmed from source |
| `sizing_output` | Ends (line) | `ends` | `sizing_order.ends`, `beam.ends` | Confirmed from source |
| `sizing_output` | Length (m) (line) | `length` | `beam.length` | Confirmed from source |
| `sizing_output` | Weight (Pounds) (line) | `weight` | `sizing_order.weight`, `beam.weight` | Confirmed from source |
| `sizing_output` | Yarn in Beam (line) | `yarn_lbs` | `beam.yarn_lbs` | Confirmed from source |
| `sizing_output` | Pick-up % (line) | `pickup_pct` | - | Confirmed from source |

#### 10. Module Dependencies
Gets the order from Sizing Input. Gives beams to Beam Loading, bill to Payables, waste to Inventory.

#### 11. Error Handling
| Case | Result |
|---|---|
| Closed order [R] | `SI-001 is closed: everything has been received` |
| No beam and not closing [S] | `add a beam, or close the order` |
| Beams plus returned above sent [S] | `yarn in beams and returned is more than was sent` |
| Claim without wastage [S] | `there is no unreturned yarn to claim: close the order with wastage` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Two units use the same beam number | Refused with a free suffix | [S] |
| PC was not sent the rate | Bill worked out on the server | [S] |
| Several lots on the order | Used, returned and wasted weight taken lot by lot, first line first | [S] |
| Closing receipt | Earlier receipts of the order are locked | [S] |

#### 13. Testing Scenarios
Receive all beams: order Closed. Receive one of two: stays open, no wastage. Change bill: warning. Duplicate beam
number: refused. Cancel a receipt whose beam is loaded: refused.

#### 14. Known Issues
Defect P2 is fixed, see below. Not verified: claim at runtime, alert list, server upload.

**Fixed in version 0.2.0 (P2)** [R]: after a cancel, older versions showed internal IDs instead of lot and beam numbers in the
Effects tab. The numbers are now shown.

#### 15. Change-Impact Analysis
Beam keys feed view `beam`, Beam Loading, Production, Doffing, Beam Finished (beam-end weight uses `yarn_lbs`). A
closing receipt locks earlier receipts of the same order.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Claim flow at runtime; alert list appearance; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Full receipt and closed order [R] |
| Server, printing, other roles | Not verified |
| Fully Verified | **No** |
