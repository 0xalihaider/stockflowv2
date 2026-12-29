#### 1. Business Purpose
Takes processed cloth back, creates the printed or packed lots, records the processor's charge and any loss claim.

##### Real-world purpose
Processed cloth comes back in one or more lorries, some good, some rejected, some not processed at all, with cut
pieces, and shorter than it left. This entry turns that into sellable lots, measures the loss, and creates the
processor's bill and any claim.

##### When to use it, before you start and common mistakes

- **When to use it:** Cloth comes back from the processor.
- **Before you start:** The issue is saved and still open.
- **Example (DEMO DATA):** Of 500 m, 480 m come back good. With the last lorry you tick Close, and 20 m are booked as loss.

Common mistakes:

- Ticking Close too early. All cloth that is still out becomes loss.
- Typing rejected meters as good. They need their own box.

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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Receipt | Filled by the app, can be changed | Date | Date of the entry |
| **Against Issue** | Receipt | Yes | Choose from the list | Process Issue the cloth is coming back from |
| **Quality** | Receipt | Filled by the app, can be changed | Choose from the list | Which cloth quality came back |
| **Good Output (m or pieces)** | Output | No | Number | Processed goods received in good condition: meters or pieces |
| **Rejected Output (m or pieces)** | Output | No | Number | Processed but faulty goods: meters or pieces |
| **Returned Unprocessed (m)** | Output | No | Number | Meters sent back without processing |
| **Fents / Cut Pieces (m)** | Output | No | Number | Short leftover lengths, in meters |
| **Packing Spec (pieces)** | Output | No | Choose from the list | Piece length and packing of the goods |
| **Close this issue** | Output | No | Tick box | Tick when nothing more will come back |
| **Claim from processor** | Claim and notes | No | Tick box | Charge the processor for loss above the allowance |
| **Claim Amount** | Claim and notes | Filled by the app, can be changed | Number | Amount claimed by debit note |
| **Processor Bill (blank = from rate)** | Bill | Filled by the app, can be changed | Number | Processor's bill amount |
| **Bill No** | Bill | No | Text | Number on the processor's bill |
| **Due Date** | Bill | Filled by the app, can be changed | Date, may be empty | Date the bill is to be paid |
| **Notes** | Claim and notes | No | Text | Any note about this entry |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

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
