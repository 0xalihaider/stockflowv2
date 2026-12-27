#### 1. Business maqsad
Process hua kapra wapas leta hai, printed ya packed lot banata hai, processor ka charge aur loss ka claim record karta
hai.

#### 2. Screen [U]
List aur form; daayen Quality Info panel. Likhte waqt summary dikhati hai ke processor ke paas abhi kitna baqi hai.

![Data ke sath](screenshots/process_receipt_data.png)
![Detail View](screenshots/process_receipt_detail.png)
![Dropdown](screenshots/process_receipt_dropdown.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Issue se pehle nahi |
| Against Issue | Khule issues ka dropdown | Zaroori, closed na ho |
| Quality | Dropdown | Zaroori jab ek se zyada quality baqi ho |
| Good Output, Rejected Output (m or pieces) | Haath se | Pieces wale process mein poore number |
| Returned Unprocessed (m) | Haath se | Baqi se zyada nahi |
| Fents / Cut Pieces (m) | Haath se | |
| Packing Spec (pieces) | Dropdown | Piece output ke liye zaroori |
| Close this issue | Checkbox | |
| Claim from processor | Checkbox | Sirf close par jab loss allowance se zyada ho |
| Claim Amount | Haath se; khali = zyada loss × kapre ki cost | Cost maloom na ho to likhna zaroori [R] |
| Processor Bill (blank = from rate), Bill No, Due Date, Notes | Haath se | Due date khali = party ke credit days |

Calculate hone wale: Meters Sent, Received Before, Still at Processor, Received Now, Meters Used, Length Loss, Loss %,
Bill from Rate, Processor Bill, Claim, Debit Note, Lot Cost per Meter aur per Unit. Photo lag sakti hai.

#### 4. Workflow
Issue chunen, jo wapas aaya likhen, aakhri lorry par Close tick, bill likhen, Save.

#### 5. Add line
Line grid nahi. [S]

#### 6. Business logic [S]
- Output se lots bante hain: main `PL-` (printed) ya `PK-` (packed), rejected par `-B`, fents par `-F`.
- Loss = bheja − pehle aaya − ab aaya, sirf close par. Loss % bheje meters ka.
- Bill: setting `processing_bill_per` = `issue` (default) close par ek bill; `receipt` har dafa.
- Rate se bill charge basis ke mutabiq; alag likha bill warning deta hai.
- Claim = zyada loss × bheji cost per meter, ya likha hua; Debit Note banta hai.
- Lot cost = (kapre ki cost + charge − claim) ÷ nikle meters; kapre ki cost maloom na ho to khali.
- Baqi se zyada lene par warning; `over_receipt_allowance_pct` se zyada par kuch roles ko approval chahiye.
- Close wali receipt us issue ki pichli receipts lock karti hai.

Runtime [R]: 300 m good → lot PL-0001, abhi bill nahi. Phir 174 good, 6 rejected, close → loss 20 m (4%), bill 14,400.
Doosra issue: 150 good, 10 wapas, close, claim 500 → loss 20%, bill 4,500, DN-001.

Runtime [R], setting `receipt`: 40 m ki thori receipt par 1,200 ka bill foran. Manager ne 100 m ke muqable 150 m
liye: entry `pending` (`over_receipt`) save hui, koi stock post nahi hua.

#### 7. Technical mapping
`SPECS["process_receipt"]`, `ProcessReceiptPage`; `services/ops/receipt.py` (`ProcessReceipt`, `issue_status`),
`services/approvals.py`; server `private.doc_process_receipt`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; view `processed_lot`. Permission `processing.process_receipt`.

#### 8. Dependencies
Issue leta hai. Cloth Stock, Sales, In-house Packing ko lots; Payables ko bill; Party Ledger ko claim.

#### 9. Errors [R]
| Halat | Message |
|---|---|
| Kuch nahi likha | `good: enter what came back, or close the issue` |
| Zyada wapsi | `returned: only 200.00 m can come back unprocessed` |
| Bina zyada loss claim | `there is no loss above the allowance to claim` |
| Claim bina raqam | `claim_amount: type the amount to claim` |
| Closed issue | `issue_id: PI-0002 is closed` |
| Zyada receipt | Popup `this is 50.00 m more than is still at the processor` |
| Zyada loss | Popup `loss is 25.00%, allowed 6.00%` |

#### 10. Change ka asar
Loss, bill aur lot cost formulas Payables, sales margin, stock value aur processor statement par asar karte hain. Local
aur server code sath badlen.

#### 11. Test cases
Thori receipt phir close; rejected se `-B` lot; zyada loss par claim; close ke baad pehli receipt cancel (refuse).

#### 12. Needs Verification [NV]
Pending entry ko screen par approve ya reject karna; piece aur multi-unit output; photo; client kapra; server upload.
