#### 1. Business Purpose (maqsad)
Printer ya packer ko jane wala kapra record karta hai, taake pata rahe har processor ke paas kya hai aur charge kitna
banna chahiye.

##### Asal zindagi mein maqsad
Grey kapra printer ya packer ke paas jata hai. Wahan hote hue bhi woh factory (ya client) ki malkiyat rehta hai.
Record na ho to koi saabit nahi kar sakta ke processor ke paas kitna hai ya us ka bill kitna hona chahiye.

#### 2. UI Overview (screen ka taaruf)
Baayen list; daayen kapre ki grid wala form. Buttons **Pick cloth...** (tick-list popup "Pick cloth to send",
OK/Cancel), Add line, Remove line, Save, New, Cancel entry, aur saved entry par **Print challan**. Form ke neeche
"Grey stock before: N thans · after: N thans" likha aata hai.

![Data ke sath](screenshots/process_issue_data.png)
![Detail View](screenshots/process_issue_detail.png)
![Dropdown](screenshots/process_issue_dropdown.png)
![Pick cloth](screenshots/process_issue_pick_cloth.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Saved list | Issues, Open, Partly received ya Closed status ke saath |
| Header | Process, processor, design, rate, dates, transport |
| Cloth grid | Is lorry par thans ya printed lots |
| Totals line aur calculated rows | Meters, cost sent, expected charge, grey stock pehle aur baad |

#### 3. Field-by-Field Explanation (har field)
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

##### Dhyan wale fields
- **Process** pehle chunein: yeh tay karta hai kaunsa cloth stage chuna ja sakta hai aur allowed loss kitna hai.
- **Rate** is processor aur process ke pichle rate se bharta hai. Check karein: receipt isi se bill banati hai.
- **Charge Basis** tay karta hai rate kis se zarb ho: bheje meters, mile meters, pieces, ya ek lump sum.
- Line ka **Meters** sab bhejne ke liye khali chhora ja sakta hai. Grey than hamesha poora jata hai.

#### 4. Buttons and Actions (buttons aur kaam)
Har than ya printed lot ki ek line `document.data.lines[]` mein. Sab lines ka owner ek hona chahiye.

| Button | Natija |
|---|---|
| Pick cloth... | Ek saath kai items tick karein; OK se lines banti hain |
| Add line / Remove line | Fi line ek cloth item |
| Save | Kapra At processor mein |
| Print challan | Delivery kaghaz, bina rate ya amount |
| Cancel entry | Kapra wapas; receipt ban chuki ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Process aur Processor chunen, Pick cloth ya lines, rate dekhen, Save, Print challan.

##### Walk-through [R]
1. New; Process, phir Processor chunein.
2. **Pick cloth...**, paanch thans tick, OK.
3. Rate 30 aur basis check; vehicle aur driver likhein.
4. Meters Sent 500 aur Expected charge 14,100 se 15,000 parhein.
5. Save, phir **Print challan**.

Save ke baad: Grey cloth −500 m; At processor +500 m; issue status Open; abhi kuch dena nahi.

#### 6. Business Logic (kaam ke rules)
- Stock Grey cloth ya Printed se **At processor** mein jata hai, processor aur issue ke sath.
- Andazan charge allowed loss se zero loss tak ki range hai. Per piece ke liye packing spec zaroori.
- Client ka kapra sirf tab jab us ka Job Work Order processing allow kare aur khula ho.
- Is processor ke paas `processing_alert_days` (15) se purana kapra ho to warning.
- Status: Open, Partly received, Closed. Paisa post nahi hota.

Runtime [R]: 100 m ke paanch than, rate 30 per meter received → Grey −500, At processor +500, andaza 14,100 se 15,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Sent | Line meters ka jama |
| Cost Sent | Lines ki cloth cost ka jama; koi cost na maloom ho to khali |
| Expected charge to | Bina loss Rate × quantity |
| Expected charge from | Allowed loss ke baad Rate × quantity |
| Expected Back | Khali ho to Date + process ke normal din |

##### Saare checks (source: `ProcessIssue.build`)
| Check | Message |
|---|---|
| Design isi process ka | `design_id: is a design of another process` |
| Dates | `expected_back: is before the date sent`; `date: is before <no> was made` |
| Kapra chuna, ek baar | `lines: choose the cloth to send`; `item_id: is on the list twice` |
| Stage allowed | `<no>: this process does not take <stage> cloth` |
| Stock | `<no> is not in stock`; `meters: <no> has only <n> m` |
| Grey than poora | `<no> is sent whole: split the than first (Than Tools)` |
| Client ki ijazat | `<no>: its Job Work Order does not allow processing` |
| Ek owner | `lines: one entry sends the cloth of one owner` |
| Warning | `this processor still holds cloth older than <n> days: ...` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `process_issue` | `private.doc_process_issue` `supabase/migrations/20270160000000_processing.sql:65` | `stock_movement` (via `post_movement`) |

Har line ki do movements: Grey cloth ya Printed se bahar, At processor mein andar (processor aur issue ke tag ke
saath). Na bill, na ledger line.

#### 9. Technical Mapping (code se taluq)
`SPECS["process_issue"]`, `ProcessIssuePage`; `services/ops/processing.py` (`ProcessIssue`); server
`private.doc_process_issue`; tables `document`, `stock_movement`, `outbox`. Permission `processing.process_issue`.

Print challan verified [R]: PI-0001 ke PDF mein challan number, date, processor, process, design, paanch than quality,
grade aur meters ke sath, total 500, aur dastakhat ki lines hain. Rate ya raqam nahi.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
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

#### 10. Module Dependencies (doosre modules se taluq)
Thans (Doffing), printed lots, Process Types, Designs, Packing Specs, Parties leta hai. Khula issue Receive from
Processing aur Stock at Processors ko deta hai.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Koi line nahi | `lines: choose the cloth to send` |
| Than stock mein nahi | `item_id: TH-0001 is not in stock` |
| Grey than ka hissa | `TH-0006 is sent whole: split the than first (Than Tools)` |
| Wahi than do dafa | `item_id: is on the list twice` |
| Receipt ke baad cancel | `cannot change: already used by PR-P-0001, PR-P-0002` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Printed lot ka hissa bhejna | Ijazat | [S] |
| Ek owner ki mili-juli qualities | Ijazat; receipt poochhti hai kaunsi quality wapas aayi | [S] |
| PC ko rate nahi mila | Receipt par bill server nikalta hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Poore than bhejen; than ka hissa bhejne ki koshish; wahi than dobara; bina receipt issue cancel karke Grey stock dekhen.

#### 14. Known Issues (maloom masail)
Is screen mein koi defect nahi mila. Verify nahi: runtime par client cloth, kaghaz par printing.

#### 15. Change-Impact Analysis (badlao ka asar)
Receipts `lines`, `meters`, `rate`, `rate_basis`, `cost_sent`, `owner` parhti hain. Inhen badalne se loss, bill, claim,
lot cost aur server function par asar parta hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client kapre ke rules chala kar; asli printer par print; server upload; doosre roles screen par.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Bhejna, inkaar, cancel inkaar, challan PDF [R] |
| Server, doosre roles, asli printer | Verify nahi hua |
| Fully Verified | **Nahi** |
