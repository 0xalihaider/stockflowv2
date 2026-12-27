#### 1. Business purpose
Records cloth leaving for a printer or packer, so the factory knows what each processor holds and what the charge
should be.

#### 2. Screen [U]
List on the left; form with a cloth grid on the right. Buttons **Pick cloth...** (tick-list popup "Pick cloth to
send", OK/Cancel), Add line, Remove line, Save, New, Cancel entry, and **Print challan** on a saved entry. A line
under the form shows "Grey stock before: N thans · after: N thans".

![With data](screenshots/process_issue_data.png)
![Detail View](screenshots/process_issue_detail.png)
![Dropdown](screenshots/process_issue_dropdown.png)
![Pick cloth](screenshots/process_issue_pick_cloth.png)

#### 3. Fields [S]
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

#### 4. Workflow
Choose Process and Processor, Pick cloth or add lines, check rate, Save, Print challan.

#### 5. Add line [S]
One line per than or printed lot, stored in `document.data.lines[]`. All lines must have one owner.

#### 6. Business logic [S]
- Stock moves from Grey cloth or Printed to **At processor**, tagged with processor and issue.
- Expected charge runs from the allowed loss up to no loss. Per piece needs a packing spec.
- Client cloth is allowed only if its Job Work Order allows processing and is open.
- Warning when this processor still holds cloth older than `processing_alert_days` (15).
- Status: Open, Partly received, Closed. No money is posted.

Runtime [R]: five 100 m thans at 30 per meter received → Grey −500, At processor +500, expected 14,100 to 15,000.

#### 7. Technical mapping
`SPECS["process_issue"]`, `ProcessIssuePage`; `services/ops/processing.py` (`ProcessIssue`); server
`private.doc_process_issue`; tables `document`, `stock_movement`, `outbox`. Permission `processing.process_issue`.

Print challan verified [R]: the PDF for PI-0001 lists challan number, date, processor, process, design, five thans
with quality, grade and meters, total 500, and signature lines. It carries no rate or amount.

#### 8. Dependencies
Gets thans (Doffing), printed lots, Process Types, Designs, Packing Specs, Parties. Gives the open issue to Receive
from Processing and Stock at Processors.

#### 9. Errors [R]
| Case | Message |
|---|---|
| No lines | `lines: choose the cloth to send` |
| Than not in stock | `item_id: TH-0001 is not in stock` |
| Part of a grey than | `TH-0006 is sent whole: split the than first (Than Tools)` |
| Same than twice | `item_id: is on the list twice` |
| Cancel after receipts | `cannot change: already used by PR-P-0001, PR-P-0002` |

#### 10. Change impact
Receipts read `lines`, `meters`, `rate`, `rate_basis`, `cost_sent`, `owner`. Changing them affects loss, bill, claim
and lot cost, and the server function.

#### 11. Test cases
Send whole thans; try part of a than; send the same than again; cancel an unused issue and check Grey stock returns.

#### 12. Needs Verification [NV]
Client-cloth rules at runtime; printing on a real printer; server upload; other roles on screen.
