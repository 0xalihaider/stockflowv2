#### 1. Business Purpose
Records cloth leaving for a printer or packer, so the factory knows what each processor holds and what the charge
should be.

##### Real-world purpose
Grey cloth goes out to a printer or a packer. It stays the factory's (or the client's) property while it is there.
Without a record, nobody can prove how much a processor holds or what their bill should be.

##### When to use it, before you start and common mistakes

- **When to use it:** Cloth leaves for an outside printer or packer.
- **Before you start:** Feature Processing is on. The process type, the processor and the cloth in stock exist. Add the design in **Masters > Process Types** if you print to a design.
- **Example (DEMO DATA):** Thans of 500 m go to Demo Printer for design D-01.

Common mistakes:

- Trying to send part of a than. Split it first in **Inventory > Than Tools**.
- Not checking the suggested rate. It is the last rate of this processor, and the price may have changed.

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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Issue | Filled by the app, can be changed | Date | Date of the entry |
| **Process** | Issue | Yes | Choose from the list: Packing, Printing | Process the cloth is sent for, such as printing |
| **Processor** | Issue | Yes | Choose from the list | Printer or packer the cloth goes to |
| **Design** | What to make | No | Choose from the list | Design or print number to print |
| **Colour Way** | What to make | No | Text | Colour way of the design |
| **Output Spec (packing)** | What to make | No | Choose from the list | Piece length and packing asked for |
| **Rate** | Charge and transport | Filled by the app, can be changed | Number | Processing rate agreed |
| **Charge Basis** | Charge and transport | Filled by the app, can be changed | Choose from the list: Per meter received, Per meter sent, Per piece, Lump sum | What the rate is charged per |
| **Expected Back** | Issue | No | Date, may be empty | Date the cloth should come back |
| **Vehicle No** | Charge and transport | No | Text | Vehicle that carries the cloth |
| **Driver** | Charge and transport | No | Text | Driver of the vehicle |
| **Notes** | Charge and transport | No | Text | Any note about this entry |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Than / Lot** | Choose from the list | Than or printed lot sent |
| **Meters (blank = all)** | Number | Meters sent; blank sends all that is in stock |
| **Stage** | Linked, read only | Grey or printed cloth |
| **Grade** | Linked, read only | Grade of the cloth |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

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
