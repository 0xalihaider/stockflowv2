#### 1. Business Purpose (maqsad)
Process hua kapra wapas leta hai, printed ya packed lot banata hai, processor ka charge aur loss ka claim record karta
hai.

##### Asal zindagi mein maqsad
Process hua kapra ek ya zyada lorry mein wapas aata hai: kuch achha, kuch rejected, kuch bina process, cut pieces
ke saath, aur jitna gaya tha us se chhota. Yeh entry is se bikne wale lots banati hai, loss naapti hai, aur
processor ka bill aur claim banati hai.

#### 2. UI Overview (screen ka taaruf)
List aur form; daayen Quality Info panel. Likhte waqt summary dikhati hai ke processor ke paas abhi kitna baqi hai.

![Data ke sath](screenshots/process_receipt_data.png)
![Detail View](screenshots/process_receipt_detail.png)
![Dropdown](screenshots/process_receipt_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Saved list | Status wali receipts |
| Form, upar | Issue, quality, chaar quantities |
| Form, neeche | Close, claim, bill, due date, photo |
| Summary | Likhte waqt processor ke paas bacha |
| Quality Info panel | Aa rahi quality ki construction |

#### 3. Field-by-Field Explanation (har field)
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

##### Har meter kahan jata hai
| Aap likhte hain | Matlab |
|---|---|
| Good Output | Bikne wala printed ya packed kapra |
| Rejected Output | Process hua magar kharab; `-B` wala apna lot |
| Returned Unprocessed | Jaisa gaya waisa wapas, apne thans ya lots mein |
| Fents / Cut Pieces | Chhote tukre; `-F` wala lot |
| Close this issue tick | Jo bacha woh loss |

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Control | Natija |
|---|---|
| Against Issue dropdown | Sirf open issues |
| Close this issue | Issue khatam; loss aur (default) bill |
| Claim from processor | Allowance se zyada loss ka Debit Note |
| Save | Post, ya approval chahiye to pending save |
| Cancel entry | Ulta; band issue ki pehli receipt locked |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Issue chunen, jo wapas aaya likhen, aakhri lorry par Close tick, bill likhen, Save.

##### Walk-through [R]
**Pehli lorry:** New → issue chunein → Good 300 → Save. Lot PL-0001; abhi bill nahi.

**Aakhri lorry:** New → wohi issue → Good 174, Rejected 6 → **Close this issue** tick → loss 20 m (4%) aur bill
14,400 check → bill number likhein → Save.

**Claim ke saath:** loss allowance se zyada ho to **Claim from processor** tick; poochhe to amount likhein (doosre
run mein: 150 good, 10 returned, claim 500 → bill 4,500, DN-001).

#### 6. Business Logic (kaam ke rules)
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

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Fi unit meters | Meters ke liye 1; packing spec se piece length, ya piece length × pieces per pack |
| Received Now | Good + rejected (meters mein) + returned + fents |
| Loss (close par) | Bheje meters − pehle mile − abhi mile |
| Loss % | Loss ÷ bheje meters × 100 |
| Claim (khali) | (Loss − bheja × allowed % ÷ 100) × bheje ka cost per meter |
| Lot cost per meter | (Cloth cost + charge − claim) ÷ bahar aaye meters |
| Due date (khali) | Date + processor ke credit days |

##### Saare checks (source: `ProcessReceipt.build`)
| Check | Message |
|---|---|
| Issue | `issue_id: choose an open issue`; `<no> is closed`; `date: is before <no> was sent` |
| Packing spec | `packing_spec_id: choose the packing spec: it says how long a piece is` |
| Units | `good: whole numbers only`; multi-unit off |
| Kuch likha ho | `good: enter what came back, or close the issue` |
| Quality | `choose which quality came back`; `was not sent on this issue` |
| Returned | `returned: only <n> m can come back unprocessed` |
| Loss minus na ho | `close: more came back than was sent: the loss cannot be negative` |
| Claim | `there is no loss above the allowance to claim`; `claim_amount: type the amount to claim` |
| Lot number | `good: lot <no> is already used` |
| Warnings | bache se zyada; loss allowed se upar; bill expected se alag; bill close par banta hai |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `process_receipt` | `private.doc_process_receipt` `supabase/migrations/20270161000000_process_receipt.sql:84` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Stock: At processor −; printed ya packed lots +; wapas kapra apne source mein; loss ek movement ke tor par. Paisa:
processor bill aur ledger credit, claim ka Debit Note. Approval pending ho to kuch post nahi.

#### 9. Technical Mapping (code se taluq)
`SPECS["process_receipt"]`, `ProcessReceiptPage`; `services/ops/receipt.py` (`ProcessReceipt`, `issue_status`),
`services/approvals.py`; server `private.doc_process_receipt`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; view `processed_lot`. Permission `processing.process_receipt`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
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

#### 10. Module Dependencies (doosre modules se taluq)
Issue leta hai. Cloth Stock, Sales, In-house Packing ko lots; Payables ko bill; Party Ledger ko claim.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Kuch nahi likha | `good: enter what came back, or close the issue` |
| Zyada wapsi | `returned: only 200.00 m can come back unprocessed` |
| Bina zyada loss claim | `there is no loss above the allowance to claim` |
| Claim bina raqam | `claim_amount: type the amount to claim` |
| Closed issue | `issue_id: PI-0002 is closed` |
| Zyada receipt | Popup `this is 50.00 m more than is still at the processor` |
| Zyada loss | Popup `loss is 25.00%, allowed 6.00%` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Haq na rakhne wale role ki over-receipt | Pending, stock nahi | [R] |
| Setting: bill per receipt | Har receipt par bill | [R] |
| Cloth cost na maloom | Lot cost khali; claim amount likhna zaroori | [R] |
| Kai lines mein wapas kapra | Aakhri line se pehle liya jata hai | [S] |
| PC ko rate nahi mila | Bill server par chhora jata hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Thori receipt phir close; rejected se `-B` lot; zyada loss par claim; close ke baad pehli receipt cancel (refuse).

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Verify nahi: screen par pending receipt approve ya reject karna.

#### 15. Change-Impact Analysis (badlao ka asar)
Loss, bill aur lot cost formulas Payables, sales margin, stock value aur processor statement par asar karte hain. Local
aur server code sath badlen.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Pending entry ko screen par approve ya reject karna; piece aur multi-unit output; photo; client kapra; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Part aur final receipt, claim, per-receipt bill, pending [R] |
| Approval screen, piece units, server | Verify nahi hua |
| Fully Verified | **Nahi** |
