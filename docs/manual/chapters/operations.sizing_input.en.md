#### 1. Business Purpose
Sends tana (warp) yarn to an outside sizing unit and records the order: how many beams, what length, at what rate.

##### Real-world purpose
Warp yarn cannot go on a loom as it is. A sizing unit coats it and winds it on beams. This entry is the factory's
order to that unit and its proof of how much yarn left the store. The yarn is still ours while it is away, so it is
held in a place called **At sizing** and checked off when beams come back.

##### When to use it, before you start and common mistakes

- **When to use it:** Warp yarn leaves for the sizing unit.
- **Before you start:** A Tana lot with stock, the quality and the sizing party exist.
- **Example (DEMO DATA):** 500 Pounds of lot T-031 go to Demo Sizing for 2 beams of 1,000 m each.

Common mistakes:

- Sending yarn of two counts in one entry. It is refused.
- Ignoring the warning that the yarn is short of what is needed. The beams will then be shorter than ordered.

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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Order | Filled by the app, can be changed | Date | Date of the entry |
| **Sizing Party** | Order | Yes | Choose from the list | Sizing factory that receives the yarn |
| **Quality** | Order | Yes | Choose from the list | Cloth quality (recipe) |
| **Total Ends** | Beams and rate | Filled by the app, can be changed | Number | Tana threads; per inch |
| **Beam Length (m)** | Beams and rate | Yes | Number | Tana length wanted on each beam, in meters |
| **No. of Beams** | Beams and rate | Yes | Number | Number of beams to be made |
| **Sizing Rate** | Beams and rate | Filled by the app, can be changed | Number | Sizing charge per beam or per Pound |
| **Rate Basis** | Beams and rate | Filled by the app, can be changed | Choose from the list: Per beam, Per Pound | Whether the rate is per beam or per Pound |
| **Job Work Order** | Order | No | Choose from the list | Job Work Order this entry belongs to |
| **Vehicle No** | Transport | No | Text | Number of the vehicle that carried the goods |
| **Driver** | Transport | No | Text | Name of the vehicle driver |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Yarn Lot** | Choose from the list | One batch of yarn from one bill |
| **Bags Sent** | Number | Yarn bag, usually 100 Pounds |
| **Weight (Pounds, part bags)** | Number | Yarn sent, in Pounds |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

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
| Warning: not enough yarn | `the yarn sent is <n> Pounds short of what is needed` |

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
