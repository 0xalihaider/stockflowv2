#### 1. Business maqsad
Printer ya packer ko jane wala kapra record karta hai, taake pata rahe har processor ke paas kya hai aur charge kitna
banna chahiye.

#### 2. Screen [U]
Baayen list; daayen kapre ki grid wala form. Buttons **Pick cloth...** (tick-list popup "Pick cloth to send",
OK/Cancel), Add line, Remove line, Save, New, Cancel entry, aur saved entry par **Print challan**. Form ke neeche
"Grey stock before: N thans · after: N thans" likha aata hai.

![Data ke sath](screenshots/process_issue_data.png)
![Detail View](screenshots/process_issue_detail.png)
![Dropdown](screenshots/process_issue_dropdown.png)
![Pick cloth](screenshots/process_issue_pick_cloth.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se | Kapra banne se pehle nahi | Ageing |
| Process | Dropdown | Zaroori | Allowed stages, loss %, charge basis, din |
| Processor | Dropdown | Processor role | Bill, stock kis ke paas |
| Design, Colour Way | Ikhtiyari | Design usi process ka ho | Lot ki pehchan |
| Output Spec (packing) | Ikhtiyari | Packing spec | Piece length |
| Rate | Haath se; khali = is party aur process ka aakhri rate, warna design ka standard rate | | Andazan charge |
| Charge Basis | Per meter sent / per meter received / per piece / Lump sum; default process se | | Bill |
| Expected Back | Ikhtiyari; khali = date + process ke normal din | Date se pehle nahi | Follow-up |
| Vehicle No, Driver, Notes | Haath se | Text | Challan |
| Than / Lot | Line dropdown | Stock mein ho, repeat nahi, ek owner | Stock |
| Meters (blank = all) | Line | Stock se zyada nahi; grey than poora jata hai | Stock |
| Stage, Grade | Khud | | Sirf dikhane ko |

Calculate hone wale: Thans, Printed Lots, Meters Sent, Cost Sent (Rs), Expected charge from / to.

#### 4. Workflow
Process aur Processor chunen, Pick cloth ya lines, rate dekhen, Save, Print challan.

#### 5. Add line [S]
Har than ya printed lot ki ek line `document.data.lines[]` mein. Sab lines ka owner ek hona chahiye.

#### 6. Business logic [S]
- Stock Grey cloth ya Printed se **At processor** mein jata hai, processor aur issue ke sath.
- Andazan charge allowed loss se zero loss tak ki range hai. Per piece ke liye packing spec zaroori.
- Client ka kapra sirf tab jab us ka Job Work Order processing allow kare aur khula ho.
- Is processor ke paas `processing_alert_days` (15) se purana kapra ho to warning.
- Status: Open, Partly received, Closed. Paisa post nahi hota.

Runtime [R]: 100 m ke paanch than, rate 30 per meter received → Grey −500, At processor +500, andaza 14,100 se 15,000.

#### 7. Technical mapping
`SPECS["process_issue"]`, `ProcessIssuePage`; `services/ops/processing.py` (`ProcessIssue`); server
`private.doc_process_issue`; tables `document`, `stock_movement`, `outbox`. Permission `processing.process_issue`.

Print challan verified [R]: PI-0001 ke PDF mein challan number, date, processor, process, design, paanch than quality,
grade aur meters ke sath, total 500, aur dastakhat ki lines hain. Rate ya raqam nahi.

#### 8. Dependencies
Thans (Doffing), printed lots, Process Types, Designs, Packing Specs, Parties leta hai. Khula issue Receive from
Processing aur Stock at Processors ko deta hai.

#### 9. Errors [R]
| Halat | Message |
|---|---|
| Koi line nahi | `lines: choose the cloth to send` |
| Than stock mein nahi | `item_id: TH-0001 is not in stock` |
| Grey than ka hissa | `TH-0006 is sent whole: split the than first (Than Tools)` |
| Wahi than do dafa | `item_id: is on the list twice` |
| Receipt ke baad cancel | `cannot change: already used by PR-P-0001, PR-P-0002` |

#### 10. Change ka asar
Receipts `lines`, `meters`, `rate`, `rate_basis`, `cost_sent`, `owner` parhti hain. Inhen badalne se loss, bill, claim,
lot cost aur server function par asar parta hai.

#### 11. Test cases
Poore than bhejen; than ka hissa bhejne ki koshish; wahi than dobara; bina receipt issue cancel karke Grey stock dekhen.

#### 12. Needs Verification [NV]
Client kapre ke rules chala kar; asli printer par print; server upload; doosre roles screen par.
