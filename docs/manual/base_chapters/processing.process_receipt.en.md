#### 1. Business purpose
Takes processed cloth back, creates the printed or packed lots, records the processor's charge and any loss claim.

#### 2. Screen [U]
List and form; a Quality Info panel sits on the right. The summary shows what is still at the processor while typing.

![With data](screenshots/process_receipt_data.png)
![Detail View](screenshots/process_receipt_detail.png)
![Dropdown](screenshots/process_receipt_dropdown.png)

#### 3. Fields [S]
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

#### 4. Workflow
Choose the issue, enter what came back, tick Close on the last lorry, enter the bill, Save.

#### 5. Add line
No line grid. [S]

#### 6. Business logic [S]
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

#### 7. Technical mapping
`SPECS["process_receipt"]`, `ProcessReceiptPage`; `services/ops/receipt.py` (`ProcessReceipt`, `issue_status`),
`services/approvals.py`; server `private.doc_process_receipt`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; view `processed_lot`. Permission `processing.process_receipt`.

#### 8. Dependencies
Gets the issue. Gives lots to Cloth Stock, Sales, In-house Packing; bill to Payables; claim to Party Ledger.

#### 9. Errors [R]
| Case | Message |
|---|---|
| Nothing entered | `good: enter what came back, or close the issue` |
| Too much returned | `returned: only 200.00 m can come back unprocessed` |
| Claim without excess loss | `there is no loss above the allowance to claim` |
| Claim without amount | `claim_amount: type the amount to claim` |
| Closed issue | `issue_id: PI-0002 is closed` |
| Over-receipt | Popup `this is 50.00 m more than is still at the processor` |
| High loss | Popup `loss is 25.00%, allowed 6.00%` |

#### 10. Change impact
Loss, bill and lot cost formulas affect Payables, sales margin, stock value and the processor statement. Change local
and server code together.

#### 11. Test cases
Part receipt then close; rejected output makes a `-B` lot; claim on high loss; cancel the first receipt after close
(refused).

#### 12. Needs Verification [NV]
Approving or rejecting the pending entry on screen; piece and multi-unit output; photo; client cloth; server upload.
