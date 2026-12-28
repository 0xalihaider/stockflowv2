# StockFlow — Complete Software Documentation

**Muawwiz Weaving** · Version 0.1.0 · Last Verified Date 27-12-2026

## Table of Contents

3. Dashboard
4. Operations
5. Processing
6. Inventory
7. Sales
8. Finance
9. Workers and Payroll
10. Masters
11. Reports
12. Admin

## 1. Software Overview

StockFlow is a desktop ERP for a power-loom weaving factory. It works offline: each entry is saved on the PC first and uploaded later.

## 2. Verification status

Verified = read from the running app or code. Inferred = concluded from code structure, not exercised. Needs Verification = not established. No module is 'Fully Verified' yet.


## 3. Dashboard

### 3.1 Dashboard

**Navigation path:** Dashboard → Dashboard · **Status:** Technical Verification Pending

![Dashboard ](screenshots/dashboard_0.png)


## 4. Operations

**Evidence tags used in this module:** [R] run on a throw-away database (`tools/docs_scenarios.py`), [S] read in
source code, [U] seen on screen, [NV] Needs Verification.

#### Module overview
Operations records the factory floor: yarn comes in, goes to sizing, returns as beams, is loaded on looms, woven,
and doffed as cloth rolls (thans).

```mermaid
flowchart LR
  BE[Bora Entry] --> SI[Sizing Input] --> SO[Sizing Output] --> BL[Beam Loading] --> DP[Daily Production] --> DF[Doffing]
  BE --> YR[Yarn Purchase Return]
  DBR[Direct Beam Receipt] --> BL
  BL --> BF[Beam Finished]
  LS[Loom Status Board] -.repair blocks.-> BL
  JW[Job Work Orders] -.client yarn.-> BE
```

#### How every Operations save works [S]
Source: `services/ops/service.py`, `DocumentService.save`.

1. A new form gets a fixed `post_id`, so pressing Save twice stores one entry.
2. Role permission and feature switch are checked. Hidden or view-only fields are cleaned (`Locks`).
3. The entry type's `build` method validates and calculates.
4. One SQLite transaction writes `document`, stock (`stock_movement`), money (`ledger_line`, `bill`,
   `bill_allocation`, `cash_line`), the upload queue (`outbox`) and the audit log.
5. Stock may not go below zero (cloth on a loom may overrun).
6. With warnings, nothing is stored until the user answers **Save anyway?** with Yes.
7. Upload calls server function `sf_save_document`, which dispatches to `private.doc_<type>`.

**Edit** reverses the old postings and posts new ones; **Reason for change** is required. **Cancel entry** reverses
and keeps the record. Both are refused if a later entry uses this one [R], if it is already cancelled, or if the server
refused it (settle it in Sync Conflicts first). A Manager may edit their own entry of today when the setting
`manager_edit_own_same_day` is on.

#### Common error messages [S]
| Message | Meaning | What to do |
|---|---|---|
| `<field>: required` | A mandatory value is blank | Fill it |
| `<field> must be above 0` / `0 or more` | Zero or negative number | Correct the number |
| `<field>: not found` / `is not active` | Master record missing or deactivated | Pick an active one |
| `changed by <user> at <time>; reload and try again` | A newer version was saved | Reopen the entry |
| `this would leave less than nothing in <place>` | Stock would go negative | Check quantities and earlier entries |
| `cannot change: already used by <numbers>` | Later entries depend on it | Cancel those first |

<!-- module-extension -->

#### Submodules of this module
| Submodule | Purpose | Gets from | Gives to |
|---|---|---|---|
| Bora Entry | Receive yarn bags into stock | Parties, Job Work Orders | Yarn Stock, payables |
| Yarn Purchase Return | Send yarn back to the supplier | Bora Entry | Yarn Stock, ledger |
| Sizing Input | Send warp yarn to sizing | Yarn Stock | Sizing Output |
| Sizing Output | Receive beams, wastage and bill | Sizing Input | Beam Stock, Waste, payables |
| Direct Beam Receipt | Bought or client beams | Parties, Quality | Beam Stock, payables |
| Beam Loading | Load, move, feed and finish beams | Beam Stock | Production, Doffing |
| Daily Production | Meters, weft and stops per shift | Beam Loading | Efficiency, wages |
| Doffing | Cut cloth off as thans | Beam Loading | Cloth Stock, wages |
| Loom Status Board | Running, stopped, repair | Looms | Downtime, load checks |
| Job Work Orders | Client weaving orders | Parties, Quality | Bora, Sizing, delivery |

#### Who can do what (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Applies to every submenu of this module (`domain/permissions.py`) [S]. The Owner may change these. Only the Owner screens were run [R].

#### Defect register (27-12-2026)

Open defects. No application code was changed.

##### bora_entry

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Bora Entry: save a lot. 2. Cancel the entry with a reason. 3. Open it again, Effects tab. |
| Affected views | Cancelled Bora Entry Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

![P2](screenshots/bora_entry_cancelled_effects.png)

##### sizing_output

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Sizing Output: receive beams and save. 2. Cancel the entry before a beam is used. 3. Effects tab. |
| Affected views | Cancelled Sizing Output Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

##### direct_beam_receipt

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Direct Beam Receipt: save a beam. 2. Cancel the entry before the beam is used. 3. Effects tab. |
| Affected views | Cancelled Direct Beam Receipt Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

### 4.1 Bora Entry

**Navigation path:** Operations → Bora Entry · **Status:** In Progress

#### 1. Business Purpose
Records yarn bags (bora) arriving at the factory: own yarn bought from a supplier, or a job-work client's yarn. It
creates the yarn **lots** that later steps draw from, and for own yarn the supplier's bill.

##### Real-world purpose
A lorry reaches the gate with bags of yarn and the supplier's bill or challan. Three things must be recorded at
once: **what arrived** (lots and weight), **what we owe** (the bill) and **what we already paid**. One Bora Entry
does all three, so the store book and the supplier's account cannot drift apart.

For a job-work client the same lorry brings yarn that is **not ours**: it is stocked under the client's name and no
bill is made.

##### Where it sits in the module
Bora Entry is the start of the chain: **Bora Entry** → Sizing Input → Sizing Output → Beam Loading → Daily
Production → Doffing. Side paths from it: Yarn Purchase Return (send yarn back), Bana Issue (weft to a loom), Yarn
Use Change and Waste reuse (Inventory).

#### 2. UI Overview
Left: saved entries with Search, From, To, Party and Status filters, Columns, Excel, PDF, Print. Right: form **New Bora
Entry** / **Edit Bora Entry**: header fields, line grid with Add line and Remove line, totals, photo, and Save, New,
Cancel entry. A click on a list row opens the Detail View: tabs Summary, Lines, Effects, Linked entries, Attachments,
History; buttons Prev, Next, Print / PDF, Edit, Cancel entry.

![With saved entries](screenshots/bora_entry_data.png)
![Detail View](screenshots/bora_entry_detail.png)
![Dropdown](screenshots/bora_entry_dropdown.png)
![Warning popup](screenshots/save_anyway_popup.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| List (left) | Every saved entry. Search, From, To, Party and Status narrow it |
| Header form (right, top) | Facts true for the whole delivery: who, when, whose yarn, transport, money |
| Line grid | One row per lot |
| Totals under the grid and summary rows | Calculated; nothing to type |
| Photo | A picture of the supplier's bill or the weighbridge slip |
| Buttons | Save, New, Cancel entry, Add line, Remove line |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today by default | A date | Bill, due date, stock date |
| Supplier | Dropdown from Parties | Own: Supplier or Job Work Client. Client: Job Work Client only | Bill, ledger, lot |
| Owner | Own (default) / Client (job work) | Decides whether rate and bill exist | Stock ownership |
| Job Work Order | Optional dropdown | Open, Owner = Client, same client | Job reconciliation |
| Invoice No, Vehicle No, Driver Name, Driver Phone, Notes | Manual, optional | Free text, no duplicate check | Reference |
| Credit Days | Manual; blank = party's days | 0 or more | Due Date = Date + Credit Days |
| Paid Now | Manual, optional | Not above the bill | Creates a payment |
| Paid From | Accounts dropdown | Required when Paid Now > 0 | Cash/bank |
| Claim from supplier | Checkbox | Only if own yarn is short | Creates a Debit Note |
| Yarn Type | Line dropdown | Cotton, PC, Polyester, Other | Lot |
| Count | Line, manual | Above 0 | Lot; must match quality later |
| Use | Line dropdown | Tana or Bana | Tana or Bana store |
| Lot No | Line, manual or blank | Blank = next T-### / B-###; unused | Lot identity |
| Bags | Line, manual | Above 0 | Bill Pounds |
| Pounds/Bag | Line; blank = setting `weight_per_bag_lbs` (100) | Above 0 | Bill Pounds |
| Bill Pounds | Calculated | Bags × Pounds/Bag | Bill amount |
| Weighed Pounds | Line; blank = Bill Pounds | Above 0 | Weight that enters stock |
| Short / Excess | Calculated | Weighed − Bill (negative = short) | Warning, claim |
| Rate per 10 Pounds | Line, manual | Required for Own; 0 for Client | Bill and lot cost |

Calculated summary rows: Total Bags, Total Weight (Pounds), Short / Excess (Pounds), Bill Amount, Claim, Debit Note, Due
Date, Gatepass (filled only while `legacy_gatepasses` is on).

##### What each field means and how to fill it
| Field | How to fill it | Why it matters |
|---|---|---|
| Date | The day the yarn arrived, not the day you type it | Starts the credit days and the age of the lot |
| Supplier | Pick the party. If missing, add it in Masters > Parties first. For client yarn only Job Work Clients are accepted | The money and the ownership are tied to this party |
| Owner | Leave **Own** for bought yarn. Choose **Client (job work)** when the yarn stays the client's | A wrong choice gives the factory stock and a bill it should not have |
| Job Work Order | Only for client yarn. Choose the client's open order | Links the yarn to the order for reconciliation and client returns |
| Invoice No | Copy the supplier's bill or challan number exactly | The only link to the supplier's paper. The app does **not** check it for repeats (PD-98) |
| Vehicle No, Driver Name, Driver Phone | From the lorry | Reference in disputes |
| Credit Days | Leave blank to use the party's days | Sets the Due Date and so Payables |
| Paid Now | Only money handed over now | Creates a real payment; do not enter the same money again in Make Payment |
| Paid From | The cash or bank account used | That account's balance goes down |
| Claim from supplier | Tick when you will deduct short weight from the supplier | Creates a Debit Note that reduces what you owe |
| Notes | Anything worth remembering | Free text |
| Yarn Type, Count | From the bag label | Count decides which sizing and qualities the lot suits |
| Use | **Tana** (warp) or **Bana** (weft) | Decides the store, and only Tana lots can be sized |
| Lot No | Leave blank for the next T-### or B-###, or type your own | Every later entry picks the lot by this number |
| Bags, Pounds/Bag | Bags delivered; weight of one bag | Gives Bill Pounds, the weight you are charged for |
| Weighed Pounds | Your own scale reading; blank if not weighed | Gives the weight that really enters stock |
| Rate per 10 Pounds | As printed on the supplier's bill | Gives the amount and the lot cost |

#### 4. Buttons and Actions
Add line adds an empty row; Remove line removes the selected one. At least one line is required. Each line is one lot
with its own `id`, stored in `document.data.lines[]`; view `yarn_lot` is built from these lines. Stock is posted per
line; the bill is the sum of line amounts. A lot number cannot repeat in the form or the database.

##### Every control
| Control | When to use | Result |
|---|---|---|
| Add line | Once per lot | An empty row; totals follow as you type |
| Remove line | A row added by mistake | Row removed from the form only |
| Save | Form complete | Validation, warnings, then one transaction |
| New | Start the next delivery | Form cleared; unsaved typing is lost |
| Cancel entry | The entry should never have existed | Stock, bill and ledger reversed; record kept; reason required |
| Dropdowns | Supplier, Owner, Job Work Order, Paid From, Yarn Type, Use | Only valid records are offered |
| Claim from supplier | Short weight | Checkbox; refused when nothing is short |
| Photo | Attach the bill | Stored with the entry |
| List row click | Read an entry | Detail View with History and Effects |

##### Line-level behaviour
- Bill Pounds and Short / Excess recalculate as you type Bags, Pounds/Bag or Weighed Pounds.
- Weighed Pounds left blank is stored as equal to Bill Pounds. When the entry is reopened the box is shown blank again, so
  changing Bags changes the weight too.
- Two lines may have the same yarn and count; they are still separate lots with separate numbers.
- Each line keeps a hidden identifier. An edit keeps that identifier, so later entries stay attached to the lot.

#### 5. Step-by-Step Workflow
1. Open Operations → Bora Entry. Press New if an old entry is shown.
2. Set Date, Supplier, Owner; for client yarn choose the Job Work Order.
3. Add line for each lot: Yarn Type, Count, Use, Bags, Rate per 10 Pounds, and Weighed Pounds if weighed.
4. Optionally enter Paid Now with Paid From, or tick Claim from supplier.
5. Attach a photo if needed, press Save, answer the warning popup if shown.
6. The entry gets a number (BE-0001), shows as Saved, and uploads when online.

##### Walk-through with real figures [R]
**Goal:** a supplier delivers 5 bags of warp and 5 bags of weft at 3,000 per 10 Pounds, on credit.

1. Press **New**. Set the delivery date and pick the supplier. Owner stays Own.
2. Type the Invoice No after searching the list for it.
3. **Add line**: Cotton, count 30, Tana, 5 bags. Bill Pounds shows 500 when Pounds/Bag is left blank (100).
4. Type the rate 3000. The line amount is 500 ÷ 10 × 3000 = 150,000.
5. **Add line** again for Bana with the same figures.
6. Press **Save**. Result: two lots, Tana store +500 Pounds, Bana store +500 Pounds, the supplier is owed 300,000.

**Variation, short weight:** the scale shows 480 Pounds for one lot. Type 480 in Weighed Pounds. On Save the warning
appears. Answer Yes to continue. Stock is 480, the bill stays 150,000. Tick **Claim from supplier** to raise Debit
Note DN-001 for 20 Pounds × 300 = 6,000.

**Variation, client yarn:** Owner = Client, pick the client and the order, leave the rate 0. Stock enters under the
client; no bill, no ledger line.

##### After saving
The list shows the new number. Payables shows the bill with its due date. Yarn Stock shows the lots. The entry
waits in the upload queue until the PC is online.

#### 6. Business Logic
- Bill Pounds = Bags × Pounds/Bag. Amount = Bill Pounds ÷ 10 × Rate per 10 Pounds (billed, never weighed weight).
- Lot cost per Pound = Amount ÷ Weighed Pounds, so short weight makes the yarn dearer.
- Warning when |Short / Excess| is above `weight_tolerance_pct` (default 1%) of Bill Pounds.
- Claim = short Pounds × rate ÷ 10, over short lines only.
- Bill and ledger credit only when the bill is above 0. With Paid Now = 0, earlier supplier advances are applied.
- Paid Now makes a real Make Payment entry; any part above the bill balance is an advance. With setting
  `paid_now_needs_payment_permission`, users who cannot make payments do not see the two fields.
- An edit keeps the old Bill Pounds if Bags and Pounds/Bag did not change.

Runtime [R]: 2 lines of 5 bags at 3000 → 500 Pounds Tana, 500 Pounds Bana, supplier credit 300,000. Weighed 480 against 500
with claim → stock 480, bill 150,000, claim 6,000, Debit Note DN-001.

##### Why the rules are so
- The supplier is paid on **billed** weight; the store holds **weighed** weight. Keeping both lets a claim be made
  and keeps the stock honest.
- Client yarn has no rate because the factory never pays for it; a rate would inflate stock value and debts.
- Advances are applied only when nothing was paid now, and the claim amount is held back from them.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Bill Pounds | Bags × Pounds/Bag |
| Short / Excess | Weighed Pounds − Bill Pounds |
| Line amount | Bill Pounds ÷ 10 × Rate per 10 Pounds |
| Rate per Pound | Rate per 10 Pounds ÷ 10 |
| Cost per Pound of the lot | Amount ÷ Weighed Pounds |
| Claim | Sum over short lines of short Pounds × Rate per 10 Pounds ÷ 10 |
| Due Date | Date + Credit Days |

Example [R]: 500 billed, 480 weighed, rate 3000 → amount 150,000, cost per Pound 312.50, claim 6,000.

##### All checks (source: `BoraEntry.build`)
| Check | Message |
|---|---|
| At least one line | `lines: add at least one line` |
| Job Work Order matches client yarn | `order_id: is not this client's order` |
| Own yarn has a rate | `rate_per_10: our own yarn needs a rate` |
| Client yarn has no rate | `rate_per_10: job work yarn has no rate` |
| Lot number unused | `lot_no: lot <no> is already used` |
| Paid Now not above bill | `paid_now: cannot be more than the bill (<amount>)` |
| Claim needs short own yarn | `claim_supplier: there is no short weight of our own yarn to claim` |
| Payment right, when the setting is on | `Your role cannot make payments; leave Paid Now empty` |
| Warning only: weight difference above tolerance | `lot <no>: weighed <w> lbs against <b> billed, short\|excess <d> lbs` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `bora_entry` | `private.doc_bora_entry` `supabase/migrations/20270120000000_debit_note.sql:59` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

**What one Save writes** [S]
| Record | When |
|---|---|
| `document` (with the lines inside `data`) | Always |
| `stock_movement`, one per line | Always |
| `bill` and `ledger_line` (supplier credit) | Bill above 0 |
| Payment and `cash_line` | Paid Now above 0 |
| `bill_allocation` | Payment or advance applied |
| Debit Note | Claim ticked |
| `gatepass` | Only while legacy gatepasses are on |
| `outbox`, audit log | Always |

**Who reads it next:** view `yarn_lot` feeds Sizing Input, Daily Production, Bana Issue, returns and Yarn Stock.

#### 9. Technical Mapping
| Part | Location |
|---|---|
| Screen | `ui/pages/operations.py`: `SPECS["bora_entry"]`, `BoraPage`; base `ui/pages/document_page.py` |
| Rules | `services/ops/purchase.py`: `BoraEntry.build`, `next_lot_no` |
| Formulas | `domain/formulas.py`: `bora_bill_lbs`, `bora_amount`, `short_excess`, `due_date` |
| Server | `sf_save_document` → `private.doc_bora_entry` |
| Tables | `document`, `stock_movement`, `bill`, `ledger_line`, `bill_allocation`, `outbox`; view `yarn_lot` |
| Permission | `operations.bora_entry` |

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `bora_entry` | Date | `date` | - | Confirmed from source |
| `bora_entry` | Supplier | `party_id` | - | Confirmed from source |
| `bora_entry` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `bora_entry` | Job Work Order | `order_id` | `yarn_lot.order_id` | Confirmed from source |
| `bora_entry` | Invoice No | `invoice_no` | - | Confirmed from source |
| `bora_entry` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `bora_entry` | Driver Name | `driver_name` | - | Confirmed from source |
| `bora_entry` | Driver Phone | `driver_phone` | - | Confirmed from source |
| `bora_entry` | Credit Days | `credit_days` | - | Confirmed from source |
| `bora_entry` | Paid Now | `paid_now` | - | Confirmed from source |
| `bora_entry` | Paid From | `paid_from` | - | Confirmed from source |
| `bora_entry` | Claim from supplier | `claim_supplier` | - | Confirmed from source |
| `bora_entry` | Notes | `notes` | - | Confirmed from source |
| `bora_entry` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `bora_entry` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `bora_entry` | Use (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `bora_entry` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `bora_entry` | Bags (line) | `bags` | `yarn_lot.bags` | Confirmed from source |
| `bora_entry` | Pounds/Bag (line) | `lbs_per_bag` | `yarn_lot.lbs_per_bag` | Confirmed from source |
| `bora_entry` | Bill Pounds (line) | `bill_lbs` | - | Confirmed from source |
| `bora_entry` | Weighed Pounds (line) | `weighed_lbs` | - | Confirmed from source |
| `bora_entry` | Short / Excess (line) | `short_excess_lbs` | - | Confirmed from source |
| `bora_entry` | Rate per 10 Pounds (line) | `rate_per_10` | `yarn_lot.rate_per_10` | Confirmed from source |

#### 10. Module Dependencies
Gets: Parties, Accounts, Job Work Orders, Settings. Gives: lots to Sizing Input, Daily Production, Bana Issue, Yarn
Purchase Return and Yarn Stock; bills to Payables; ledger lines to Party Ledger.

##### Relationships
| Module | Relationship |
|---|---|
| Masters | Parties, accounts, settings (bag weight, tolerance) |
| Operations | Lots used by Sizing Input, Daily Production, Bana Issue; returned by Yarn Purchase Return |
| Inventory | Yarn Stock, Use Change, Stock Adjustment |
| Finance | Payables, Party Ledger, Cash and Bank |
| Reports | Purchase and stock figures |

#### 11. Error Handling
| Case | Result |
|---|---|
| No lines | `lines: add at least one line` |
| Lot already used | `lot_no: lot T-031 is already used` |
| Own yarn, rate 0 | `rate_per_10: our own yarn needs a rate` |
| Paid Now above bill | `paid_now: cannot be more than the bill (150,000.00)` |
| Short weight | Popup `lot T-092: weighed 480 lbs against 500 billed, short 20 lbs` |
| Cancel after lot was used | `entry: cannot change: already used by ...` |

##### How failures behave
A refused Save writes nothing. The message appears under the form and names the field. A warning opens **Save
anyway?**; answering No leaves the form as typed. If the server later refuses the upload, the entry appears in Sync
Conflicts and is settled there.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Save pressed twice | One entry only: the form holds one `post_id` | [S] |
| Weighed above Bill (excess) | Stock takes the excess, bill unchanged, warning above tolerance | [S] |
| Same supplier invoice twice | Both saved; see Known Issues | [R] |
| Edit changes Bags after part of the lot was used | Refused if a later entry would be left without stock | [S] |
| Supplier has an advance | Advance set against the new bill when Paid Now is 0 | [S] |
| Offline | Saved locally, uploaded later | [S] |
| Two PCs offline with no PC code | Same entry number possible; the server refuses the second | [S] |

#### 13. Testing Scenarios
| # | Do | Expect |
|---|---|---|
| 1 | Own, 5 bags × 100 at 3000 | Stock +500 Pounds, bill 150,000 |
| 2 | Weighed 480 | Warning; stock 480; bill unchanged |
| 3 | Same, claim ticked | Debit Note 6,000 |
| 4 | Client owner with a rate | Refused: `job work yarn has no rate` |
| 5 | Paid Now 10,000 | Payment entry, cash out, bill part paid |
| 6 | Cancel unused entry | Stock and ledger return |

Automated tests: `tests/test_bora_v3.py`.

##### Further scenarios
| # | Do | Expect |
|---|---|---|
| 7 | No lines, Save | `lines: add at least one line` |
| 8 | Two lines with the same Lot No | Second refused |
| 9 | Same Invoice No again | Saved (current behaviour, PD-98) |
| 10 | Paid Now above the bill | Refused with the bill amount |

#### 14. Known Issues
##### Duplicate supplier invoice risk
**Confirmed** [S][R]: saving Invoice No `INV-77` twice for one supplier created BE-0001 and BE-0002, two bills of
150,000 and twice the stock, with no warning.

- `services/ops/purchase.py` stores `invoice_no` as plain text and never searches it.
- `services/duplicates.py` has rules for `payment` and `purchase_bill` only, none for `bora_entry`.
- No unique constraint on `bill` in SQLite (`0013_bills.sql`) or on the server (`20270105000000_bills.sql`).
- The bill is numbered with the Bora number (BE-), so the supplier's invoice number is not on the bill.
- Purchase Bill's warning compares supplier, total and date, not the supplier invoice number.
- Rule SYNC-25 asks for a possible-duplicate warning on the same supplier bill. Bora Entry does not do it.

**Possible consequences:** supplier balance overstated, the same bill paid twice, yarn stock that is not in the store,
wrong lot cost, and sizing or returns drawn from stock that does not exist.

**May a repeat be legitimate?** [NV] Possibly: one invoice delivered in several lorries and entered per lorry, or a
supplier who restarts numbering each year. The client must decide: warn, block, or allow (OPEN_QUESTIONS PD-98).
The application was not changed.

**Until decided:** before saving, search the Bora Entry list and check the supplier's statement.

| ID | Issue | Status |
|---|---|---|
| PD-98 | No warning for a repeated supplier invoice | Open; behaviour unchanged |

Limitations: no printed Bora challan; lists are printed only; a shared PC keeps another user's queued entries until
that user signs in.

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Bora Entry: save a lot. 2. Cancel the entry with a reason. 3. Open it again, Effects tab. |
| Affected views | Cancelled Bora Entry Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

![P2](screenshots/bora_entry_cancelled_effects.png)

#### 15. Change-Impact Analysis
A line key change affects view `yarn_lot` (local migrations), the server function, edit/reload of old entries, stock
reports and lot cost. An amount formula change affects bills, ledger, claims, purchase returns and sizing claim values.
Change the Python and server SQL together and regenerate `zz_parity_test.sql`.

##### Before changing this screen
| If you change | Also check |
|---|---|
| A line key | View `yarn_lot`, `private.doc_bora_entry`, `next_lot_no`, returns, old entries |
| The amount formula | Bill, ledger, claim, purchase return, sizing claim |
| The tolerance rule | Warning text, tests, Settings help |
| Adding a duplicate rule | Needs a business decision first; local service and server must agree |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Upload to the real server; photo upload; list Print output; screen behaviour for Manager, Accountant and Viewer;
export content with hidden cost fields.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Yes, main and error cases [R] |
| Screen seen | Owner screenshots [U] |
| Server, other roles, printing | Not verified |
| Fully Verified | **No** |

![Bora Entry ](screenshots/operations_bora_entry_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | owner |
| 10 | order_id |
| 11 | invoice_no |
| 12 | vehicle_no |
| 13 | driver_name |
| 14 | driver_phone |
| 15 | credit_days |
| 16 | paid_now |
| 17 | paid_from |
| 18 | claim_supplier |
| 19 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `bora_entry.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.party_id`

|  |  |
|---|---|
| Purpose | Supplier or job-work client who sent the yarn |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client (job work) |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order this entry belongs to |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.invoice_no`

|  |  |
|---|---|
| Purpose | Supplier's own bill or challan number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['invoice_no']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.driver_name`

|  |  |
|---|---|
| Purpose | Name of the vehicle driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.driver_phone`

|  |  |
|---|---|
| Purpose | Driver's phone number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_phone']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.credit_days`

|  |  |
|---|---|
| Purpose | Days allowed to pay this bill |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['credit_days']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.paid_now`

|  |  |
|---|---|
| Purpose | Money paid at the time of entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_now']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.paid_from`

|  |  |
|---|---|
| Purpose | Cash or bank account that paid |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_from']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.claim_supplier`

|  |  |
|---|---|
| Purpose | Claim the short weight from the supplier |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['claim_supplier']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.total_bags`

|  |  |
|---|---|
| Purpose | Bags in all lines |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of bags of all lines |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.total_lbs`

|  |  |
|---|---|
| Purpose | Weight that goes into stock |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of weighed Pounds of all lines |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.short_excess_lbs`

|  |  |
|---|---|
| Purpose | Difference from the billed weight; minus means short |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Weighed Pounds − Bill Pounds |
| Used in | — |
| Database mapping | `document.data` lines `short_excess_lbs` (Inferred) |

##### `bora_entry.bill_total`

|  |  |
|---|---|
| Purpose | Amount of the supplier's bill |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of line amounts |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.claim_amount`

|  |  |
|---|---|
| Purpose | Value of the short weight claimed |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Short Pounds ÷ 10 × Rate per 10 Pounds |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.debit_note_no`

|  |  |
|---|---|
| Purpose | Number of the debit note made for the claim |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.due_date`

|  |  |
|---|---|
| Purpose | Last date to pay |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date plus credit days |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.gatepass_no`

|  |  |
|---|---|
| Purpose | Gatepass number from the old gatepass system; blank when it is switched off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.yarn_type`

|  |  |
|---|---|
| Purpose | Material of the yarn |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `yarn_type` (Inferred) |

##### `bora_entry.count`

|  |  |
|---|---|
| Purpose | Yarn thickness; higher = finer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `count` (Inferred) |

##### `bora_entry.use`

|  |  |
|---|---|
| Purpose | Whether the yarn is for tana or bana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `use` (Inferred) |

##### `bora_entry.lot_no`

|  |  |
|---|---|
| Purpose | One batch of yarn from one bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | next_lot_no |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `bora_entry.bags`

|  |  |
|---|---|
| Purpose | Yarn bag, usually 100 Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bags` (Inferred) |

##### `bora_entry.lbs_per_bag`

|  |  |
|---|---|
| Purpose | Weight of one bag in Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_weight_per_bag |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `lbs_per_bag` (Inferred) |

##### `bora_entry.bill_lbs`

|  |  |
|---|---|
| Purpose | Weight the supplier charges for |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bags × Pounds per bag |
| Used in | — |
| Database mapping | `document.data` lines `bill_lbs` (Inferred) |

##### `bora_entry.weighed_lbs`

|  |  |
|---|---|
| Purpose | Weight found on our scale |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weighed_lbs` (Inferred) |

##### `bora_entry.rate_per_10`

|  |  |
|---|---|
| Purpose | Price of 10 Pounds of yarn |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `rate_per_10` (Inferred) |

##### `bora_entry.rate_per_lb`

|  |  |
|---|---|
| Purpose | Price of one Pound |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate per 10 Pounds ÷ 10 |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.cost_per_lb`

|  |  |
|---|---|
| Purpose | Cost of one Pound in stock |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount ÷ Weighed Pounds |
| Used in | — |
| Database mapping | Needs Verification |

##### `bora_entry.amount`

|  |  |
|---|---|
| Purpose | Amount of this line |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill Pounds ÷ 10 × Rate per 10 Pounds |
| Used in | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `bora_entry.rate_per_bag`

|  |  |
|---|---|
| Purpose | Price of one bag |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount ÷ Bags |
| Used in | — |
| Database mapping | `document.data` lines `rate_per_bag` (Inferred) |

### 4.2 Yarn Purchase Return

**Navigation path:** Operations → Yarn Purchase Return · **Status:** In Progress

#### 1. Business Purpose
Sends own yarn back to its supplier and reduces what the factory owes. Client yarn is not returned here; use Return
yarn to client on the Job Work Order.

##### Real-world purpose
Yarn is found defective, of the wrong count or surplus after it was received. It goes back on a vehicle. The store
must lose the weight and the supplier's account must be reduced by its value, in one entry, with a challan to travel
with the goods.

#### 2. UI Overview
List with filters on the left; form on the right with Save, New, Cancel entry and, on a saved entry, a challan print.

![With data](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| List | Saved returns, with Search, date, party and status filters |
| Form | Three linked dropdowns (Supplier → Bora Entry → Lot), then quantity and reason |
| Calculated rows | Weight returned, rate, amount |
| Print challan | Appears on a saved entry |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Stock and ledger date |
| Supplier | Dropdown | Must be the Bora Entry's supplier | Ledger |
| Against Bora Entry | Dropdown | Required; own-yarn entry only | Lot and bill |
| Lot | Dropdown | A lot of that entry | Store, rate |
| Bags Returned | Manual, optional | 0 or more | Default for Pounds Returned |
| Pounds Returned | Manual; blank = bags × Pounds/Bag | Above 0, not above stock | Stock out, amount |
| Reason | Manual | Required | Record |
| Vehicle No, Driver | Manual, optional | Text | Challan |
| Weight Returned (Pounds), Rate per Pound, Return Amount | Calculated | Rate as billed on the lot | Ledger |

##### How the linked fields behave
Choose **Supplier** first. **Against Bora Entry** then lists that supplier's entries, and **Lot** lists the lots of
the chosen entry. Changing a field above clears the choices below it. **Bags Returned** is a convenience: if you
leave Pounds Returned blank, Pounds = bags × the lot's Pounds/Bag. Type Pounds directly for part bags.

#### 4. Buttons and Actions
No line grid: one lot per entry. Several lots need several entries. [S]

| Control | Result |
|---|---|
| Print challan | Prints the return challan of the saved entry |
| Save | Validation, warnings, posting |
| Cancel entry | Yarn comes back to the store; the ledger debit and bill allocation are reversed |
| New | Empty form |

There are no lines. One entry returns from one lot.

#### 5. Step-by-Step Workflow
1. Choose Supplier, then Against Bora Entry, then Lot.
2. Enter bags or Pounds and the Reason. Save.

##### Walk-through [R]
**Goal:** send 50 Pounds of weft lot B-032 back.

**Before you start:** know the supplier, the Bora Entry it arrived on, the weight and why.

1. Press **New**, set the date, choose the supplier.
2. Choose the Bora Entry, then lot B-032.
3. Type 50 in Pounds Returned. The rate (300) and amount (15,000) are worked out.
4. Type the reason; add vehicle and driver for the challan.
5. **Save**, then **Print challan**.

After saving: Bana store −50 Pounds; supplier ledger debit 15,000; the Bora bill's unpaid amount falls by 15,000.

#### 6. Business Logic
- Amount = Pounds × rate per Pound of the lot.
- Stock leaves Tana or Bana store by the lot's Use.
- Ledger debit to the supplier; the amount is set against that Bora Entry's bill. What the bill cannot take remains
  a supplier advance, with a warning.
- If this PC was not sent the yarn cost, a warning says the amount is worked out on the server.

Runtime [R]: 50 Pounds of B-032 → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Pounds (when blank) | Bags × Pounds/Bag of the lot |
| Return Amount | Pounds × rate per Pound as billed |
| Set against the bill | The smaller of Return Amount and the bill balance |

##### All checks (source: `YarnReturn.build`)
| Check | Message |
|---|---|
| A Bora Entry is chosen | `entry_id: choose a Bora Entry` |
| It is own yarn | `entry_id: is client yarn: use the Job Work yarn return` |
| It is this supplier's | `entry_id: is not this supplier's entry` |
| Lot belongs to it | `lot_id: choose a lot of this Bora Entry` |
| Weight above 0 and in store | `lbs: only <n> lbs of lot <no> are in store` |
| Reason given | `return_reason: required` |
| Warning: cost not on this PC | `the return amount is worked out on the server` |
| Warning: more than unpaid | `this is more than the bill still has to be paid; the rest is a supplier advance` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `yarn_return` | `private.doc_yarn_return` `supabase/migrations/20270156000000_yarn_return.sql:35` | `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

One stock movement (source `purchase_return`, negative), and, when the amount is above 0, one supplier ledger debit
and a bill allocation. No cash moves: a refund received in money is a separate finance entry [NV for the screen used].

#### 9. Technical Mapping
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `yarn_return` | Date | `date` | - | Confirmed from source |
| `yarn_return` | Supplier | `party_id` | - | Confirmed from source |
| `yarn_return` | Against Bora Entry | `entry_id` | - | Confirmed from source |
| `yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `yarn_return` | Bags Returned | `bags` | - | Confirmed from source |
| `yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `yarn_return` | Driver | `driver_name` | - | Confirmed from source |

#### 10. Module Dependencies
Gets lots and bills from Bora Entry. Gives to Yarn Stock, Party Ledger, Payables.

#### 11. Error Handling
| Case | Result |
|---|---|
| No Bora Entry [S] | `entry_id: choose a Bora Entry` |
| Client yarn [S] | `is client yarn: use the Job Work yarn return` |
| More than in store [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Blank reason [S] | `return_reason: required` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Lot partly sent to sizing | Only what is still in the store can return | [S] |
| Bill already fully paid | No allocation; the whole amount is an advance with the supplier | [S] |
| Lot without a rate | No money is posted | [S] |
| User without cost rights | Amount is posted by the server, with a warning | [S] |

#### 13. Testing Scenarios
Return 50 Pounds: stock −50, debit 50 × rate. Return more than stock: refused. Return above the unpaid bill: warning,
rest is advance. Cancel: stock and balance restored.

| # | Do | Expect |
|---|---|---|
| 1 | Return 2 bags, Pounds blank, 100 Pounds/Bag | 200 Pounds out |
| 2 | Choose a client's entry | Refused |
| 3 | Return after full payment | Warning; advance |

#### 14. Known Issues
No defect was found in this screen. Not verified: challan layout on paper.

#### 15. Change-Impact Analysis
The rate rule affects supplier balance and Payables. It reads `rate_per_lb` (or `rate_per_10`) from the Bora line, so
renaming those breaks returns for old entries. Keep `private.doc_yarn_return` in step.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Printed challan layout; over-bill warning at runtime; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Main case and stock limit [R] |
| Server, printing, other roles | Not verified |
| Fully Verified | **No** |

![Yarn Purchase Return ](screenshots/operations_purchase_return_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | entry_id |
| 10 | lot_id |
| 11 | bags |
| 12 | lbs |
| 13 | return_reason |
| 14 | vehicle_no |
| 15 | driver_name |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `yarn_return.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_return.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_return.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_return.party_id`

|  |  |
|---|---|
| Purpose | Supplier the yarn goes back to |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.entry_id`

|  |  |
|---|---|
| Purpose | Bora Entry the yarn came in on |
| Input type | ref |
| Source | Needs Verification (list: return_entries) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['entry_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.lot_id`

|  |  |
|---|---|
| Purpose | Lot that is being returned |
| Input type | ref |
| Source | Needs Verification (list: return_lots) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lot_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.bags`

|  |  |
|---|---|
| Purpose | Number of bags returned |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bags']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.lbs`

|  |  |
|---|---|
| Purpose | Weight returned in pounds |
| Input type | number |
| Source | Calculated |
| Required | Yes |
| Default | bags_weight |
| Editable | No |
| Options | — |
| Formula | Bags × Pounds per bag of the lot |
| Used in | — |
| Database mapping | `document.data['lbs']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.rate_per_lb`

|  |  |
|---|---|
| Purpose | Rate of the lot per pound |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_return.amount`

|  |  |
|---|---|
| Purpose | Value of the yarn returned; the payable to the supplier goes down by this much |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Pounds × rate per Pound |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_return.return_reason`

|  |  |
|---|---|
| Purpose | Why the yarn goes back |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['return_reason']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.driver_name`

|  |  |
|---|---|
| Purpose | Name of the vehicle driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `yarn_return` (Inferred) |

### 4.3 Sizing Input

**Navigation path:** Operations → Sizing Input · **Status:** In Progress

#### 1. Business Purpose
Sends tana (warp) yarn to an outside sizing unit and records the order: how many beams, what length, at what rate.

##### Real-world purpose
Warp yarn cannot go on a loom as it is. A sizing unit coats it and winds it on beams. This entry is the factory's
order to that unit and its proof of how much yarn left the store. The yarn is still ours while it is away, so it is
held in a place called **At sizing** and checked off when beams come back.

#### 2. UI Overview
List on the left; form with yarn-lot grid on the right. A saved entry adds **Print challan** (Sizing Challan).

![With data](screenshots/sizing_input_data.png)
![Detail View](screenshots/sizing_input_detail.png)
![Dropdown](screenshots/sizing_input_dropdown.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| List with Status | Which orders are open or closed |
| Order header | Unit, quality, ends, beam length, number of beams, rate |
| Lot grid | Which tana lots and how much of each leave the store |
| Calculated rows | Yarn needed, spare or shortfall, expected cloth, expected bill |
| Print challan | Sizing Challan to send with the yarn |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Order age |
| Sizing Party | Dropdown | Role Sizing Unit | Bill later |
| Quality | Dropdown | Required | Ends, crimp |
| Total Ends | Manual; blank = quality's ends | Above 0 | Yarn needed |
| Beam Length (m) | Manual | Above 0 | Yarn needed, expected cloth |
| No. of Beams | Manual | Whole number above 0 | Closing the order |
| Sizing Rate | Manual; blank = party default rate | 0 or more | Expected bill |
| Rate Basis | Per beam (default) / Per Pound | | Bill method |
| Job Work Order | Optional; taken from the lots if one | Open, same client | Job work |
| Vehicle No, Driver | Manual | Text | Challan |
| Yarn Lot | Line dropdown | Tana lot, no repeats; same count, yarn type, owner | Stock |
| Bags Sent | Line | 0 or more | Default weight |
| Weight (Pounds, part bags) | Line; blank = bags × Pounds/Bag | Above 0, not above lot balance | Stock moved |

Calculated: Count, Yarn Type, Owner, Total Bags and other summary rows.

##### Fields that need care
- **Quality** decides the default ends and the crimp used for expected cloth.
- **Total Ends**, **Beam Length** and **No. of Beams** together give the yarn the order needs. Check the "yarn
  needed" figure before the lorry leaves.
- **Sizing Rate** and **Rate Basis** decide the bill that Sizing Output will expect. A blank rate takes the party's
  default rate.
- **Weight** in a lot line may be left blank to send whole bags.

#### 4. Buttons and Actions
Each line is one tana lot, stored in `document.data.lines[]`. All lines must share count, yarn type and owner. Later
use and wastage are taken from the first line first; the last line takes any remainder.

| Control | Result |
|---|---|
| Add line / Remove line | One row per tana lot |
| Lot dropdown | Tana lots from the books, refilled by the page |
| Print challan | Sizing Challan of a saved entry |
| Save / New / Cancel entry | As in the module introduction; Cancel returns the yarn to the Tana store |

##### Line-level behaviour
All lines must have the same count, yarn type and owner, because they become one set of beams. When beams and
returns come back, they are taken from the first line first; the last line takes any remainder.

#### 5. Step-by-Step Workflow
Choose Sizing Party and Quality, enter length, beams and rate, Add line per lot, Save, Print challan.

##### Walk-through [R]
**Goal:** order 2 beams of 1,080 m, 4,788 ends, from 500 Pounds of count 30 warp, at 20,000 per beam.

**Before you start:** the Sizing Unit exists in Parties; the lot has stock; the quality exists.

1. **New**; choose the sizing party and the quality (ends fill from it).
2. Enter beam length 1080, beams 2, rate 20000, basis Per beam.
3. **Add line**, choose lot T-031, type the weight 500.
4. Read the figures: yarn needed 448.81 Pounds, spare 51.19, expected cloth 1,000 m, expected bill 40,000.
5. **Save**, then **Print challan** and send it with the yarn.

After saving: Tana store −500, At sizing +500. No money is posted. The order shows as open in Sizing Output.

#### 6. Business Logic
- Yarn needed = yarn in one beam (ends, length, count) × beams. Spare = weight − needed. Short yarn warns.
- Expected cloth = beam length reduced by the quality's tana crimp.
- Expected bill = beams × rate, or Pounds × rate.
- Stock: Tana store −, At sizing +. No money is posted here.

Runtime [R]: 500 Pounds, 2 beams of 1080 m, 4788 ends, rate 20,000 per beam → yarn needed 448.81 Pounds, spare 51.19,
expected cloth 1000 m, expected bill 40,000.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Yarn needed | Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams |
| Spare | Weight sent − Yarn needed |
| Expected cloth | Beam Length ÷ (1 + Tana Crimp) |
| Expected bill | Rate × beams (per beam) or Rate × Pounds sent (per Pound) |

##### All checks (source: `SizingInput.build`, `_lots`, `_order`)
| Check | Message |
|---|---|
| Party is a Sizing Unit | `party_id: choose a Sizing Unit` |
| At least one lot | `lot_id: add a yarn lot` |
| Warp lots only | `lot_id: only tana yarn is sized` |
| No lot twice | `lot_id: lot <no> is entered twice` |
| Same count, type, owner | `lot_id: the lots must have the same count, yarn type and owner` |
| Stock enough | `weight: more than the lot balance (<n> lbs)` |
| Whole beams | `beams: a whole number` |
| Order belongs to the yarn's client | `order_id: is not this client's order` |
| Warning: not enough yarn | `the yarn sent is <n> lbs short of what is needed` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `sizing_input` | `private.doc_sizing_input` `supabase/migrations/20270124000000_sizing_lots.sql:12` | `gatepass` (via `post_gatepass`), `stock_movement` (via `post_movement`) |

Movements per lot (source `sizing_in`): Tana store −, At sizing +, the latter tagged with the sizing party and this
entry. View `sizing_order` shows the order and its status. No bill or ledger row.

#### 9. Technical Mapping
`SPECS["sizing_input"]`, `SizingInputPage`; `services/ops/sizing.py` (`SizingInput`, `_lots`); server
`private.doc_sizing_input`; tables `document`, `stock_movement`, `outbox`; view `sizing_order`. Permission
`operations.sizing_input`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `sizing_input` | Date | `date` | - | Confirmed from source |
| `sizing_input` | Sizing Party | `party_id` | - | Confirmed from source |
| `sizing_input` | Quality | `quality_id` | `sizing_order.quality_id` | Confirmed from source |
| `sizing_input` | Total Ends | `ends` | `sizing_order.ends` | Confirmed from source |
| `sizing_input` | Beam Length (m) | `beam_length` | `sizing_order.beam_length` | Confirmed from source |
| `sizing_input` | No. of Beams | `beams` | `sizing_order.beams` | Confirmed from source |
| `sizing_input` | Sizing Rate | `rate` | `sizing_order.rate` | Confirmed from source |
| `sizing_input` | Rate Basis | `rate_basis` | `sizing_order.rate_basis` | Confirmed from source |
| `sizing_input` | Job Work Order | `order_id` | `sizing_order.order_id` | Confirmed from source |
| `sizing_input` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `sizing_input` | Driver | `driver_name` | - | Confirmed from source |
| `sizing_input` | Yarn Lot (line) | `lot_id` | `sizing_order.lot_id` | Confirmed from source |
| `sizing_input` | Bags Sent (line) | `bags` | - | Confirmed from source |
| `sizing_input` | Weight (Pounds, part bags) (line) | `weight` | `sizing_order.weight` | Confirmed from source |

#### 10. Module Dependencies
Gets lots (Bora Entry, client yarn), Quality, Parties. Gives the open order to Sizing Output.

#### 11. Error Handling
| Case | Result |
|---|---|
| Weight above balance [R] | `weight: more than the lot balance (0.00 lbs)` |
| Bana lot [S] | `only tana yarn is sized` |
| Same lot twice [S] | `lot <no> is entered twice` |
| Mixed count/type/owner [S] | `the lots must have the same count, yarn type and owner` |
| Fractional beams [S] | `beams: a whole number` |
| Not a Sizing Unit [S] | `party_id: choose a Sizing Unit` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Less yarn than needed | Saved after a warning | [S] |
| Lots from different job orders | No order is picked automatically | [S] |
| Client yarn | The beams and any return stay the client's | [S] |
| Cancel after a receipt | Refused until the receipt is cancelled | [S] |

#### 13. Testing Scenarios
Send 500 Pounds: Tana −500, At sizing +500. Send above balance: refused. Two counts: refused. Cancel before any receipt:
yarn returns to Tana store.

#### 14. Known Issues
No defect was found. Not verified: challan print, server upload.

#### 15. Change-Impact Analysis
Sizing Output reads `count`, `ends`, `rate`, `rate_basis`, `lines`, `quality_id` from this entry. Changing any of them
affects wastage, sizing bill, claims and Stock at sizing.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Challan print; party default rate fill on screen; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Main case and over-balance [R] |
| Server, printing, other roles | Not verified |
| Fully Verified | **No** |

![Sizing Input ](screenshots/operations_sizing_input_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | ends |
| 11 | beam_length |
| 12 | beams |
| 13 | rate |
| 14 | rate_basis |
| 15 | order_id |
| 16 | vehicle_no |
| 17 | driver_name |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `sizing_input.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.party_id`

|  |  |
|---|---|
| Purpose | Sizing factory that receives the yarn |
| Input type | ref |
| Source | Needs Verification (list: sizers) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.ends`

|  |  |
|---|---|
| Purpose | Tana threads; per inch |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | quality_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['ends']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.beam_length`

|  |  |
|---|---|
| Purpose | Tana length wanted on each beam, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_length']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.beams`

|  |  |
|---|---|
| Purpose | Number of beams to be made |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beams']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.rate`

|  |  |
|---|---|
| Purpose | Sizing charge per beam or per Pound |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_default_rate |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.rate_basis`

|  |  |
|---|---|
| Purpose | Whether the rate is per beam or per Pound |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | per_beam |
| Editable | Needs Verification |
| Options | Per beam, Per Pound |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate_basis']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order this entry belongs to |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.driver_name`

|  |  |
|---|---|
| Purpose | Name of the vehicle driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.count`

|  |  |
|---|---|
| Purpose | Yarn thickness; higher = finer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.yarn_type`

|  |  |
|---|---|
| Purpose | Material of the yarn |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.bags`

|  |  |
|---|---|
| Purpose | Yarn bag, usually 100 Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bags` (Inferred) |

##### `sizing_input.weight`

|  |  |
|---|---|
| Purpose | Yarn sent, in Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | bags_weight |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `sizing_input.yarn_needed`

|  |  |
|---|---|
| Purpose | Yarn the ordered beams need |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.spare`

|  |  |
|---|---|
| Purpose | Yarn sent above the need; minus means short |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Weight sent − Yarn needed |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.expected_cloth`

|  |  |
|---|---|
| Purpose | Cloth one beam should give |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Beam Length ÷ (1 + Tana Crimp) |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.expected_bill`

|  |  |
|---|---|
| Purpose | Sizing charge expected |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate × number of beams, or Rate × Pounds sent |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.gatepass_no`

|  |  |
|---|---|
| Purpose | Gatepass number from the old gatepass system; blank when it is switched off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_input.lot_id`

|  |  |
|---|---|
| Purpose | One batch of yarn from one bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `lot_id` (Inferred) |

### 4.4 Sizing Output

**Navigation path:** Operations → Sizing Output · **Status:** In Progress

#### 1. Business Purpose
Receives sized beams (and left-over yarn) back from the sizing unit, works out wastage, and records the sizing bill.

##### Real-world purpose
The sizing unit sends beams back, often in more than one lorry, with some yarn left over and a bill. The factory
needs to know which beams arrived, how much yarn disappeared (wastage), and what it owes. This entry settles the
order raised in Sizing Input.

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
Defect P2 below was found later. Not verified: claim at runtime, alert list, server upload.

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Sizing Output: receive beams and save. 2. Cancel the entry before a beam is used. 3. Effects tab. |
| Affected views | Cancelled Sizing Output Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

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

#### Tab: From sizing

![Sizing Output From sizing](screenshots/operations_sizing_output_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | input_id |
| 9 | returned |
| 10 | close |
| 11 | claim_unreturned |
| 12 | claim_amount |
| 13 | bill |
| 14 | due_date |
| 15 | vehicle_no |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `sizing_output.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.input_id`

|  |  |
|---|---|
| Purpose | Sizing Input these beams came from |
| Input type | ref |
| Source | Needs Verification (list: open_sizing) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['input_id']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.returned`

|  |  |
|---|---|
| Purpose | Yarn the sizing factory sent back, in Pounds |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['returned']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.close`

|  |  |
|---|---|
| Purpose | Tick when nothing more will come back |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['close']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_unreturned`

|  |  |
|---|---|
| Purpose | Claim the missing yarn from the sizing factory |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['claim_unreturned']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_amount`

|  |  |
|---|---|
| Purpose | Amount claimed for missing yarn |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['claim_amount']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_expected`

|  |  |
|---|---|
| Purpose | Value of the unreturned yarn |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Unreturned Pounds × lot cost per Pound |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.bill`

|  |  |
|---|---|
| Purpose | Sizing factory's bill amount |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bill']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.due_date`

|  |  |
|---|---|
| Purpose | Last date to pay |
| Input type | optional_date |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date plus credit days |
| Used in | — |
| Database mapping | `document.data['due_date']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.wastage`

|  |  |
|---|---|
| Purpose | Yarn lost in sizing, found when the order is closed |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sent − yarn in all beams − all returned |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.wastage_pct`

|  |  |
|---|---|
| Purpose | Sizing wastage as a percentage |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Wastage ÷ Sent × 100 |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.expected_bill`

|  |  |
|---|---|
| Purpose | Sizing charge expected |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate × number of beams, or Rate × Pounds charged |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.debit_note_no`

|  |  |
|---|---|
| Purpose | Number of the debit note made for the claim |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.gatepass_no`

|  |  |
|---|---|
| Purpose | Gatepass number from the old gatepass system; blank when it is switched off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sizing_output.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `sizing_output.ends`

|  |  |
|---|---|
| Purpose | Tana threads; per inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `sizing_output.length`

|  |  |
|---|---|
| Purpose | Tana length on the beam, in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `sizing_output.weight`

|  |  |
|---|---|
| Purpose | Weight of sized yarn on the beam, in Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `sizing_output.yarn_lbs`

|  |  |
|---|---|
| Purpose | Raw yarn in the beam, without size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Used in | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `sizing_output.pickup_pct`

|  |  |
|---|---|
| Purpose | Weight added by size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |
| Used in | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

#### Tab: Client beams

![Sizing Output Client beams](screenshots/operations_sizing_output_1.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | order_id |
| 11 | vehicle_no |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |

#### Fields

##### `client_beams.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_beams.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `client_beams` (Inferred) |

##### `client_beams.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_beams.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_beams.party_id`

|  |  |
|---|---|
| Purpose | Client who sent the beams |
| Input type | ref |
| Source | Needs Verification (list: clients) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order this entry belongs to |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `client_beams` (Inferred) |

##### `client_beams.gatepass_no`

|  |  |
|---|---|
| Purpose | Gatepass number from the old gatepass system; blank when it is switched off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_beams.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `client_beams.ends`

|  |  |
|---|---|
| Purpose | Tana threads; per inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `client_beams.length`

|  |  |
|---|---|
| Purpose | Tana length on the beam, in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `client_beams.weight`

|  |  |
|---|---|
| Purpose | Weight of sized yarn on the beam, in Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `client_beams.yarn_lbs`

|  |  |
|---|---|
| Purpose | Raw yarn in the beam, without size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Used in | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `client_beams.pickup_pct`

|  |  |
|---|---|
| Purpose | Weight added by size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |
| Used in | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

### 4.5 Direct Beam Receipt

**Navigation path:** Operations → Direct Beam Receipt · **Status:** In Progress

#### 1. Business Purpose
Records ready beams that did not come from our own Sizing Input: beams bought ready, or a job-work client's beams.

##### Real-world purpose
Not every beam comes from our own sizing order. A factory may buy a ready beam, or a client may send their own warp
to be woven. Both must appear in Beam Stock so that they can be loaded, and only bought beams create a debt.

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
Defect P2 below was found later. Not verified: client-owned receipt at runtime.

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Direct Beam Receipt: save a beam. 2. Cancel the entry before the beam is used. 3. Effects tab. |
| Affected views | Cancelled Direct Beam Receipt Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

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

![Direct Beam Receipt ](screenshots/operations_direct_beam_receipt_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | party_id |
| 11 | owner |
| 12 | order_id |
| 13 | quality_id |
| 14 | rate |
| 15 | amount |
| 16 | vehicle_no |
| 17 | driver_name |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `direct_beam.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `direct_beam.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `direct_beam.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `direct_beam.party_id`

|  |  |
|---|---|
| Purpose | Client who sent the beams, or who sold them |
| Input type | ref |
| Source | Needs Verification (list: beam_senders) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | from_party |
| Editable | Needs Verification |
| Options | Own (bought), Client (job work) |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order this entry belongs to |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.rate`

|  |  |
|---|---|
| Purpose | Price of one bought beam |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.amount`

|  |  |
|---|---|
| Purpose | Supplier bill for bought beams |
| Input type | number |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate per beam × number of beams |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.due_date`

|  |  |
|---|---|
| Purpose | Date the bill must be paid |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Date + credit days |
| Used in | — |
| Database mapping | Needs Verification |

##### `direct_beam.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.driver_name`

|  |  |
|---|---|
| Purpose | Name of the vehicle driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `direct_beam.ends`

|  |  |
|---|---|
| Purpose | Tana threads; per inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `direct_beam.length`

|  |  |
|---|---|
| Purpose | Tana length on the beam, in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `direct_beam.weight`

|  |  |
|---|---|
| Purpose | Weight of sized yarn on the beam, in Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `direct_beam.yarn_lbs`

|  |  |
|---|---|
| Purpose | Raw yarn in the beam, without size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Used in | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `direct_beam.pickup_pct`

|  |  |
|---|---|
| Purpose | Weight added by size |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam weight − Yarn in beam) ÷ Yarn in beam × 100 |
| Used in | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

##### `direct_beam.count`

|  |  |
|---|---|
| Purpose | Yarn thickness; higher = finer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | quality_count |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `count` (Inferred) |

### 4.6 Beam Loading

**Navigation path:** Operations → Beam Loading · **Status:** In Progress

#### 1. Business Purpose
Puts a beam on a loom. The same screen ends a beam (**Beam Finished**), moves it (**Beam Transfer**) and, when Daily
Production is off, issues weft yarn (**Bana Issue to Loom**).

##### Real-world purpose
A sized beam is useless until it is knotted onto a loom. From that moment the loom "holds" that warp: production,
doffing and wages all hang on the load record. This screen covers the life of a beam on a loom: **load**, **move**,
**feed with weft**, and **finish**.

#### 2. UI Overview
List and form. A saved load adds the buttons Beam Finished and Beam Transfer; Bana Issue to Loom shows only when the
`daily_production` switch is off.

![With data](screenshots/beam_loading_data.png)
![Beam Finished dialog](screenshots/beam_finished_dialog.png)
![Beam Transfer](screenshots/beam_transfer_form.png)
![Bana Issue to Loom](screenshots/bana_issue_form.png)

##### Four forms in one screen
| Form | Opened by | Records |
|---|---|---|
| Beam Loading | The screen itself | Which beam is on which loom, fitter, weavers |
| Beam Transfer | Button on a saved load, or Loom Status Board | A part-woven beam moving looms |
| Bana Issue to Loom | Button (only with Daily Production off), or the board | Weft given to the loom |
| Beam Finished | Button on a saved load | End of the beam, leftover warp and weft wastage |

#### 3. Field-by-Field Explanation
| Form | Field | Rules |
|---|---|---|
| Load | Date | Warning if before the beam arrived |
| Load | Loom | Free loom (1 beam, or 2 on a double-beam loom), not in Repair |
| Load | Beam | Status Ready |
| Load | Fitter (Knotter) | Optional employee |
| Load | Weavers by shift | Filled from the loom; editable |
| Load | Expected Finish | Calculated |
| Beam Finished | Yarn left on the beam | Waste, or Reusable beam-end yarn (Tana store) |
| Beam Finished | The last than runs onto the next beam | Checkbox |
| Transfer | From Loom, Beam (two-beam loom), To Loom, Reason for moving | Reason required; To Loom free |
| Bana Issue | Loom, Beam (two-beam loom), Bana Lot, Bana Issued (Pounds) | Bana lot of the right count and owner |

##### Fields that need care
- **Loom**: a double-beam loom takes two loads; then every later entry asks which **Beam**.
- **Weavers** come from the loom master. Change them here if this beam is woven by others: they decide who earns.
- **Yarn left on the beam**: *Waste* sends the end to waste stock; *Reusable beam-end yarn* makes a new Tana lot.
- **The last than runs onto the next beam**: tick when cloth is still on the loom and will be cut with the next beam.

#### 4. Buttons and Actions
No line grid. [S]

| Button | When | Effect |
|---|---|---|
| Save | Loading | Beam leaves Ready and goes On loom |
| Beam Finished | The beam has run out | Dialog; closes the load |
| Beam Transfer | Loom broke down or plan changed | Meters and weft move to the other loom |
| Bana Issue to Loom | Production is not being logged | Weft moves from store to loom |
| Cancel entry | Wrong load or finish | Reversal; refused if later entries depend on it, or the loom now holds another beam |

#### 5. Step-by-Step Workflow
Load: choose Loom and Beam, check weavers, Save. Finish: doff the last than, open the load, press Beam Finished, choose
what happens to left yarn, OK.

##### Walk-through [R]
**Load:** New → choose a free loom → choose a Ready beam → check fitter and weavers → Save. Beams ready −1, On loom
+1,080 m; Expected Finish shown.

**Transfer:** open the load → Beam Transfer → To Loom → reason → Save. In the run, 1,047.6 m and 1.12 Pounds of weft
moved.

**Finish:** first doff the last than (or tick that it crosses) → open the load → **Beam Finished** → choose what
happens to the left yarn → OK. In the run: On loom −1,047.6 m, 217.67 Pounds to waste (beam end) and 10.14 Pounds weft
waste.

#### 6. Business Logic
- Load: Beams ready −1, On loom + beam length. Fitter earning is posted when contract pay is on.
- Expected Finish = date + cloth on beam ÷ expected meters per day.
- Finish: refused while woven meters not doffed exceed `doffing_over_length_pct`, unless the last than crosses.
  Beam end metres = length − cloth × (1 + crimp); its Pounds go to Waste or a new lot `BE-yarn <beam>`. Bana issued above
  what the cloth needed becomes Waste; above `bana_wastage_alert_pct` warns.
- Transfer: remaining meters and bana move to the new loom; cannot be dated before later entries of that beam.

Runtime [R]: load → Beams ready −1, On loom +1080 m. Transfer → 1047.6 m and 1.12 Pounds bana moved. Finish (last than
crosses) → On loom −1047.6, waste 217.67 Pounds beam end and 10.14 Pounds bana.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Cloth on the beam | Beam length ÷ (1 + tana crimp) |
| Expected Finish | Load date + cloth ÷ expected meters per day, rounded up |
| Not doffed | Daily Production meters − doffed meters |
| Beam end meters | Beam length − cloth woven × (1 + crimp), not below 0 |
| Beam end Pounds | Beam yarn Pounds in proportion to end meters (F-50) |

##### All checks (source: `BeamLoading`, `BeamTransfer`, `BeamFinish`, `BanaIssue`)
| Check | Message |
|---|---|
| Loom has room | `loom_id: this loom already has a beam` / `two beams` |
| Loom not in Repair | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam Ready | `beam_id: the beam is <status>, not ready` |
| Loom has a beam | `loom_id: there is no beam on this loom`; `beam_id: this loom has two beams; choose one` |
| Date order | `date: is before the beam was on this loom`; `is before entries already made on this beam` |
| Transfer target | `the beam is already on this loom`; `this loom has no room for another beam` |
| Bana lot | `is not bana yarn`; wrong count; different owner; `more than the lot balance (<n> lbs)` |
| Finish once | `this beam is already finished` |
| Doff first | `<m> m woven on beam <no> is not doffed: doff the last than first` |
| Cancel | `cannot cancel: <loom> has another beam on it now` |
| Warnings (`weaving_checks`) | reed width above the loom's; beam received after the load date; much unwoven warp at finish; bana wastage above `bana_wastage_alert_pct` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `beam_loading` | `private.doc_beam_loading` `supabase/migrations/20270193000000_weaving_checks.sql:39` | none: stores only the `document` row |
| `beam_finish` | `private.doc_beam_finish` `supabase/migrations/20270135000000_beam_finished_v3.sql:227` | `stock_movement` (via `post_movement`) |
| `beam_transfer` | `private.doc_beam_transfer` `supabase/migrations/20270193000000_weaving_checks.sql:47` | none: stores only the `document` row |
| `bana_issue` | `private.doc_bana_issue` `supabase/migrations/20270158000000_beam_transfer_bana_issue.sql:117` | `stock_movement` (via `post_movement`) |

Load: two beam movements (Beams ready −1, On loom +length) and a fitter earning when contract pay is on. Finish: On
loom and On loom bana cleared, beam end to Waste or a new Tana lot, weft excess to Waste.

#### 9. Technical Mapping
`SPECS["beam_loading"]`, `BeamLoadingPage`, `BeamEndDialog`; `services/ops/weaving.py` (`BeamLoading`, `BeamFinish`,
`BeamTransfer`, `BanaIssue`); server `private.doc_beam_loading`, `doc_beam_finish`, `doc_beam_transfer`,
`doc_bana_issue`; views `beam_load`, `beam`. Permission `operations.beam_loading`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `beam_loading` | Date | `date` | - | Confirmed from source |
| `beam_loading` | Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_loading` | Beam | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_loading` | Fitter (Knotter) | `fitter_id` | `beam_load.fitter_id` | Confirmed from source |
| `beam_loading` | Weavers by shift | `weavers` | - | Confirmed from source |
| `beam_transfer` | Date | `date` | - | Confirmed from source |
| `beam_transfer` | From Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_transfer` | Beam (two-beam loom) | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_transfer` | To Loom | `to_loom_id` | - | Confirmed from source |
| `beam_transfer` | Reason for moving | `move_reason` | - | Confirmed from source |
| `bana_issue` | Date | `date` | - | Confirmed from source |
| `bana_issue` | Loom | `loom_id` | - | Confirmed from source |
| `bana_issue` | Beam (two-beam loom) | `beam_id` | - | Confirmed from source |
| `bana_issue` | Bana Lot | `bana_lot_id` | `bana_issued.lot_id` | Confirmed from source |
| `bana_issue` | Bana Issued (Pounds) | `bana_lbs` | `bana_issued.lbs` | Confirmed from source |

#### 10. Module Dependencies
Gets beams (Sizing Output, Direct Beam Receipt), looms, employees, Loom Status. Gives the running load to Daily
Production and Doffing.

#### 11. Error Handling
| Case | Result |
|---|---|
| Loom full [R] | `this loom already has a beam` |
| Loom in Repair [S] | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam not ready [S] | `the beam is <status>, not ready` |
| Finish with undoffed cloth [R] | `5.00 m woven on beam BM-0101 is not doffed: doff the last than first` |
| Finish twice [S] | `this beam is already finished` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Double-beam loom | Two open loads; entries ask which beam | [S] |
| Finish with undoffed cloth within the over-length tolerance | Allowed | [S] |
| Reusable beam end of 0 Pounds | No new lot | [S] |
| Contract pay on but user may not see pay | Earning is left to the server | [S] |

#### 13. Testing Scenarios
Load ready beam; load second beam on single loom (refused); finish with undoffed cloth (refused); finish with reuse
(new Tana lot); transfer then cancel while first loom is taken (refused).

#### 14. Known Issues
No defect was found. Open question: whether a double-beam loom weaves one cloth from two warps (PD-82). The server
copy of the weaving checks is in a migration that is not committed (`20270193000000`).

#### 15. Change-Impact Analysis
The load record drives Production, Doffing, Loom Status Board, contract earnings, waste stock and yarn reuse. Finishing
locks the thans of the beam. The weaving checks are also in an uncommitted server migration (`20270193000000`).

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Reuse option and Bana Issue on screen with Daily Production off; fitter earning; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Load, transfer, finish, refusals [R] |
| Reuse option, Bana Issue with production off, server | Not verified |
| Fully Verified | **No** |

![Beam Loading ](screenshots/operations_beam_loading_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Beam Transfer |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |
| 8 | date |
| 9 | loom_id |
| 10 | beam_id |
| 11 | fitter_id |
| 12 | weavers |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Beam Transfer | Needs Verification | Needs Verification |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `beam_loading.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_loading.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_loading.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_loading.loom_id`

|  |  |
|---|---|
| Purpose | Loom number |
| Input type | ref |
| Source | Needs Verification (list: free_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.beam_id`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | ref |
| Source | Needs Verification (list: ready_beams) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.fitter_id`

|  |  |
|---|---|
| Purpose | Fitter who knotted the beam on the loom |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['fitter_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.weavers`

|  |  |
|---|---|
| Purpose | Weaver of each shift for this beam |
| Input type | weavers |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['weavers']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.expected_finish`

|  |  |
|---|---|
| Purpose | Date the beam is expected to finish |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 4.7 Daily Production

**Navigation path:** Operations → Daily Production · **Status:** In Progress

#### 1. Business Purpose
Records, per loom and shift, meters woven, weft yarn used and stoppages.

##### Real-world purpose
At the end of every shift someone writes down what each loom wove, how much weft it used and how long it stood. That
record drives loom efficiency, warp and weft consumption, wastage and weaver earnings.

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

#### Tab: Shift grid

![Daily Production Shift grid](screenshots/operations_daily_production_0.png)

| No | Screen |
|---|---|
| 1 | Save shift |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Save shift | Needs Verification | Needs Verification |

#### Tab: Entries

![Daily Production Entries](screenshots/operations_daily_production_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | shift |
| 9 | loom_id |
| 10 | beam_id |
| 11 | weaver_id |
| 12 | pick_counter |
| 13 | meters |
| 14 | bana_lot_id |
| 15 | bana_lbs |
| 16 | stop_min |
| 17 | stop_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `production.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `production` (Inferred) |

##### `production.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.shift`

|  |  |
|---|---|
| Purpose | Shift of this entry |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Morning (12 h), Night (12 h) |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['shift']`, doc_type `production` (Inferred) |

##### `production.loom_id`

|  |  |
|---|---|
| Purpose | Loom number |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `production` (Inferred) |

##### `production.beam_id`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_id']`, doc_type `production` (Inferred) |

##### `production.weaver_id`

|  |  |
|---|---|
| Purpose | Weaver who ran the loom in this shift |
| Input type | ref |
| Source | Needs Verification (list: weavers) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['weaver_id']`, doc_type `production` (Inferred) |

##### `production.pick_counter`

|  |  |
|---|---|
| Purpose | Reading of the loom's pick counter |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['pick_counter']`, doc_type `production` (Inferred) |

##### `production.meters`

|  |  |
|---|---|
| Purpose | Cloth woven in this shift, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['meters']`, doc_type `production` (Inferred) |

##### `production.bana_lot_id`

|  |  |
|---|---|
| Purpose | Bana yarn lot given to the loom |
| Input type | ref |
| Source | Needs Verification (list: bana_lots) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bana_lot_id']`, doc_type `production` (Inferred) |

##### `production.bana_lbs`

|  |  |
|---|---|
| Purpose | Bana yarn given to the loom, in Pounds |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bana_lbs']`, doc_type `production` (Inferred) |

##### `production.stop_min`

|  |  |
|---|---|
| Purpose | Minutes the loom was stopped |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['stop_min']`, doc_type `production` (Inferred) |

##### `production.stop_reason`

|  |  |
|---|---|
| Purpose | Why the loom stopped |
| Input type | ref |
| Source | Needs Verification (list: list:stop_reason) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['stop_reason']`, doc_type `production` (Inferred) |

##### `production.max_meters`

|  |  |
|---|---|
| Purpose | Most the loom can weave in this shift |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | RPM × 60 ÷ (PPI × 39.37) × shift hours |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.efficiency`

|  |  |
|---|---|
| Purpose | Real meters ÷ possible meters |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Real meters ÷ possible meters |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.running_efficiency`

|  |  |
|---|---|
| Purpose | Efficiency counting only the running time |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters ÷ (RPM × (shift minutes − stop minutes) ÷ (PPI × 39.37)) × 100 |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.bana_expected`

|  |  |
|---|---|
| Purpose | Bana these meters should use |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × bana Pounds per meter |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.picks`

|  |  |
|---|---|
| Purpose | Picks woven |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × PPI (× 1.0936 if the pick rate is per yard) |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.tana_used`

|  |  |
|---|---|
| Purpose | Tana used from the beam |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × (1 + Tana Crimp) |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.loom_no`

|  |  |
|---|---|
| Purpose | Number of the loom |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `production.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 4.8 Doffing

**Navigation path:** Operations → Doffing · **Status:** In Progress

#### 1. Business Purpose
Takes woven cloth off the loom as a **than** (roll), puts it into grey cloth stock and records who earns for it.

##### Real-world purpose
Doffing is the moment cloth becomes a countable thing. Before it, the factory has meters on a loom; after it, a
numbered roll with a grade, an owner and the workers who made it. Sales, processing and wages all start from this
record.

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
Three tests in `test_doffing_v3.py` failed on 27-12-2026 because of the new weaving warnings in uncommitted work; not
fixed by this documentation task. Than cost stays empty until the Cost Sheet (PD-04).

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

![Doffing ](screenshots/operations_doffing_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | loom_id |
| 9 | beam_id |
| 10 | prev_beam_id |
| 11 | prev_meters |
| 12 | meters |
| 13 | grade |
| 14 | fault_notes |
| 15 | weight_kg |
| 16 | split_method |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `doffing.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `doffing` (Inferred) |

##### `doffing.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.loom_id`

|  |  |
|---|---|
| Purpose | Loom number |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `doffing` (Inferred) |

##### `doffing.beam_id`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_id']`, doc_type `doffing` (Inferred) |

##### `doffing.prev_beam_id`

|  |  |
|---|---|
| Purpose | Earlier beam, if this than began on it |
| Input type | ref |
| Source | Needs Verification (list: previous_beams) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['prev_beam_id']`, doc_type `doffing` (Inferred) |

##### `doffing.prev_meters`

|  |  |
|---|---|
| Purpose | Meters of this than woven from the earlier beam |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['prev_meters']`, doc_type `doffing` (Inferred) |

##### `doffing.meters`

|  |  |
|---|---|
| Purpose | Measured length of the than, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['meters']`, doc_type `doffing` (Inferred) |

##### `doffing.grade`

|  |  |
|---|---|
| Purpose | Quality grade of the cloth |
| Input type | ref |
| Source | Needs Verification (list: list:grade) |
| Required | Yes |
| Default | grade_a |
| Editable | Needs Verification |
| Options | A, B, Rag, Fent |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['grade']`, doc_type `doffing` (Inferred) |

##### `doffing.fault_notes`

|  |  |
|---|---|
| Purpose | Faults seen in the cloth |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['fault_notes']`, doc_type `doffing` (Inferred) |

##### `doffing.weight_kg`

|  |  |
|---|---|
| Purpose | Weight of the than in kg |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['weight_kg']`, doc_type `doffing` (Inferred) |

##### `doffing.measured_gsm`

|  |  |
|---|---|
| Purpose | Grams per square meter |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.cost`

|  |  |
|---|---|
| Purpose | Cost of this than |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the monthly cost sheet |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.split_method`

|  |  |
|---|---|
| Purpose | How the than is shared between weavers |
| Input type | choice |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | By shift meters, Equal, Manual % |
| Formula | By shift meters since the last doff, equal, or typed % |
| Used in | — |
| Database mapping | `document.data['split_method']`, doc_type `doffing` (Inferred) |

##### `doffing.shares`

|  |  |
|---|---|
| Purpose | Each worker's share of this than, in percent |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Must add up to 100% |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.split_text`

|  |  |
|---|---|
| Purpose | Shares used for this than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `doffing.split_reason`

|  |  |
|---|---|
| Purpose | Why a worker's share is 0 |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['split_reason']`, doc_type `doffing` (Inferred) |

##### `doffing.employee_id`

|  |  |
|---|---|
| Purpose | Worker who shares in this than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `doffing.pct`

|  |  |
|---|---|
| Purpose | Share of the than, in percent |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `pct` (Inferred) |

### 4.9 Loom Status Board

**Navigation path:** Operations → Loom Status Board · **Status:** In Progress

#### 1. Business Purpose
Shows every loom at a glance and records when a loom stops, goes to repair or runs again.

##### Real-world purpose
A supervisor needs to see at once which looms are running, which stand idle and why. Recording each stop with a time
and reason makes downtime measurable.

#### 2. UI Overview
A board of loom tiles with buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, and
a status form with its history.

![Board](screenshots/loom_status_data.png)

##### The board
One tile per loom with its beam and state; status buttons act on the selected tile; the form and its history sit with
the board.

#### 3. Field-by-Field Explanation
| Field | Rules |
|---|---|
| Date | A date |
| Time | HH:MM |
| Loom | Required |
| State | Running, Stopped, Repair |
| Stop Reason | From the list; not used for Running |
| Notes | Text |

##### Fields that need care
**Time** is the time the change really happened, typed as HH:MM. Downtime is measured from it. **Stop Reason** is
needed for Stopped and Repair and is ignored for Running.

#### 4. Buttons and Actions
No line grid. [S]

| Button | Effect |
|---|---|
| Stopped / Repair / Running | Opens the status form for the selected loom with that state |
| Beam Transfer | Transfer form for the loom |
| Bana Issue to Loom | Weft issue form |
| Save | Stores the status record |
| Cancel entry | Removes it from the downtime calculation; the record is kept |

#### 5. Step-by-Step Workflow
Select a loom tile, press Stopped, Repair or Running, check date, time and reason, Save. Beam Transfer and Bana Issue
open their forms for the selected loom.

##### Walk-through [R]
1. Click the loom tile. 2. Press **Repair**. 3. Check date, type 09:30, choose "Power cut". 4. **Save** (LS-0001).
5. When fixed, press **Running**, type the time, Save: the downtime minutes are now fixed.

#### 6. Business Logic
No stock or money is posted. Downtime runs from a Stopped or Repair record to the loom's next record. A loom in Repair
cannot receive a beam (load or transfer).

Runtime [R]: a Repair record saved as LS-0001 with time 09:30 and reason Power cut.

#### 7. Calculations and Validations
| Calculation or check | Rule |
|---|---|
| Downtime | From a Stopped or Repair record to the loom's next record; "still open" until then |
| Time format | `time: enter the time as HH:MM` |
| State | Must be Running, Stopped or Repair |
| Reason | Must be from the Stop Reason list when not Running |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `loom_state` | `private.doc_loom_state` `supabase/migrations/20270136000000_loom_status_form.sql:29` | none: stores only the `document` row |

Only the `document` row and the upload queue. No stock, money or earnings.

#### 9. Technical Mapping
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `loom_state` | Date | `date` | - | Confirmed from source |
| `loom_state` | Time | `time` | - | Confirmed from source |
| `loom_state` | Loom | `loom_id` | - | Confirmed from source |
| `loom_state` | Status | `state` | - | Confirmed from source |
| `loom_state` | Reason (not for Running) | `stop_reason` | - | Confirmed from source |
| `loom_state` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies
Gets looms, loads, stop reasons. Affects Beam Loading, Beam Transfer, production warnings, downtime report.

#### 11. Error Handling
| Case | Result |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| No reason for Stopped/Repair [S] | `stop_reason must be one of ...` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Loom in Repair | Load and transfer to it are refused; production entry warns | [S] |
| Loom Stopped | Beams can still be loaded | [S] |
| Record from an older build without time or reason | Goes to Sync Conflicts | [S] |

#### 13. Testing Scenarios
Mark Repair then try to load a beam (refused); mark Running and check downtime minutes; open entry shows "still open".

#### 14. Known Issues
Board tiles have not been checked by eye with many looms and two beams; history is not paged (project status file).

#### 15. Change-Impact Analysis
State names are used by beam rules, weaving checks and the server; adding a state needs all three.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Board tile layout with many looms and two beams; history paging (not present per project status); server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Repair record, bad time [R] |
| Board layout at scale, server | Not verified |
| Fully Verified | **No** |

#### Tab: Board

![Loom Status Board Board](screenshots/operations_loom_status_0.png)

| No | Screen |
|---|---|
| 1 | Stopped |
| 2 | Repair |
| 3 | Running |
| 4 | Beam Transfer |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Beam Transfer | Needs Verification | Needs Verification |
| Repair | Needs Verification | Needs Verification |
| Running | Needs Verification | Needs Verification |
| Stopped | Needs Verification | Needs Verification |

#### Tab: Loom Status

![Loom Status Board Loom Status](screenshots/operations_loom_status_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | time |
| 9 | loom_id |
| 10 | state |
| 11 | stop_reason |
| 12 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `loom_state.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `loom_state.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `loom_state` (Inferred) |

##### `loom_state.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `loom_state.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `loom_state.loom_id`

|  |  |
|---|---|
| Purpose | Loom number |
| Input type | ref |
| Source | Needs Verification (list: looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `loom_state` (Inferred) |

##### `loom_state.state`

|  |  |
|---|---|
| Purpose | What the loom is doing now |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Stopped, Repair, Running |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['state']`, doc_type `loom_state` (Inferred) |

##### `loom_state.time`

|  |  |
|---|---|
| Purpose | Time the status changed |
| Input type | time |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['time']`, doc_type `loom_state` (Inferred) |

##### `loom_state.stop_reason`

|  |  |
|---|---|
| Purpose | Why the loom stopped |
| Input type | ref |
| Source | Needs Verification (list: list:stop_reason) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['stop_reason']`, doc_type `loom_state` (Inferred) |

##### `loom_state.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `loom_state` (Inferred) |

### 4.10 Job Work Orders

**Navigation path:** Operations → Job Work Orders · **Status:** In Progress

#### 1. Business Purpose
An order from a client who supplies yarn and pays for weaving. It ties the client's yarn, beams, cloth and returns
together.

##### Real-world purpose
Much weaving is done for others: the client sends yarn, the factory weaves for a fee. The order is the agreement and
the folder that keeps the client's material separate from ours until it is delivered or returned.

#### 2. UI Overview
List and form; a saved order adds **Return yarn to client**.

![With data](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

##### The screen in parts
Order list with status; order form; on a saved order, **Return yarn to client**.

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | A date |
| Client | Dropdown | Job Work Client |
| Quality | Dropdown | Required |
| Meters Ordered | Manual | Above 0 |
| Conversion Rate | Manual | 0 or more |
| Basis | Per pick per meter, per pick per yard, or per meter; default from setting | |
| Allowed Wastage % | Manual; blank = setting | 0 or more |
| Processing by us allowed? | Checkbox | Blocks Process Issue when off |
| Closed | Checkbox | Only when nothing is held |
| Notes | Text | |
| Return form: yarn lot, Pounds, reason | | Lot of this order; Pounds not above stock; reason required |

##### Fields that need care
- **Conversion Rate** and **Basis** together decide the delivery bill. A per-pick rate multiplies by the quality's
  PPI; a per-meter rate does not.
- **Allowed Wastage %** is what the client accepts as lost.
- **Processing by us allowed?** must be ticked before the client's cloth can be sent for printing or packing.
- **Closed** can be ticked only when nothing of the client's is left.

#### 4. Buttons and Actions
No line grid. [S]

| Control | Result |
|---|---|
| Save | Creates or changes the order (allowed even while in use) |
| Return yarn to client | Opens the return form for this order |
| Cancel entry | Refused once other entries use the order |
| New | Empty form |

#### 5. Step-by-Step Workflow
Create the order; receive client yarn with Bora Entry (Owner = Client, this order); size, weave and doff; deliver from
Sales; return spare yarn; tick Closed.

##### Walk-through [R]
**Goal:** weave 1,000 m for a client at 0.45.

1. New; choose client and quality, meters 1000, rate 0.45, basis. Save (JW-001).
2. When the yarn arrives: Bora Entry with Owner = Client and this order.
3. Size or receive beams, load, weave, doff: all stay the client's.
4. Bill by Job Work Delivery (Sales).
5. Return spare yarn: open the order, Return yarn to client, lot, Pounds, reason (100 Pounds gave CYR-001).
6. Tick **Closed** when nothing is held.

#### 6. Business Logic
The order posts no stock or money itself. Status is Open, Partly delivered, Delivered or Closed. After yarn or cloth is
recorded, Client and Quality cannot change. The order may be edited while in use. Closing requires zero client yarn and
zero undelivered cloth. A closed order accepts nothing more.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn in without bill; close refused; 100 Pounds returned
(CYR-001, Tana store −100).

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Status | Closed; else Delivered when delivered meters reach ordered; Partly delivered; Open |
| Wastage default | Setting `wastage_pct` |
| Basis default | `pick_` + setting `pick_rate_unit` |
| Client fixed after use | `party_id: yarn or cloth is already recorded on this order` |
| Close only when empty | `closed: the order still holds <n> lbs of the client's yarn and <m> m of cloth not delivered` |
| Return | `lot_id: choose a yarn lot of this Job Work Order`; `lbs: only <n> lbs of lot <no> are in store`; reason required |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `job_order` | `private.doc_job_order` `supabase/migrations/20270127000000_job_work_v3.sql:59` | none: stores only the `document` row |
| `client_yarn_return` | `private.doc_client_yarn_return` `supabase/migrations/20270159000000_client_return_integrity.sql:60` | `stock_movement` (via `post_movement`) |

The order stores only its `document` row (view `job_order`). The return entry posts one stock movement out of the
store, under the client's ownership.

#### 9. Technical Mapping
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `job_order` | Date | `date` | - | Confirmed from source |
| `job_order` | Client | `party_id` | - | Confirmed from source |
| `job_order` | Quality | `quality_id` | `job_order.quality_id` | Confirmed from source |
| `job_order` | Meters Ordered | `meters` | `job_order.meters` | Confirmed from source |
| `job_order` | Conversion Rate | `rate` | `job_order.rate` | Confirmed from source |
| `job_order` | Basis | `rate_basis` | - | Confirmed from source |
| `job_order` | Allowed Wastage % | `wastage_pct` | `job_order.wastage_pct` | Confirmed from source |
| `job_order` | Processing by us allowed? | `processing_allowed` | - | Confirmed from source |
| `job_order` | Closed | `closed` | - | Confirmed from source |
| `job_order` | Notes | `notes` | - | Confirmed from source |
| `client_yarn_return` | Date | `date` | - | Confirmed from source |
| `client_yarn_return` | Job Work Order | `order_id` | - | Confirmed from source |
| `client_yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `client_yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `client_yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `client_yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |

#### 10. Module Dependencies
Gets Parties, Quality. Used by Bora Entry, Sizing, Direct Beam Receipt, delivery and Processing.

#### 11. Error Handling
| Case | Result |
|---|---|
| Close while holding yarn [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Return without reason [R] | `return_reason: required` |
| Change client after use [S] | `yarn or cloth is already recorded on this order` |
| Entry on closed order [S] | `<order> is closed` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Processing not allowed | Process Issue of this order's cloth is refused | [S] |
| Job work switched off | Order not offered; saved data kept | [S] |
| Order closed | Later entries naming it are refused | [S] |

#### 13. Testing Scenarios
Create, receive yarn, try to close (refused), return yarn, close, try another Bora Entry on it (refused).

#### 14. Known Issues
No defect was found. Delivery billing per basis is documented with the Sales module, not yet written.

#### 15. Change-Impact Analysis
The rate basis drives job-work delivery billing. `processing_allowed` blocks processing. Reconciliation queries read
every entry that names the order.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Delivery billing per basis (Sales module); statuses after delivery at runtime; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Order, client yarn in, close refusal, return [R] |
| Delivery statuses, server | Not verified |
| Fully Verified | **No** |

![Job Work Orders ](screenshots/operations_job_work_orders_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | meters |
| 11 | rate |
| 12 | rate_basis |
| 13 | wastage_pct |
| 14 | processing_allowed |
| 15 | closed |
| 16 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `job_order.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_order.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `job_order` (Inferred) |

##### `job_order.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_order.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_order.party_id`

|  |  |
|---|---|
| Purpose | Client who wants the cloth woven |
| Input type | ref |
| Source | Needs Verification (list: clients) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `job_order` (Inferred) |

##### `job_order.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `job_order` (Inferred) |

##### `job_order.meters`

|  |  |
|---|---|
| Purpose | Cloth ordered, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['meters']`, doc_type `job_order` (Inferred) |

##### `job_order.rate`

|  |  |
|---|---|
| Purpose | Weaving fee agreed with the client |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `job_order` (Inferred) |

##### `job_order.rate_basis`

|  |  |
|---|---|
| Purpose | Whether the fee is per pick or per meter |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_pick_rate_unit |
| Editable | Needs Verification |
| Options | Per pick per meter, Per pick per yard, Per meter |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate_basis']`, doc_type `job_order` (Inferred) |

##### `job_order.wastage_pct`

|  |  |
|---|---|
| Purpose | Yarn wastage the client allows |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_wastage_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['wastage_pct']`, doc_type `job_order` (Inferred) |

##### `job_order.processing_allowed`

|  |  |
|---|---|
| Purpose | Whether we may print or pack this client's cloth |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['processing_allowed']`, doc_type `job_order` (Inferred) |

##### `job_order.closed`

|  |  |
|---|---|
| Purpose | Tick when the order is finished |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['closed']`, doc_type `job_order` (Inferred) |

##### `job_order.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `job_order` (Inferred) |


## 5. Processing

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

### 5.1 Send for Processing

**Navigation path:** Processing → Send for Processing · **Status:** In Progress

#### 1. Business Purpose
Records cloth leaving for a printer or packer, so the factory knows what each processor holds and what the charge
should be.

##### Real-world purpose
Grey cloth goes out to a printer or a packer. It stays the factory's (or the client's) property while it is there.
Without a record, nobody can prove how much a processor holds or what their bill should be.

#### 2. UI Overview
List on the left; form with a cloth grid on the right. Buttons **Pick cloth...** (tick-list popup "Pick cloth to
send", OK/Cancel), Add line, Remove line, Save, New, Cancel entry, and **Print challan** on a saved entry. A line
under the form shows "Grey stock before: N thans · after: N thans".

![With data](screenshots/process_issue_data.png)
![Detail View](screenshots/process_issue_detail.png)
![Dropdown](screenshots/process_issue_dropdown.png)
![Pick cloth](screenshots/process_issue_pick_cloth.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| Saved list | Issues with Open, Partly received or Closed status |
| Header | Process, processor, design, rate, dates, transport |
| Cloth grid | The thans or printed lots on this lorry |
| Totals line and calculated rows | Meters, cost sent, expected charge, grey stock before and after |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual | Not before the cloth was made | Ageing |
| Process | Dropdown | Required | Allowed stages, loss %, charge basis, days |
| Processor | Dropdown | A processor role | Bill, stock holder |
| Design, Colour Way | Optional | Design must belong to the process | Lot identity |
| Output Spec (packing) | Optional | Packing spec | Piece length |
| Rate | Manual; blank = last rate for this party and process, else design standard rate | | Expected charge |
| Charge Basis | Per meter sent / per meter received / per piece / Lump sum; default from process | | Bill |
| Expected Back | Optional; blank = date + process normal days | Not before Date | Follow-up |
| Vehicle No, Driver, Notes | Manual | Text | Challan |
| Than / Lot | Line dropdown | In stock, not repeated, one owner | Stock |
| Meters (blank = all) | Line | Not above stock; a grey than goes whole | Stock |
| Stage, Grade | Automatic | | Display |

Calculated: Thans, Printed Lots, Meters Sent, Cost Sent (Rs), Expected charge from / to.

##### Fields that need care
- **Process** must be chosen first: it limits which cloth stages can be picked and sets the allowed loss.
- **Rate** is filled from the last rate of this processor and process. Check it: the receipt bills from it.
- **Charge Basis** decides what the rate multiplies: meters sent, meters received, pieces, or a single lump sum.
- **Meters** on a line may be left blank to send all. A grey than always goes whole.

#### 4. Buttons and Actions
One line per than or printed lot, stored in `document.data.lines[]`. All lines must have one owner.

| Button | Result |
|---|---|
| Pick cloth... | Tick several items at once; OK adds them as lines |
| Add line / Remove line | One cloth item per line |
| Save | Cloth moves to At processor |
| Print challan | Delivery paper without rate or amount |
| Cancel entry | Cloth returns; refused once a receipt exists |

#### 5. Step-by-Step Workflow
Choose Process and Processor, Pick cloth or add lines, check rate, Save, Print challan.

##### Walk-through [R]
1. New; choose Process, then Processor.
2. **Pick cloth...**, tick five thans, OK.
3. Check rate 30 and basis; add vehicle and driver.
4. Read Meters Sent 500 and Expected charge 14,100 to 15,000.
5. Save, then **Print challan**.

After saving: Grey cloth −500 m; At processor +500 m; issue status Open; nothing owed yet.

#### 6. Business Logic
- Stock moves from Grey cloth or Printed to **At processor**, tagged with processor and issue.
- Expected charge runs from the allowed loss up to no loss. Per piece needs a packing spec.
- Client cloth is allowed only if its Job Work Order allows processing and is open.
- Warning when this processor still holds cloth older than `processing_alert_days` (15).
- Status: Open, Partly received, Closed. No money is posted.

Runtime [R]: five 100 m thans at 30 per meter received → Grey −500, At processor +500, expected 14,100 to 15,000.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Meters Sent | Sum of line meters |
| Cost Sent | Sum of the cloth cost of the lines, blank when any cost is unknown |
| Expected charge to | Rate × quantity with no loss |
| Expected charge from | Rate × quantity after the allowed loss |
| Expected Back | Date + process normal days, when blank |

##### All checks (source: `ProcessIssue.build`)
| Check | Message |
|---|---|
| Design of this process | `design_id: is a design of another process` |
| Dates | `expected_back: is before the date sent`; `date: is before <no> was made` |
| Cloth chosen, once | `lines: choose the cloth to send`; `item_id: is on the list twice` |
| Stage allowed | `<no>: this process does not take <stage> cloth` |
| Stock | `<no> is not in stock`; `meters: <no> has only <n> m` |
| Grey than whole | `<no> is sent whole: split the than first (Than Tools)` |
| Client permission | `<no>: its Job Work Order does not allow processing` |
| One owner | `lines: one entry sends the cloth of one owner` |
| Warning | `this processor still holds cloth older than <n> days: ...` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `process_issue` | `private.doc_process_issue` `supabase/migrations/20270160000000_processing.sql:65` | `stock_movement` (via `post_movement`) |

Per line, two movements: out of Grey cloth or Printed, into At processor tagged with processor and issue. No bill and
no ledger line.

#### 9. Technical Mapping
`SPECS["process_issue"]`, `ProcessIssuePage`; `services/ops/processing.py` (`ProcessIssue`); server
`private.doc_process_issue`; tables `document`, `stock_movement`, `outbox`. Permission `processing.process_issue`.

Print challan verified [R]: the PDF for PI-0001 lists challan number, date, processor, process, design, five thans
with quality, grade and meters, total 500, and signature lines. It carries no rate or amount.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `process_issue` | Date | `date` | - | Confirmed from source |
| `process_issue` | Process | `process_type_id` | - | Confirmed from source |
| `process_issue` | Processor | `party_id` | - | Confirmed from source |
| `process_issue` | Design | `design_id` | - | Confirmed from source |
| `process_issue` | Colour Way | `colour_way` | - | Confirmed from source |
| `process_issue` | Output Spec (packing) | `packing_spec_id` | - | Confirmed from source |
| `process_issue` | Rate | `rate` | - | Confirmed from source |
| `process_issue` | Charge Basis | `rate_basis` | - | Confirmed from source |
| `process_issue` | Expected Back | `expected_back` | - | Confirmed from source |
| `process_issue` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `process_issue` | Driver | `driver_name` | - | Confirmed from source |
| `process_issue` | Notes | `notes` | - | Confirmed from source |
| `process_issue` | Than / Lot (line) | `item_id` | - | Confirmed from source |
| `process_issue` | Meters (blank = all) (line) | `meters` | - | Confirmed from source |
| `process_issue` | Stage (line) | `stage` | - | Confirmed from source |
| `process_issue` | Grade (line) | `grade` | - | Confirmed from source |

#### 10. Module Dependencies
Gets thans (Doffing), printed lots, Process Types, Designs, Packing Specs, Parties. Gives the open issue to Receive
from Processing and Stock at Processors.

#### 11. Error Handling
| Case | Message |
|---|---|
| No lines | `lines: choose the cloth to send` |
| Than not in stock | `item_id: TH-0001 is not in stock` |
| Part of a grey than | `TH-0006 is sent whole: split the than first (Than Tools)` |
| Same than twice | `item_id: is on the list twice` |
| Cancel after receipts | `cannot change: already used by PR-P-0001, PR-P-0002` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Printed lot sent in part | Allowed | [S] |
| Mixed qualities of one owner | Allowed; the receipt asks which quality came back | [S] |
| PC was not sent the rate | Bill is worked out on the server at receipt | [S] |

#### 13. Testing Scenarios
Send whole thans; try part of a than; send the same than again; cancel an unused issue and check Grey stock returns.

#### 14. Known Issues
No defect was found in this screen. Not verified: client cloth at runtime, paper printing.

#### 15. Change-Impact Analysis
Receipts read `lines`, `meters`, `rate`, `rate_basis`, `cost_sent`, `owner`. Changing them affects loss, bill, claim
and lot cost, and the server function.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Client-cloth rules at runtime; printing on a real printer; server upload; other roles on screen.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Send, refusals, cancel refusal, challan PDF [R] |
| Server, other roles, real printer | Not verified |
| Fully Verified | **No** |

![Send for Processing ](screenshots/processing_process_issue_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | process_type_id |
| 9 | party_id |
| 10 | design_id |
| 11 | colour_way |
| 12 | packing_spec_id |
| 13 | rate |
| 14 | rate_basis |
| 15 | expected_back |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Pick cloth... | Needs Verification | Needs Verification |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `process_issue.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `process_issue` (Inferred) |

##### `process_issue.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.process_type_id`

|  |  |
|---|---|
| Purpose | Process the cloth is sent for, such as printing |
| Input type | ref |
| Source | Needs Verification (list: process_types) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Packing, Printing |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['process_type_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.party_id`

|  |  |
|---|---|
| Purpose | Printer or packer the cloth goes to |
| Input type | ref |
| Source | Needs Verification (list: processors) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.design_id`

|  |  |
|---|---|
| Purpose | Design or print number to print |
| Input type | ref |
| Source | Needs Verification (list: designs) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['design_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.colour_way`

|  |  |
|---|---|
| Purpose | Colour way of the design |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['colour_way']`, doc_type `process_issue` (Inferred) |

##### `process_issue.packing_spec_id`

|  |  |
|---|---|
| Purpose | Piece length and packing asked for |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.item_id`

|  |  |
|---|---|
| Purpose | Than or printed lot sent |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item_id` (Inferred) |

##### `process_issue.meters`

|  |  |
|---|---|
| Purpose | Meters sent; blank sends all that is in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | all_in_stock |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `process_issue.owner`

|  |  |
|---|---|
| Purpose | Whose cloth this is: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.item_no`

|  |  |
|---|---|
| Purpose | Number of the than or lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.stage`

|  |  |
|---|---|
| Purpose | Grey or printed cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `stage` (Inferred) |

##### `process_issue.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.grade`

|  |  |
|---|---|
| Purpose | Grade of the cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `process_issue.cost`

|  |  |
|---|---|
| Purpose | Cost of this than or lot, when known |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.than_count`

|  |  |
|---|---|
| Purpose | Number of thans sent |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | count of thans |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.lot_count`

|  |  |
|---|---|
| Purpose | Number of printed lots sent |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | count of lots |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.cost_sent`

|  |  |
|---|---|
| Purpose | Cost of all the cloth sent; blank until every item has a cost |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sum of item costs |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.rate`

|  |  |
|---|---|
| Purpose | Processing rate agreed |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `process_issue` (Inferred) |

##### `process_issue.rate_basis`

|  |  |
|---|---|
| Purpose | What the rate is charged per |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | process_basis |
| Editable | Needs Verification |
| Options | Per meter received, Per meter sent, Per piece, Lump sum |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate_basis']`, doc_type `process_issue` (Inferred) |

##### `process_issue.expected_low`

|  |  |
|---|---|
| Purpose | Lowest charge to expect, at the allowed loss |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x quantity after allowed loss |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.expected_bill`

|  |  |
|---|---|
| Purpose | Highest charge to expect, with no loss |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x quantity |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_issue.expected_back`

|  |  |
|---|---|
| Purpose | Date the cloth should come back |
| Input type | optional_date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['expected_back']`, doc_type `process_issue` (Inferred) |

##### `process_issue.vehicle_no`

|  |  |
|---|---|
| Purpose | Vehicle that carries the cloth |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `process_issue` (Inferred) |

##### `process_issue.driver_name`

|  |  |
|---|---|
| Purpose | Driver of the vehicle |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `process_issue` (Inferred) |

##### `process_issue.notes`

|  |  |
|---|---|
| Purpose | Any note about this entry |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `process_issue` (Inferred) |

### 5.2 Receive from Processing

**Navigation path:** Processing → Receive from Processing · **Status:** In Progress

#### 1. Business Purpose
Takes processed cloth back, creates the printed or packed lots, records the processor's charge and any loss claim.

##### Real-world purpose
Processed cloth comes back in one or more lorries, some good, some rejected, some not processed at all, with cut
pieces, and shorter than it left. This entry turns that into sellable lots, measures the loss, and creates the
processor's bill and any claim.

#### 2. UI Overview
List and form; a Quality Info panel sits on the right. The summary shows what is still at the processor while typing.

![With data](screenshots/process_receipt_data.png)
![Detail View](screenshots/process_receipt_detail.png)
![Dropdown](screenshots/process_receipt_dropdown.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| Saved list | Receipts with status |
| Form, upper part | Issue, quality, the four quantities |
| Form, lower part | Close, claim, bill, due date, photo |
| Summary | Still at processor while typing |
| Quality Info panel | Construction of the quality being received |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the issue |
| Against Issue | Dropdown of open issues | Required, not closed |
| Quality | Dropdown | Required when more than one quality is still out |
| Good Output, Rejected Output (m or pieces) | Manual | Whole numbers if the process returns pieces |
| Returned Unprocessed (m) | Manual | Not above what is still there |
| Fents / Cut Pieces (m) | Manual | |
| Packing Spec (pieces) | Dropdown | Needed for piece output |
| Close this issue | Checkbox | |
| Claim from processor | Checkbox | Only on close with loss above the allowance |
| Claim Amount | Manual; blank = excess loss at cloth cost | Must be typed when cloth cost is unknown [R] |
| Processor Bill (blank = from rate), Bill No, Due Date, Notes | Manual | Due date blank = party credit days |

Calculated: Meters Sent, Received Before, Still at Processor, Received Now, Meters Used, Length Loss, Loss %, Bill from
Rate, Processor Bill, Claim, Debit Note, Lot Cost per Meter and per Unit. A photo can be attached.

##### Where each meter goes
| You enter | Meaning |
|---|---|
| Good Output | Sellable printed or packed cloth |
| Rejected Output | Processed but faulty; own lot with `-B` |
| Returned Unprocessed | Comes back as it left, to its own thans or lots |
| Fents / Cut Pieces | Short ends; lot with `-F` |
| Close this issue ticked | Whatever remains becomes loss |

#### 4. Buttons and Actions
No line grid. [S]

| Control | Result |
|---|---|
| Against Issue dropdown | Lists open issues only |
| Close this issue | Ends the issue; loss and (by default) bill |
| Claim from processor | Debit Note for loss above the allowance |
| Save | Posts, or saves as pending when approval is needed |
| Cancel entry | Reversal; an earlier receipt of a closed issue is locked |

#### 5. Step-by-Step Workflow
Choose the issue, enter what came back, tick Close on the last lorry, enter the bill, Save.

##### Walk-through [R]
**First lorry:** New → choose the issue → Good 300 → Save. Lot PL-0001; no bill yet.

**Last lorry:** New → same issue → Good 174, Rejected 6 → tick **Close this issue** → check loss 20 m (4%) and bill
14,400 → enter the bill number → Save.

**With a claim:** when loss is above the allowance, tick **Claim from processor**; type the amount if asked
(second run: 150 good, 10 returned, claim 500 → bill 4,500, DN-001).

#### 6. Business Logic
- Output creates lots: main `PL-` (printed) or `PK-` (packed), rejected adds `-B`, fents `-F`.
- Loss = sent − received before − received now, only on close. Loss % of meters sent.
- Bill: setting `processing_bill_per` = `issue` (default) makes one bill at close; `receipt` bills each time.
- Bill from rate by charge basis; a different typed bill warns.
- Claim = excess loss × cost per meter sent, or typed; it becomes a Debit Note.
- Lot cost = (cloth cost + charge − claim) ÷ meters out; blank while cloth cost is unknown.
- Receiving above what is out warns; above `over_receipt_allowance_pct` it needs approval for some roles.
- A closing receipt locks earlier receipts of the issue.

Runtime [R]: 300 m good → lot PL-0001, no bill yet. Then 174 good, 6 rejected, close → loss 20 m (4%), bill 14,400.
Second issue: 150 good, 10 returned, close with claim 500 → loss 20%, bill 4,500, DN-001.

Runtime [R], setting `receipt`: part receipt of 40 m billed 1,200 at once. Manager receiving 150 m against 100 m:
entry saved as `pending` (`over_receipt`), no stock posted.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Meters per unit | 1 for meters; piece length, or piece length × pieces per pack, from the packing spec |
| Received Now | Good + rejected (in meters) + returned + fents |
| Loss (on close) | Meters sent − received before − received now |
| Loss % | Loss ÷ meters sent × 100 |
| Claim (blank) | (Loss − sent × allowed % ÷ 100) × cost per meter sent |
| Lot cost per meter | (Cloth cost + charge − claim) ÷ meters out |
| Due date (blank) | Date + processor credit days |

##### All checks (source: `ProcessReceipt.build`)
| Check | Message |
|---|---|
| Issue | `issue_id: choose an open issue`; `<no> is closed`; `date: is before <no> was sent` |
| Packing spec | `packing_spec_id: choose the packing spec: it says how long a piece is` |
| Units | `good: whole numbers only`; multi-unit switched off |
| Something entered | `good: enter what came back, or close the issue` |
| Quality | `choose which quality came back`; `was not sent on this issue` |
| Returned | `returned: only <n> m can come back unprocessed` |
| Loss not negative | `close: more came back than was sent: the loss cannot be negative` |
| Claim | `there is no loss above the allowance to claim`; `claim_amount: type the amount to claim` |
| Lot number | `good: lot <no> is already used` |
| Warnings | more than still out; loss above allowed; bill differs from expected; bill is made at close |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `process_receipt` | `private.doc_process_receipt` `supabase/migrations/20270161000000_process_receipt.sql:84` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Stock: At processor −; printed or packed lots +; returned cloth back to its source; loss recorded as a movement.
Money: processor bill and ledger credit, Debit Note for a claim. When approval is pending, nothing is posted.

#### 9. Technical Mapping
`SPECS["process_receipt"]`, `ProcessReceiptPage`; `services/ops/receipt.py` (`ProcessReceipt`, `issue_status`),
`services/approvals.py`; server `private.doc_process_receipt`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; view `processed_lot`. Permission `processing.process_receipt`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `process_receipt` | Date | `date` | - | Confirmed from source |
| `process_receipt` | Against Issue | `issue_id` | - | Confirmed from source |
| `process_receipt` | Quality | `quality_id` | `processed_lot.quality_id` | Confirmed from source |
| `process_receipt` | Good Output (m or pieces) | `good` | - | Confirmed from source |
| `process_receipt` | Rejected Output (m or pieces) | `rejected` | - | Confirmed from source |
| `process_receipt` | Returned Unprocessed (m) | `returned` | - | Confirmed from source |
| `process_receipt` | Fents / Cut Pieces (m) | `fents` | - | Confirmed from source |
| `process_receipt` | Packing Spec (pieces) | `packing_spec_id` | - | Confirmed from source |
| `process_receipt` | Close this issue | `close` | - | Confirmed from source |
| `process_receipt` | Claim from processor | `claim_loss` | - | Confirmed from source |
| `process_receipt` | Claim Amount | `claim_amount` | - | Confirmed from source |
| `process_receipt` | Processor Bill (blank = from rate) | `bill` | - | Confirmed from source |
| `process_receipt` | Bill No | `bill_no` | - | Confirmed from source |
| `process_receipt` | Due Date | `due_date` | - | Confirmed from source |
| `process_receipt` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies
Gets the issue. Gives lots to Cloth Stock, Sales, In-house Packing; bill to Payables; claim to Party Ledger.

#### 11. Error Handling
| Case | Message |
|---|---|
| Nothing entered | `good: enter what came back, or close the issue` |
| Too much returned | `returned: only 200.00 m can come back unprocessed` |
| Claim without excess loss | `there is no loss above the allowance to claim` |
| Claim without amount | `claim_amount: type the amount to claim` |
| Closed issue | `issue_id: PI-0002 is closed` |
| Over-receipt | Popup `this is 50.00 m more than is still at the processor` |
| High loss | Popup `loss is 25.00%, allowed 6.00%` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Over-receipt by a role without the right | Pending, no stock | [R] |
| Setting bill per receipt | Bill on each receipt | [R] |
| Cloth cost unknown | Lot cost blank; claim amount must be typed | [R] |
| Returned cloth with several lines | Taken from the last line first | [S] |
| PC was not sent the rate | Bill left to the server | [S] |

#### 13. Testing Scenarios
Part receipt then close; rejected output makes a `-B` lot; claim on high loss; cancel the first receipt after close
(refused).

#### 14. Known Issues
No defect was found. Not verified: approving or rejecting a pending receipt on screen.

#### 15. Change-Impact Analysis
Loss, bill and lot cost formulas affect Payables, sales margin, stock value and the processor statement. Change local
and server code together.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Approving or rejecting the pending entry on screen; piece and multi-unit output; photo; client cloth; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Part and final receipt, claim, per-receipt billing, pending [R] |
| Approval screen, piece units, server | Not verified |
| Fully Verified | **No** |

![Receive from Processing ](screenshots/processing_process_receipt_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | date |
| 6 | issue_id |
| 7 | quality_id |
| 8 | good |
| 9 | rejected |
| 10 | returned |
| 11 | fents |
| 12 | packing_spec_id |
| 13 | close |
| 14 | claim_loss |
| 15 | claim_amount |
| 16 | bill |
| 17 | bill_no |
| 18 | due_date |
| 19 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `process_receipt.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_id`

|  |  |
|---|---|
| Purpose | Process Issue the cloth is coming back from |
| Input type | ref |
| Source | Needs Verification (list: open_issues) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['issue_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.quality_id`

|  |  |
|---|---|
| Purpose | Which cloth quality came back |
| Input type | ref |
| Source | Needs Verification (list: issue_qualities) |
| Required | Yes |
| Default | from_issue |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.packing_spec_id`

|  |  |
|---|---|
| Purpose | Piece length and packing of the goods |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.good`

|  |  |
|---|---|
| Purpose | Processed goods received in good condition: meters or pieces |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['good']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.rejected`

|  |  |
|---|---|
| Purpose | Processed but faulty goods: meters or pieces |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rejected']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.returned`

|  |  |
|---|---|
| Purpose | Meters sent back without processing |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['returned']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.fents`

|  |  |
|---|---|
| Purpose | Short leftover lengths, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['fents']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.close`

|  |  |
|---|---|
| Purpose | Tick when nothing more will come back |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['close']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.claim_loss`

|  |  |
|---|---|
| Purpose | Charge the processor for loss above the allowance |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['claim_loss']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.claim_amount`

|  |  |
|---|---|
| Purpose | Amount claimed by debit note |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['claim_amount']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.bill`

|  |  |
|---|---|
| Purpose | Processor's bill amount |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bill']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.bill_no`

|  |  |
|---|---|
| Purpose | Number on the processor's bill |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bill_no']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.due_date`

|  |  |
|---|---|
| Purpose | Date the bill is to be paid |
| Input type | optional_date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['due_date']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.notes`

|  |  |
|---|---|
| Purpose | Any note about this entry |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.party_id`

|  |  |
|---|---|
| Purpose | Printer or packer it comes from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.process_type_id`

|  |  |
|---|---|
| Purpose | Process that was done |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.design_id`

|  |  |
|---|---|
| Purpose | Design that was printed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.colour_way`

|  |  |
|---|---|
| Purpose | Colour way of the design |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.owner`

|  |  |
|---|---|
| Purpose | Whose cloth this is: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.output_unit`

|  |  |
|---|---|
| Purpose | Unit the output is counted in |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.meters_sent`

|  |  |
|---|---|
| Purpose | Meters sent on the issue |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.received_before`

|  |  |
|---|---|
| Purpose | Meters on earlier receipts |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sum of earlier receipts |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.still_before`

|  |  |
|---|---|
| Purpose | Meters still at the processor before this receipt |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sent - received before |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.good_m`

|  |  |
|---|---|
| Purpose | Good output in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.rejected_m`

|  |  |
|---|---|
| Purpose | Rejected output in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.meters_used`

|  |  |
|---|---|
| Purpose | Meters used by the pieces |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | pieces x piece length |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.received_total`

|  |  |
|---|---|
| Purpose | Meters in all buckets of this receipt |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sum of the four buckets |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.loss`

|  |  |
|---|---|
| Purpose | Meters lost, worked out when the issue is closed |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sent - good - rejected - returned - fents |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.loss_pct`

|  |  |
|---|---|
| Purpose | Loss as a percent of meters sent |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | loss / sent x 100 |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.debit_note_no`

|  |  |
|---|---|
| Purpose | Debit note made for the claim |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.expected_bill`

|  |  |
|---|---|
| Purpose | Bill worked out from the rate |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x quantity |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.charge`

|  |  |
|---|---|
| Purpose | Processing charge counted in the cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.cloth_cost`

|  |  |
|---|---|
| Purpose | Cost of the cloth used |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.cost_per_unit`

|  |  |
|---|---|
| Purpose | Cost of one meter or piece of output |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (cloth cost + charge - claim) / output |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.cost_per_meter`

|  |  |
|---|---|
| Purpose | Cost of one meter of output |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (cloth cost + charge - claim) / output meters |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_cost_per_unit`

|  |  |
|---|---|
| Purpose | Cost per unit over the whole closed issue |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_cost_per_meter`

|  |  |
|---|---|
| Purpose | Cost per meter over the whole closed issue |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 5.3 In-house Packing

**Navigation path:** Processing → In-house Packing · **Status:** In Progress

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

![In-house Packing ](screenshots/processing_inhouse_packing_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | packing_spec_id |
| 9 | piece_length_m |
| 10 | pieces_per_pack |
| 11 | pieces |
| 12 | output_unit |
| 13 | fents |
| 14 | material_cost |
| 15 | carton_nos |
| 16 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `inhouse_packing.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.item_id`

|  |  |
|---|---|
| Purpose | Printed lot or grey than to pack |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item_id` (Inferred) |

##### `inhouse_packing.meters`

|  |  |
|---|---|
| Purpose | Meters taken from it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | all_in_stock |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `inhouse_packing.packing_spec_id`

|  |  |
|---|---|
| Purpose | Piece length and pieces per pack |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.piece_length_m`

|  |  |
|---|---|
| Purpose | Length of one piece in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | packing_spec |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces_per_pack`

|  |  |
|---|---|
| Purpose | Pieces in one pack |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | one |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['pieces_per_pack']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces`

|  |  |
|---|---|
| Purpose | Pieces packed |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['pieces']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.output_unit`

|  |  |
|---|---|
| Purpose | Unit the lot is counted in |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Pieces, Packs, Cartons, Bales |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['output_unit']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces_per_unit`

|  |  |
|---|---|
| Purpose | Pieces in one unit of the lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.fents`

|  |  |
|---|---|
| Purpose | Short leftover lengths, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['fents']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.material_cost`

|  |  |
|---|---|
| Purpose | Poly bags, cartons and labels |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['material_cost']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.employee_id`

|  |  |
|---|---|
| Purpose | Worker who packed, and how many pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.carton_nos`

|  |  |
|---|---|
| Purpose | Carton or bale numbers |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['carton_nos']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.item_no`

|  |  |
|---|---|
| Purpose | Number of the than or lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.stage`

|  |  |
|---|---|
| Purpose | Grey or printed cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `stage` (Inferred) |

##### `inhouse_packing.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.grade`

|  |  |
|---|---|
| Purpose | Quality grade of the cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `inhouse_packing.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.meters_used`

|  |  |
|---|---|
| Purpose | Meters used by the pieces |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | pieces x piece length |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.loss`

|  |  |
|---|---|
| Purpose | Cloth lost in packing |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | meters taken - meters used - fents |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost`

|  |  |
|---|---|
| Purpose | Cost of the cloth taken |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cloth_cost`

|  |  |
|---|---|
| Purpose | Cost of the cloth used |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | sum of source costs |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost_per_unit`

|  |  |
|---|---|
| Purpose | Cost of one piece |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | cost per meter x piece length |
| Used in | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost_per_meter`

|  |  |
|---|---|
| Purpose | Cost of one meter packed |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (cloth + material) / meters out |
| Used in | — |
| Database mapping | Needs Verification |

### 5.4 Unpack / Re-process

**Navigation path:** Processing → Unpack / Re-process · **Status:** In Progress

#### 1. Business Purpose
Opens packed pieces again, to sell them loose or pack them to a different length.

##### Real-world purpose
A customer wants another piece length, or loose cloth. Packed pieces are opened. The stock must move back from
"pieces" to meters, or into a new packed lot, without losing the trace to the original rolls.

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
Defect P1 below was found later. Not verified: client-owned lots.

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

![Unpack / Re-process ](screenshots/processing_unpack_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | lot_id |
| 11 | units |
| 12 | unpack_reason |
| 13 | repack |
| 14 | piece_length_m |
| 15 | pieces |
| 16 | fents |
| 17 | material_cost |
| 18 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `unpack.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `unpack` (Inferred) |

##### `unpack.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.lot_id`

|  |  |
|---|---|
| Purpose | Packed lot to open |
| Input type | ref |
| Source | Needs Verification (list: packed_lots) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lot_id']`, doc_type `unpack` (Inferred) |

##### `unpack.units`

|  |  |
|---|---|
| Purpose | How many pieces or packs to open |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['units']`, doc_type `unpack` (Inferred) |

##### `unpack.unpack_reason`

|  |  |
|---|---|
| Purpose | Why the goods are opened |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['unpack_reason']`, doc_type `unpack` (Inferred) |

##### `unpack.repack`

|  |  |
|---|---|
| Purpose | Pack the cloth again in this entry |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['repack']`, doc_type `unpack` (Inferred) |

##### `unpack.piece_length_m`

|  |  |
|---|---|
| Purpose | Length of one new piece in meters |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `unpack` (Inferred) |

##### `unpack.pieces`

|  |  |
|---|---|
| Purpose | Pieces packed again |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['pieces']`, doc_type `unpack` (Inferred) |

##### `unpack.fents`

|  |  |
|---|---|
| Purpose | Short leftover lengths, in meters |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['fents']`, doc_type `unpack` (Inferred) |

##### `unpack.material_cost`

|  |  |
|---|---|
| Purpose | Poly bags, cartons and labels |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['material_cost']`, doc_type `unpack` (Inferred) |

##### `unpack.employee_id`

|  |  |
|---|---|
| Purpose | Worker who packed, and how many pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `unpack.notes`

|  |  |
|---|---|
| Purpose | Any note about this entry |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `unpack` (Inferred) |

##### `unpack.lot_no`

|  |  |
|---|---|
| Purpose | Number of the lot opened |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.unit`

|  |  |
|---|---|
| Purpose | Unit of the lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.meters`

|  |  |
|---|---|
| Purpose | Cloth in the units opened |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.owner`

|  |  |
|---|---|
| Purpose | Own or client cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.loss`

|  |  |
|---|---|
| Purpose | Cloth lost in repacking |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.cost_per_unit`

|  |  |
|---|---|
| Purpose | Cost of one new piece |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `unpack.cost_per_meter`

|  |  |
|---|---|
| Purpose | Cost of one meter |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 5.5 Stock at Processors and Reconciliation

**Navigation path:** Processing → Stock at Processors and Reconciliation · **Status:** In Progress

#### 1. Business Purpose
Shows, per issue, what was sent, what came back and what is still with each processor. Read only.

##### Real-world purpose
Before paying a processor, or when cloth is late, the owner asks: what did we send, what came back, what is still
there, and since when? This view answers it and prints a statement to show the processor.

#### 2. UI Overview
Processor dropdown (All processors), checkbox **Only cloth still out** (on by default), **Print statement**, search,
Columns, Excel, PDF, Print. Double-click a row to open the issue. A message counts issues out longer than the alert days.

![With data](screenshots/processor_stock_data.png)

##### The screen in parts
Filter bar (processor, **Only cloth still out**, search), the table, export and print buttons, and an overdue count.
It has no form: nothing is entered here.

#### 3. Field-by-Field Explanation
Processor, issue number, date, Sent, Good, Rejected, Returned, Fents, Loss, Still at Processor, Days out, Expected
back, Status. All calculated from issues, receipts and stock movements.

##### How to read a row
Each row is one issue. The quantities from Good to Still at Processor must add up to Sent. **Days out** counts from
the issue date.

#### 4. Buttons and Actions
None.

| Control | Result |
|---|---|
| Processor dropdown | Limits rows to one processor |
| Only cloth still out | Hides finished issues |
| Print statement | Statement of the chosen processor |
| Search, Columns, Excel, PDF, Print | Standard list tools |
| Double-click | Opens the issue |

#### 5. Step-by-Step Workflow
Choose a processor, review overdue rows, press Print statement (a processor must be chosen).

##### Walk-through [R]
1. Open Stock at Processors. 2. Choose a processor. 3. Look at rows counted as overdue. 4. Double-click to check the
issue. 5. **Print statement** and reconcile with the processor.

#### 6. Business Logic
Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. Overdue when days out exceed
`processing_alert_days`. Status Closed, Partly received or Open.

Runtime [R]: three issues showed Closed, Closed and Open; the open one 24 days out and overdue.

#### 7. Calculations and Validations
| Value | Rule |
|---|---|
| Still at Processor | Sent − Good − Rejected − Returned − Fents − Loss |
| Days out | Today − issue date |
| Overdue | Still out and days above setting `processing_alert_days` |
| Status | Closed, Partly received, Open |
| Print without a processor | `Choose a processor first` |

#### 8. Data Flow
Read only: nothing is written locally, queued or sent to the server.

#### 9. Technical Mapping
`ui/pages/processor_stock.py` (`ProcessorStockPage`); `services/ops/processor_stock.py` (`rows`, `statement`); reads
`document_live`, `stock_movement_live`, `party`. No write, no server function. Permission
`processing.processor_stock` (view).

#### 10. Module Dependencies
Send for Processing and Receive from Processing.

#### 11. Error Handling
`Choose a processor first` when printing without one [S]. `The printer could not be used` [S].

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Cancelled receipt | Its quantities leave the row | [S] |
| Over-receipt | Still at Processor shows what the movements give | [NV] |
| Receipt pending approval | No stock effect until approved | [S] |

#### 13. Testing Scenarios
Totals of a row must add up to Sent; untick Only cloth still out to see closed issues; print the statement.

#### 14. Known Issues
No defect was found. The view reads everything in one query; speed on large data is not measured.

#### 15. Change-Impact Analysis
Depends on the receipt bucket keys (`good_m`, `rejected_m`, `returned`, `fents`, `loss`).

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Statement layout on paper (the PDF file is produced [R]); speed with large data.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Three issues, statement PDF [R] |
| Paper layout, large data | Not verified |
| Fully Verified | **No** |

![Stock at Processors and Reconciliation ](screenshots/processing_processor_stock_0.png)

| No | Screen |
|---|---|
| 1 | Only cloth still out |
| 2 | Print statement |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| Only cloth still out | Needs Verification | Needs Verification |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Print statement | Needs Verification | Needs Verification |


## 6. Inventory

### Inventory: the module in one story

The Inventory module answers one question: **what do we have, where is it, and whose is it?**

The app never keeps a "current stock" number that someone can type over. Every entry in Operations, Processing,
Sales or Inventory writes **stock movements**: plus or minus a quantity, at a place, for an owner. A stock screen
is the sum of those movements (rule INV-01). So if a figure looks wrong, **Stock Movement History** shows which
entry made it.

**Places** stock can be: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on looms, Grey cloth, At
processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", or a job work client. Client stock is in our building but is not our property.

#### Two kinds of screens
| Kind | Screens | What they do |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Show figures; change nothing |
| Entries (change stock) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Save, edit and cancel entries |

#### Which entry to use
| You want to | Use |
|---|---|
| Start using the software with the stock you already have | Opening Stock |
| Get rid of waste, or use it again | Waste Disposal |
| Change a than's grade, cut it, or mark it as rag | Than Tools |
| Use warp yarn as weft, or the reverse | Yarn Use Change |
| Correct the book to match a physical count | Stock Adjustment |

#### Who can do what (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| The read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | No access |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | No access | View | No access |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. The Owner may change these. Only the Owner screens were run; the Manager
refusals for Stock Adjustment and Opening Stock were confirmed at runtime [R].

#### Evidence tags
[R] verified by running the app's code on a throw-away database (`tools/docs_inventory.py`); [S] read in source;
[U] seen on screen; [NV] Needs Verification.

#### Findings of this module, in one place
| # | Finding | Effect | Evidence |
|---|---|---|---|
| F1 | Editing a saved Stock Adjustment re-calculates the difference against today's stock (PD-99) | An edit of only the wording can change stock | [R] |
| F2 | Waste sold through Disposal is not in the "Sold Pounds" column | "Sold Pounds" shows 0 and "Received Pounds" is too low by the sold quantity | [R][S] |
| F3 | Opening yarn has no column in Yarn Stock | Balance is right, but the columns do not add up to it | [R][S] |
| F4 | Thans that were processed, split or marked fent show status "Adjusted out" | The status misleads; the meters are right | [R][S] |
| F5 | Where-Is shows a row with no quality and counts waste Pounds under "Sold Awaiting Dispatch" | A total mixes Pounds with meters and pieces | [R][U] |
| F6 | Opening Waste accepts Owner = Client but books the waste as Own | Client waste appears as ours | [R][S] |
| F7 | Opening Stock has two tabs numbered "3." | Cosmetic | [U] |

No application behaviour was changed while documenting.

<!-- module-extension -->

#### Defect register (audit of 27-12-2026)

F1 to F7, P1 and P2 are open. No application code was changed.

##### F1 (PD-99): editing an old Stock Adjustment changes stock

| Item | Detail |
|---|---|
| Defect ID | F1 / PD-99 |
| Module / submodule | Inventory / Stock Adjustment |
| Description | Saving an edit of an old adjustment recalculates the difference against today's stock. |
| Steps to reproduce | 1. Save an adjustment (system 275, counted 273). 2. Add 5 Pounds to the lot by waste reuse. 3. Open the adjustment, change only the reason text, Save. |
| Expected behaviour | Only the wording changes; the difference stays -2. |
| Actual behaviour | System becomes 280, difference -7, balance 273. The later 5 Pounds are removed (they were removed again after the test). |
| Business impact | A harmless text correction can silently change stock. |
| Data integrity impact | High: stock quantity changes without a new count. |
| Potentially affected modules | All stock views, Sizing, Production, sales availability, Stock at Processors |
| Known workaround | Do not edit old adjustments. Create a new adjustment instead, until the issue is investigated and resolved. |
| Technical investigation | `StockAdjustment.build` (`services/ops/inventory.py`) reads the current balance on every save, also on edit, and computes counted - system. The reopened form also shows current figures. |
| Verification status | Reproduced at runtime [R] |
| Business decision required | Yes: should an edit keep the original system quantity, recalculate, or be blocked? |

##### F2: waste sold through Disposal is missing from Sold Pounds

| Item | Detail |
|---|---|
| Defect ID | F2 |
| Module / submodule | Inventory / Waste (Waste Stock) |
| Description | Waste sold with action Sell is not counted in the Sold Pounds column. |
| Steps to reproduce | 1. Have 13.19 Pounds sizing waste. 2. Dispose 11 Pounds by write off, reuse and give away. 3. Sell 1 Pound with action Sell. 4. Open Waste Stock. |
| Expected behaviour | Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19. |
| Actual behaviour | Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19. |
| Business impact | Waste sales and waste received are under-reported. |
| Data integrity impact | Balance is correct; two report columns are wrong. |
| Potentially affected modules | Waste Stock, anyone reconciling waste with Other Sales |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `waste_by_source` (`services/inventory/stock.py`) counts only source `waste_sale`; a sale made by Disposal posts source `sale`, which is in no column. |
| Verification status | Reproduced at runtime [R] and read in source [S] |
| Business decision required | No: the column should include the sale. |

##### F3: opening yarn has no column in Yarn Stock

| Item | Detail |
|---|---|
| Defect ID | F3 |
| Module / submodule | Inventory / Yarn Stock |
| Description | Yarn entered by Opening Stock is in the balance but in no movement column. |
| Steps to reproduce | 1. Enter an opening yarn lot of 200 Pounds. 2. Open Yarn Stock. |
| Expected behaviour | The columns add up to the balance. |
| Actual behaviour | Received 0.00, Balance 200. |
| Business impact | The row cannot be explained from its columns. |
| Data integrity impact | Balance is correct; presentation is incomplete. |
| Potentially affected modules | Yarn Stock and its exports |
| Known workaround | Unresolved. No verified workaround. Stock Movement History does list the opening movement [R]. |
| Technical investigation | `yarn_stock` (`services/inventory/stock.py`) has no column for source `opening`, nor for `sale` (the sale case was not run [NV]). |
| Verification status | Opening case reproduced [R]; sale case source only [S] |
| Business decision required | Yes: which column, or a new one? |

##### F4: processed, split and fent thans show Adjusted out

| Item | Detail |
|---|---|
| Defect ID | F4 |
| Module / submodule | Inventory / Cloth Stock (By Item) |
| Description | A than that left grey stock by processing, split or fent shows status Adjusted out. |
| Steps to reproduce | 1. Send a than for processing and receive it, or split it, or mark it as fent. 2. Open Cloth Stock, By Item. |
| Expected behaviour | A status naming what happened. |
| Actual behaviour | Status Adjusted out although no adjustment was made (TH-0001, TH-0007, TH-0008). |
| Business impact | Staff may think stock was written off by hand. |
| Data integrity impact | Meters are correct; the status is misleading. |
| Potentially affected modules | Cloth Stock, than tracing, exports |
| Known workaround | Unresolved. No verified workaround. The than's movements in Stock Movement History show the real cause [R]. |
| Technical investigation | `than_status` (`services/inventory/stock.py`) returns At processor while a balance is there, then Sold or Delivered; anything else falls back to Adjusted out. |
| Verification status | Reproduced [R] and read in source [S] |
| Business decision required | Yes: what the status names should be. |

##### F5: Where-Is mixes sold waste into cloth

| Item | Detail |
|---|---|
| Defect ID | F5 |
| Module / submodule | Inventory / Cloth Stock (Where-Is) |
| Description | Sold waste awaiting dispatch appears in the cloth table. |
| Steps to reproduce | 1. Sell 1 Pound of waste and do not make the gatepass. 2. Open Cloth Stock, Where-Is. |
| Expected behaviour | Only cloth quantities. |
| Actual behaviour | A row with an empty quality; 1.00 (Pounds) is added to Sold Awaiting Dispatch. |
| Business impact | The total cannot be read as cloth. |
| Data integrity impact | No stored data is wrong; a total mixes units. |
| Potentially affected modules | Where-Is view and exports |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `where_is` (`services/inventory/cloth.py`) includes every movement at the sold-awaiting-dispatch place; waste movements have no quality. |
| Verification status | Reproduced [R], seen on screen [U] |
| Business decision required | Yes: hide waste there, or show it separately? |

##### F6: opening waste of a client is booked as Own

| Item | Detail |
|---|---|
| Defect ID | F6 |
| Module / submodule | Inventory / Opening Stock (Waste) |
| Description | The Waste tab accepts Owner = Client but stores the waste as Own. |
| Steps to reproduce | 1. Opening Stock, Waste tab. 2. Owner Client, choose the client. 3. Save. 4. Look at the waste owner. |
| Expected behaviour | Waste owned by the client, or the choice refused. |
| Actual behaviour | Stored owner is own. |
| Business impact | Client property is shown as ours and could be sold. |
| Data integrity impact | High: wrong owner on a stock movement. |
| Potentially affected modules | Waste Stock, Disposal, Stock Summary, job work reconciliation |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `OpeningWaste.rows` (`services/ops/opening.py`) sets owner own and calls `p.movement` without an owner. |
| Verification status | Reproduced [R] and read in source [S] |
| Business decision required | Yes: allow client opening waste, or remove the choice? |

##### F7: two Opening Stock tabs are numbered 3

| Item | Detail |
|---|---|
| Defect ID | F7 |
| Module / submodule | Inventory / Opening Stock |
| Description | Grey Cloth and Printed, Packed, Fents are both numbered 3. |
| Steps to reproduce | Open Opening Stock and read the tab names. |
| Expected behaviour | Each tab has its own number. |
| Actual behaviour | Two tabs start with 3. |
| Business impact | Minor confusion in training. |
| Data integrity impact | None. |
| Potentially affected modules | Opening Stock screen |
| Known workaround | Unresolved. No verified workaround. Use the tab name, not the number. |
| Technical investigation | Tab labels in `ui/pages/operations.py` both start with 3. |
| Verification status | Seen on screen [U] and in source [S] |
| Business decision required | No. |

**Defect P1: internal ID shown instead of a processed lot number**

| Item | Detail |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot number, for example PL-0001. |
| Steps to reproduce | 1. Stock Adjustment: Stock Place Printed, choose a lot, enter a counted quantity and reason, save. 2. Click the entry. |
| Affected views | Stock Adjustment Detail View of a printed, packed or fent lot: Summary. |
| User impact | The user cannot read which lot was adjusted. No readable lot number row was found. Print / PDF: not checked. |
| Technical cause | `services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`). |
| Source evidence | `_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in `migrations/0055_opening_stock.sql`. |
| Database relationship | The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to `processed_lot.id`; the number is `processed_lot.lot_no`. |
| Code change required | Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file was changed. The line-tab key names would remain. |
| Verification status | [R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S] |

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

### 6.1 Stock Summary

**Navigation path:** Inventory → Stock Summary · **Status:** In Progress

#### 1. Business Purpose
One look at everything the factory holds: one tile for each stock place. The Owner uses it to see where material
is stuck (for example, much yarn at sizing, or much cloth at processors).

#### 2. UI Overview
![Stock Summary](screenshots/inv_stock_summary.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Meaning |
|---|---|---|
| Owner | Dropdown, optional | All owners, Own, or one client |
| Up to | Date, optional | Position on that date |

#### 4. Buttons and Actions
| Action | Result |
|---|---|
| Change a filter | Tiles are calculated again |
| Double click a tile | Stock Movement History opens with that place |
| Point at Stock Value (Own) | A note explains what is counted |

#### 5. Step-by-Step Workflow
**What you are trying to do:** read the position of stock today, or on an earlier date.

**Before you start:** nothing to type. The figures come from entries already saved.

1. Open **Inventory > Stock Summary**. Each tile shows a name, a quantity and its unit.
2. **Owner** (optional). "All owners" adds our stock and clients' stock. Choose "Own" to see only our property, or
   a client name to answer "what of theirs do we hold?".
3. **Up to** (optional date). Empty means now. A date counts only movements on or before that day, for example the
   position at month end.
4. Double click a tile. **Stock Movement History** opens, limited to that place, so you can see which entries made
   the figure.

**Buttons:** there is no Save, Add or Delete. The screen only reads.

**How the tiles are calculated** [S]
- A tile is the sum of movements at its place.
- *Ready Beams* shows two numbers: how many beams, and their total length in meters.
- *Beams on Looms* is the meters of warp not yet woven.
- Processing tiles (Grey at Processors, Printed, Packed, Fents) appear only when the Processing feature is on.
- Packed goods are counted by unit; separate tiles appear for packs, cartons and bales when there are any.
- *Waste* has one total tile and one tile for each waste source that has stock.
- *Stock Value (Own)* appears only to a user who may see cost. It is own yarn at its lot rate plus own cloth whose
  cost is known. When some stock has no cost yet, the tile says **(yarn only)**. Read it as a minimum, not as the
  full value.

**Practical example** [R]: before the test entries the screen showed Tana 38 Pounds, Bana 295 Pounds, 1 ready beam, grey
cloth 500 m, waste 22.98 Pounds. After the Inventory entries of this chapter set, including opening stock, it showed
Tana 258 Pounds, Bana 278 Pounds, 2 ready beams, grey cloth 476 m, waste 27.98 Pounds.

**After saving:** nothing is saved.

**If something is unusual:** a negative tile is coloured red [S]; open its movements to find the cause.

#### 6. Business Logic
Read only. `stock.summary()` adds `stock_movement_live` rows by place. Cancelled and refused entries are not
counted.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Tile quantity | Sum of live movements at the place, after Owner and Up to filters |
| Stock Value (Own) | Own yarn at lot rate + own cloth with known cost |
| Negative tile | Shown red |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Open or filter | `SummaryPage` calls `stock.summary()` |
| 2. Read | Local SQLite view `stock_movement_live` only |
| 3. Show | Tiles are drawn; nothing is written or uploaded |

#### 9. Technical Mapping
`ui/pages/stock_page.py` (`SummaryPage`), `services/inventory/stock.py` (`summary`, `_stock_value`,
`_cloth_value`), filters in `services/inventory/filters.py`. Read locally; no server function. Permission
`inventory.stock_summary`. Full table: `Technical_Mapping.md`.

#### 10. Module Dependencies
Depends on every entry that moves stock. A wrong figure is corrected in the source entry, or by Stock Adjustment,
never here. Changing how an entry posts movements changes these tiles.

#### 11. Error Handling
A role without the view right cannot open the screen. A user without cost rights does not get the value tile.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| No stock at a place | Zero or no tile | [S] |
| Some cost unknown | Value tile says yarn only | [S] |
| Date in the past | Only movements up to that date | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py` and `tests/test_inventory_pages.py` passed with the other Inventory test files (96 passed,
27-12-2026) [R].

#### 14. Known Issues
None specific to this screen. The tiles are widely spaced on a 1366-pixel screen [U].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new stock place | Tiles, Movement History `PLACES`, adjustment places |
| Cost rules | Value tile and who may see it |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** The screen for Manager, Accountant and Viewer; the processing-off layout; speed with large data.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Stock Summary ](screenshots/inventory_stock_summary_0.png)

### 6.2 Yarn Stock

**Navigation path:** Inventory → Yarn Stock · **Status:** In Progress

#### 1. Business Purpose
Shows, lot by lot, how much yarn came in, where it went and how much is left.

#### 2. UI Overview
![Yarn Stock](screenshots/inv_yarn_stock.png)

#### 3. Field-by-Field Explanation
| Field | Meaning |
|---|---|
| Owner | All, Own or one client |
| Lot | One lot |
| Count | Yarn count |
| Up to | Position on that date |

#### 4. Buttons and Actions
| Action | Result |
|---|---|
| Click or Enter on a row | Lot Detail View |
| Columns | Show or hide columns |
| Excel / PDF / Print | Export the list shown |

#### 5. Step-by-Step Workflow
**What you are trying to do:** answer "how much of lot T-031 is left?" or "which lots are old?".

**Before you start:** lots are created by Bora Entry, by job work yarn receipts, or by Opening Stock.

1. Open **Inventory > Yarn Stock**. Each row is one lot.
2. Narrow the list with **Owner**, **Lot**, **Count** (yarn count, for example 30) and **Up to**.
3. Read the row from left to right: *Received Pounds*, *Sent to Sizing*, *Returned* (came back from sizing),
   *Issued to Looms*, *Purchase Return* (given back to the supplier or client), *Use Change* (moved between Tana
   and Bana), *Adjusted* (count corrections), *Balance Pounds*.
4. Users with cost rights also see *Rate per Pound* and *Value* = balance × rate.
5. *Days in Stock* counts from the lot's date to today.
6. Click a row to open the lot's Detail View.
7. **Search**, **Columns**, **Excel**, **PDF** and **Print** work on the list shown; they change no data.

**Calculation** [S]: Balance = the sum of all movements of the lot in the Tana and Bana stores. Yarn that is at
sizing is not in this balance.

**Practical example** [R]: lot T-031 received 500 Pounds, sent 500 to sizing, got 38 back: balance 38. Lot B-032
received 500, issued 205 to looms: balance 295.

**Saved data and later use:** the screen saves nothing. Sizing Input, Daily Production and Bana Issue take from
the same balances.

**Exceptions:** a negative balance is shaded red [S]. A lot with no cost has an empty value.

#### 6. Business Logic
`stock.yarn_stock()` groups movements by lot and by the kind of entry that made them. "Received" adds Bora,
beam-finished and doffing returns, and waste reused into the lot.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Balance Pounds | Sum of the lot's movements in Tana and Bana stores |
| Value | Balance × rate per Pound (cost rights only) |
| Days in Stock | Today − lot date |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Filter | Owner, Lot, Count, Up to |
| 2. Read | `stock.yarn_stock()` groups movements by lot and source |
| 3. Show | One row per lot; no write |

#### 9. Technical Mapping
`stock_page.YARN`, `services/inventory/stock.py` (`yarn_stock`, `lot_cost`), view `stock_movement_live`, table
`yarn_lot`. Permission `inventory.yarn_stock`.

#### 10. Module Dependencies
Bora Entry, Sizing Input and Output, Daily Production, Bana Issue, Yarn Purchase Return, Yarn Use Change, Stock
Adjustment, Waste Disposal (Reuse), Opening Stock. A new kind of yarn movement must also be given a column here,
or the columns will not add up (see section 14).

#### 11. Error Handling
Read only, so no validation errors.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Opening lot | Balance without a matching column (F3) | [R] |
| Waste reused into the lot | Counted under Received | [R] |
| Negative balance | Row shaded red | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py` passed [R]. The findings below have no test.

#### 14. Known Issues
**F3 [R][S]:** yarn entered through Opening Stock is in *Balance* but in no column. Lot OP-T1 showed Received 0.00
and Balance 200. The same code has no column for yarn sold (source type `sale`) [S]; a yarn sale was not run here
[NV].

**Also [S]:** waste reused into a lot is counted under *Received Pounds*. Lot B-032 showed 505 after 5 Pounds of waste
were reused into it [R].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new kind of yarn movement | Add its column, or columns stop adding to the balance |
| Lot costing | Value column, Stock Summary value tile |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Columns after a yarn sale; client lots on screen; the screen for other roles; large lists.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Yarn Stock ](screenshots/inventory_yarn_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `yarn_stock.lot_no`

|  |  |
|---|---|
| Purpose | One batch of yarn from one bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.yarn_type`

|  |  |
|---|---|
| Purpose | Material of the yarn |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.count`

|  |  |
|---|---|
| Purpose | Yarn thickness; higher = finer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.use`

|  |  |
|---|---|
| Purpose | Whether the yarn is for tana or bana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.received`

|  |  |
|---|---|
| Purpose | Pounds received into this lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.sent`

|  |  |
|---|---|
| Purpose | Pounds sent to sizing |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.returned`

|  |  |
|---|---|
| Purpose | Pounds sizing sent back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.issued`

|  |  |
|---|---|
| Purpose | Pounds given to looms |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.purchase_return`

|  |  |
|---|---|
| Purpose | Yarn returned to the supplier or client, Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.use_change`

|  |  |
|---|---|
| Purpose | Pounds moved between Tana and Bana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.adjusted`

|  |  |
|---|---|
| Purpose | Quantity changed by stock adjustments |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.balance`

|  |  |
|---|---|
| Purpose | Pounds now in stock |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Sum of stock movements |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.rate_per_lb`

|  |  |
|---|---|
| Purpose | Cost of one Pound of this lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.value`

|  |  |
|---|---|
| Purpose | Value of the balance |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Balance Pounds × rate per Pound |
| Used in | — |
| Database mapping | Needs Verification |

##### `yarn_stock.days`

|  |  |
|---|---|
| Purpose | Days it has been in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 6.3 Beam Stock

**Navigation path:** Inventory → Beam Stock · **Status:** In Progress

#### 1. Business Purpose
Lists every beam, where it is, and how much warp it still holds. It is used to plan which beam goes on which loom.

#### 2. UI Overview
![Beam Stock](screenshots/inv_beam_stock.png)

#### 3. Field-by-Field Explanation
Owner, Lot, Quality, Count.

#### 4. Buttons and Actions
Row click opens the Detail View. Columns, Excel, PDF, Print and Search act on the list shown.

#### 5. Step-by-Step Workflow
**What you are trying to do:** find a ready beam of the needed quality, or see how long a loom's beam will last.

**Before you start:** beams come from Sizing Output, Direct Beam Receipt or Opening Stock.

1. Open **Inventory > Beam Stock**. Each row is one beam.
2. Filter by **Owner**, **Lot**, **Quality** or **Count**. There is no date filter: a beam's status is always as of
   now.
3. *Source* says how the beam arrived (Sizing Output or Direct Receipt) and *Entry* gives that entry's number.
4. *Status*: **Ready** (waiting), **On loom** with the loom number, **Finished**.
5. *Meters of Tana Left*: a Ready beam has its full length; a loaded beam has what the movements leave.
6. *Expected Cloth Left*: cloth the remaining warp should give, after the quality's warp crimp.
7. Click a row for the beam's Detail View.

**Calculation** [S]: expected cloth = formula `cloth_from_beam(meters left, tana crimp)`. The crimp comes from the
quality; if the beam has no quality, from Settings.

**Practical example** [R]: BM-0101 Finished, 0 m left. BM-0102 Ready, 1,080 m. OP-BM1 (opening) Ready, 900 m,
source "Direct Receipt", entry OPN-002.

**Saved data:** nothing is saved. Beam Loading and Daily Production change these figures.

**Exceptions:** *Beam Cost* is empty on every row. The code sets it empty until the Cost Sheet provides it [S].

#### 6. Business Logic
`stock.beam_stock()` reads table `beam`, the open rows of `beam_load`, and movements at place `on_loom`.
Finished beams stay in the list.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Meters of Tana Left | Full length for Ready; sum of On loom movements when loaded |
| Expected Cloth Left | Meters left ÷ (1 + tana crimp) |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count |
| 2. Read | `stock.beam_stock()` reads `beam`, `beam_load` and movements |
| 3. Show | One row per beam; no write |

#### 9. Technical Mapping
`stock_page.BEAMS`, `services/inventory/stock.py` (`beam_stock`), tables `beam`, `beam_load`, `quality`,
`yarn_lot`, `loom`, `document`. Permission `inventory.beam_stock`.

#### 10. Module Dependencies
Sizing Output, Direct Beam Receipt, Opening Beams, Beam Loading, Daily Production, Beam Finished, Doffing, Quality
master (crimp). A change of crimp in the master changes *Expected Cloth Left* for beams already listed.

#### 11. Error Handling
Read only.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Finished beam | Stays in the list with 0 m | [R] |
| Opening beam | Source shows Direct Receipt | [R] |
| Beam without quality | Crimp taken from Settings | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py` and `tests/test_inventory_pages.py` passed [R].

#### 14. Known Issues
An opening beam shows source "Direct Receipt" [R]; there is no "Opening" wording in this column.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| Tana crimp in a quality | Expected Cloth Left of existing beams changes |
| Beam statuses | Loading, board and this filter |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** An "On loom" row on screen; client beams; Beam Cost after a Cost Sheet; large lists.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Beam Stock ](screenshots/inventory_beam_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `beam_stock.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.quality`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.lot_no`

|  |  |
|---|---|
| Purpose | Yarn lot(s) used in the beam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.source`

|  |  |
|---|---|
| Purpose | Made by sizing or received ready |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.sizing_output`

|  |  |
|---|---|
| Purpose | Entry that brought the beam in |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.length`

|  |  |
|---|---|
| Purpose | Tana length on the beam, in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.status`

|  |  |
|---|---|
| Purpose | Where the beam is: in store, on loom or finished |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.meters_left`

|  |  |
|---|---|
| Purpose | Tana still on the beam, in meters |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Beam Length − meters woven × (1 + Tana Crimp) |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.expected_cloth`

|  |  |
|---|---|
| Purpose | Cloth the remaining tana should give |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Tana left ÷ (1 + Tana Crimp) |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_stock.beam_cost`

|  |  |
|---|---|
| Purpose | Cost of the beam |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | From the monthly cost sheet |
| Used in | — |
| Database mapping | Needs Verification |

### 6.4 Cloth Stock

**Navigation path:** Inventory → Cloth Stock · **Status:** In Progress

#### 1. Business Purpose
All finished-side stock: grey cloth, printed cloth, packed goods, fents (rags and remnants), and one table that
shows where each quality is.

#### 2. UI Overview
![Grey by quality](screenshots/inv_grey_cloth_stock.png)
![Printed](screenshots/inv_grey_cloth_stock_printed.png)
![Packed](screenshots/inv_grey_cloth_stock_packed.png)
![Fents](screenshots/inv_grey_cloth_stock_fents.png)
![Where-Is](screenshots/inv_grey_cloth_stock_where_is.png)

#### 3. Field-by-Field Explanation
Owner, Quality, Up to (date).

#### 4. Buttons and Actions
| Action | Result |
|---|---|
| Tabs | Grey, Printed, Packed, Fents, Where-Is |
| Double click a By Quality or Where-Is row | Movement History for that quality |
| Click a than (By Item) | Than Detail View |
| Columns / Excel / PDF / Print / Search | Act on the list shown |

#### 5. Step-by-Step Workflow
**What you are trying to do:** answer a buyer ("how many meters of A grade are free?") or trace a client's cloth.

**Before you start:** grey cloth comes from Doffing or Opening Stock; printed and packed goods from Processing.

**Grey cloth**
1. Open **Inventory > Cloth Stock**. The **Grey** tab opens on **By Quality**: one row per quality, grade and
   owner, with the number of thans and total meters.
2. Double click a row to see its movements.
3. Open **By Item** for one row per than: meters as made, loom, beam, doffing date, days in stock and status.
4. Click a than to open its Detail View.

**Printed, Packed, Fents** (only when Processing is on)
1. Each tab has **By Quality** (lots, quantity, unit) and **By Item** (one row per processed lot, with source,
   date made, days and status).

**Where-Is**
1. One row per quality and owner. Columns follow the journey: *Grey in Factory*, *Grey at Printers*, *Printed in
   Factory*, *Printed at Packers*, *Packed (pcs)*, *Fents*, *Sold Awaiting Dispatch*.
2. Example use: a client asks where their cloth is. Choose the client in **Owner** and read one row.

**Filters:** Owner, Quality, Up to.

**Calculation** [S]: By Quality adds meters of movements at Grey cloth; the than count includes only thans with
meters left.

**Practical example** [R]: after re-grading one than to B, the screen showed grade A: 5 thans, 376 m; grade B: 1
than, 100 m; total 476 m.

**Than status** [S]: *In stock*, *Returned*, *At processor*, *Sold*, *Delivered*, *Adjusted out*. See section 14
before trusting "Adjusted out".

**Saved data:** nothing is saved. Sales, Processing and Job Work Delivery take from these balances.

**Exceptions:** *Value* is empty for grey cloth: than cost is expected from the Cost Sheet [S].

#### 6. Business Logic
`stock.grey_cloth_by_quality`, `stock.grey_cloth_by_than` with `than_status`; `cloth.by_quality`, `cloth.by_item`,
`cloth.where_is` for processed stages.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| By Quality meters | Sum of Grey cloth movements per quality, grade, owner |
| Than count | Only thans with meters left |
| Where-Is columns | Balance of each processing stage per quality and owner |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Choose tab and filter | Owner, Quality, Up to |
| 2. Read | `stock.py` and `cloth.py` read thans, lots and movements |
| 3. Show | Tables; double click opens history; no write |

#### 9. Technical Mapping
`stock_page.CLOTH_BY_QUALITY`, `CLOTH_BY_THAN`, `PRINTED_VIEWS`, `PACKED_VIEWS`, `FENT_VIEWS`, `WHERE_IS`;
`services/inventory/stock.py`, `services/inventory/cloth.py`. One permission for all tabs:
`inventory.grey_cloth_stock`.

#### 10. Module Dependencies
Doffing, Than Tools, Processing (all entries), Sales Invoice, Sales Return, Dispatch Gatepass, Job Work Delivery,
Stock Adjustment, Opening Stock.

#### 11. Error Handling
Read only. With the Processing feature off, the Printed, Packed and Fents tabs are not shown [S].

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Processed, split or fent than | Shows Adjusted out (F4) | [R] |
| Sold waste | Row with blank quality in Where-Is (F5) | [R] |
| Processing off | Only grey views | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py`, `test_inventory_pages.py`, `test_stock_movements.py` passed [R].

#### 14. Known Issues
**F4 [R][S]:** a than sent for processing and received (TH-0001), a than that was split (TH-0007) and a than
marked as fent (TH-0008) all show status **Adjusted out**. No adjustment was made to them. The status code only
looks for sale, delivery and adjustment movements and uses "Adjusted out" when it finds none.

**F5 [R][U]:** after 1 Pound of waste was sold and not yet dispatched, **Where-Is** showed a row with an empty
quality, and the *Sold Awaiting Dispatch* total was 1.00, which is waste in Pounds inside a cloth table.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new movement that takes cloth | `than_status`, or the than shows Adjusted out |
| Grades | By Quality grouping, sales pickers |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** By Item tabs for processed lots and Where-Is for client cloth on screen; statuses Sold and Delivered; large lists.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

#### Tab: Grey

![Cloth Stock Grey](screenshots/inventory_grey_cloth_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `grey_cloth_stock.quality`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grade`

|  |  |
|---|---|
| Purpose | Quality grade of the cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.thans`

|  |  |
|---|---|
| Purpose | Number of thans in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.meters`

|  |  |
|---|---|
| Purpose | Meters in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.value`

|  |  |
|---|---|
| Purpose | Value of this cloth |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | From the monthly cost sheet |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.than_no`

|  |  |
|---|---|
| Purpose | Roll of grey cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.loom_no`

|  |  |
|---|---|
| Purpose | Number of the loom |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.beam_no`

|  |  |
|---|---|
| Purpose | Roller holding sized tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.doffed_on`

|  |  |
|---|---|
| Purpose | Date the than was cut from the loom |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.days`

|  |  |
|---|---|
| Purpose | Days it has been in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.status`

|  |  |
|---|---|
| Purpose | Whether the than is still in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.design`

|  |  |
|---|---|
| Purpose | Printed design |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.lots`

|  |  |
|---|---|
| Purpose | Number of lots |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.quantity`

|  |  |
|---|---|
| Purpose | Quantity in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.unit`

|  |  |
|---|---|
| Purpose | Meters, pieces or packs |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.item_no`

|  |  |
|---|---|
| Purpose | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.source`

|  |  |
|---|---|
| Purpose | Entry that made it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.made_on`

|  |  |
|---|---|
| Purpose | Date it was made |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grey`

|  |  |
|---|---|
| Purpose | Grey cloth in the factory |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grey_out`

|  |  |
|---|---|
| Purpose | Grey cloth at printers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.printed`

|  |  |
|---|---|
| Purpose | Printed cloth in the factory |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.printed_out`

|  |  |
|---|---|
| Purpose | Printed cloth at packers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.packed`

|  |  |
|---|---|
| Purpose | Packed pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.fents`

|  |  |
|---|---|
| Purpose | Short lengths in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.sold`

|  |  |
|---|---|
| Purpose | Sold, not yet dispatched |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### Tab: Printed

![Cloth Stock Printed](screenshots/inventory_grey_cloth_stock_1.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Packed

![Cloth Stock Packed](screenshots/inventory_grey_cloth_stock_2.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Fents

![Cloth Stock Fents](screenshots/inventory_grey_cloth_stock_3.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Where-Is

![Cloth Stock Where-Is](screenshots/inventory_grey_cloth_stock_4.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

### 6.5 Waste Stock and Waste Disposal

**Navigation path:** Inventory → Waste Stock and Waste Disposal · **Status:** In Progress

#### 1. Business Purpose
Waste yarn and cloth has weight and value. This screen shows how much waste is held, and records what happens to
it: sold, used again, given away, returned to the client, or written off.

#### 2. UI Overview
![Waste Stock](screenshots/inv_waste.png)
![Disposal](screenshots/inv_waste_disposal.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Waste Type | Dropdown | Required |
| Owner | Dropdown | Default Own |
| Quantity (Pounds) | Manual | Greater than 0, not above stock |
| Action | Dropdown | Default Write off |
| Receiver or Buyer | Dropdown | Required for Sell, Give away, Return to client (set from the owner) |
| Rate per Pound (Sell) | Manual | Required and above 0 for Sell |
| Reuse into Lot | Dropdown | Required for Reuse; own Bana lot |
| Reason | Manual | Required for Give away and Write off |
| Notes | Manual | Optional |

#### 4. Buttons and Actions
Save, New, Cancel entry, Columns, Excel, PDF, Print, Search, From, To, Party, Status [U].

#### 5. Step-by-Step Workflow
**Where waste comes from:** Sizing, Daily Production (bana waste), finished beams (beam ends), processing loss,
than cuts, Opening Stock. You do not type waste in on this screen.

**A. Check the waste (tab Waste Stock)**
Six rows, one per source: Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag. Columns:
*Received Pounds*, *Sold Pounds*, *Disposed Pounds*, *Adjusted*, *Balance Pounds*. Filters: Owner, Up to. Double click a row to
see waste movements (all sources) [S].

**B. Dispose of waste (tab Disposal)**

*What you are trying to do:* take a weight of one waste type out of stock and record why.

*Before you start:* know the waste type, whose waste it is, the weight, and for a sale the buyer and the rate.

1. **Date** — the day the waste left. Starts as today.
2. **Waste Type** — one of the six sources. Required, because each source has its own balance.
3. **Owner** — Own, or a client. A client's waste is not ours: it can only be returned or written off.
4. **Quantity (Pounds)** — not more than that owner's stock of that type.
5. **Action** — decides what else is asked:

| Action | Also needed | What happens on Save |
|---|---|---|
| Write off | Reason | Waste goes down. Nothing else |
| Sell | Receiver or Buyer, Rate per Pound | An **Other Sale** is made with this entry; it moves the stock and raises the bill |
| Reuse | Reuse into Lot (an own Bana lot) | Waste goes down; the Bana lot goes up by the same weight |
| Give away | Receiver or Buyer, Reason | Waste goes down |
| Return to client | Owner = that client | Client waste goes down; the client is the receiver |

6. **Notes** — free text.
7. Press **Save**. **New** clears the form for the next entry. On a saved entry, type **Reason for change** before
   saving an edit, or use **Cancel entry**.

**Add line:** there are no lines; one entry is one waste type.

**Where the data goes:** the entry gets a number (WD-001). Movements are written from the oldest waste of that type
first, so each keeps the lot or beam it came from [S]. A sale also writes the Other Sale, its bill and the party
ledger; the cloth-side "Sold awaiting dispatch" holds the weight until a Dispatch Gatepass.

**Practical examples** [R] (13.19 Pounds of sizing waste in stock):
- Write off 5 Pounds, reason "Spoiled" → WD-001, waste −5.
- Reuse 5 Pounds into lot B-032 → WD-002, waste −5, Bana store +5.
- Sell 1 Pound at 40 → WD-003, Other Sale OS-001, bill 40.00, waste −1, sold awaiting dispatch +1.
- Give away 1 Pound, "Charity" → WD-004, waste −1.

**Cancel** [R]: cancelling the reuse entry and the sale entry was accepted; cancel reverses the movements.

**Exceptions** [R]: more than in stock: *"Pounds: only 13.19 Pounds of this waste are in stock"*. Write off without a
reason: *"disposal_reason: required"*.

**When Waste tracking is off** (Feature Control): new waste is written off at once by the entry that made it [S].

#### 6. Business Logic
The **Waste Sale** entry of the older version is switched off (*"Waste Sale is switched off in Feature Control"*
[R]); saved ones stay readable. Selling is now done by Sell here, or in Other Sales.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Balance per source and owner | Sum of waste movements |
| Order of consumption | Oldest waste of the type first |
| Sale amount | Pounds × rate per Pound |
| Quantity check | `lbs: only <n> lbs of this waste are in stock` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `waste_disposal` | `private.doc_waste_disposal` `supabase/migrations/20270166000000_waste_disposal.sql:20` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["waste_disposal"]`, `WasteDisposalPage`; `services/ops/waste.py` (`WasteDisposal`, `write_off_new`);
`DocumentService._sell_waste`; server `private.doc_waste_disposal`. Permission `inventory.waste`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `waste_disposal` | Date | `date` | - | Confirmed from source |
| `waste_disposal` | Waste Type | `waste_source` | - | Confirmed from source |
| `waste_disposal` | Owner | `owner` | - | Confirmed from source |
| `waste_disposal` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `waste_disposal` | Action | `action` | - | Confirmed from source |
| `waste_disposal` | Receiver or Buyer | `party_id` | - | Confirmed from source |
| `waste_disposal` | Rate per Pound (Sell) | `rate` | - | Confirmed from source |
| `waste_disposal` | Reuse into Lot | `reuse_lot_id` | - | Confirmed from source |
| `waste_disposal` | Reason | `disposal_reason` | - | Confirmed from source |
| `waste_disposal` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies
Sell needs the Other Sales feature and the right to add Other Sales. If the buyer is over the credit limit, the
entry asks you to make the sale in Other Sales [S]. Reuse changes Yarn Stock.

#### 11. Error Handling
| Message | Cause |
|---|---|
| only … Pounds of this waste are in stock | Weight above the balance of that type and owner |
| disposal_reason: required | Write off or Give away without reason |
| a client's waste can only be returned or written off | Sell, Reuse or Give away with a client owner |
| choose whose waste goes back | Return to client with owner Own |
| choose a bana lot of our own | Reuse into a wrong lot |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Client's waste | Only return or write off | [S] |
| Sold through Sell | Not counted in Sold Pounds (F2) | [R] |
| Waste tracking off | New waste written off by its own entry | [S] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
**F2 [R][S]:** waste sold through Sell is not counted in *Sold Pounds*, which counts only the old Waste Sale entry.
After selling 1 Pound, sizing showed Received 12.19 (real 13.19), Sold 0.00, Disposed 11.00, Balance 1.19. The
balance is right; the first two columns are not.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new waste source | Six rows of Waste Stock, form list, adjustment list (three types today) |
| Sell path | Other Sales, bills, gatepass, Sold Pounds column |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Client waste return at runtime; server upload of a Sell entry; credit-limit message; printing.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

#### Tab: Waste Stock

![Waste Stock and Waste Disposal Waste Stock](screenshots/inventory_waste_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Disposal

![Waste Stock and Waste Disposal Disposal](screenshots/inventory_waste_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | waste_source |
| 9 | owner |
| 10 | lbs |
| 11 | action |
| 12 | party_id |
| 13 | rate |
| 14 | reuse_lot_id |
| 15 | disposal_reason |
| 16 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `waste_disposal.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_disposal.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_disposal.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_disposal.waste_source`

|  |  |
|---|---|
| Purpose | Kind of waste |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['waste_source']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.owner`

|  |  |
|---|---|
| Purpose | Our waste or a client's |
| Input type | ref |
| Source | Needs Verification (list: waste_owners) |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.lbs`

|  |  |
|---|---|
| Purpose | Weight disposed of |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lbs']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.action`

|  |  |
|---|---|
| Purpose | What is done with it |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Write off, Sell, Reuse, Give away, Return to client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['action']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.party_id`

|  |  |
|---|---|
| Purpose | Who receives it |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.rate`

|  |  |
|---|---|
| Purpose | Price per Pound when the waste is sold |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.reuse_lot_id`

|  |  |
|---|---|
| Purpose | Bana lot it goes into |
| Input type | ref |
| Source | Needs Verification (list: own_bana_lots) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['reuse_lot_id']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.disposal_reason`

|  |  |
|---|---|
| Purpose | Why |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['disposal_reason']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.notes`

|  |  |
|---|---|
| Purpose | Any note about this entry |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `waste_disposal` (Inferred) |

### 6.6 Than Tools

**Navigation path:** Inventory → Than Tools · **Status:** In Progress

#### 1. Business Purpose
After doffing, a than may need a new grade, may have to be cut into pieces, or may be so damaged that it becomes a
fent (rag). Than Tools records this so that stock, grade and history stay true.

#### 2. UI Overview
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the than |
| Tool | Dropdown | Default Regrade |
| Than | Dropdown | Required, in stock |
| New Grade (regrade) | Dropdown (grade list) | Required for Regrade |
| Cut Loss (split) | Manual | Default 0 |
| Reason | Manual | Required |
| Piece Meters (split) | Grid | Two or more, each above 0 |

Shown, not typed: Meters, Grade Before.

#### 4. Buttons and Actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
**What you are trying to do:** change one than that is in our grey cloth stock.

**Before you start:** the than number, the reason, and for a split the measured length of each piece and the
length lost in cutting.

1. **Date** — not before the than was made.
2. **Tool** — Regrade, Split, or Mark as Fent / Rag.
3. **Than** — the list offers thans in stock. A than already sent out cannot be changed.
4. **Reason** — required for every tool, because the grade and length affect the price.

**Regrade**
5. **New Grade** — different from the present grade.
6. **Save.** The meters go out of the old grade and into the new grade. If contract pay is on, and you may see pay,
   the difference between the two grade rates is added to or taken from each weaver's earnings, at the rates of the
   doffing date [S].

**Split**
5. Press **Add line** once for each piece and type its meters in *Piece Meters (split)*. **Remove line** takes a
   wrong row out. The total under the grid adds the rows.
6. **Cut Loss** — meters destroyed by cutting; 0 if none.
7. Pieces + cut loss must equal the than's meters exactly.
8. **Save.** The old than goes out; new thans are created, named *TH-0007-1*, *TH-0007-2*, with the same quality,
   grade, loom, beam and doffing date. Cost per meter is carried to each piece.

**Mark as Fent / Rag**
5. **Save.** All remaining meters leave grey cloth and become a fent lot *TH-0008-F* with grade "Fent".

**Saved data:** entry number TT-001 and so on. New pieces appear in Cloth Stock and can be processed, sold or
adjusted.

**Practical examples** [R]:
- Regrade TH-0006 (100 m) from A to B, "Reed mark" → −100 A, +100 B.
- Split TH-0007 (100 m) into 60 and 38 with cut loss 2, "Hole" → −100, +60, +38. The 2 m leave stock.
- Fent TH-0008 → grey cloth −100, fents +100.

**Exceptions** [R]
- *"pieces: pieces and cut loss must add up to 100.00 m"*
- *"pieces: a split makes two or more pieces"*
- *"new_grade: is the grade it already has"*
- *"than_id: TH-0001 is not in stock"*
- Cancelling a split whose piece was used later: *"cannot change: already used by TT-004"*. Cancel the later entry
  first.

Cancelling a regrade and a fent that were not used was accepted [R].

#### 6. Business Logic
One stock movement source type per tool: `regrade` or `split` (fent posts as `regrade`, so History shows
"Regrade" for a fent [R]). A split piece has no weaver shares of its own, so a later regrade of a piece changes no
earnings.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Split sum | Pieces + cut loss = meters in stock |
| Piece cost | Than cost per meter × piece meters |
| Regrade pay | New grade pay − old grade pay, at doffing date rates |
| Checks | `choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `than_tool` | `private.doc_than_tool` `supabase/migrations/20270167000000_than_tools.sql:93` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

#### 9. Technical Mapping
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `than_tool` | Date | `date` | - | Confirmed from source |
| `than_tool` | Tool | `tool` | - | Confirmed from source |
| `than_tool` | Than | `than_id` | - | Confirmed from source |
| `than_tool` | New Grade (regrade) | `new_grade` | `than.g`, `than.g` | Confirmed from source |
| `than_tool` | Cut Loss (split) | `cut_loss` | - | Confirmed from source |
| `than_tool` | Reason | `tool_reason` | - | Confirmed from source |
| `than_tool` | Piece Meters (split) (line) | `meters` | `than.meters` | Confirmed from source |

#### 10. Module Dependencies
Doffing (makes thans), Contract pay, Cloth Stock, Processing, Sales. Once a piece is used elsewhere, the split is
locked.

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Than partly sent out | Only meters still in stock are acted on | [S] |
| Regrade of a split piece | No earnings change: it has no shares | [S] |
| Piece used later | Split cannot be cancelled | [R] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
**F4 [R]:** the old than of a split or fent shows status "Adjusted out" in Cloth Stock.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| Piece numbering | Labels, sales pickers, history |
| Grade pay rules | Contract Rate Card, Worker Ledger |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Earning amounts on regrade with contract pay, on screen; printing labels for pieces; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Than Tools ](screenshots/inventory_than_tools_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | tool |
| 11 | than_id |
| 12 | new_grade |
| 13 | cut_loss |
| 14 | tool_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `than_tool.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `than_tool.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `than_tool` (Inferred) |

##### `than_tool.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `than_tool.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `than_tool.tool`

|  |  |
|---|---|
| Purpose | Regrade, split or mark as fent |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Regrade, Split, Mark as Fent / Rag |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['tool']`, doc_type `than_tool` (Inferred) |

##### `than_tool.than_id`

|  |  |
|---|---|
| Purpose | Than in stock |
| Input type | ref |
| Source | Needs Verification (list: stock_thans) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['than_id']`, doc_type `than_tool` (Inferred) |

##### `than_tool.new_grade`

|  |  |
|---|---|
| Purpose | Grade after re-inspection |
| Input type | ref |
| Source | Needs Verification (list: list:grade) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | A, B, Rag, Fent |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['new_grade']`, doc_type `than_tool` (Inferred) |

##### `than_tool.meters`

|  |  |
|---|---|
| Purpose | Meters on the than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `than_tool.cut_loss`

|  |  |
|---|---|
| Purpose | Meters lost in cutting |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cut_loss']`, doc_type `than_tool` (Inferred) |

##### `than_tool.tool_reason`

|  |  |
|---|---|
| Purpose | Why |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['tool_reason']`, doc_type `than_tool` (Inferred) |

##### `than_tool.than_no`

|  |  |
|---|---|
| Purpose | Than number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `than_tool.old_grade`

|  |  |
|---|---|
| Purpose | Grade before |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 6.7 Yarn Use Change

**Navigation path:** Inventory → Yarn Use Change · **Status:** In Progress

#### 1. Business Purpose
A lot is bought as warp (Tana) or weft (Bana). Sometimes a factory must use some of it for the other purpose. This
entry moves the weight between the two stores and keeps the lot's identity and owner.

#### 2. UI Overview
![Yarn Use Change](screenshots/inv_yarn_use_change.png)
![Saved entry](screenshots/inv_yarn_use_change_entry.png)
![Detail View](screenshots/inv_yarn_use_change_detail.png)
![Dropdown](screenshots/inv_yarn_use_change_dropdown.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Lot | Dropdown | Required |
| Move to | Dropdown | Default Tana store |
| Quantity (Pounds) | Manual | Above 0, not above the "from" store |
| Reason | Manual | Required |

#### 4. Buttons and Actions
Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
**What you are trying to do:** make some yarn of a lot available to the other store.

**Before you start:** the lot number, the weight and the reason.

1. **Date.**
2. **Lot** — choose the lot.
3. **Move to** — Tana store or Bana store. The "from" store is the other one, so it is not asked.
4. **Quantity (Pounds)** — not more than the lot has in the "from" store.
5. **Reason** — required, because warp and weft yarn are not always interchangeable.
6. **Save.**

**After saving:** number YU-001; two movements: minus in the old store, plus in the new one. The lot can now be
chosen wherever the new store's lots are used (for example, a Bana lot moved to Tana can be sent to sizing) [S].
The *Use Change* column of Yarn Stock shows the net effect on the two stores together.

**Practical example** [R]: move 20 Pounds of B-032 to Tana, "Short of warp" → Bana store −20, Tana store +20.

**Exceptions** [R]
- *"change_reason: required"*
- *"Pounds: only 295.00 Pounds of this lot are in the Bana store"*

**Edit or cancel:** open the entry; give a reason; Save, or Cancel entry. Cancel of an unused move was accepted
[R]. When the moved yarn was already used, the app is expected to refuse [NV].

**Add line:** none; one lot per entry.

#### 6. Business Logic
Owner and owner party are taken from the lot, so client yarn stays the client's. The entry also marks the lot as
usable in the new store (`used_as`).

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Limit | Not above the lot's balance in the from store |
| From store | Always the other one than Move to |
| Checks | `change_reason: required`; `lbs: only <n> lbs of this lot are in the <use> store` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `use_change` | `private.doc_use_change` `supabase/migrations/20270167000000_than_tools.sql:54` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["use_change"]`, `UseChangePage`; `services/ops/than_tools.py` (`UseChange`); server
`private.doc_use_change`. Permission `inventory.yarn_use_change`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `use_change` | Date | `date` | - | Confirmed from source |
| `use_change` | Lot | `lot_id` | - | Confirmed from source |
| `use_change` | Move to | `to_use` | - | Confirmed from source |
| `use_change` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `use_change` | Reason | `change_reason` | - | Confirmed from source |

#### 10. Module Dependencies
Yarn Stock, Sizing Input, Daily Production, Bana Issue, Waste reuse, Stock Adjustment.

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Client lot | Stays the client's | [S] |
| Moved yarn already used | Cancel expected to be refused | [NV] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py` passed [R].

#### 14. Known Issues
None.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| Lot use rules (`used_as`) | Sizing lot list, bana lot list, waste reuse, adjustment |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Cancel after the moved yarn was used; client lot; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Yarn Use Change ](screenshots/inventory_yarn_use_change_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | lot_id |
| 9 | to_use |
| 10 | lbs |
| 11 | change_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `use_change.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `use_change.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `use_change` (Inferred) |

##### `use_change.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `use_change.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `use_change.lot_id`

|  |  |
|---|---|
| Purpose | Yarn lot |
| Input type | ref |
| Source | Needs Verification (list: all_lots) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lot_id']`, doc_type `use_change` (Inferred) |

##### `use_change.to_use`

|  |  |
|---|---|
| Purpose | Store it goes to |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Tana store, Bana store |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['to_use']`, doc_type `use_change` (Inferred) |

##### `use_change.lbs`

|  |  |
|---|---|
| Purpose | Weight moved |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lbs']`, doc_type `use_change` (Inferred) |

##### `use_change.change_reason`

|  |  |
|---|---|
| Purpose | Why |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['change_reason']`, doc_type `use_change` (Inferred) |

##### `use_change.from_use`

|  |  |
|---|---|
| Purpose | Store it comes from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 6.8 Stock Adjustment

**Navigation path:** Inventory → Stock Adjustment · **Status:** In Progress

#### 1. Business Purpose
When a physical count differs from the book, the Owner corrects the book and records why.

#### 2. UI Overview
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | According to the place |
| Counted Quantity | Manual | Must differ from system |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 4. Buttons and Actions
Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
**What you are trying to do:** make the book equal to what you counted, without hiding the difference.

**Before you start:** count or weigh the item. Know the reason. Make sure all entries of the day are saved first,
or the difference will include them.

1. **Date.**
2. **Stock Place** — Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, or At processor. The form
   then asks only for the item of that place:

| Place | Item asked |
|---|---|
| Tana or Bana store | Lot |
| Grey cloth | Than |
| Waste | Waste Source (Sizing, Bana, Beam ends) |
| Printed, Packed, Fents | Printed / Packed / Fent Lot |
| At processor | Processing Issue, and the Than / Lot Sent |

3. **Counted Quantity** — what you found. Type the total, **not** the difference.
4. The form shows **System Quantity** and **Difference** = counted − system. Check them before saving.
5. **Reason** — required.
6. **Save.** Number ADJ-001. One movement of the difference is written. For waste shortage, the oldest waste is
   reduced first.

**After saving:** every stock view includes the difference; Movement History shows source "Adjustment". No money,
bill or ledger entry is made [S].

**Practical examples** [R]
- Bana lot B-032, system 275, counted 273, "Year-end count" → difference −2.
- Than TH-0009, system 100 m, counted 98, "Re-measured" → difference −2 m.

**Exceptions** [R]
- *"adjust_reason: required"*
- *"counted: is the same as the system quantity; nothing to adjust"*
- *"lot_id: is not a lot of this store"*
- Manager: *"Your role cannot add Stock Adjustment"*

**Edit: read this first (F1).** Opening a saved adjustment shows System Quantity and Difference calculated against
**today's** stock, not the values saved. Saving the edit posts the new difference. Example [R]: ADJ-001 was saved
with difference −2. Later 5 Pounds were reused into the lot. Editing only the wording of the reason saved
system 280, difference −7, and the balance went to 273: the later 5 Pounds were removed by the edit. To correct an old
count, make a **new** adjustment instead of editing.

**Cancel** reverses the adjustment; accepted at runtime [R].

#### 6. Business Logic
System quantity is the balance of exactly that item at that place for its owner. The owner of the item is kept.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Difference | Counted − system quantity |
| System quantity | Balance of that item, place and owner, calculated at save time |
| Waste shortage | Taken from the oldest waste first |
| Checks | `adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `stock_adjustment` | `private.doc_stock_adjustment` `supabase/migrations/20270168000000_adjust_places.sql:10` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `stock_adjustment` | Date | `date` | - | Confirmed from source |
| `stock_adjustment` | Stock Place | `place` | - | Confirmed from source |
| `stock_adjustment` | Lot | `lot_id` | - | Confirmed from source |
| `stock_adjustment` | Than | `than_id` | - | Confirmed from source |
| `stock_adjustment` | Waste Source | `waste_source` | - | Confirmed from source |
| `stock_adjustment` | Printed / Packed / Fent Lot | `processed_lot_id` | - | Confirmed from source |
| `stock_adjustment` | Processing Issue | `issue_id` | - | Confirmed from source |
| `stock_adjustment` | Than / Lot Sent | `item_id` | - | Confirmed from source |
| `stock_adjustment` | Counted Quantity | `counted` | - | Confirmed from source |
| `stock_adjustment` | Reason | `adjust_reason` | - | Confirmed from source |

#### 10. Module Dependencies
All stock views, sales availability, processor statements (place At processor).

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Editing an old entry | Difference is recalculated against today (F1, PD-99) | [R] |
| Not the Owner | Refused | [R] |
| Counted equals system | Refused | [R] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` passed [R]. No test covers an edit after
later movements.

#### 14. Known Issues
**F1 [R]**, recorded as open question PD-99. Whether an edit should keep the original difference is a business
decision. [NV]

**Defect P1: internal ID shown instead of a processed lot number**

| Item | Detail |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot number, for example PL-0001. |
| Steps to reproduce | 1. Stock Adjustment: Stock Place Printed, choose a lot, enter a counted quantity and reason, save. 2. Click the entry. |
| Affected views | Stock Adjustment Detail View of a printed, packed or fent lot: Summary. |
| User impact | The user cannot read which lot was adjusted. No readable lot number row was found. Print / PDF: not checked. |
| Technical cause | `services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`). |
| Source evidence | `_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in `migrations/0055_opening_stock.sql`. |
| Database relationship | The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to `processed_lot.id`; the number is `processed_lot.lot_no`. |
| Code change required | Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file was changed. The line-tab key names would remain. |
| Verification status | [R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S] |

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new stock place | Place list, system-quantity filters, server function |
| Edit behaviour | Needs a business decision first (PD-99) |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** At processor, printed, packed, fents and waste adjustments on screen; server behaviour on the same edit; server
upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Stock Adjustment ](screenshots/inventory_stock_adjustment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | place |
| 9 | lot_id |
| 10 | counted |
| 11 | adjust_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `stock_adjustment.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.place`

|  |  |
|---|---|
| Purpose | Store or stage where the stock was counted |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | tana_store |
| Editable | Needs Verification |
| Options | Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, At processor |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['place']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.lot_id`

|  |  |
|---|---|
| Purpose | One batch of yarn from one bill |
| Input type | ref |
| Source | Needs Verification (list: all_lots) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lot_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.than_id`

|  |  |
|---|---|
| Purpose | Roll of grey cloth |
| Input type | ref |
| Source | Needs Verification (list: all_thans) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['than_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.waste_source`

|  |  |
|---|---|
| Purpose | Kind of waste counted |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['waste_source']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.processed_lot_id`

|  |  |
|---|---|
| Purpose | Printed, packed or fent lot |
| Input type | ref |
| Source | Needs Verification (list: processed_lots) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['processed_lot_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.issue_id`

|  |  |
|---|---|
| Purpose | Issue the cloth is out on |
| Input type | ref |
| Source | Needs Verification (list: open_issues) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['issue_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.item_id`

|  |  |
|---|---|
| Purpose | Than or lot on that issue |
| Input type | ref |
| Source | Needs Verification (list: issue_items) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['item_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.counted`

|  |  |
|---|---|
| Purpose | Quantity found by counting |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['counted']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.adjust_reason`

|  |  |
|---|---|
| Purpose | Why the count differs |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['adjust_reason']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.system`

|  |  |
|---|---|
| Purpose | Quantity the app shows now |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of stock movements |
| Used in | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.difference`

|  |  |
|---|---|
| Purpose | Gain or loss to be posted |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Counted − System |
| Used in | — |
| Database mapping | Needs Verification |

### 6.9 Opening Stock

**Navigation path:** Inventory → Opening Stock · **Status:** In Progress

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

#### Tab: 1. Yarn

![Opening Stock 1. Yarn](screenshots/inventory_opening_stock_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `opening_yarn.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_yarn.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_yarn.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_yarn.owner`

|  |  |
|---|---|
| Purpose | Own stock or a client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.party_id`

|  |  |
|---|---|
| Purpose | The client, for their stock |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.use`

|  |  |
|---|---|
| Purpose | Tana or Bana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `use` (Inferred) |

##### `opening_yarn.lot_no`

|  |  |
|---|---|
| Purpose | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `opening_yarn.yarn_type`

|  |  |
|---|---|
| Purpose | Yarn type |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `yarn_type` (Inferred) |

##### `opening_yarn.count`

|  |  |
|---|---|
| Purpose | Yarn count |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `count` (Inferred) |

##### `opening_yarn.total_lbs`

|  |  |
|---|---|
| Purpose | Weight in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `total_lbs` (Inferred) |

##### `opening_yarn.cost_per_lb`

|  |  |
|---|---|
| Purpose | Cost of one Pound |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `cost_per_lb` (Inferred) |

#### Tab: 2. Beams

![Opening Stock 2. Beams](screenshots/inventory_opening_stock_1.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `opening_beams.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_beams.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_beams.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_beams.owner`

|  |  |
|---|---|
| Purpose | Own stock or a client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.party_id`

|  |  |
|---|---|
| Purpose | The client, for their stock |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.beam_no`

|  |  |
|---|---|
| Purpose | Beam number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `opening_beams.ends`

|  |  |
|---|---|
| Purpose | Ends on the beam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `opening_beams.length`

|  |  |
|---|---|
| Purpose | Meters left on the beam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `opening_beams.weight`

|  |  |
|---|---|
| Purpose | Beam weight |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `opening_beams.count`

|  |  |
|---|---|
| Purpose | Yarn count |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `count` (Inferred) |

#### Tab: 3. Grey Cloth

![Opening Stock 3. Grey Cloth](screenshots/inventory_opening_stock_2.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `opening_than.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_than.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `opening_than` (Inferred) |

##### `opening_than.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_than.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_than.owner`

|  |  |
|---|---|
| Purpose | Own stock or a client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `opening_than` (Inferred) |

##### `opening_than.party_id`

|  |  |
|---|---|
| Purpose | The client, for their stock |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_than` (Inferred) |

##### `opening_than.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_than` (Inferred) |

##### `opening_than.than_no`

|  |  |
|---|---|
| Purpose | Than number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `than_no` (Inferred) |

##### `opening_than.meters`

|  |  |
|---|---|
| Purpose | Meters on the than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `opening_than.grade`

|  |  |
|---|---|
| Purpose | Grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `opening_than.cost_per_m`

|  |  |
|---|---|
| Purpose | Cost of one meter |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `cost_per_m` (Inferred) |

#### Tab: 3. Printed, Packed, Fents

![Opening Stock 3. Printed, Packed, Fents](screenshots/inventory_opening_stock_3.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |
| 13 | kind |
| 14 | piece_length_m |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `opening_lot.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_lot.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_lot.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_lot.owner`

|  |  |
|---|---|
| Purpose | Own stock or a client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.party_id`

|  |  |
|---|---|
| Purpose | The client, for their stock |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.kind`

|  |  |
|---|---|
| Purpose | Printed, packed or fent |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Printed, Packed, Fents |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['kind']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.piece_length_m`

|  |  |
|---|---|
| Purpose | Meters in one piece, for packed goods that may be opened later |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.lot_no`

|  |  |
|---|---|
| Purpose | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `opening_lot.quantity`

|  |  |
|---|---|
| Purpose | Quantity in stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `opening_lot.colour_way`

|  |  |
|---|---|
| Purpose | Colour way |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `colour_way` (Inferred) |

##### `opening_lot.grade`

|  |  |
|---|---|
| Purpose | Grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `opening_lot.cost_per_unit`

|  |  |
|---|---|
| Purpose | Cost of one unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `cost_per_unit` (Inferred) |

#### Tab: 4. Waste

![Opening Stock 4. Waste](screenshots/inventory_opening_stock_4.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | owner |
| 9 | party_id |
| 10 | waste_source |
| 11 | lbs |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `opening_waste.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_waste.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_waste.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `opening_waste.owner`

|  |  |
|---|---|
| Purpose | Own stock or a client's |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['owner']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.party_id`

|  |  |
|---|---|
| Purpose | The client, for their stock |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.waste_source`

|  |  |
|---|---|
| Purpose | Kind of waste |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['waste_source']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.lbs`

|  |  |
|---|---|
| Purpose | Weight in stock |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lbs']`, doc_type `opening_waste` (Inferred) |

#### Tab: 5. Parties and Bills

![Opening Stock 5. Parties and Bills](screenshots/inventory_opening_stock_5.png)

#### Tab: 6. Cash and Bank

![Opening Stock 6. Cash and Bank](screenshots/inventory_opening_stock_6.png)

#### Tab: 7. Workers

![Opening Stock 7. Workers](screenshots/inventory_opening_stock_7.png)

### 6.10 Stock Movement History

**Navigation path:** Inventory → Stock Movement History · **Status:** In Progress

#### 1. Business Purpose
The proof behind every stock figure: each plus and minus, when, where, by which entry and by whom.

#### 2. UI Overview
![Movement History](screenshots/inv_movement_history.png)

#### 3. Field-by-Field Explanation
Owner, Lot, Quality, Count, From, Up to.

#### 4. Buttons and Actions
Row click or Enter opens the source entry. Search, Columns, Excel, PDF, Print act on rows loaded on screen; whether
an export contains all filtered rows is [NV].

#### 5. Step-by-Step Workflow
**What you are trying to do:** explain a balance ("why is this lot 2 Pounds short?").

**Before you start:** know the lot, quality or date period.

1. Open **Inventory > Stock Movement History**. Newest movements are on top; the count of movements is shown.
2. Filter by **Owner**, **Lot**, **Quality**, **Count**, **From**, **Up to**. You may also arrive here by double
   clicking a tile or row in another stock view; that narrowing ends when you change a filter [S].
3. Read a row: *Date*, *Place*, *Lot / Beam / Than*, *Quality*, *Owner*, *+ / − Quantity*, *Unit*, *Source* (the
   kind of entry), *Reference No*, *User*.
4. Click a row to open the entry that made it. There you may edit or cancel it, if your role allows.
5. A reversal (from an edit or cancel) is shown with "(reversal)" after the source. Nothing is deleted.

**Practical example** [R]: after the opening entries, the newest rows were Waste +15 (OPN-005), Packed +20
(OPN-004), Grey cloth +80 (OPN-003), Beams ready +1 (OPN-002), Tana store +200 (OPN-001).

**Saved data:** nothing.

**Exceptions:** large histories load 500 rows at a time as you scroll [S].

#### 6. Business Logic
`stock.movements()` reads `stock_movement_live` ordered by date, then time, newest first. An edit appears as the
old movement reversed and the new one posted.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Order | Newest date and time first |
| + / − Quantity | The signed movement as posted |
| Reversal | An edit or cancel adds an opposite row |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count, From, Up to |
| 2. Read | `stock.movements()` reads `stock_movement_live`, 500 rows at a time |
| 3. Open source | A row click opens the entry that posted it |

#### 9. Technical Mapping
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Module Dependencies
Every stock posting. A new kind of entry needs a name in the `SOURCES` list, or its internal code is shown.

#### 11. Error Handling
Read only.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Fent entry | Listed as Regrade | [R] |
| Waste sale | Listed as Sale | [R] |
| User not synced | Identifier shown instead of name | [R] |

#### 13. Testing Scenarios
`tests/test_stock_movements.py` passed [R].

#### 14. Known Issues
A "Mark as Fent" entry is listed with source "Regrade" [R]. A waste sale is listed with source "Sale" [R].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new entry that posts stock | `SOURCES` list, or its code is shown |
| Movement columns | Every stock view and export |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Export of a very long filtered history; speed with large data; user names after server sync (a test user shows as
its identifier).

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |

![Stock Movement History ](screenshots/inventory_movement_history_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `movement_history.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.place`

|  |  |
|---|---|
| Purpose | Store or stage that changed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.item`

|  |  |
|---|---|
| Purpose | Lot, beam or than that moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.quality`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.owner`

|  |  |
|---|---|
| Purpose | Whose goods these are: our own or a job-work client's |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.quantity`

|  |  |
|---|---|
| Purpose | Plus came in, minus went out |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.unit`

|  |  |
|---|---|
| Purpose | Unit of the quantity |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.source`

|  |  |
|---|---|
| Purpose | Kind of entry that moved it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.reference`

|  |  |
|---|---|
| Purpose | Number of that entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `movement_history.user`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |


## 7. Sales

### 7.1 Sales Invoice

**Navigation path:** Sales → Sales Invoice · **Status:** Technical Verification Pending

![Sales Invoice ](screenshots/sales_invoice_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | delivery_address |
| 10 | discount |
| 11 | freight |
| 12 | other_charges |
| 13 | received_now |
| 14 | received_into |
| 15 | override_reason |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |
| Save, buyer collects now | Needs Verification | Needs Verification |

#### Fields

##### `sales_invoice.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.party_id`

|  |  |
|---|---|
| Purpose | Who buys |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.delivery_address`

|  |  |
|---|---|
| Purpose | Where the goods go |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['delivery_address']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.item`

|  |  |
|---|---|
| Purpose | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `sales_invoice.quantity`

|  |  |
|---|---|
| Purpose | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `sales_invoice.rate`

|  |  |
|---|---|
| Purpose | Price of one unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `rate` (Inferred) |

##### `sales_invoice.amount`

|  |  |
|---|---|
| Purpose | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `sales_invoice.subtotal`

|  |  |
|---|---|
| Purpose | Sum of the lines |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.discount`

|  |  |
|---|---|
| Purpose | Taken off the amount |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['discount']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.freight`

|  |  |
|---|---|
| Purpose | Freight charged |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['freight']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.other_charges`

|  |  |
|---|---|
| Purpose | Other charges |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['other_charges']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.tax`

|  |  |
|---|---|
| Purpose | Sales tax |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.total`

|  |  |
|---|---|
| Purpose | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.received_now`

|  |  |
|---|---|
| Purpose | Money received with this sale |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_now']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.received_into`

|  |  |
|---|---|
| Purpose | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_into']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.credit_days`

|  |  |
|---|---|
| Purpose | Days to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.due_date`

|  |  |
|---|---|
| Purpose | Pay by |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.override_reason`

|  |  |
|---|---|
| Purpose | Why the credit limit is passed |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['override_reason']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.cost_of_goods`

|  |  |
|---|---|
| Purpose | What the goods cost us |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.gross_profit`

|  |  |
|---|---|
| Purpose | Amount less discount and cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.cost_note`

|  |  |
|---|---|
| Purpose | Whether the cost is final or still provisional |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_invoice.vehicle_no`

|  |  |
|---|---|
| Purpose | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.driver_name`

|  |  |
|---|---|
| Purpose | Driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `sales_invoice` (Inferred) |

### 7.2 Dispatch Gatepass

**Navigation path:** Sales → Dispatch Gatepass · **Status:** Technical Verification Pending

#### Tab: Gatepass

![Dispatch Gatepass Gatepass](screenshots/sales_dispatch_gatepass_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | vehicle_no |
| 11 | driver_name |
| 12 | driver_phone |
| 13 | driver_cnic |
| 14 | transporter |
| 15 | bilty_no |
| 16 | packages |
| 17 | loaded_by |
| 18 | checked_by |
| 19 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `dispatch_gatepass.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.vehicle_no`

|  |  |
|---|---|
| Purpose | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_name`

|  |  |
|---|---|
| Purpose | Driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_phone`

|  |  |
|---|---|
| Purpose | Driver phone |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_phone']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_cnic`

|  |  |
|---|---|
| Purpose | Driver CNIC |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_cnic']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.transporter`

|  |  |
|---|---|
| Purpose | Transport company |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['transporter']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.bilty_no`

|  |  |
|---|---|
| Purpose | Bilty number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bilty_no']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.packages`

|  |  |
|---|---|
| Purpose | Number of packages |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['packages']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.loaded_by`

|  |  |
|---|---|
| Purpose | Who loaded |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loaded_by']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.checked_by`

|  |  |
|---|---|
| Purpose | Who checked |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['checked_by']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.item`

|  |  |
|---|---|
| Purpose | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `dispatch_gatepass.quantity`

|  |  |
|---|---|
| Purpose | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `dispatch_gatepass.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `dispatch_gatepass` (Inferred) |

#### Tab: Left Gate

![Dispatch Gatepass Left Gate](screenshots/sales_dispatch_gatepass_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | gatepass_id |
| 9 | left_time |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `gate_left.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `gate_left.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `gate_left` (Inferred) |

##### `gate_left.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `gate_left.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `gate_left.gatepass_id`

|  |  |
|---|---|
| Purpose | Gatepass that left |
| Input type | ref |
| Source | Needs Verification (list: open_gatepasses) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['gatepass_id']`, doc_type `gate_left` (Inferred) |

##### `gate_left.left_time`

|  |  |
|---|---|
| Purpose | Time the vehicle left |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['left_time']`, doc_type `gate_left` (Inferred) |

### 7.3 Gatepass Register

**Navigation path:** Sales → Gatepass Register · **Status:** Technical Verification Pending

![Gatepass Register ](screenshots/sales_gatepass_register_0.png)

| No | Screen |
|---|---|
| 1 | Not yet left the gate |
| 2 | Old gatepasses |
| 3 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Not yet left the gate | Needs Verification | Needs Verification |
| Old gatepasses | Needs Verification | Needs Verification |
| Print | Prints the list. | No |

### 7.4 Sales Return

**Navigation path:** Sales → Sales Return · **Status:** Technical Verification Pending

![Sales Return ](screenshots/sales_return_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | return_reason |
| 11 | settle |
| 12 | account_id |
| 13 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `sales_return.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `sales_return` (Inferred) |

##### `sales_return.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.return_reason`

|  |  |
|---|---|
| Purpose | Why it came back |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaving fault, Print fault, Short length, Wrong item, Other |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['return_reason']`, doc_type `sales_return` (Inferred) |

##### `sales_return.item`

|  |  |
|---|---|
| Purpose | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `sales_return.quantity`

|  |  |
|---|---|
| Purpose | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `sales_return.return_grade`

|  |  |
|---|---|
| Purpose | Grade as it came back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `return_grade` (Inferred) |

##### `sales_return.amount`

|  |  |
|---|---|
| Purpose | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.settle`

|  |  |
|---|---|
| Purpose | Keep as advance or pay back |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Keep as advance, Refund |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['settle']`, doc_type `sales_return` (Inferred) |

##### `sales_return.account_id`

|  |  |
|---|---|
| Purpose | Account the refund comes from |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `sales_return` (Inferred) |

##### `sales_return.invoice_no`

|  |  |
|---|---|
| Purpose | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.total`

|  |  |
|---|---|
| Purpose | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.refund`

|  |  |
|---|---|
| Purpose | Money paid back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `sales_return.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `sales_return` (Inferred) |

##### `sales_return.party_id`

|  |  |
|---|---|
| Purpose | Who buys |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 7.5 Job Work Delivery and Conversion Bill

**Navigation path:** Sales → Job Work Delivery and Conversion Bill · **Status:** Technical Verification Pending

![Job Work Delivery and Conversion Bill ](screenshots/sales_job_work_delivery_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | order_id |
| 11 | processing_charges |
| 12 | credit_days |
| 13 | vehicle_no |
| 14 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `job_work_delivery.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order this entry belongs to |
| Input type | ref |
| Source | Needs Verification (list: open_job_orders) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.party_id`

|  |  |
|---|---|
| Purpose | Client receiving the cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.than_id`

|  |  |
|---|---|
| Purpose | Than being delivered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `than_id` (Inferred) |

##### `job_work_delivery.meters`

|  |  |
|---|---|
| Purpose | Meters delivered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `job_work_delivery.ppi`

|  |  |
|---|---|
| Purpose | Picks per inch used for the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.picks`

|  |  |
|---|---|
| Purpose | Picks charged |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × PPI (× 1.0936 if the rate is per yard) |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.rate`

|  |  |
|---|---|
| Purpose | Weaving fee from the order |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.rate_basis`

|  |  |
|---|---|
| Purpose | Whether the fee is per pick or per meter |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.processing_charges`

|  |  |
|---|---|
| Purpose | Printing or packing charges added |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['processing_charges']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.tax`

|  |  |
|---|---|
| Purpose | Sales tax on the conversion bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.amount`

|  |  |
|---|---|
| Purpose | Conversion bill amount |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From meters and the order's rate, on the order's basis |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.credit_days`

|  |  |
|---|---|
| Purpose | Days the client has to pay |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['credit_days']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.due_date`

|  |  |
|---|---|
| Purpose | Last date to pay |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date plus credit days |
| Used in | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.gatepass_no`

|  |  |
|---|---|
| Purpose | Record of sold goods leaving the factory in a vehicle |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 7.6 Other Sales

**Navigation path:** Sales → Other Sales · **Status:** Technical Verification Pending

![Other Sales ](screenshots/sales_other_sales_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | delivery_address |
| 10 | discount |
| 11 | freight |
| 12 | other_charges |
| 13 | received_now |
| 14 | received_into |
| 15 | override_reason |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `other_sale.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `other_sale` (Inferred) |

##### `other_sale.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.party_id`

|  |  |
|---|---|
| Purpose | Who buys |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `other_sale` (Inferred) |

##### `other_sale.delivery_address`

|  |  |
|---|---|
| Purpose | Where the goods go |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['delivery_address']`, doc_type `other_sale` (Inferred) |

##### `other_sale.item`

|  |  |
|---|---|
| Purpose | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `other_sale.quantity`

|  |  |
|---|---|
| Purpose | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `other_sale.rate`

|  |  |
|---|---|
| Purpose | Price of one unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `rate` (Inferred) |

##### `other_sale.amount`

|  |  |
|---|---|
| Purpose | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `other_sale.subtotal`

|  |  |
|---|---|
| Purpose | Sum of the lines |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.discount`

|  |  |
|---|---|
| Purpose | Taken off the amount |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['discount']`, doc_type `other_sale` (Inferred) |

##### `other_sale.freight`

|  |  |
|---|---|
| Purpose | Freight charged |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['freight']`, doc_type `other_sale` (Inferred) |

##### `other_sale.other_charges`

|  |  |
|---|---|
| Purpose | Other charges |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['other_charges']`, doc_type `other_sale` (Inferred) |

##### `other_sale.tax`

|  |  |
|---|---|
| Purpose | Sales tax |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.total`

|  |  |
|---|---|
| Purpose | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.received_now`

|  |  |
|---|---|
| Purpose | Money received with this sale |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_now']`, doc_type `other_sale` (Inferred) |

##### `other_sale.received_into`

|  |  |
|---|---|
| Purpose | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_into']`, doc_type `other_sale` (Inferred) |

##### `other_sale.credit_days`

|  |  |
|---|---|
| Purpose | Days to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.due_date`

|  |  |
|---|---|
| Purpose | Pay by |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.override_reason`

|  |  |
|---|---|
| Purpose | Why the credit limit is passed |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['override_reason']`, doc_type `other_sale` (Inferred) |

##### `other_sale.cost_of_goods`

|  |  |
|---|---|
| Purpose | What the goods cost us |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.gross_profit`

|  |  |
|---|---|
| Purpose | Amount less discount and cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.cost_note`

|  |  |
|---|---|
| Purpose | Whether the cost is final or still provisional |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `other_sale.vehicle_no`

|  |  |
|---|---|
| Purpose | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `other_sale` (Inferred) |

##### `other_sale.driver_name`

|  |  |
|---|---|
| Purpose | Driver |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['driver_name']`, doc_type `other_sale` (Inferred) |

##### `other_sale.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `other_sale` (Inferred) |


## 8. Finance

### 8.1 Payables

**Navigation path:** Finance → Payables · **Status:** Technical Verification Pending

#### Tab: Payables

![Payables Payables](screenshots/finance_payables_0.png)

| No | Screen |
|---|---|
| 1 | Pay |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Pay | Needs Verification | Needs Verification |
| Print | Prints the list. | No |

#### Fields

##### `payables.bill_no`

|  |  |
|---|---|
| Purpose | Payable / receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.party_name`

|  |  |
|---|---|
| Purpose | Name of the party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.bill_date`

|  |  |
|---|---|
| Purpose | Date of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.due_date`

|  |  |
|---|---|
| Purpose | Last date to pay |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Bill date plus credit days |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.total`

|  |  |
|---|---|
| Purpose | Amount of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.paid`

|  |  |
|---|---|
| Purpose | Already paid on this bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.balance`

|  |  |
|---|---|
| Purpose | Still to pay |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Bill total − payments set against it |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.days_overdue`

|  |  |
|---|---|
| Purpose | Days past the due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payables.status`

|  |  |
|---|---|
| Purpose | Whether the bill is unpaid, partly paid or paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### Tab: Purchase Bills

![Payables Purchase Bills](screenshots/finance_payables_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | for_month |
| 9 | party_id |
| 10 | supplier_invoice_no |
| 11 | head_id |
| 12 | description |
| 13 | amount |
| 14 | credit_days |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `purchase_bill.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `purchase_bill.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `purchase_bill.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `purchase_bill.party_id`

|  |  |
|---|---|
| Purpose | Supplier of the bill |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.for_month`

|  |  |
|---|---|
| Purpose | Month whose cost this belongs to |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['for_month']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.supplier_invoice_no`

|  |  |
|---|---|
| Purpose | Supplier's own bill number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['supplier_invoice_no']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.head_id`

|  |  |
|---|---|
| Purpose | Expense head |
| Input type | ref |
| Source | Needs Verification (list: expense_heads) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Bad debts – workers, Bank charges, Electricity, Gas, Generator diesel, Loading / unloading labour, Office and stationery, Other, Packing material, Rent, Repairs and spare parts, Staff salaries, Starch / chemicals, Taxes and fees, Tea and mess, Telephone and internet, Transport and freight, Weaver wages |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['head_id']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.description`

|  |  |
|---|---|
| Purpose | What was bought |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['description']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.amount`

|  |  |
|---|---|
| Purpose | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.credit_days`

|  |  |
|---|---|
| Purpose | Days allowed to pay |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['credit_days']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.due_date`

|  |  |
|---|---|
| Purpose | Date plus credit days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 8.2 Payment Invoices

**Navigation path:** Finance → Payment Invoices · **Status:** In Progress

**Switch:** Feature Control → Payment authorization. It is off by default. While it is off this screen is hidden and payments are saved as before.

**Purpose:** no money leaves the company without an authorization. This covers salaries, advances, reimbursements, supplier, contractor, sizing, processing, packing, job work and transport payments, expenses paid from an account, and customer refunds. Money received is not affected.

**Steps**

1. Click **New**. Enter the date, recipient type, recipient, category, amount, purpose and payment method.
2. Click **Save**. The status is **Pending Verification**. **Save as draft** keeps it with you instead.
3. For the owner's signature: click **Print**, get the paper signed, then **Attach signed copy** and confirm submission. The status becomes **Awaiting Approval**.
4. An approver decides on the Payment Approval screen. A Manager or the Owner can also approve without a signed paper.
5. After **Approved**, record the money on the usual screen (Make Payment, Daily Expenses, Advances and Loans, Pay Worker, Final Settlement or Sales Return). The amount and recipient must match. The invoice then shows **Paid**.

**Statuses:** Draft, Pending Verification, Awaiting Signed Invoice, Awaiting Approval, Approved, Rejected, Paid, Cancelled.

**Rules**

- An invoice can be edited only before it is printed or decided. To change an approved one, cancel it and make a new one.
- Uploading a photo approves nothing.
- Creating, printing and uploading work offline. Approval needs internet.
- A second open invoice for the same recipient, amount and category asks you to confirm.

| Category | Paid with |
| --- | --- |
| Supplier payment, Contractor payment, Other | Make Payment |
| Advance | Advances and Loans |
| Salary | Pay Worker or Final Settlement |
| Expense, Reimbursement | Daily Expenses, paid from an account |
| Refund | Sales Return with a refund |

![Payment Invoices ](screenshots/finance_payment_invoices_0.png)

| No | Screen |
|---|---|
| 1 | View signed copy |
| 2 | New |
| 3 | Edit |
| 4 | Print |
| 5 | Attach signed copy |
| 6 | Cancel invoice |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Attach signed copy | Attaches the photo or scan of the signed invoice and submits it. | Changes |
| Cancel invoice | Cancels a payment invoice that is not paid. A reason is needed. | Changes |
| Edit | Changes the selected invoice before it is printed or decided. | Changes |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| Print | Prints the list. | No |
| View signed copy | Opens the uploaded signed invoice. | No |

### 8.3 Payment Approval

**Navigation path:** Finance → Payment Approval · **Status:** In Progress

**Switch:** Feature Control → Payment authorization. **Right:** Payment Approval (Owner by default; the Owner can give it to other roles).

The list opens on the entries **Waiting for a decision**. Decisions need internet.

| Action | What it does |
| --- | --- |
| View signed copy | Opens the uploaded signed invoice. |
| Approve signed invoice | Approves as **Owner Signature**. Open the signed copy first. |
| Approve Payment | Approves as **Direct Digital Approval**. No picture is needed. |
| Reject | Needs a reason. |
| Request new copy | Needs a reason. The invoice waits for a clearer picture. |

- An accountant, or a role copied from Accountant, cannot use Approve Payment or decide their own entry.
- Approval is not payment: the money is recorded afterwards.
- The invoice keeps who did what and when.

![Payment Approval ](screenshots/finance_payment_approval_0.png)

| No | Screen |
|---|---|
| 1 | View signed copy |
| 2 | Approve signed invoice |
| 3 | Approve Payment |
| 4 | Reject |
| 5 | Request new copy |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Approve Payment | Approves without a signed paper (Direct Digital Approval), after a confirmation. | Changes |
| Approve signed invoice | Approves after the signed copy was opened (Owner Signature). | Changes |
| Reject | Refuses the request. A reason is needed. | Changes |
| Request new copy | Sends the invoice back for a clearer signed copy. A reason is needed. | Changes |
| View signed copy | Opens the uploaded signed invoice. | No |

### 8.4 Make Payment

**Navigation path:** Finance → Make Payment · **Status:** Technical Verification Pending

![Make Payment ](screenshots/finance_make_payment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | amount |
| 10 | account_id |
| 11 | mode |
| 12 | cheque_no |
| 13 | cheque_date |
| 14 | reference |
| 15 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `payment.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payment.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `payment` (Inferred) |

##### `payment.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payment.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payment.party_id`

|  |  |
|---|---|
| Purpose | Party being paid |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `payment` (Inferred) |

##### `payment.amount`

|  |  |
|---|---|
| Purpose | Money being paid |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `payment` (Inferred) |

##### `payment.account_id`

|  |  |
|---|---|
| Purpose | Cash or bank account that pays |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `payment` (Inferred) |

##### `payment.mode`

|  |  |
|---|---|
| Purpose | How it is paid: cash, bank transfer or cheque |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | account_type |
| Editable | Needs Verification |
| Options | Cash, Bank transfer, Cheque, Online |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['mode']`, doc_type `payment` (Inferred) |

##### `payment.cheque_no`

|  |  |
|---|---|
| Purpose | Number printed on the cheque |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_no']`, doc_type `payment` (Inferred) |

##### `payment.cheque_date`

|  |  |
|---|---|
| Purpose | Date written on the cheque |
| Input type | optional_date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_date']`, doc_type `payment` (Inferred) |

##### `payment.reference`

|  |  |
|---|---|
| Purpose | Bank or slip reference |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['reference']`, doc_type `payment` (Inferred) |

##### `payment.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `payment` (Inferred) |

##### `payment.allocated`

|  |  |
|---|---|
| Purpose | Part of the payment set against this bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `payment.advance`

|  |  |
|---|---|
| Purpose | Money not set against any bill; used on later bills |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount paid − amount allocated |
| Used in | — |
| Database mapping | Needs Verification |

##### `payment.bill_no`

|  |  |
|---|---|
| Purpose | Payable / receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bill_no` (Inferred) |

##### `payment.bill_date`

|  |  |
|---|---|
| Purpose | Date of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bill_date` (Inferred) |

##### `payment.balance`

|  |  |
|---|---|
| Purpose | Still unpaid on this bill |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill total − payments set against it |
| Used in | — |
| Database mapping | `document.data` lines `balance` (Inferred) |

### 8.5 Receivables

**Navigation path:** Finance → Receivables · **Status:** Technical Verification Pending

#### Tab: Receivables

![Receivables Receivables](screenshots/finance_receivables_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | Receive |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Receive | Needs Verification | Needs Verification |

#### Fields

##### `receivables.bill_no`

|  |  |
|---|---|
| Purpose | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.party_name`

|  |  |
|---|---|
| Purpose | Party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.bill_date`

|  |  |
|---|---|
| Purpose | Date of the invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.due_date`

|  |  |
|---|---|
| Purpose | Last day to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.total`

|  |  |
|---|---|
| Purpose | Invoice total |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.received`

|  |  |
|---|---|
| Purpose | Money received |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.balance`

|  |  |
|---|---|
| Purpose | Still unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.days_overdue`

|  |  |
|---|---|
| Purpose | Days past the due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.status`

|  |  |
|---|---|
| Purpose | Paid, partly paid or unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.credit_limit`

|  |  |
|---|---|
| Purpose | Highest receivable allowed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receivables.limit_used`

|  |  |
|---|---|
| Purpose | Share of the limit used |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 8.6 Receive Payment

**Navigation path:** Finance → Receive Payment · **Status:** Technical Verification Pending

![Receive Payment ](screenshots/finance_receive_payment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | amount |
| 10 | account_id |
| 11 | mode |
| 12 | cheque_no |
| 13 | cheque_date |
| 14 | cheque_bank |
| 15 | reference |
| 16 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `receipt.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receipt.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `receipt` (Inferred) |

##### `receipt.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receipt.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receipt.party_id`

|  |  |
|---|---|
| Purpose | Party who pays |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `receipt` (Inferred) |

##### `receipt.amount`

|  |  |
|---|---|
| Purpose | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `receipt` (Inferred) |

##### `receipt.account_id`

|  |  |
|---|---|
| Purpose | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `receipt` (Inferred) |

##### `receipt.mode`

|  |  |
|---|---|
| Purpose | Cash, bank transfer, cheque or online |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | account_type |
| Editable | Needs Verification |
| Options | From account, Cash, Bank transfer, Cheque, Online |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['mode']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_no`

|  |  |
|---|---|
| Purpose | Number printed on the cheque |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_no']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_date`

|  |  |
|---|---|
| Purpose | Date written on the cheque |
| Input type | optional_date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_date']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_bank`

|  |  |
|---|---|
| Purpose | Bank of the cheque |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_bank']`, doc_type `receipt` (Inferred) |

##### `receipt.reference`

|  |  |
|---|---|
| Purpose | Bank or slip reference |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['reference']`, doc_type `receipt` (Inferred) |

##### `receipt.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `receipt` (Inferred) |

##### `receipt.allocated`

|  |  |
|---|---|
| Purpose | Part set against this invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receipt.advance`

|  |  |
|---|---|
| Purpose | Money kept as advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `receipt.bill_no`

|  |  |
|---|---|
| Purpose | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bill_no` (Inferred) |

##### `receipt.bill_date`

|  |  |
|---|---|
| Purpose | Date of the invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bill_date` (Inferred) |

##### `receipt.balance`

|  |  |
|---|---|
| Purpose | Still unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `balance` (Inferred) |

### 8.7 Party Ledger

**Navigation path:** Finance → Party Ledger · **Status:** Technical Verification Pending

#### Tab: Statement

![Party Ledger Statement](screenshots/finance_party_ledger_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `party_ledger.date`

|  |  |
|---|---|
| Purpose | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.type`

|  |  |
|---|---|
| Purpose | Kind of line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.reference`

|  |  |
|---|---|
| Purpose | Number of the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.description`

|  |  |
|---|---|
| Purpose | What the line is for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.debit`

|  |  |
|---|---|
| Purpose | Receivable goes up, or we paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.credit`

|  |  |
|---|---|
| Purpose | Payable goes up, or they paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.balance`

|  |  |
|---|---|
| Purpose | Running balance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party_ledger.dr_cr`

|  |  |
|---|---|
| Purpose | Receivable or payable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### Tab: Manual Entry

![Party Ledger Manual Entry](screenshots/finance_party_ledger_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | side |
| 10 | amount |
| 11 | entry_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `ledger_entry.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `ledger_entry.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `ledger_entry.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `ledger_entry.party_id`

|  |  |
|---|---|
| Purpose | The party |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.side`

|  |  |
|---|---|
| Purpose | Debit raises the receivable, credit lowers it |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Debit, Credit |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['side']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.amount`

|  |  |
|---|---|
| Purpose | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.entry_reason`

|  |  |
|---|---|
| Purpose | Why the correction is made |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['entry_reason']`, doc_type `ledger_entry` (Inferred) |

### 8.8 Cheque Register

**Navigation path:** Finance → Cheque Register · **Status:** Technical Verification Pending

#### Tab: Cheques

![Cheque Register Cheques](screenshots/finance_cheque_register_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `cheque_register.cheque_no`

|  |  |
|---|---|
| Purpose | Number on the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.direction`

|  |  |
|---|---|
| Purpose | Received or issued |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.party_name`

|  |  |
|---|---|
| Purpose | Party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.bank`

|  |  |
|---|---|
| Purpose | Bank |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.amount`

|  |  |
|---|---|
| Purpose | Cheque amount |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.cheque_date`

|  |  |
|---|---|
| Purpose | Date on the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.status`

|  |  |
|---|---|
| Purpose | Where the cheque stands |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.status_date`

|  |  |
|---|---|
| Purpose | When the status was set |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.deposited_to`

|  |  |
|---|---|
| Purpose | Account it went to |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_register.days_left`

|  |  |
|---|---|
| Purpose | Days to the cheque date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### Tab: Change Status

![Cheque Register Change Status](screenshots/finance_cheque_register_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | cheque_id |
| 9 | status |
| 10 | account_id |
| 11 | bounce_charge |
| 12 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `cheque_status.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_status.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.status`

|  |  |
|---|---|
| Purpose | What happened to the cheque |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Deposited, Cleared, Bounced, Cancelled |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['status']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_status.cheque_id`

|  |  |
|---|---|
| Purpose | The cheque |
| Input type | ref |
| Source | Needs Verification (list: cheques) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['cheque_id']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.account_id`

|  |  |
|---|---|
| Purpose | Account it was deposited to |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.bounce_charge`

|  |  |
|---|---|
| Purpose | Charge for a bounced cheque |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bounce_charge']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.cheque_no`

|  |  |
|---|---|
| Purpose | Cheque number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_status.amount`

|  |  |
|---|---|
| Purpose | Cheque amount |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cheque_status.party_id`

|  |  |
|---|---|
| Purpose | Party of the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 8.9 Cash and Bank Book

**Navigation path:** Finance → Cash and Bank Book · **Status:** Technical Verification Pending

#### Tab: Book

![Cash and Bank Book Book](screenshots/finance_cash_bank_book_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Account Transfer

![Cash and Bank Book Account Transfer](screenshots/finance_cash_bank_book_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | account_id |
| 9 | to_account_id |
| 10 | amount |
| 11 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `account_transfer.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `account_transfer.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `account_transfer.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `account_transfer.account_id`

|  |  |
|---|---|
| Purpose | Account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.to_account_id`

|  |  |
|---|---|
| Purpose | Account the money enters |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['to_account_id']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.amount`

|  |  |
|---|---|
| Purpose | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `account_transfer` (Inferred) |

#### Tab: Daily Cash Closing

![Cash and Bank Book Daily Cash Closing](screenshots/finance_cash_bank_book_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | account_id |
| 9 | counted |
| 10 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `cash_closing.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_closing.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_closing.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_closing.account_id`

|  |  |
|---|---|
| Purpose | Account being counted |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['account_id']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.counted`

|  |  |
|---|---|
| Purpose | Cash actually counted |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['counted']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.expected`

|  |  |
|---|---|
| Purpose | Balance the books show |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_closing.difference`

|  |  |
|---|---|
| Purpose | Counted minus expected |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 8.10 Daily Expenses

**Navigation path:** Finance → Daily Expenses · **Status:** Technical Verification Pending

![Daily Expenses ](screenshots/finance_daily_expenses_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | for_month |
| 9 | head_id |
| 10 | description |
| 11 | paid_to |
| 12 | amount |
| 13 | paid_from |
| 14 | party_id |
| 15 | credit_days |
| 16 | loom_id |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `expense.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `expense.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `expense` (Inferred) |

##### `expense.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `expense.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `expense.head_id`

|  |  |
|---|---|
| Purpose | Expense head |
| Input type | ref |
| Source | Needs Verification (list: expense_heads) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Bad debts – workers, Bank charges, Electricity, Gas, Generator diesel, Loading / unloading labour, Office and stationery, Other, Packing material, Rent, Repairs and spare parts, Staff salaries, Starch / chemicals, Taxes and fees, Tea and mess, Telephone and internet, Transport and freight, Weaver wages |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['head_id']`, doc_type `expense` (Inferred) |

##### `expense.for_month`

|  |  |
|---|---|
| Purpose | Month whose cost this belongs to |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['for_month']`, doc_type `expense` (Inferred) |

##### `expense.description`

|  |  |
|---|---|
| Purpose | What it was for |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['description']`, doc_type `expense` (Inferred) |

##### `expense.paid_to`

|  |  |
|---|---|
| Purpose | Who was paid |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_to']`, doc_type `expense` (Inferred) |

##### `expense.amount`

|  |  |
|---|---|
| Purpose | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `expense` (Inferred) |

##### `expense.paid_from`

|  |  |
|---|---|
| Purpose | Account that pays; blank means on credit |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_from']`, doc_type `expense` (Inferred) |

##### `expense.party_id`

|  |  |
|---|---|
| Purpose | Party the amount is payable to, when on credit |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `expense` (Inferred) |

##### `expense.credit_days`

|  |  |
|---|---|
| Purpose | Days allowed to pay |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['credit_days']`, doc_type `expense` (Inferred) |

##### `expense.due_date`

|  |  |
|---|---|
| Purpose | Date plus credit days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `expense.loom_id`

|  |  |
|---|---|
| Purpose | Loom the cost is for |
| Input type | ref |
| Source | Needs Verification (list: looms) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `expense` (Inferred) |

### 8.11 Monthly Cost Sheet

**Navigation path:** Finance → Monthly Cost Sheet · **Status:** Technical Verification Pending

![Monthly Cost Sheet ](screenshots/finance_cost_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Lock month |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| Lock month | Needs Verification | Needs Verification |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Fields

##### `cost_sheet.line`

|  |  |
|---|---|
| Purpose | Cost line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cost_sheet.amount`

|  |  |
|---|---|
| Purpose | Rupees of the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cost_sheet.per_meter`

|  |  |
|---|---|
| Purpose | Cost of one meter |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cost_sheet.share`

|  |  |
|---|---|
| Purpose | Share of the total |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |


## 9. Workers and Payroll

### 9.1 Employees

**Navigation path:** Workers and Payroll → Employees · **Status:** Technical Verification Pending

![Employees ](screenshots/masters_employees_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | father_name |
| 9 | cnic |
| 10 | phone |
| 11 | address |
| 12 | job |
| 13 | pay_type |
| 14 | pay_cycle |
| 15 | joining_date |
| 16 | leaving_date |
| 17 | opening_balance |
| 18 | opening_date |
| 19 | linked_user_id |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `employee.name`

|  |  |
|---|---|
| Purpose | Worker's name |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.name` |

##### `employee.job`

|  |  |
|---|---|
| Purpose | Work the employee does |
| Input type | list |
| Source | Needs Verification (list: job) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaver, Fitter, Supervisor, Guard, Store Keeper, Manager, Accountant, Helper, Other, Packer, Driver |
| Formula | — |
| Used in | — |
| Database mapping | `employee.job` |

##### `employee.default_looms`

|  |  |
|---|---|
| Purpose | Looms and shifts this worker runs, set on the Looms screen |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.active` |

##### `employee.pay_type`

|  |  |
|---|---|
| Purpose | Fixed salary or paid by work |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Salary, Contract |
| Formula | — |
| Used in | — |
| Database mapping | `employee.pay_type` |

##### `employee.father_name`

|  |  |
|---|---|
| Purpose | Father's name |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.father_name` |

##### `employee.cnic`

|  |  |
|---|---|
| Purpose | National identity card number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.cnic` |

##### `employee.phone`

|  |  |
|---|---|
| Purpose | Phone number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.phone` |

##### `employee.address`

|  |  |
|---|---|
| Purpose | Postal address |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.address` |

##### `employee.rate`

|  |  |
|---|---|
| Purpose | Monthly salary |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.working_days`

|  |  |
|---|---|
| Purpose | Days in a full month of salary |
| Input type | int |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.ot_factor`

|  |  |
|---|---|
| Purpose | Multiplier for overtime pay |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.contract_basis`

|  |  |
|---|---|
| Purpose | What a contract worker is paid for |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter of cloth, Per piece packed, Per beam fitted, Per day |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.rate_override`

|  |  |
|---|---|
| Purpose | A special rate for this worker instead of the rate card |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.pay_cycle`

|  |  |
|---|---|
| Purpose | How often this worker is normally paid |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Weekly, Fortnightly, Monthly, On demand |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.effective_date`

|  |  |
|---|---|
| Purpose | Date the new pay type or salary starts |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.joining_date`

|  |  |
|---|---|
| Purpose | Date the employee joined |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.joining_date` |

##### `employee.leaving_date`

|  |  |
|---|---|
| Purpose | Date the employee left |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.leaving_date` |

##### `employee.opening_balance`

|  |  |
|---|---|
| Purpose | Wages payable (+) or advance receivable (-) on go-live day |
| Input type | signed |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.opening_date`

|  |  |
|---|---|
| Purpose | Date of the opening balance |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.opening_reason`

|  |  |
|---|---|
| Purpose | Why the opening balance was changed |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.linked_user_id`

|  |  |
|---|---|
| Purpose | App login of this employee |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `employee.linked_user_id` |

##### `employee.current_balance`

|  |  |
|---|---|
| Purpose | Payable to the worker now; below zero is receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `employee.pay_history`

|  |  |
|---|---|
| Purpose | Every change of pay type or salary with its date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 9.2 Contract Rate Card

**Navigation path:** Workers and Payroll → Contract Rate Card · **Status:** Technical Verification Pending

![Contract Rate Card ](screenshots/payroll_rate_card_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | job |
| 8 | basis |
| 9 | quality_id |
| 10 | grade |
| 11 | loom_type |
| 12 | rate |
| 13 | effective_from |
| 14 | effective_to |
| 15 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `rate_card.job`

|  |  |
|---|---|
| Purpose | Kind of work the rate is for |
| Input type | list |
| Source | Needs Verification (list: job) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaver, Fitter, Supervisor, Guard, Store Keeper, Manager, Accountant, Helper, Other, Packer, Driver |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.job` |

##### `rate_card.basis`

|  |  |
|---|---|
| Purpose | Paid per meter, piece, beam or day |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter of cloth, Per piece packed, Per beam fitted, Per day |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.basis` |

##### `rate_card.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality the rate is for; blank means all |
| Input type | ref |
| Source | Needs Verification (list: quality) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | All qualities |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.quality_id` |

##### `rate_card.grade`

|  |  |
|---|---|
| Purpose | Cloth grade the rate is for; blank means all |
| Input type | list |
| Source | Needs Verification (list: grade) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | All grades, A, B, Rag, Fent |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.grade` |

##### `rate_card.loom_type`

|  |  |
|---|---|
| Purpose | Loom type the rate is for; blank means all |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | All, Normal Power Loom, Automatic Loom, Air Jet |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.loom_type` |

##### `rate_card.rate`

|  |  |
|---|---|
| Purpose | Rupees for one meter, piece, beam or day |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.rate` |

##### `rate_card.effective_from`

|  |  |
|---|---|
| Purpose | First day the rate applies |
| Input type | date |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.effective_from` |

##### `rate_card.effective_to`

|  |  |
|---|---|
| Purpose | Last day the rate applies; blank means no end |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.effective_to` |

##### `rate_card.notes`

|  |  |
|---|---|
| Purpose | Any remark about this rate |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.notes` |

##### `rate_card.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `rate_card.active` |

### 9.3 Attendance

**Navigation path:** Workers and Payroll → Attendance · **Status:** Technical Verification Pending

![Attendance ](screenshots/payroll_attendance_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `attendance.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `attendance.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `attendance` (Inferred) |

##### `attendance.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `attendance.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `attendance.employee_id`

|  |  |
|---|---|
| Purpose | Worker whose attendance this is |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `attendance.attendance_status`

|  |  |
|---|---|
| Purpose | Present, absent, leave, half day or holiday |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | present |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `attendance_status` (Inferred) |

##### `attendance.in_time`

|  |  |
|---|---|
| Purpose | Time the worker came in (optional) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `in_time` (Inferred) |

##### `attendance.out_time`

|  |  |
|---|---|
| Purpose | Time the worker left (optional) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `out_time` (Inferred) |

##### `attendance.ot_hours`

|  |  |
|---|---|
| Purpose | Overtime hours worked that day |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ot_hours` (Inferred) |

### 9.4 Contract Earnings

**Navigation path:** Workers and Payroll → Contract Earnings · **Status:** Technical Verification Pending

#### Tab: Earnings

![Contract Earnings Earnings](screenshots/payroll_earnings_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Earning Adjustment

![Contract Earnings Earning Adjustment](screenshots/payroll_earnings_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | employee_id |
| 9 | amount |
| 10 | adjust_reason |
| 11 | linked_id |
| 12 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `earning_adjustment.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.employee_id`

|  |  |
|---|---|
| Purpose | Worker whose earnings are corrected |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['employee_id']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.amount`

|  |  |
|---|---|
| Purpose | Rupees added (+) or taken back (−) |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.adjust_reason`

|  |  |
|---|---|
| Purpose | Why the earning is adjusted |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['adjust_reason']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.linked_id`

|  |  |
|---|---|
| Purpose | Entry this adjustment is about, if any |
| Input type | ref |
| Source | Needs Verification (list: earning_entries) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['linked_id']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `earning_adjustment` (Inferred) |

### 9.5 Advances and Loans

**Navigation path:** Workers and Payroll → Advances and Loans · **Status:** Technical Verification Pending

#### Tab: Advance / Loan

![Advances and Loans Advance / Loan](screenshots/payroll_advances_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | employee_id |
| 9 | advance_type |
| 10 | amount |
| 11 | paid_from |
| 12 | recovery_plan |
| 13 | instalment |
| 14 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `advance.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `advance` (Inferred) |

##### `advance.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance.employee_id`

|  |  |
|---|---|
| Purpose | Worker who receives the money |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['employee_id']`, doc_type `advance` (Inferred) |

##### `advance.advance_type`

|  |  |
|---|---|
| Purpose | Advance against coming pay, or a larger loan repaid in instalments |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | advance |
| Editable | Needs Verification |
| Options | Advance, Loan |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['advance_type']`, doc_type `advance` (Inferred) |

##### `advance.amount`

|  |  |
|---|---|
| Purpose | Money given |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `advance` (Inferred) |

##### `advance.paid_from`

|  |  |
|---|---|
| Purpose | Cash or bank account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_from']`, doc_type `advance` (Inferred) |

##### `advance.recovery_plan`

|  |  |
|---|---|
| Purpose | How the money is taken back from pay |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | by_type |
| Editable | Needs Verification |
| Options | Full at next pay, Fixed instalment per pay, Manual |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['recovery_plan']`, doc_type `advance` (Inferred) |

##### `advance.instalment`

|  |  |
|---|---|
| Purpose | Amount taken back at each pay |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['instalment']`, doc_type `advance` (Inferred) |

##### `advance.notes`

|  |  |
|---|---|
| Purpose | Why the money was given |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `advance` (Inferred) |

##### `advance.recovered`

|  |  |
|---|---|
| Purpose | Already taken back from pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance.outstanding`

|  |  |
|---|---|
| Purpose | Still receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### Tab: Outstanding

![Advances and Loans Outstanding](screenshots/payroll_advances_1.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

#### Tab: Write-off

![Advances and Loans Write-off](screenshots/payroll_advances_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | advance_id |
| 9 | write_off_reason |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `advance_write_off.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.advance_id`

|  |  |
|---|---|
| Purpose | Advance that will not be recovered |
| Input type | ref |
| Source | Needs Verification (list: advances) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['advance_id']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.write_off_reason`

|  |  |
|---|---|
| Purpose | Why it is written off |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['write_off_reason']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.advance_no`

|  |  |
|---|---|
| Purpose | Number of the advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.employee_id`

|  |  |
|---|---|
| Purpose | Worker it was receivable from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.amount`

|  |  |
|---|---|
| Purpose | Money written off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `advance_write_off.expense_head`

|  |  |
|---|---|
| Purpose | Expense head the loss goes to |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 9.6 Salary Sheet

**Navigation path:** Workers and Payroll → Salary Sheet · **Status:** Technical Verification Pending

![Salary Sheet ](screenshots/payroll_salary_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Post Sheet |
| 4 | New |
| 5 | Create Salary Sheet |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |
| 10 | month |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Create Salary Sheet | Needs Verification | Needs Verification |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Post Sheet | Needs Verification | Needs Verification |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |

#### Fields

##### `salary_sheet.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.month`

|  |  |
|---|---|
| Purpose | Month the salary is for |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Dec 2026, Nov 2026, Oct 2026, Sep 2026, Aug 2026, Jul 2026, Jun 2026, May 2026, Apr 2026, Mar 2026, Feb 2026, Jan 2026, Dec 2025, Nov 2025, Oct 2025, Sep 2025, Aug 2025, Jul 2025, Jun 2025, May 2025, Apr 2025, Mar 2025, Feb 2025, Jan 2025 |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['month']`, doc_type `salary_sheet` (Inferred) |

##### `salary_sheet.employee_id`

|  |  |
|---|---|
| Purpose | Salary worker of this row |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `salary_sheet.days_present`

|  |  |
|---|---|
| Purpose | Days worked; from Attendance, or typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `days_present` (Inferred) |

##### `salary_sheet.ot_hours`

|  |  |
|---|---|
| Purpose | Overtime hours of the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `ot_hours` (Inferred) |

##### `salary_sheet.advance_deduction`

|  |  |
|---|---|
| Purpose | Advance taken back from this salary; follows the recovery plan unless typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `advance_deduction` (Inferred) |

##### `salary_sheet.deduction_reason`

|  |  |
|---|---|
| Purpose | Why the other amount is cut |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `deduction_reason` (Inferred) |

##### `salary_sheet.working_days`

|  |  |
|---|---|
| Purpose | Days in a full month of salary |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the worker or Settings |
| Used in | — |
| Database mapping | `document.data` lines `working_days` (Inferred) |

##### `salary_sheet.ot_factor`

|  |  |
|---|---|
| Purpose | Multiplies the hourly rate for overtime |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the worker or Settings |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.monthly_salary`

|  |  |
|---|---|
| Purpose | Salary valid in the month, pro-rata if it changed |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Average salary of the days on salary |
| Used in | — |
| Database mapping | `document.data` lines `monthly_salary` (Inferred) |

##### `salary_sheet.earned_salary`

|  |  |
|---|---|
| Purpose | Salary earned for the days present |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Monthly Salary × Days Present ÷ Working Days |
| Used in | — |
| Database mapping | `document.data` lines `earned_salary` (Inferred) |

##### `salary_sheet.ot_amount`

|  |  |
|---|---|
| Purpose | Money for overtime |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Hours × (Salary ÷ Working Days ÷ 8) × OT factor |
| Used in | — |
| Database mapping | `document.data` lines `ot_amount` (Inferred) |

##### `salary_sheet.bonus`

|  |  |
|---|---|
| Purpose | Extra amount given this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `bonus` (Inferred) |

##### `salary_sheet.gross`

|  |  |
|---|---|
| Purpose | Everything earned this month; posted to the Worker Ledger |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Earned + Overtime + Bonus |
| Used in | — |
| Database mapping | `document.data` lines `gross` (Inferred) |

##### `salary_sheet.advance_outstanding`

|  |  |
|---|---|
| Purpose | Advances and loans still receivable |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ advance − recovered − written off |
| Used in | — |
| Database mapping | `document.data` lines `advance_outstanding` (Inferred) |

##### `salary_sheet.other_deduction`

|  |  |
|---|---|
| Purpose | Any other amount cut, with a reason |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `other_deduction` (Inferred) |

##### `salary_sheet.net`

|  |  |
|---|---|
| Purpose | Salary to hand over |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Gross − Advance Deduction − Other Deduction |
| Used in | — |
| Database mapping | `document.data` lines `net` (Inferred) |

##### `salary_sheet.total_gross`

|  |  |
|---|---|
| Purpose | Gross of all rows |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Gross |
| Used in | — |
| Database mapping | Needs Verification |

##### `salary_sheet.total_net`

|  |  |
|---|---|
| Purpose | Net salary of all rows |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Net Salary |
| Used in | — |
| Database mapping | Needs Verification |

### 9.7 Contract Pay Sheet

**Navigation path:** Workers and Payroll → Contract Pay Sheet · **Status:** Technical Verification Pending

![Contract Pay Sheet ](screenshots/payroll_contract_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Post Sheet |
| 4 | New |
| 5 | Create Pay Sheet |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |
| 10 | date |
| 11 | period_from |
| 12 | period_to |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add line | Adds one empty line to the entry grid. Totals under the grid follow the lines. | Only on Save |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Create Pay Sheet | Needs Verification | Needs Verification |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Post Sheet | Needs Verification | Needs Verification |
| Print | Prints the list. | No |
| Remove line | Removes the selected line from the form. | Only on Save |

#### Fields

##### `contract_sheet.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `contract_sheet.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `contract_sheet.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `contract_sheet.period_from`

|  |  |
|---|---|
| Purpose | First day of the pay period |
| Input type | date |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['period_from']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.period_to`

|  |  |
|---|---|
| Purpose | Last day of the pay period |
| Input type | date |
| Source | Calculated |
| Required | Yes |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Not after the sheet date |
| Used in | — |
| Database mapping | `document.data['period_to']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.employee_id`

|  |  |
|---|---|
| Purpose | Contract worker of this row |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `contract_sheet.detail`

|  |  |
|---|---|
| Purpose | Cloth woven by quality and grade, beams and days of the period |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `detail` (Inferred) |

##### `contract_sheet.deduction_reason`

|  |  |
|---|---|
| Purpose | Why the other amount is cut |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `deduction_reason` (Inferred) |

##### `contract_sheet.earnings`

|  |  |
|---|---|
| Purpose | Earned in the period |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ earning lines |
| Used in | — |
| Database mapping | `document.data` lines `earnings` (Inferred) |

##### `contract_sheet.adjustments`

|  |  |
|---|---|
| Purpose | Corrections and bonuses of the period, + or − |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `adjustments` (Inferred) |

##### `contract_sheet.earlier`

|  |  |
|---|---|
| Purpose | Payable from before, less anything already paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `earlier` (Inferred) |

##### `contract_sheet.advance_outstanding`

|  |  |
|---|---|
| Purpose | Advances and loans still receivable |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ advance − recovered − written off |
| Used in | — |
| Database mapping | `document.data` lines `advance_outstanding` (Inferred) |

##### `contract_sheet.advance_deduction`

|  |  |
|---|---|
| Purpose | Advance taken back now; follows the recovery plan unless typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `advance_deduction` (Inferred) |

##### `contract_sheet.other_deduction`

|  |  |
|---|---|
| Purpose | Any other amount cut, with a reason |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data` lines `other_deduction` (Inferred) |

##### `contract_sheet.net`

|  |  |
|---|---|
| Purpose | Payable to the worker after deductions |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Earnings + Adjustments + Earlier − Deductions |
| Used in | — |
| Database mapping | `document.data` lines `net` (Inferred) |

##### `contract_sheet.pay_now`

|  |  |
|---|---|
| Purpose | Money to hand over now |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Not above Net Payable |
| Used in | — |
| Database mapping | `document.data` lines `pay_now` (Inferred) |

##### `contract_sheet.carry`

|  |  |
|---|---|
| Purpose | Left for later |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Net Payable − Pay Now |
| Used in | — |
| Database mapping | `document.data` lines `carry` (Inferred) |

##### `contract_sheet.total_earnings`

|  |  |
|---|---|
| Purpose | Earnings of all rows |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Earnings |
| Used in | — |
| Database mapping | Needs Verification |

##### `contract_sheet.total_net`

|  |  |
|---|---|
| Purpose | Net payable of all rows |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Net Payable |
| Used in | — |
| Database mapping | Needs Verification |

##### `contract_sheet.total_pay_now`

|  |  |
|---|---|
| Purpose | Money to hand over for the sheet |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Pay Now |
| Used in | — |
| Database mapping | Needs Verification |

### 9.8 Pay Worker

**Navigation path:** Workers and Payroll → Pay Worker · **Status:** Technical Verification Pending

![Pay Worker ](screenshots/payroll_pay_worker_0.png)

| No | Screen |
|---|---|
| 1 | Pay |
| 2 | New |
| 3 | Final Settlement |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |
| 8 | date |
| 9 | employee_id |
| 10 | paid_from |
| 11 | amount |
| 12 | other_deduction |
| 13 | deduction_reason |
| 14 | notes |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| Final Settlement | Needs Verification | Needs Verification |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Pay | Needs Verification | Needs Verification |
| Print | Prints the list. | No |

#### Fields

##### `pay_worker.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.employee_id`

|  |  |
|---|---|
| Purpose | Worker being paid |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['employee_id']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.paid_from`

|  |  |
|---|---|
| Purpose | Cash or bank account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_from']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.notes`

|  |  |
|---|---|
| Purpose | Anything to remember about this payment |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.deduction_reason`

|  |  |
|---|---|
| Purpose | Why it is deducted |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['deduction_reason']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.sheet_id`

|  |  |
|---|---|
| Purpose | Pay sheet paid first, if any |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.amount`

|  |  |
|---|---|
| Purpose | Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['amount']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.other_deduction`

|  |  |
|---|---|
| Purpose | Taken off before paying, with a reason |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['other_deduction']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.unpaid`

|  |  |
|---|---|
| Purpose | Earned and not yet paid, before advances are taken off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.advance_outstanding`

|  |  |
|---|---|
| Purpose | Advances and loans not yet recovered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.net_payable`

|  |  |
|---|---|
| Purpose | Payable to the worker now; nothing if receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.advance_recovered`

|  |  |
|---|---|
| Purpose | Advances this payment takes back, oldest first |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.new_advance`

|  |  |
|---|---|
| Purpose | Paid above what was unpaid: becomes a new advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `pay_worker.balance_after`

|  |  |
|---|---|
| Purpose | Worker's balance after this payment; minus = receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

### 9.9 Worker Ledger

**Navigation path:** Workers and Payroll → Worker Ledger · **Status:** Technical Verification Pending

![Worker Ledger ](screenshots/payroll_worker_ledger_0.png)

| No | Screen |
|---|---|
| 1 | Print khata |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Print khata | Needs Verification | Needs Verification |

#### Fields

##### `worker_ledger.date`

|  |  |
|---|---|
| Purpose | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.type`

|  |  |
|---|---|
| Purpose | Earned, advance, paid and so on |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.reference`

|  |  |
|---|---|
| Purpose | Number of the entry; click to open it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.description`

|  |  |
|---|---|
| Purpose | What the line is for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.earned`

|  |  |
|---|---|
| Purpose | Money added for the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.paid`

|  |  |
|---|---|
| Purpose | Money given to or taken from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.balance`

|  |  |
|---|---|
| Purpose | Running balance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_ledger.dr_cr`

|  |  |
|---|---|
| Purpose | Receivable or payable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |


## 10. Masters

### 10.1 Parties

**Navigation path:** Masters → Parties · **Status:** Technical Verification Pending

![Parties ](screenshots/masters_parties_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | party_name |
| 6 | party_type |
| 7 | roles |
| 8 | contact_person |
| 9 | phone |
| 10 | address |
| 11 | delivery_addresses |
| 12 | city |
| 13 | ntn |
| 14 | strn |
| 15 | cnic |
| 16 | opening_balance |
| 17 | opening_side |
| 18 | opening_date |
| 19 | credit_limit |
| 20 | credit_days |
| 21 | over_limit_action |
| 22 | overdue_block_days |
| 23 | default_rate |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `party.party_name`

|  |  |
|---|---|
| Purpose | Name of the party |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.party_name` |

##### `party.party_type`

|  |  |
|---|---|
| Purpose | Company or person |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | company |
| Editable | Needs Verification |
| Options | Company, Person |
| Formula | — |
| Used in | — |
| Database mapping | `party.party_type` |

##### `party.roles`

|  |  |
|---|---|
| Purpose | What we do with them: supplier, buyer, sizing and so on |
| Input type | multi |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.roles` |

##### `party.contact_person`

|  |  |
|---|---|
| Purpose | Person to talk to |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.contact_person` |

##### `party.phone`

|  |  |
|---|---|
| Purpose | Phone number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.phone` |

##### `party.address`

|  |  |
|---|---|
| Purpose | Postal address |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.address` |

##### `party.city`

|  |  |
|---|---|
| Purpose | City |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.city` |

##### `party.ntn`

|  |  |
|---|---|
| Purpose | National Tax Number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.ntn` |

##### `party.strn`

|  |  |
|---|---|
| Purpose | Sales Tax Registration Number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.strn` |

##### `party.cnic`

|  |  |
|---|---|
| Purpose | National identity card number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.cnic` |

##### `party.opening_balance`

|  |  |
|---|---|
| Purpose | Receivable or payable when the party was added |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.opening_balance` |

##### `party.opening_side`

|  |  |
|---|---|
| Purpose | Receivable or payable |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Receivable, Payable |
| Formula | — |
| Used in | — |
| Database mapping | `party.opening_side` |

##### `party.opening_date`

|  |  |
|---|---|
| Purpose | Date the opening balance is as of |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.opening_date` |

##### `party.opening_reason`

|  |  |
|---|---|
| Purpose | Why the opening balance was changed |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `party.credit_limit`

|  |  |
|---|---|
| Purpose | Highest receivable or payable; days to pay |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.credit_limit` |

##### `party.credit_days`

|  |  |
|---|---|
| Purpose | Highest receivable or payable; days to pay |
| Input type | int |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.credit_days` |

##### `party.over_limit_action`

|  |  |
|---|---|
| Purpose | Warn or block when the credit limit is crossed |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Warn, Block |
| Formula | — |
| Used in | — |
| Database mapping | `party.over_limit_action` |

##### `party.overdue_block_days`

|  |  |
|---|---|
| Purpose | Block new sales if a bill is overdue more than this many days |
| Input type | int |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.overdue_block_days` |

##### `party.default_rate`

|  |  |
|---|---|
| Purpose | Usual sizing rate per beam with this party |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.default_rate` |

##### `party.rate_grey_m`

|  |  |
|---|---|
| Purpose | Usual sale rate of one meter of grey cloth |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_grey_m` |

##### `party.rate_printed_m`

|  |  |
|---|---|
| Purpose | Usual sale rate of one meter of printed cloth |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_printed_m` |

##### `party.rate_packed_m`

|  |  |
|---|---|
| Purpose | Usual sale rate of one meter of packed cloth |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_packed_m` |

##### `party.rate_printing_m`

|  |  |
|---|---|
| Purpose | Usual printing charge per meter |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_printing_m` |

##### `party.rate_packing_pc`

|  |  |
|---|---|
| Purpose | Usual packing charge per piece |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_packing_pc` |

##### `party.rate_conversion_pick`

|  |  |
|---|---|
| Purpose | Usual job-work fee per pick |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.rate_conversion_pick` |

##### `party.delivery_addresses`

|  |  |
|---|---|
| Purpose | Places where this party takes delivery, one address per line |
| Input type | lines |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.delivery_addresses` |

##### `party.cloth_held`

|  |  |
|---|---|
| Purpose | Meters of cloth now lying with this processor |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of stock movements at this processor |
| Used in | — |
| Database mapping | Needs Verification |

##### `party.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `party.active` |

### 10.2 Quality Master

**Navigation path:** Masters → Quality Master · **Status:** Technical Verification Pending

![Quality Master ](screenshots/masters_qualities_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | quality_name |
| 6 | tana_count |
| 7 | tana_yarn_type |
| 8 | bana_count |
| 9 | bana_yarn_type |
| 10 | epi |
| 11 | ppi |
| 12 | width_in |
| 13 | weave |
| 14 | tana_crimp_pct |
| 15 | bana_crimp_pct |
| 16 | wastage_pct |
| 17 | reed_count |
| 18 | ends_per_dent |
| 19 | selvedge_ends |
| 20 | than_length |
| 21 | sale_rate |
| 22 | rate_printed |
| 23 | rate_packed |
| 24 | conversion_rate |
| 25 | total_ends |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `quality.quality_name`

|  |  |
|---|---|
| Purpose | Full recipe in the market format |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.quality_name` |

##### `quality.tana_count`

|  |  |
|---|---|
| Purpose | Thickness of the warp yarn. Higher count = finer, thinner yarn |
| Input type | number |
| Source | Manual |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.tana_count` |

##### `quality.tana_yarn_type`

|  |  |
|---|---|
| Purpose | Material of the warp yarn |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cotton, PC, Polyester, Other |
| Formula | — |
| Used in | — |
| Database mapping | `quality.tana_yarn_type` |

##### `quality.bana_count`

|  |  |
|---|---|
| Purpose | Thickness of the weft yarn |
| Input type | number |
| Source | Manual |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.bana_count` |

##### `quality.bana_yarn_type`

|  |  |
|---|---|
| Purpose | Material of the weft yarn |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cotton, PC, Polyester, Other |
| Formula | — |
| Used in | — |
| Database mapping | `quality.bana_yarn_type` |

##### `quality.epi`

|  |  |
|---|---|
| Purpose | Number of tana threads side by side in one inch of cloth width |
| Input type | number |
| Source | Manual |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.epi` |

##### `quality.ppi`

|  |  |
|---|---|
| Purpose | How many bana (weft) threads are packed into one inch of cloth along its length. More picks = heavier, closer cloth, and the loom takes longer to weave a meter. |
| Input type | number |
| Source | Manual |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | picks for pay, meters from counter, bana per meter |
| Database mapping | `quality.ppi` |

##### `quality.width_in`

|  |  |
|---|---|
| Purpose | Width of the finished grey cloth, in inches |
| Input type | number |
| Source | Manual |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.width_in` |

##### `quality.weave`

|  |  |
|---|---|
| Purpose | Pattern in which tana and bana cross |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Plain, Twill, Satin, Dobby, Other |
| Formula | — |
| Used in | — |
| Database mapping | `quality.weave` |

##### `quality.tana_crimp_pct`

|  |  |
|---|---|
| Purpose | Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_tana_crimp_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.tana_crimp_pct` |

##### `quality.bana_crimp_pct`

|  |  |
|---|---|
| Purpose | Extra bana length; cloth on the loom (reed width) is wider than finished cloth |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_bana_crimp_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.bana_crimp_pct` |

##### `quality.wastage_pct`

|  |  |
|---|---|
| Purpose | Normal yarn loss in sizing and weaving |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | setting_wastage_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.wastage_pct` |

##### `quality.sale_rate`

|  |  |
|---|---|
| Purpose | Default price per meter (grey, printed) and per piece (packed) |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.sale_rate` |

##### `quality.reed_count`

|  |  |
|---|---|
| Purpose | Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana) |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.reed_count` |

##### `quality.ends_per_dent`

|  |  |
|---|---|
| Purpose | Tana threads passed through each dent |
| Input type | int |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.ends_per_dent` |

##### `quality.selvedge_ends`

|  |  |
|---|---|
| Purpose | Extra tana threads at both edges (kinara) to make strong edges |
| Input type | int |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.selvedge_ends` |

##### `quality.than_length`

|  |  |
|---|---|
| Purpose | Normal length of one roll |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.than_length` |

##### `quality.rate_printed`

|  |  |
|---|---|
| Purpose | Default price per meter of printed cloth |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.rate_printed` |

##### `quality.rate_packed`

|  |  |
|---|---|
| Purpose | Default price per piece of packed cloth |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.rate_packed` |

##### `quality.conversion_rate`

|  |  |
|---|---|
| Purpose | Default job-work fee per pick |
| Input type | number |
| Source | Manual |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.conversion_rate` |

##### `quality.quality_code`

|  |  |
|---|---|
| Purpose | Short code for this cloth recipe |
| Input type | Auto-no. |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.quality_code` |

##### `quality.total_ends`

|  |  |
|---|---|
| Purpose | All tana threads across the beam |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | EPI × Width + Selvedge |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.reed_width`

|  |  |
|---|---|
| Purpose | Width of the tana in the reed, before the cloth narrows |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Width × (1 + Bana Crimp) |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.tana_lbs_m`

|  |  |
|---|---|
| Purpose | Weight of tana yarn in one meter of cloth |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count) |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.bana_lbs_m`

|  |  |
|---|---|
| Purpose | Weight of bana yarn in one meter of cloth |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count) |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.yarn_lbs_m`

|  |  |
|---|---|
| Purpose | Total yarn to buy for one meter |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Tana + Bana Pounds/m) × (1 + Wastage) |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.picks_per_m`

|  |  |
|---|---|
| Purpose | Picks in one meter; used for pick-based pay and conversion bills |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | PPI × 39.37 |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.gsm`

|  |  |
|---|---|
| Purpose | Weight of one square meter of cloth in grams |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Tana + Bana Pounds/m) × 453.59 ÷ (Width × 0.0254) |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.expected_m_day`

|  |  |
|---|---|
| Purpose | Meters one loom can weave in a day, per loom type |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | RPM × 60 × 24 × target efficiency ÷ picks per meter |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.contract_rate`

|  |  |
|---|---|
| Purpose | Weaver rate per meter for each grade |
| Input type | Linked (Rate Card) |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.latest_cost`

|  |  |
|---|---|
| Purpose | Latest cost of one meter, from the Cost Sheet |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the Cost Sheet |
| Used in | — |
| Database mapping | Needs Verification |

##### `quality.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `quality.active` |

### 10.3 Looms

**Navigation path:** Masters → Looms · **Status:** Technical Verification Pending

![Looms ](screenshots/masters_looms_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | loom_no |
| 8 | loom_type |
| 9 | width_in |
| 10 | double_beam |
| 11 | rpm |
| 12 | hall |
| 13 | weavers |
| 14 | efficiency_target |
| 15 | preview_quality |
| 16 | max_m_hour |
| 17 | expected_m_day |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `loom.loom_no`

|  |  |
|---|---|
| Purpose | Number of the loom |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.loom_no` |

##### `loom.loom_type`

|  |  |
|---|---|
| Purpose | Kind of loom |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Normal Power Loom, Automatic Loom, Air Jet |
| Formula | — |
| Used in | — |
| Database mapping | `loom.loom_type` |

##### `loom.width_in`

|  |  |
|---|---|
| Purpose | Widest cloth the loom can weave, in inches |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.width_in` |

##### `loom.double_beam`

|  |  |
|---|---|
| Purpose | Tick if the loom runs two beams |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.double_beam` |

##### `loom.double_beam_text`

|  |  |
|---|---|
| Purpose | Whether the loom runs two beams |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `loom.rpm`

|  |  |
|---|---|
| Purpose | Picks the loom throws per minute |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.rpm` |

##### `loom.hall`

|  |  |
|---|---|
| Purpose | Hall or shed where the loom stands |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.hall` |

##### `loom.weavers`

|  |  |
|---|---|
| Purpose | Usual weaver of each shift |
| Input type | weavers |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.weavers` |

##### `loom.weaver_names`

|  |  |
|---|---|
| Purpose | Names of the usual weavers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `loom.default_weaver_id`

|  |  |
|---|---|
| Purpose | Old single weaver setting; use Weavers by Shift |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.default_weaver_id` |

##### `loom.efficiency_target`

|  |  |
|---|---|
| Purpose | Efficiency we aim for on this loom |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.efficiency_target` |

##### `loom.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `loom.active` |

### 10.4 Process Types and Designs

**Navigation path:** Masters → Process Types and Designs · **Status:** Technical Verification Pending

#### Tab: Process Types

![Process Types and Designs Process Types](screenshots/masters_process_types_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | input_stages |
| 9 | output_stage |
| 10 | output_unit |
| 11 | allowed_loss_pct |
| 12 | normal_days |
| 13 | charge_basis |
| 14 | bill_on |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `process_type.name`

|  |  |
|---|---|
| Purpose | Name of the work done outside or in-house, such as Printing |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.name` |

##### `process_type.input_stages`

|  |  |
|---|---|
| Purpose | Kinds of cloth that may be sent for this work |
| Input type | multi |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.input_stages` |

##### `process_type.output_stage`

|  |  |
|---|---|
| Purpose | What the cloth becomes after this work |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.output_stage` |

##### `process_type.output_unit`

|  |  |
|---|---|
| Purpose | Unit in which the finished goods come back |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | m, pcs, pack, carton, bale |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.output_unit` |

##### `process_type.allowed_loss_pct`

|  |  |
|---|---|
| Purpose | Loss that is accepted, as a percentage of what was sent |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.allowed_loss_pct` |

##### `process_type.normal_days`

|  |  |
|---|---|
| Purpose | Days the work normally takes |
| Input type | int |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.normal_days` |

##### `process_type.charge_basis`

|  |  |
|---|---|
| Purpose | How the processor charges for the work |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter received, Per meter sent, Per piece, Lump sum |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.charge_basis` |

##### `process_type.bill_on`

|  |  |
|---|---|
| Purpose | Whether a bill is made when cloth is sent or when it comes back |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Receipt, Issue |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.bill_on` |

##### `process_type.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `process_type.active` |

#### Tab: Designs

![Process Types and Designs Designs](screenshots/masters_process_types_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | design_no |
| 8 | name |
| 9 | process_type_id |
| 10 | colour_ways |
| 11 | standard_rate |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `design.design_no`

|  |  |
|---|---|
| Purpose | Design or print number |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `design.design_no` |

##### `design.name`

|  |  |
|---|---|
| Purpose | Name of the design |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `design.name` |

##### `design.process_type_id`

|  |  |
|---|---|
| Purpose | Work this design belongs to |
| Input type | ref |
| Source | Needs Verification (list: process_type) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Packing, Printing |
| Formula | — |
| Used in | — |
| Database mapping | `design.process_type_id` |

##### `design.colour_ways`

|  |  |
|---|---|
| Purpose | Colours this design is made in, one per line |
| Input type | lines |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `design.colour_ways` |

##### `design.standard_rate`

|  |  |
|---|---|
| Purpose | Usual rate for this design |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `design.standard_rate` |

##### `design.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `design.active` |

#### Tab: Packing Specs

![Process Types and Designs Packing Specs](screenshots/masters_process_types_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | piece_length_m |
| 9 | pieces_per_pack |
| 10 | packs_per_carton |
| 11 | material_cost_per_piece |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `packing_spec.name`

|  |  |
|---|---|
| Purpose | Name of this way of packing |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.name` |

##### `packing_spec.piece_length_m`

|  |  |
|---|---|
| Purpose | Length of one packed piece in meters |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.piece_length_m` |

##### `packing_spec.pieces_per_pack`

|  |  |
|---|---|
| Purpose | Pieces in one pack |
| Input type | int |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.pieces_per_pack` |

##### `packing_spec.packs_per_carton`

|  |  |
|---|---|
| Purpose | Packs in one carton |
| Input type | int |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.packs_per_carton` |

##### `packing_spec.material_cost_per_piece`

|  |  |
|---|---|
| Purpose | Cost of packing material used on one piece |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.material_cost_per_piece` |

##### `packing_spec.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `packing_spec.active` |

### 10.5 Expense Heads

**Navigation path:** Masters → Expense Heads · **Status:** Technical Verification Pending

![Expense Heads ](screenshots/masters_expense_heads_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | cost_group |
| 9 | include_in_cost |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `expense_head.name`

|  |  |
|---|---|
| Purpose | Name of the expense head |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `expense_head.name` |

##### `expense_head.cost_group`

|  |  |
|---|---|
| Purpose | Fixed or variable cost |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Fixed, Variable |
| Formula | — |
| Used in | — |
| Database mapping | `expense_head.cost_group` |

##### `expense_head.include_in_cost`

|  |  |
|---|---|
| Purpose | Count this expense in cost per meter |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `expense_head.include_in_cost` |

##### `expense_head.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `expense_head.active` |

### 10.6 Cash and Bank Accounts

**Navigation path:** Masters → Cash and Bank Accounts · **Status:** Technical Verification Pending

![Cash and Bank Accounts ](screenshots/masters_accounts_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | type |
| 9 | bank |
| 10 | account_no |
| 11 | iban |
| 12 | opening_balance |
| 13 | opening_date |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `account.name`

|  |  |
|---|---|
| Purpose | Name of the cash or bank account |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.name` |

##### `account.type`

|  |  |
|---|---|
| Purpose | Cash or bank |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cash, Bank, Mobile wallet |
| Formula | — |
| Used in | — |
| Database mapping | `account.type` |

##### `account.bank`

|  |  |
|---|---|
| Purpose | Bank name |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.bank` |

##### `account.account_no`

|  |  |
|---|---|
| Purpose | Bank account number |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.account_no` |

##### `account.iban`

|  |  |
|---|---|
| Purpose | International bank account number (IBAN) |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.iban` |

##### `account.opening_balance`

|  |  |
|---|---|
| Purpose | Money in the account at the start |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.opening_balance` |

##### `account.opening_date`

|  |  |
|---|---|
| Purpose | Date the opening balance is as of |
| Input type | date |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.opening_date` |

##### `account.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `account.active` |

### 10.7 Lists

**Navigation path:** Masters → Lists · **Status:** Technical Verification Pending

![Lists ](screenshots/masters_lists_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | kind |
| 8 | name |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| New | Clears the form for a new entry. Unsaved typing is lost. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

#### Fields

##### `list_item.kind`

|  |  |
|---|---|
| Purpose | Which list this item belongs to |
| Input type | choice |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Shift, Stop Reason, Grade, Yarn Type, Unit, Waste Type, Job |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.kind` |

##### `list_item.code`

|  |  |
|---|---|
| Purpose | Short code |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.code` |

##### `list_item.name`

|  |  |
|---|---|
| Purpose | Name |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.name` |

##### `list_item.hours`

|  |  |
|---|---|
| Purpose | Length of the shift in hours |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.hours` |

##### `list_item.sale_rate_pct`

|  |  |
|---|---|
| Purpose | Grade's sale price as a percentage of grade A |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.sale_rate_pct` |

##### `list_item.disposal_action`

|  |  |
|---|---|
| Purpose | Usual way to dispose of this waste |
| Input type | choice |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | Sell, Reuse, Give away, Write off, Return to client |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.disposal_action` |

##### `list_item.active`

|  |  |
|---|---|
| Purpose | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `list_item.active` |


## 11. Reports

### 11.1 Production

**Navigation path:** Reports → Production · **Status:** Technical Verification Pending

![Production ](screenshots/reports_production_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.2 Stock

**Navigation path:** Reports → Stock · **Status:** Technical Verification Pending

![Stock ](screenshots/reports_stock_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.3 Wastage

**Navigation path:** Reports → Wastage · **Status:** Technical Verification Pending

![Wastage ](screenshots/reports_wastage_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.4 Processing

**Navigation path:** Reports → Processing · **Status:** Technical Verification Pending

![Processing ](screenshots/reports_processing_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.5 Finance

**Navigation path:** Reports → Finance · **Status:** Technical Verification Pending

![Finance ](screenshots/reports_finance_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.6 Payroll

**Navigation path:** Reports → Payroll · **Status:** Technical Verification Pending

![Payroll ](screenshots/reports_payroll_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 11.7 Cost and Profit

**Navigation path:** Reports → Cost and Profit · **Status:** Technical Verification Pending

![Cost and Profit ](screenshots/reports_cost_profit_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |


## 12. Admin

### 12.1 Users

**Navigation path:** Admin → Users · **Status:** Technical Verification Pending

![Users ](screenshots/admin_users_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | Change role |
| 6 | Deactivate |
| 7 | Refresh |
| 8 | Save employee and language |
| 9 | Reset password |
| 10 | The sign-in already exists (made in the Supabase dashboard) |
| 11 | Add user |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Add user | Needs Verification | Needs Verification |
| Change role | Needs Verification | Needs Verification |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Deactivate | Marks the selected master record inactive (or active again). Nothing is deleted. | Changes |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Refresh | Needs Verification | Needs Verification |
| Reset password | Needs Verification | Needs Verification |
| Save employee and language | Needs Verification | Needs Verification |
| The sign-in already exists (made in the Supabase dashboard) | Needs Verification | Needs Verification |

### 12.2 Roles and Permissions

**Navigation path:** Admin → Roles and Permissions · **Status:** Technical Verification Pending

![Roles and Permissions ](screenshots/admin_roles_0.png)

| No | Screen |
|---|---|
| 1 | Copy this role |
| 2 | Override credit limit |
| 3 | See costs and profit |
| 4 | See salaries and pay rates |
| 5 | Approve large expenses |
| 6 | Lock a month |
| 7 | Approve large advances |
| 8 | Manage Feature Control |
| 9 | Manage Field Visibility |
| 10 | Edit Field Help |
| 11 | Save permissions |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Approve large advances | Needs Verification | Needs Verification |
| Approve large expenses | Needs Verification | Needs Verification |
| Copy this role | Needs Verification | Needs Verification |
| Edit Field Help | Needs Verification | Needs Verification |
| Lock a month | Needs Verification | Needs Verification |
| Manage Feature Control | Needs Verification | Needs Verification |
| Manage Field Visibility | Needs Verification | Needs Verification |
| Override credit limit | Needs Verification | Needs Verification |
| Save permissions | Needs Verification | Needs Verification |
| See costs and profit | Needs Verification | Needs Verification |
| See salaries and pay rates | Needs Verification | Needs Verification |

### 12.3 Field Visibility

**Navigation path:** Admin → Field Visibility · **Status:** Technical Verification Pending

![Field Visibility ](screenshots/admin_field_visibility_0.png)

| No | Screen |
|---|---|
| 1 | Copy from role |
| 2 | Reset |
| 3 | Preview |
| 4 | Save |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Copy from role | Needs Verification | Needs Verification |
| Preview | Needs Verification | Needs Verification |
| Reset | Needs Verification | Needs Verification |
| Save | Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under the form says why and nothing is saved. | Creates or changes |

### 12.4 Feature Control

**Navigation path:** Admin → Feature Control · **Status:** Technical Verification Pending

![Feature Control ](screenshots/admin_feature_control_0.png)

| No | Screen |
|---|---|
| 1 | Turn off |
| 2 | Check |
| 3 | Turn off |
| 4 | Check |
| 5 | Turn off |
| 6 | Check |
| 7 | Turn off |
| 8 | Check |
| 9 | Turn off |
| 10 | Check |
| 11 | Turn off |
| 12 | Check |
| 13 | Turn off |
| 14 | Check |
| 15 | Turn off |
| 16 | Check |
| 17 | Turn off |
| 18 | Check |
| 19 | Turn off |
| 20 | Check |
| 21 | Turn off |
| 22 | Check |
| 23 | Turn off |
| 24 | Check |
| 25 | Turn off |
| 26 | Check |
| 27 | Turn off |
| 28 | Check |
| 29 | Turn on |
| 30 | Check |
| 31 | Turn on |
| 32 | Check |
| 33 | Turn on |
| 34 | Check |
| 35 | Turn on |
| 36 | Check |
| 37 | Turn on |
| 38 | Check |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Check | Needs Verification | Needs Verification |
| Turn off | Needs Verification | Needs Verification |
| Turn on | Needs Verification | Needs Verification |

### 12.5 Field Help

**Navigation path:** Admin → Field Help · **Status:** Technical Verification Pending

![Field Help ](screenshots/admin_field_help_0.png)

| No | Screen |
|---|---|
| 1 | Missing help |
| 2 | Edit |
| 3 | History |
| 4 | Reset to default |
| 5 | Import |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Edit | Changes the selected invoice before it is printed or decided. | Changes |
| Excel | Exports the list to an .xlsx file. | No |
| History | Needs Verification | Needs Verification |
| Import | Needs Verification | Needs Verification |
| Missing help | Needs Verification | Needs Verification |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Reset to default | Needs Verification | Needs Verification |

### 12.6 Audit Log

**Navigation path:** Admin → Audit Log · **Status:** Technical Verification Pending

![Audit Log ](screenshots/admin_audit_log_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |
| Show | Needs Verification | Needs Verification |

### 12.7 Integrity Check

**Navigation path:** Admin → Integrity Check · **Status:** Technical Verification Pending

![Integrity Check ](screenshots/admin_integrity_check_0.png)

| No | Screen |
|---|---|
| 1 | Check this PC |
| 2 | Check on the server |
| 3 | Latest server result |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Check on the server | Needs Verification | Needs Verification |
| Check this PC | Needs Verification | Needs Verification |
| Columns | Chooses which list columns are shown. The choice is not remembered after restart. | No |
| Excel | Exports the list to an .xlsx file. | No |
| Latest server result | Needs Verification | Needs Verification |
| PDF | Exports the list to a PDF file. | No |
| Print | Prints the list. | No |

### 12.8 Settings

**Navigation path:** Admin → Settings · **Status:** Technical Verification Pending

#### Tab: Factory

![Settings Factory](screenshots/admin_settings_0.png)

| No | Screen |
|---|---|
| 1 | Choose image |
| 2 | Remove |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Choose image | Needs Verification | Needs Verification |
| Remove | Needs Verification | Needs Verification |

#### Tab: Yarn and weaving

![Settings Yarn and weaving](screenshots/admin_settings_1.png)

#### Tab: Workers

![Settings Workers](screenshots/admin_settings_2.png)

#### Tab: Sales, processing and money

![Settings Sales, processing and money](screenshots/admin_settings_3.png)

#### Tab: Display, access and PCs

![Settings Display, access and PCs](screenshots/admin_settings_4.png)

#### Tab: Number series

![Settings Number series](screenshots/admin_settings_5.png)

#### Tab: Backup

![Settings Backup](screenshots/admin_settings_6.png)

| No | Screen |
|---|---|
| 1 | Save backup settings |
| 2 | Back up now |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Back up now | Needs Verification | Needs Verification |
| Save backup settings | Needs Verification | Needs Verification |

#### Tab: This PC

![Settings This PC](screenshots/admin_settings_7.png)

| No | Screen |
|---|---|
| 1 | Save PC code |

#### Buttons and actions

| Action | What it does | Changes data |
|---|---|---|
| Save PC code | Needs Verification | Needs Verification |


## A. Fields: other screens, views and reports

#### bana_issue

##### `bana_issue.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bana_issue.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bana_issue.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `bana_issue.loom_id`

|  |  |
|---|---|
| Purpose | Loom that receives the bana |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.beam_id`

|  |  |
|---|---|
| Purpose | Which beam, on a two-beam loom |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.bana_lot_id`

|  |  |
|---|---|
| Purpose | Bana yarn lot given to the loom |
| Input type | ref |
| Source | Needs Verification (list: bana_lots) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bana_lot_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.bana_lbs`

|  |  |
|---|---|
| Purpose | Bana yarn given to the loom, in Pounds |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bana_lbs']`, doc_type `bana_issue` (Inferred) |

#### beam_finish

##### `beam_finish.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.load_id`

|  |  |
|---|---|
| Purpose | Beam loading that is being finished |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.meters_left`

|  |  |
|---|---|
| Purpose | Tana left on the beam, in meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.beam_end`

|  |  |
|---|---|
| Purpose | What to do with the left yarn: waste or reuse |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_finish.last_than_crosses`

|  |  |
|---|---|
| Purpose | The last than will be cut together with the next beam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### beam_transfer

##### `beam_transfer.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_transfer.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_transfer.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_transfer.loom_id`

|  |  |
|---|---|
| Purpose | Loom the beam is on now |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['loom_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.beam_id`

|  |  |
|---|---|
| Purpose | Which beam, on a two-beam loom |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['beam_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.to_loom_id`

|  |  |
|---|---|
| Purpose | Loom the beam moves to |
| Input type | ref |
| Source | Needs Verification (list: free_looms) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['to_loom_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.meters_left`

|  |  |
|---|---|
| Purpose | Tana left on the beam when moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `beam_transfer.move_reason`

|  |  |
|---|---|
| Purpose | Why the beam is moved |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['move_reason']`, doc_type `beam_transfer` (Inferred) |

#### cash_book

##### `cash_book.date`

|  |  |
|---|---|
| Purpose | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.source`

|  |  |
|---|---|
| Purpose | Payment, receipt, expense and so on |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.reference`

|  |  |
|---|---|
| Purpose | Number of the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.party_head`

|  |  |
|---|---|
| Purpose | Party, head or worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.money_in`

|  |  |
|---|---|
| Purpose | Money received |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.money_out`

|  |  |
|---|---|
| Purpose | Money paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `cash_book.balance`

|  |  |
|---|---|
| Purpose | Balance after the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### client_yarn_return

##### `client_yarn_return.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.order_id`

|  |  |
|---|---|
| Purpose | Job Work Order the yarn came in for |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['order_id']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.party_id`

|  |  |
|---|---|
| Purpose | Client the yarn goes back to |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.lot_id`

|  |  |
|---|---|
| Purpose | Client yarn lot that is being returned |
| Input type | ref |
| Source | Needs Verification (list: client_lots) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lot_id']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.lbs`

|  |  |
|---|---|
| Purpose | Weight returned in pounds |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['lbs']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.return_reason`

|  |  |
|---|---|
| Purpose | Why the yarn goes back |
| Input type | text |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['return_reason']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.vehicle_no`

|  |  |
|---|---|
| Purpose | Vehicle that carries the yarn |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `client_yarn_return` (Inferred) |

#### dashboard

##### `dashboard.they_owe`

|  |  |
|---|---|
| Purpose | Total receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.we_owe`

|  |  |
|---|---|
| Purpose | Total payable to parties |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.due_this_week`

|  |  |
|---|---|
| Purpose | Bills to pay in 7 days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.overdue_buyers`

|  |  |
|---|---|
| Purpose | Invoices past their due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.cash_in_hand`

|  |  |
|---|---|
| Purpose | Money in cash accounts |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.bank_balance`

|  |  |
|---|---|
| Purpose | Money in banks and wallets |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_cheques`

|  |  |
|---|---|
| Purpose | Received cheques not cleared |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.over_limit`

|  |  |
|---|---|
| Purpose | Buyers above their credit limit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.sales_month`

|  |  |
|---|---|
| Purpose | Sales less returns this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.expenses_month`

|  |  |
|---|---|
| Purpose | Expenses, salaries and contract earnings |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.meters_month`

|  |  |
|---|---|
| Purpose | Meters doffed this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.cost_per_meter`

|  |  |
|---|---|
| Purpose | Rough cost of one meter so far |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.where_is`

|  |  |
|---|---|
| Purpose | Cloth at each stage |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.too_long`

|  |  |
|---|---|
| Purpose | Cloth at processors beyond the alert days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.owed_workers`

|  |  |
|---|---|
| Purpose | Net payable to workers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.advances_out`

|  |  |
|---|---|
| Purpose | Total receivable from workers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_boras`

|  |  |
|---|---|
| Purpose | Yarn lots with stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_sizings`

|  |  |
|---|---|
| Purpose | Sizing orders not fully back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.looms`

|  |  |
|---|---|
| Purpose | Looms by status |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.unsold`

|  |  |
|---|---|
| Purpose | Cloth older than the set days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.awaiting_dispatch`

|  |  |
|---|---|
| Purpose | Sold and not yet left |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_exits`

|  |  |
|---|---|
| Purpose | Gatepasses not yet left |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.integrity_alerts`

|  |  |
|---|---|
| Purpose | Balances that do not add up |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `dashboard.approvals`

|  |  |
|---|---|
| Purpose | Requests waiting for approval |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### debit_note

##### `debit_note.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.party_id`

|  |  |
|---|---|
| Purpose | Party the claim is against |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.amount`

|  |  |
|---|---|
| Purpose | Amount claimed from the party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.bill_id`

|  |  |
|---|---|
| Purpose | Bill that the claim reduces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `debit_note.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### final_settlement

##### `final_settlement.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.employee_id`

|  |  |
|---|---|
| Purpose | Worker who is leaving |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['employee_id']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.paid_from`

|  |  |
|---|---|
| Purpose | Account the money is paid from or received into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['paid_from']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.notes`

|  |  |
|---|---|
| Purpose | Note on the settlement |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.month`

|  |  |
|---|---|
| Purpose | Salary month settled |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.working_days`

|  |  |
|---|---|
| Purpose | Working days of a month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.days_present`

|  |  |
|---|---|
| Purpose | Days worked up to the leaving date |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['days_present']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.ot_hours`

|  |  |
|---|---|
| Purpose | Overtime hours not yet paid |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['ot_hours']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.deduction_reason`

|  |  |
|---|---|
| Purpose | Why money is deducted |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['deduction_reason']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.write_off`

|  |  |
|---|---|
| Purpose | Owner writes off what is still receivable from the worker |
| Input type | check |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['write_off']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.write_off_reason`

|  |  |
|---|---|
| Purpose | Why it is written off |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['write_off_reason']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.monthly_salary`

|  |  |
|---|---|
| Purpose | Salary of a full month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.earned_salary`

|  |  |
|---|---|
| Purpose | Salary up to the leaving date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.ot_amount`

|  |  |
|---|---|
| Purpose | Money for the overtime |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.bonus`

|  |  |
|---|---|
| Purpose | Extra money given on leaving |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['bonus']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.gross`

|  |  |
|---|---|
| Purpose | Salary, overtime and bonus together |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.other_deduction`

|  |  |
|---|---|
| Purpose | Money taken off, with a reason |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['other_deduction']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.balance_before`

|  |  |
|---|---|
| Purpose | Ledger balance before this entry; minus = receivable from worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.advance_outstanding`

|  |  |
|---|---|
| Purpose | Advances not yet recovered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.amount`

|  |  |
|---|---|
| Purpose | Money paid to the worker now |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.received`

|  |  |
|---|---|
| Purpose | Cash the worker pays back |
| Input type | number |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.written_off_amount`

|  |  |
|---|---|
| Purpose | Money forgiven |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.expense_head`

|  |  |
|---|---|
| Purpose | Expense head that carries a write-off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `final_settlement.balance_after`

|  |  |
|---|---|
| Purpose | Balance left after settling; 0 = closed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### month_lock

##### `month_lock.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.month`

|  |  |
|---|---|
| Purpose | Month to lock or unlock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.locked`

|  |  |
|---|---|
| Purpose | Ticked = no more changes in the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.cost_per_meter`

|  |  |
|---|---|
| Purpose | Grey cost per meter at the lock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `month_lock.notes`

|  |  |
|---|---|
| Purpose | Notes |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### waste_sale

##### `waste_sale.doc_no`

|  |  |
|---|---|
| Purpose | Number of this entry, given by the app |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_sale.date`

|  |  |
|---|---|
| Purpose | Date of the entry |
| Input type | date |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['date']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.status`

|  |  |
|---|---|
| Purpose | Whether the entry is active or cancelled |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_sale.created_by`

|  |  |
|---|---|
| Purpose | User who made the entry |
| Input type | Needs Verification |
| Source | System-generated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_sale.party_id`

|  |  |
|---|---|
| Purpose | Buyer of the waste |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['party_id']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.weight`

|  |  |
|---|---|
| Purpose | Waste sold, in Pounds |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['weight']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.rate`

|  |  |
|---|---|
| Purpose | Price of one Pound of waste |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['rate']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.credit_days`

|  |  |
|---|---|
| Purpose | Days the buyer has to pay |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['credit_days']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.received_now`

|  |  |
|---|---|
| Purpose | Money received at the time of sale |
| Input type | number |
| Source | Needs Verification |
| Required | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_now']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.received_into`

|  |  |
|---|---|
| Purpose | Cash or bank account that got the money |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['received_into']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.vehicle_no`

|  |  |
|---|---|
| Purpose | Number of the vehicle that carried the goods |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.notes`

|  |  |
|---|---|
| Purpose | Any remark you want to keep |
| Input type | text |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | `document.data['notes']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.amount`

|  |  |
|---|---|
| Purpose | Sale amount |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Weight × Rate per Pound |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_sale.due_date`

|  |  |
|---|---|
| Purpose | Last date to pay |
| Input type | Calc |
| Source | Calculated |
| Required | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date plus credit days |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_sale.gatepass_no`

|  |  |
|---|---|
| Purpose | Record of sold goods leaving the factory in a vehicle |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

#### waste_stock

##### `waste_stock.label`

|  |  |
|---|---|
| Purpose | Type of waste |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_stock.in_lbs`

|  |  |
|---|---|
| Purpose | Pounds that came into waste |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_stock.sold`

|  |  |
|---|---|
| Purpose | Pounds sold |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_stock.disposed`

|  |  |
|---|---|
| Purpose | Waste disposed of |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_stock.adjusted`

|  |  |
|---|---|
| Purpose | Quantity changed by stock adjustments |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `waste_stock.balance`

|  |  |
|---|---|
| Purpose | Pounds of waste now held |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Sum of stock movements |
| Used in | — |
| Database mapping | Needs Verification |

#### worker_earning

##### `worker_earning.entry_date`

|  |  |
|---|---|
| Purpose | Date the money was earned |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.employee_id`

|  |  |
|---|---|
| Purpose | Worker who earned it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.source`

|  |  |
|---|---|
| Purpose | Entry the earning came from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.quality_id`

|  |  |
|---|---|
| Purpose | Cloth quality of the work |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.grade`

|  |  |
|---|---|
| Purpose | Grade of the than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.quantity`

|  |  |
|---|---|
| Purpose | Meters, beams or days paid for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.rate`

|  |  |
|---|---|
| Purpose | Rate used when it was earned |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.amount`

|  |  |
|---|---|
| Purpose | Rupees earned or adjusted |
| Input type | Calc |
| Source | Calculated |
| Required | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Than meters × share × rate |
| Used in | — |
| Database mapping | Needs Verification |

##### `worker_earning.paid_on`

|  |  |
|---|---|
| Purpose | Payment that covered this earning, oldest earnings first |
| Input type | Needs Verification |
| Source | Needs Verification |
| Required | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Used in | — |
| Database mapping | Needs Verification |


## B. Roles and Permissions

| Role | Key | Actions |
|---|---|---|
| owner | dashboard | view |
| owner | dashboard.money_cards | view |
| owner | dashboard.cost_cards | view |
| owner | operations.bora_entry | view, add, edit, cancel |
| owner | operations.purchase_return | view, add, edit, cancel |
| owner | operations.sizing_input | view, add, edit, cancel |
| owner | operations.sizing_output | view, add, edit, cancel |
| owner | operations.direct_beam_receipt | view, add, edit, cancel |
| owner | operations.beam_loading | view, add, edit, cancel |
| owner | operations.daily_production | view, add, edit, cancel |
| owner | operations.doffing | view, add, edit, cancel |
| owner | operations.loom_status | view, add, edit, cancel |
| owner | operations.job_work_orders | view, add, edit, cancel |
| owner | processing.process_issue | view, add, edit, cancel |
| owner | processing.process_receipt | view, add, edit, cancel |
| owner | processing.inhouse_packing | view, add, edit, cancel |
| owner | processing.unpack | view, add, edit, cancel |
| owner | processing.processor_stock | view, add, edit, cancel |
| owner | inventory.stock_summary | view |
| owner | inventory.yarn_stock | view |
| owner | inventory.beam_stock | view |
| owner | inventory.grey_cloth_stock | view |
| owner | inventory.movement_history | view |
| owner | inventory.than_tools | view, add, edit, cancel |
| owner | inventory.yarn_use_change | view, add, edit, cancel |
| owner | inventory.stock_adjustment | view, add, edit, cancel |
| owner | inventory.opening_stock | view, add, edit, cancel |
| owner | inventory.waste | view, add, edit, cancel |
| owner | sales.invoice | view, add, edit, cancel |
| owner | sales.return | view, add, edit, cancel |
| owner | sales.job_work_delivery | view, add, edit, cancel |
| owner | sales.other_sales | view, add, edit, cancel |
| owner | sales.dispatch_gatepass | view, add, edit, cancel |
| owner | finance.payables | view, add, edit, cancel |
| owner | finance.receivables | view |
| owner | finance.party_ledger | view |
| owner | finance.make_payment | view, add, edit, cancel |
| owner | finance.receive_payment | view, add, edit, cancel |
| owner | masters.employees | view, add, edit |
| owner | payroll.earnings | view, add, edit, cancel |
| owner | payroll.advances | view, add, edit, cancel |
| owner | payroll.salary_sheet | view, add, edit, cancel |
| owner | payroll.contract_sheet | view, add, edit, cancel |
| owner | payroll.pay_worker | view, add, edit, cancel |
| owner | payroll.worker_ledger | view, add, edit, cancel |
| owner | payroll.rate_card | view, add, edit |
| owner | masters.parties | view, add, edit |
| owner | masters.qualities | view, add, edit |
| owner | masters.looms | view, add, edit |
| owner | masters.process_types | view, add, edit |
| owner | masters.credit_limits | edit |
| owner | reports.production | view |
| owner | reports.stock | view |
| owner | reports.wastage | view |
| owner | reports.processing | view |
| owner | reports.finance | view |
| owner | reports.payroll | view |
| owner | reports.cost_profit | view |
| owner | admin.users | view, add, edit |
| owner | admin.roles | view, add, edit |
| owner | admin.field_visibility | view, add, edit |
| owner | admin.feature_control | view, add, edit |
| owner | admin.field_help | view, add, edit |
| owner | admin.settings | view, add, edit |
| owner | admin.audit_log | view |
| owner | admin.integrity_check | view |
| owner | finance.cheque_register | view, add, edit |
| owner | finance.payment_invoices | view, add, edit, cancel |
| owner | finance.payment_approval | view, edit |
| owner | finance.cash_bank_book | view, add, edit, cancel |
| owner | finance.daily_expenses | view, add, edit, cancel |
| owner | finance.cost_sheet | view, add |
| owner | finance.payables | view, add, edit, cancel |
| owner | finance.manual_ledger | view, add, edit, cancel |
| owner | masters.expense_heads | view, add, edit |
| owner | masters.accounts | view, add, edit |
| owner | sales.gatepass_register | view |
| owner | payroll.attendance | view, add, edit, cancel |
| owner | masters.lists | view, add, edit |
| manager | dashboard | view |
| manager | dashboard.money_cards | none |
| manager | dashboard.cost_cards | none |
| manager | operations.bora_entry | view, add |
| manager | operations.purchase_return | view, add |
| manager | operations.sizing_input | view, add |
| manager | operations.sizing_output | view, add |
| manager | operations.direct_beam_receipt | view, add |
| manager | operations.beam_loading | view, add |
| manager | operations.daily_production | view, add |
| manager | operations.doffing | view, add |
| manager | operations.loom_status | view, add |
| manager | operations.job_work_orders | view, add |
| manager | processing.process_issue | view, add |
| manager | processing.process_receipt | view, add |
| manager | processing.inhouse_packing | view, add |
| manager | processing.unpack | view, add |
| manager | processing.processor_stock | view, add |
| manager | inventory.stock_summary | view |
| manager | inventory.yarn_stock | view |
| manager | inventory.beam_stock | view |
| manager | inventory.grey_cloth_stock | view |
| manager | inventory.movement_history | view |
| manager | inventory.than_tools | view, add |
| manager | inventory.yarn_use_change | view, add |
| manager | inventory.stock_adjustment | none |
| manager | inventory.opening_stock | none |
| manager | inventory.waste | view, add |
| manager | sales.invoice | view, add |
| manager | sales.return | view, add |
| manager | sales.job_work_delivery | view, add |
| manager | sales.other_sales | view, add |
| manager | sales.dispatch_gatepass | view, add |
| manager | finance.payables | none |
| manager | finance.receivables | none |
| manager | finance.party_ledger | none |
| manager | finance.make_payment | none |
| manager | finance.receive_payment | none |
| manager | masters.employees | view |
| manager | payroll.earnings | none |
| manager | payroll.advances | none |
| manager | payroll.salary_sheet | none |
| manager | payroll.contract_sheet | none |
| manager | payroll.pay_worker | none |
| manager | payroll.worker_ledger | none |
| manager | payroll.rate_card | none |
| manager | masters.parties | view, add |
| manager | masters.qualities | view, add |
| manager | masters.looms | view, add |
| manager | masters.process_types | view, add |
| manager | masters.credit_limits | none |
| manager | reports.production | view |
| manager | reports.stock | view |
| manager | reports.wastage | view |
| manager | reports.processing | view |
| manager | reports.finance | none |
| manager | reports.payroll | none |
| manager | reports.cost_profit | none |
| manager | admin.users | none |
| manager | admin.roles | none |
| manager | admin.field_visibility | none |
| manager | admin.feature_control | none |
| manager | admin.field_help | none |
| manager | admin.settings | none |
| manager | admin.audit_log | none |
| manager | admin.integrity_check | none |
| manager | finance.cheque_register | view |
| manager | finance.payment_invoices | view, add |
| manager | finance.payment_approval | none |
| manager | finance.cash_bank_book | none |
| manager | finance.daily_expenses | view, add |
| manager | finance.cost_sheet | none |
| manager | finance.payables | none |
| manager | finance.manual_ledger | none |
| manager | masters.expense_heads | none |
| manager | masters.accounts | none |
| manager | sales.gatepass_register | none |
| manager | payroll.attendance | none |
| manager | masters.lists | none |
| accountant | dashboard | view |
| accountant | dashboard.money_cards | view |
| accountant | dashboard.cost_cards | view |
| accountant | operations.bora_entry | view |
| accountant | operations.purchase_return | view |
| accountant | operations.sizing_input | view |
| accountant | operations.sizing_output | view |
| accountant | operations.direct_beam_receipt | view |
| accountant | operations.beam_loading | view |
| accountant | operations.daily_production | view |
| accountant | operations.doffing | view |
| accountant | operations.loom_status | view |
| accountant | operations.job_work_orders | view |
| accountant | processing.process_issue | view |
| accountant | processing.process_receipt | view |
| accountant | processing.inhouse_packing | view |
| accountant | processing.unpack | view |
| accountant | processing.processor_stock | view |
| accountant | inventory.stock_summary | view |
| accountant | inventory.yarn_stock | view |
| accountant | inventory.beam_stock | view |
| accountant | inventory.grey_cloth_stock | view |
| accountant | inventory.movement_history | view |
| accountant | inventory.than_tools | view |
| accountant | inventory.yarn_use_change | view |
| accountant | inventory.stock_adjustment | view |
| accountant | inventory.opening_stock | view |
| accountant | inventory.waste | view, add, edit |
| accountant | sales.invoice | view |
| accountant | sales.return | view |
| accountant | sales.job_work_delivery | view |
| accountant | sales.other_sales | view |
| accountant | sales.dispatch_gatepass | view |
| accountant | finance.payables | view, add, edit, cancel |
| accountant | finance.receivables | view |
| accountant | finance.party_ledger | view |
| accountant | finance.make_payment | view, add, edit |
| accountant | finance.receive_payment | view, add, edit |
| accountant | masters.employees | view, add, edit |
| accountant | payroll.earnings | view, add, edit |
| accountant | payroll.advances | view, add, edit |
| accountant | payroll.salary_sheet | view, add, edit |
| accountant | payroll.contract_sheet | view, add, edit |
| accountant | payroll.pay_worker | view, add, edit |
| accountant | payroll.worker_ledger | view, add, edit |
| accountant | payroll.rate_card | view |
| accountant | masters.parties | view |
| accountant | masters.qualities | view |
| accountant | masters.looms | view |
| accountant | masters.process_types | view |
| accountant | masters.credit_limits | none |
| accountant | reports.production | view |
| accountant | reports.stock | view |
| accountant | reports.wastage | view |
| accountant | reports.processing | view |
| accountant | reports.finance | view |
| accountant | reports.payroll | view |
| accountant | reports.cost_profit | view |
| accountant | admin.users | none |
| accountant | admin.roles | none |
| accountant | admin.field_visibility | none |
| accountant | admin.feature_control | none |
| accountant | admin.field_help | none |
| accountant | admin.settings | none |
| accountant | admin.audit_log | view |
| accountant | admin.integrity_check | view |
| accountant | finance.cheque_register | view, add, edit |
| accountant | finance.payment_invoices | view, add, edit |
| accountant | finance.payment_approval | none |
| accountant | finance.cash_bank_book | view, add, edit, cancel |
| accountant | finance.daily_expenses | view, add, edit |
| accountant | finance.cost_sheet | view |
| accountant | finance.payables | view, add, edit, cancel |
| accountant | finance.manual_ledger | view, add |
| accountant | masters.expense_heads | view, add, edit |
| accountant | masters.accounts | view, add, edit |
| accountant | sales.gatepass_register | none |
| accountant | payroll.attendance | none |
| accountant | masters.lists | none |
| viewer | dashboard | view |
| viewer | dashboard.money_cards | none |
| viewer | dashboard.cost_cards | none |
| viewer | operations.bora_entry | view |
| viewer | operations.purchase_return | view |
| viewer | operations.sizing_input | view |
| viewer | operations.sizing_output | view |
| viewer | operations.direct_beam_receipt | view |
| viewer | operations.beam_loading | view |
| viewer | operations.daily_production | view |
| viewer | operations.doffing | view |
| viewer | operations.loom_status | view |
| viewer | operations.job_work_orders | view |
| viewer | processing.process_issue | view |
| viewer | processing.process_receipt | view |
| viewer | processing.inhouse_packing | view |
| viewer | processing.unpack | view |
| viewer | processing.processor_stock | view |
| viewer | inventory.stock_summary | view |
| viewer | inventory.yarn_stock | view |
| viewer | inventory.beam_stock | view |
| viewer | inventory.grey_cloth_stock | view |
| viewer | inventory.movement_history | view |
| viewer | inventory.than_tools | none |
| viewer | inventory.yarn_use_change | none |
| viewer | inventory.stock_adjustment | none |
| viewer | inventory.opening_stock | none |
| viewer | inventory.waste | view |
| viewer | sales.invoice | view |
| viewer | sales.return | view |
| viewer | sales.job_work_delivery | view |
| viewer | sales.other_sales | view |
| viewer | sales.dispatch_gatepass | view |
| viewer | finance.payables | none |
| viewer | finance.receivables | none |
| viewer | finance.party_ledger | none |
| viewer | finance.make_payment | none |
| viewer | finance.receive_payment | none |
| viewer | masters.employees | none |
| viewer | payroll.earnings | none |
| viewer | payroll.advances | none |
| viewer | payroll.salary_sheet | none |
| viewer | payroll.contract_sheet | none |
| viewer | payroll.pay_worker | none |
| viewer | payroll.worker_ledger | none |
| viewer | payroll.rate_card | none |
| viewer | masters.parties | view |
| viewer | masters.qualities | view |
| viewer | masters.looms | view |
| viewer | masters.process_types | view |
| viewer | masters.credit_limits | none |
| viewer | reports.production | view |
| viewer | reports.stock | view |
| viewer | reports.wastage | view |
| viewer | reports.processing | view |
| viewer | reports.finance | none |
| viewer | reports.payroll | none |
| viewer | reports.cost_profit | none |
| viewer | admin.users | none |
| viewer | admin.roles | none |
| viewer | admin.field_visibility | none |
| viewer | admin.feature_control | none |
| viewer | admin.field_help | none |
| viewer | admin.settings | none |
| viewer | admin.audit_log | none |
| viewer | admin.integrity_check | none |
| viewer | finance.cheque_register | view |
| viewer | finance.payment_invoices | none |
| viewer | finance.payment_approval | none |
| viewer | finance.cash_bank_book | none |
| viewer | finance.daily_expenses | view |
| viewer | finance.cost_sheet | none |
| viewer | finance.payables | none |
| viewer | finance.manual_ledger | none |
| viewer | masters.expense_heads | none |
| viewer | masters.accounts | none |
| viewer | sales.gatepass_register | none |
| viewer | payroll.attendance | none |
| viewer | masters.lists | none |


## C. Feature switches

| Switch | Name | Description | When off |
|---|---|---|---|
| waste_tracking | Waste tracking | Waste goes into Waste Stock; you decide to sell, reuse, give away, write off or return it. | Wastage is still calculated and recorded, then written off automatically at the same moment with reason “Waste tracking off”. No waste stock builds up. Existing waste stock stays visible until disposed. |
| dispatch_gatepass | Dispatch Gatepass | Sold goods stay “Sold, awaiting dispatch” until a gatepass marks the vehicle as left. | Goods are treated as dispatched when the invoice is saved. |
| processing | Processing (printing / packing) | Processing module, with printed and packed stock and sales. | Only grey cloth sales. |
| in_house_packing | In-house Packing | One-step packing entry without a party. | Packing only through Send / Receive with a packing party. |
| job_work | Job work | Weaving for clients: Owner field, Job Work Orders and Conversion Bills. | Owner is hidden and always “Own”. |
| direct_beam_receipt | Direct Beam Receipt | Beams received without a Sizing Input. | Beams only from Sizing Output. |
| contract_pay | Contract pay | Rate Card, Contract Earnings and Contract Pay Sheet. | Only salary workers. |
| attendance_register | Attendance register | Daily present / absent for salary workers. | Days Present is typed on the Salary Sheet. |
| daily_production | Daily Production entry | One row per loom per shift, with efficiency and bana issue per shift. | Doffing is the only production entry. Bana is issued with Bana Issue to Loom, efficiency reports are hidden, and contract earnings are split between shift weavers by manual % at doffing. |
| pick_counter | Pick counter | Meters can be calculated from the loom counter. | Meters are typed. |
| than_weight_check | Than weight / GSM check | Weight and GSM fields at doffing. | The fields are hidden. |
| cheques | Cheques | Cheque mode, Cheque Register and post-dated cheque tracking. | Cheque mode is hidden. |
| credit_limits | Credit limits | Warn or block a sale above the party's credit limit. | No credit check. |
| month_lock | Month lock | The Owner can lock months. | Months stay open. Edits are still audited. |
| minimum_wage_check | Minimum wage check | Warns on low contract earnings. | No warning. |
| multi_unit_packed | Multi-unit packed goods | Packed goods in pieces, packs, cartons and bales. | Packed goods are counted in pieces only. |
| weaving_checks | Weaving entry warnings | Asks before saving when one weaving step does not agree with another: loom width, beam ends and weight, weft yarn type, meters against stops, repairs or Daily Production, and unwoven beams. | No question is asked. |
| payment_authorization | Payment authorization | Money is paid only against a printed invoice, signed by the owner and approved in the app. | Payments are saved without an invoice. |
| legacy_gatepasses | Inward, sizing and hand-made gatepasses | Old gatepasses for inward goods, sizing and hand-made passes. | No new gatepass of these kinds. Saved ones stay readable and can be cancelled. |
| legacy_waste_sale | Waste Sale | The old Waste Sale entry. | No new Waste Sale. Saved ones stay readable and can be cancelled. |
| legacy_production_pay | Weaver pay from Daily Production | Weaver pay taken from Daily Production. | Contract earnings come from Doffing. Saved records stay readable. |
| legacy_b_grade | B-grade deduction | Pay deduction for B-grade cloth. | No B-grade deduction. Saved records stay readable. |
| legacy_bana_posting | Bana wastage at entry or at doffing | Post bana wastage at production entry or at doffing. | Bana wastage is judged per beam at Beam Finished. Saved records stay readable. |
| legacy_client_beams | Client beams on Sizing Output | The old Client beams tab on Sizing Output. | Client beams are entered on Direct Beam Receipt. Saved ones stay readable and can be cancelled. |


## D. Database (local SQLite)

### account

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| name | TEXT | yes | — | — |
| type | TEXT | yes | — | — |
| opening_balance | DECTEXT | yes | — | — |
| opening_date | TEXT | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| bank | TEXT | — | — | — |
| account_no | TEXT | — | — | — |
| iban | TEXT | — | — | — |

### app_setting

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| value | TEXT | yes | — | — |

### attachment

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| owner_entity | TEXT | yes | — | — |
| owner_id | TEXT | yes | — | — |
| sha256 | TEXT | yes | — | — |
| local_path | TEXT | yes | — | — |
| remote_path | TEXT | — | — | — |
| byte_size | INTEGER | yes | — | — |
| status | TEXT | yes | — | — |
| created_at | TEXT | yes | — | — |
| author_id | TEXT | — | — | — |
| last_error | TEXT | — | — | — |

### audit_log

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | INTEGER | — | yes | — |
| at_local | TEXT | yes | — | — |
| user_id | TEXT | — | — | — |
| action | TEXT | yes | — | — |
| entity | TEXT | yes | — | — |
| entity_id | TEXT | yes | — | — |
| detail | TEXT | yes | — | — |

### bill

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| direction | TEXT | yes | — | — |
| party_id | TEXT | yes | — | — |
| bill_no | TEXT | yes | — | — |
| bill_date | TEXT | yes | — | — |
| due_date | TEXT | yes | — | — |
| total | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### bill_allocation

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| bill_id | TEXT | yes | — | — |
| amount | DECTEXT | yes | — | — |
| entry_date | TEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### bill_void

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| bill_id | TEXT | yes | — | — |
| void_date | TEXT | yes | — | — |
| reason | TEXT | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### cash_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| account_id | TEXT | yes | — | — |
| money_in | DECTEXT | yes | — | — |
| money_out | DECTEXT | yes | — | — |
| party_id | TEXT | — | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### confirmed_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |

### design

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| design_no | TEXT | yes | — | — |
| name | TEXT | yes | — | — |
| process_type_id | TEXT | yes | — | — |
| colour_ways | TEXT | yes | — | — |
| standard_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### device

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| created_at | TEXT | yes | — | — |

### document

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| doc_type | TEXT | yes | — | — |
| doc_no | TEXT | yes | — | — |
| doc_date | TEXT | yes | — | — |
| party_id | TEXT | — | — | — |
| data | TEXT | yes | — | — |
| uses | TEXT | yes | — | — |
| creates | TEXT | yes | — | — |
| parent_id | TEXT | — | — | — |
| status | TEXT | yes | — | — |
| cancel_reason | TEXT | — | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |
| approval_kind | TEXT | — | — | — |
| decided_by | TEXT | — | — | — |
| decided_at | TEXT | — | — | — |
| decision_reason | TEXT | — | — | — |
| updated_by_name | TEXT | — | — | — |

### employee

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| employee_code | TEXT | — | — | — |
| name | TEXT | yes | — | — |
| father_name | TEXT | — | — | — |
| cnic | TEXT | — | — | — |
| phone | TEXT | — | — | — |
| address | TEXT | — | — | — |
| job | TEXT | yes | — | — |
| pay_type | TEXT | — | — | — |
| joining_date | TEXT | — | — | — |
| leaving_date | TEXT | — | — | — |
| linked_user_id | TEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### employee_pay

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| rate | DECTEXT | — | — | — |
| working_days | INTEGER | — | — | — |
| ot_factor | DECTEXT | — | — | — |
| contract_basis | TEXT | — | — | — |
| rate_override | DECTEXT | — | — | — |
| pay_cycle | TEXT | — | — | — |
| opening_balance | DECTEXT | — | — | — |
| opening_date | TEXT | — | — | — |
| pay_history | TEXT | yes | — | — |

### expense_head

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| cost_group | TEXT | yes | — | — |
| include_in_cost | INTEGER | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### feature_switch

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| enabled | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### field_help

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| seq | INTEGER | — | yes | — |
| field_key | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| english | TEXT | — | — | — |
| urdu | TEXT | — | — | — |
| example | TEXT | — | — | — |
| used_in | TEXT | — | — | — |
| updated_by | TEXT | — | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### field_rule

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| field_key | TEXT | yes | — | — |
| role | TEXT | — | — | — |
| user_id | TEXT | — | — | — |
| level | TEXT | — | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### flag_cache

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | session_profile.user_id |
| flag | TEXT | yes | yes | — |

### gatepass

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| gatepass_no | TEXT | yes | — | — |
| direction | TEXT | yes | — | — |
| pass_date | TEXT | yes | — | — |
| pass_time | TEXT | — | — | — |
| party_id | TEXT | — | — | — |
| source_type | TEXT | — | — | — |
| source_id | TEXT | — | — | — |
| source_no | TEXT | — | — | — |
| items | TEXT | — | — | — |
| package_count | TEXT | — | — | — |
| quantity | DECTEXT | — | — | — |
| unit | TEXT | — | — | — |
| vehicle_no | TEXT | — | — | — |
| driver_name | TEXT | — | — | — |
| driver_phone | TEXT | — | — | — |
| returnable | INTEGER | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### gatepass_event

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| gatepass_id | TEXT | yes | — | — |
| kind | TEXT | yes | — | — |
| at | TEXT | yes | — | — |
| source_id | TEXT | — | — | — |
| reason | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### integrity_run

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| run_at | TEXT | yes | — | — |
| origin | TEXT | yes | — | — |
| run_by | TEXT | — | — | — |
| passed | INTEGER | yes | — | — |
| results | TEXT | yes | — | — |
| change_id | INTEGER | yes | — | — |

### ledger_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| party_id | TEXT | yes | — | — |
| debit | DECTEXT | yes | — | — |
| credit | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### list_item

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| kind | TEXT | yes | — | — |
| code | TEXT | yes | — | — |
| name | TEXT | yes | — | — |
| hours | DECTEXT | — | — | — |
| sale_rate_pct | DECTEXT | — | — | — |
| disposal_action | TEXT | — | — | — |
| sort_no | INTEGER | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### loom

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| loom_no | TEXT | yes | — | — |
| loom_type | TEXT | yes | — | — |
| width_in | DECTEXT | yes | — | — |
| rpm | DECTEXT | yes | — | — |
| hall | TEXT | — | — | — |
| default_weaver_id | TEXT | — | — | — |
| efficiency_target | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |
| double_beam | INTEGER | yes | — | — |
| weavers | TEXT | — | — | — |

### month_lock

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| month | TEXT | yes | yes | — |
| locked | INTEGER | yes | — | — |

### number_counter

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| doc_type | TEXT | yes | yes | — |
| code | TEXT | yes | yes | — |
| period | TEXT | yes | yes | — |
| last | INTEGER | yes | — | — |

### outbox

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| seq | INTEGER | — | yes | — |
| client_doc_id | TEXT | yes | — | — |
| rpc | TEXT | yes | — | — |
| entity | TEXT | yes | — | — |
| entity_id | TEXT | yes | — | — |
| payload | TEXT | yes | — | — |
| status | TEXT | yes | — | — |
| attempts | INTEGER | yes | — | — |
| next_attempt_at | TEXT | — | — | — |
| last_error | TEXT | — | — | — |
| server_result | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| done_at | TEXT | — | — | — |
| author_id | TEXT | — | — | — |
| depends_on | TEXT | yes | — | — |
| resolved_at | TEXT | — | — | — |
| resolved_by | TEXT | — | — | — |
| resolution_reason | TEXT | — | — | — |
| replaced_by | TEXT | — | — | — |
| approved_by | TEXT | — | — | — |
| approval_reason | TEXT | — | — | — |

### packing_spec

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| piece_length_m | DECTEXT | yes | — | — |
| pieces_per_pack | INTEGER | yes | — | — |
| packs_per_carton | INTEGER | — | — | — |
| material_cost_per_piece | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### party

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| party_code | TEXT | — | — | — |
| party_name | TEXT | yes | — | — |
| party_type | TEXT | yes | — | — |
| roles | TEXT | yes | — | — |
| contact_person | TEXT | — | — | — |
| phone | TEXT | — | — | — |
| address | TEXT | — | — | — |
| city | TEXT | — | — | — |
| ntn | TEXT | — | — | — |
| strn | TEXT | — | — | — |
| cnic | TEXT | — | — | — |
| opening_balance | DECTEXT | yes | — | — |
| opening_side | TEXT | yes | — | — |
| opening_date | TEXT | — | — | — |
| credit_limit | DECTEXT | yes | — | — |
| credit_days | INTEGER | yes | — | — |
| over_limit_action | TEXT | yes | — | — |
| overdue_block_days | INTEGER | — | — | — |
| default_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |
| rate_grey_m | DECTEXT | — | — | — |
| rate_printed_m | DECTEXT | — | — | — |
| rate_packed_m | DECTEXT | — | — | — |
| rate_printing_m | DECTEXT | — | — | — |
| rate_packing_pc | DECTEXT | — | — | — |
| rate_conversion_pick | DECTEXT | — | — | — |
| delivery_addresses | TEXT | yes | — | — |

### payment_invoice

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| invoice_no | TEXT | yes | — | — |
| invoice_date | TEXT | yes | — | — |
| recipient_type | TEXT | yes | — | — |
| recipient_id | TEXT | — | — | — |
| recipient_name | TEXT | yes | — | — |
| amount | TEXT | yes | — | — |
| purpose | TEXT | yes | — | — |
| category | TEXT | yes | — | — |
| method | TEXT | yes | — | — |
| reference | TEXT | yes | — | — |
| remarks | TEXT | yes | — | — |
| authorizer_name | TEXT | yes | — | — |
| status | TEXT | yes | — | — |
| prepared_by | TEXT | — | — | — |
| prepared_by_name | TEXT | yes | — | — |
| signed_path | TEXT | — | — | — |
| uploaded_by_name | TEXT | — | — | — |
| decided_by_name | TEXT | — | — | — |
| decided_at | TEXT | — | — | — |
| reason | TEXT | — | — | — |
| paid_document_id | TEXT | — | — | — |
| paid_doc_no | TEXT | — | — | — |
| paid_at | TEXT | — | — | — |
| history | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| local_document_id | TEXT | — | — | — |
| updated_at | TEXT | yes | — | — |
| approval_method | TEXT | — | — | — |

### perm_cache

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | session_profile.user_id |
| sub_menu | TEXT | yes | yes | — |
| can_view | INTEGER | yes | — | — |
| can_add | INTEGER | yes | — | — |
| can_edit | INTEGER | yes | — | — |
| can_cancel | INTEGER | yes | — | — |

### process_type

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| input_stages | TEXT | yes | — | — |
| output_stage | TEXT | yes | — | — |
| output_unit | TEXT | yes | — | — |
| allowed_loss_pct | DECTEXT | — | — | — |
| normal_days | INTEGER | — | — | — |
| charge_basis | TEXT | yes | — | — |
| bill_on | TEXT | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### quality

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| quality_code | TEXT | — | — | — |
| quality_name | TEXT | yes | — | — |
| tana_count | DECTEXT | yes | — | — |
| tana_yarn_type | TEXT | yes | — | — |
| bana_count | DECTEXT | yes | — | — |
| bana_yarn_type | TEXT | yes | — | — |
| epi | DECTEXT | yes | — | — |
| ppi | DECTEXT | yes | — | — |
| width_in | DECTEXT | yes | — | — |
| weave | TEXT | yes | — | — |
| tana_crimp_pct | DECTEXT | yes | — | — |
| bana_crimp_pct | DECTEXT | yes | — | — |
| wastage_pct | DECTEXT | yes | — | — |
| sale_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |
| reed_count | DECTEXT | — | — | — |
| ends_per_dent | INTEGER | — | — | — |
| selvedge_ends | INTEGER | — | — | — |
| than_length | DECTEXT | — | — | — |
| rate_printed | DECTEXT | — | — | — |
| rate_packed | DECTEXT | — | — | — |
| conversion_rate | DECTEXT | — | — | — |

### rate_card

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| rate_no | TEXT | — | — | — |
| job | TEXT | yes | — | — |
| basis | TEXT | yes | — | — |
| quality_id | TEXT | — | — | — |
| grade | TEXT | — | — | — |
| loom_type | TEXT | — | — | — |
| rate | DECTEXT | — | — | — |
| effective_from | TEXT | yes | — | — |
| effective_to | TEXT | — | — | — |
| notes | TEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### server_copy

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| entity | TEXT | yes | yes | — |
| entity_id | TEXT | yes | yes | — |
| data | TEXT | yes | — | — |

### session_profile

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | — |
| full_name | TEXT | yes | — | — |
| role | TEXT | yes | — | — |
| must_change_password | INTEGER | yes | — | — |
| synced_at | TEXT | yes | — | — |
| inactive | INTEGER | yes | — | — |
| label_language | TEXT | yes | — | — |
| help_order | TEXT | yes | — | — |

### setting

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| value | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### sqlite_sequence

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| name | — | — | — | — |
| seq | — | — | — | — |

### stock_movement

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| move_date | TEXT | yes | — | — |
| place | TEXT | yes | — | — |
| lot_id | TEXT | — | — | — |
| beam_id | TEXT | — | — | — |
| than_id | TEXT | — | — | — |
| quality_id | TEXT | — | — | — |
| grade | TEXT | — | — | — |
| loom_id | TEXT | — | — | — |
| sizing_party_id | TEXT | — | — | — |
| sizing_input_id | TEXT | — | — | — |
| waste_source | TEXT | — | — | — |
| owner | TEXT | yes | — | — |
| owner_party_id | TEXT | — | — | — |
| quantity | DECTEXT | yes | — | — |
| unit | TEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| client_doc_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| printed_lot_id | TEXT | — | — | — |
| packed_lot_id | TEXT | — | — | — |
| fent_lot_id | TEXT | — | — | — |
| design_id | TEXT | — | — | — |
| processor_party_id | TEXT | — | — | — |
| issue_id | TEXT | — | — | — |
| input_stage | TEXT | — | — | — |
| sale_id | TEXT | — | — | — |

### superseded_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |

### sync_cursor

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| stream | TEXT | yes | yes | — |
| cursor | INTEGER | yes | — | — |

### worker_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| employee_id | TEXT | yes | — | — |
| kind | TEXT | yes | — | — |
| amount | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |
| quantity | DECTEXT | — | — | — |
| rate | DECTEXT | — | — | — |


## E. API (server functions)

| Function | Parameters — latest migration |
|---|---|
| sf_admin_copy_role | p_from text, p_name text — `20270115000000_permissions_v3.sql` |
| sf_admin_finish_setup |  — `20261225000000_setup_state.sql` |
| sf_admin_link_user | p_email text, p_full_name text, p_user_name text, p_role text, p_phone text default '' — `20261227000000_user_phone.sql` |
| sf_admin_list_roles |  — `20261224000000_role_admin.sql` |
| sf_admin_list_users |  — `20270141000000_user_profile.sql` |
| sf_admin_password_reset | p_user_id uuid, p_reason text — `20261226000000_password_reset.sql` |
| sf_admin_set_permissions | p_role text, p_rows jsonb, p_flags jsonb, p_reason text — `20270115000000_permissions_v3.sql` |
| sf_admin_set_user_active | p_user_id uuid, p_active boolean, p_reason text — `20261223000000_users.sql` |
| sf_admin_set_user_profile | p_user_id uuid, p_linked_employee uuid, p_label_language text, p_help_order text, p_reason text — `20270141000000_user_profile.sql` |
| sf_admin_set_user_role | p_user_id uuid, p_role text, p_reason text — `20261223000000_users.sql` |
| sf_admin_setup_state |  — `20261225000000_setup_state.sql` |
| sf_approve_entry | p_rpc text, p_author uuid, p_reason text, payload jsonb — `20270146000000_process_masters.sql` |
| sf_attach | payload jsonb — `20270101000000_attachments.sql` |
| sf_audit_log | p_from date default null, p_to date default null, p_user uuid default null, p_action text default null, p_entity text default null, p_before_id bigint default null, p_limit integer default 500 — `20270174000000_audit_read.sql` |
| sf_decide_approval | payload jsonb — `20270142000000_edit_safety.sql` |
| sf_hidden_fields |  — `20270137000000_field_enforcement.sql` |
| sf_inactive_users | p_ids uuid[] — `20261230000000_inactive_users.sql` |
| sf_my_profile |  — `20270141000000_user_profile.sql` |
| sf_password_changed |  — `20261221000000_password_change.sql` |
| sf_payment_invoice | payload jsonb — `20270197000000_payment_authorization.sql` |
| sf_pull_accounts | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_bill_allocations | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_bill_voids | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_bills | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_cash_lines | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_designs | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_documents | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_employee_pays | since bigint, max_rows integer default 500 — `20270148000000_employees_v3.sql` |
| sf_pull_feature_switches | since bigint, max_rows integer default 500 — `20270121000000_feature_switch.sql` |
| sf_pull_field_help | since bigint, max_rows integer default 500 — `20270138000000_field_help.sql` |
| sf_pull_field_rules | since bigint, max_rows integer default 500 — `20270130000000_field_visibility.sql` |
| sf_pull_gatepass_events | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_gatepasses | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_integrity_runs | since bigint, max_rows integer default 500 — `20270143000000_integrity_check.sql` |
| sf_pull_ledger_lines | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_list_items | since bigint, max_rows integer default 500 — `20270129000000_lists.sql` |
| sf_pull_month_locks | since bigint, max_rows integer default 500 — `20270108000000_month_lock.sql` |
| sf_pull_packing_specs | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_parties | since bigint, max_rows integer default 500 — `20270144000000_parties_v3.sql` |
| sf_pull_payment_invoices | since bigint, max_rows integer — `20270197000000_payment_authorization.sql` |
| sf_pull_process_types | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_qualities | since bigint, max_rows integer default 500 — `20270145000000_quality_v3.sql` |
| sf_pull_rate_cards | since bigint, max_rows integer default 500 — `20270149000000_rate_card.sql` |
| sf_pull_settings | since bigint, max_rows integer default 500 — `20270102000000_settings.sql` |
| sf_pull_stock_movements | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_worker_lines | since bigint, max_rows integer default 500 — `20270150000000_contract_earnings.sql` |
| sf_record_failed_login | identifier text — `20261222000000_audit.sql` |
| sf_record_login |  — `20261222000000_audit.sql` |
| sf_record_resolution | payload jsonb — `20270139000000_audit_v3.sql` |
| sf_record_view | payload jsonb — `20270139000000_audit_v3.sql` |
| sf_run_integrity_check |  — `20270143000000_integrity_check.sql` |
| sf_save_document | payload jsonb — `20270142000000_edit_safety.sql` |
| sf_set_feature_switch | payload jsonb — `20270122000000_feature_guard.sql` |
| sf_set_field_help | payload jsonb — `20270138000000_field_help.sql` |
| sf_set_field_rule | payload jsonb — `20270130000000_field_visibility.sql` |
| sf_upsert_account | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_design | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_employee | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_expense_head | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_list_item | payload jsonb — `20270129000000_lists.sql` |
| sf_upsert_loom | payload jsonb — `20270132000000_looms_v3.sql` |
| sf_upsert_packing_spec | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_party | payload jsonb — `20270144000000_parties_v3.sql` |
| sf_upsert_process_type | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_quality | payload jsonb — `20270145000000_quality_v3.sql` |
| sf_upsert_rate_card | payload jsonb — `20270149000000_rate_card.sql` |
| sf_upsert_setting | payload jsonb — `20270102000000_settings.sql` |


## F. Business workflow (Inferred from code and test fixtures)

```mermaid
flowchart LR
  A[Masters] --> B[Bora Entry / Yarn Purchase] --> C[Sizing] --> D[Beam Receipt] --> E[Beam Loading]
  E --> F[Daily Production] --> G[Doffing] --> H[Grey cloth stock]
  H --> I[Processing: print / pack] --> J[Sales Invoice] --> K[Dispatch Gatepass] --> L[Receive Payment]
  G --> M[Contract earnings] --> N[Pay Sheet] --> O[Pay Worker]
```

## G. Developer architecture and change impact

UI (`src/stockflow/ui`) → services (`services/`) → one SQLite transaction (rows, outbox, audit) → sync (`sync/`) →
Supabase RPC (`supabase/migrations`). Before changing a field, check: its page spec (`ui/pages/operations.py` or
`services/masters.py`), its service in `services/ops/`, `domain/fields.py`, `domain/field_help.py`, the local
migration, the server function, its reports, and its tests.

Technical mapping (entry types, stored keys, button handlers, server functions): [Technical_Mapping.md](Technical_Mapping.md).

## H. Error handling

A failed save shows its reason on the screen and saves nothing. An upload the server refuses appears in Sync conflicts.
A warning asks "Save anyway?" (switch `weaving_checks`).

## I. Testing

`uv run pytest -q`. Last full run (27-12-2026): 1895 passed, 102 skipped, 6 failed (5 weaving checks, 1 PDF export).

## J. Glossary and abbreviations

Tana = warp yarn. Bana = weft yarn. EPI = ends per inch. PPI = picks per inch. GSM = grams per square metre.
Than = one doffed cloth roll. Doffing = removing woven cloth from the loom. RPC = server function call.

## K. FAQ

**Does it work without internet?** Yes; entries upload later. The first sign-in on a PC needs internet.

**Can I delete an entry?** No. Cancel it; it is reversed and kept.

## L. Pending verification items

- Behaviour of buttons marked Needs Verification.
- Modules other than Operations, Processing and Inventory: business objective, dependencies, workflows, validation rules, exception cases,
  change impact, server mapping, and screenshots with data.
- Operations, Processing and Inventory: the items in section 16 (Verification Status) of each chapter, and the unresolved rows of `Technical_Mapping.md`.
- Hinglish translation of the field purpose, formula, feature switch and button names where still English.

## M. Revision history

| Version | Date | Change |
|---|---|---|
| 0.1 draft | 27-12-2026 | First generated draft |
| 0.2 draft | 27-12-2026 | Operations chapters added (10 submodules), with screenshots of screens holding test data |
| 0.3 draft | 27-12-2026 | Processing chapters added (5 submodules); screenshots retaken with readable text |
| 0.4 draft | 27-12-2026 | Inventory chapters added (10 submodules) with step-by-step workflows |
| 0.5 draft | 27-12-2026 | Operations, Processing and Inventory chapters brought to the same 16 sections; Inventory defect register F1 to F7 added |
