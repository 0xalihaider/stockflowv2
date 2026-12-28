#### 1. Business Purpose (maqsad)
Sizing unit se tayyar beam (aur bacha yarn) wapas leta hai, wastage nikalta hai, aur sizing bill record karta hai.

##### Asal zindagi mein maqsad
Sizing unit beams wapas bhejta hai, aksar ek se zyada lorry mein, kuch bacha yarn aur bill ke saath. Factory ko
jaanna hota hai kaunse beams aaye, kitna yarn gayab hua (wastage) aur kitna dena hai. Yeh entry Sizing Input ke
order ka hisaab karti hai.

#### 2. UI Overview (screen ka taaruf)
List aur beam grid wala form; purane khule orders form ke neeche alert ke taur par dikhte hain.

![Data ke sath](screenshots/sizing_output_data.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Sizing Input dropdown | Jis open order ki receipt hai |
| Header | Wapas yarn, close box, claim, bill aur due date |
| Beam grid | Har physical beam ki ek row |
| Form ke neeche alerts | Der se open orders |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Bill, stock |
| Sizing Input | Khule orders ka dropdown | Closed na ho | Party, rate, lots |
| Returned Yarn (Pounds) | Haath se | 0 ya zyada | Tana store mein wapas |
| Close Sizing Input? | Checkbox; sab beam aa jayen to khud tick | | Wastage posting |
| Claim unreturned yarn | Checkbox | Wastage zaroori (close) | Debit Note |
| Claim Amount | Haath se; khali = lot cost par yarn | 0 se zyada | Debit Note |
| Sizing Bill | Haath se; khali = expected | 0 ya zyada | Payable |
| Due Date | Ikhtiyari; khali = party ke credit days | Sahi date | Payable |
| Vehicle No | Haath se | Text | Record |
| Beam lines: beam number, ends, length, weight | Line grid | Number naya; ends aur length 0 se zyada | Beam stock |

Calculate hone wale: Wastage (Pounds), Wastage %, Expected Bill aur doosri summary rows.

##### Dhyan wale fields
- **Close Sizing Input?** Tick ho to jo na beam mein hai na wapas, woh wastage ban jata hai aur aur receipts qabool
  nahi. Aaye beams order ki tadad tak pohanchen to app khud tick karti hai; aur yarn ya beams aane hon to badlein.
- **Sizing Bill** expected amount se bharta hai. Unit ka asal figure likhein; farq par warning hoti hai, inkaar
  nahi.
- **Claim unreturned yarn** sirf band karne wali receipt par jahan wastage ho.
- Beam ka **weight** aur **length** beam-mein-yarn ka figure banate hain, is liye beam ticket se parhein.

#### 4. Buttons and Actions (buttons aur kaam)
Har line ek asal beam hai, `document.data.beams_in[]` mein; view `beam` isi se banta hai. Duplicate number refuse hota
hai aur suffix tajweez hota hai (jaise `BM-0101-2`).

| Control | Natija |
|---|---|
| Add line / Remove line | Har beam ki ek row |
| Close box | Band karwata ya rokta hai |
| Claim box aur Claim Amount | Sizing unit ke khilaf Debit Note |
| Save / New / Cancel entry | Cancel beams hatata aur At sizing bahaal karta hai; beam istemal ho chuka ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Sizing Input chunen, har aaye beam ki ek line, wapas yarn aur bill likhen, aur kuch na aana ho to Close tick, Save.

##### Walk-through [R]
**Maqsad:** 500 Pounds wale order ke dono beams lena, 38 Pounds yarn wapas.

1. **New**; Sizing Input chunein.
2. Do dafa **Add line**: beam number, ends, length, weight.
3. Returned Yarn mein 38. 2 mein se 2 beams aa gaye is liye close box on hai.
4. Wastage (13.19 Pounds, 2.64%) aur bill (40,000) check karein.
5. **Save**.

Save ke baad: At sizing −500; do beams Ready; Tana store +38; Waste +13.19 Pounds (sizing); unit ko 40,000 dena hai.

**Part receipt:** abhi ek beam lein aur box off rakhein. Band karne wali receipt tak wastage post nahi hota.

#### 6. Business Logic (kaam ke rules)
- Beam mein yarn ends, length aur count se nikalta hai; size pickup % likhe wazan se.
- Aaye beam No. of Beams tak pahunchen to order band, jab tak box haath se set na ho.
- Wastage (sirf close par) = bheja − sab beams ka yarn − wapas. `sizing_wastage_alert_pct` se zyada par warning.
- Bill: per beam = aaye beam × rate; per Pound = (beams + wapas + wastage) Pounds × rate. Alag bill par warning.
- `sizing_open_alert_days` se purane order par, aur (switch `weaving_checks`) ends quality se alag ya beam apne yarn se
  bohat bhari hone par bhi warning.
- Stock: At sizing −, har beam Beams ready +1, wapas yarn Tana store, wastage Waste (source sizing).

Runtime [R]: 2 beam, 38 Pounds wapas, close → At sizing −500, do beam ready, Tana +38, waste 13.19 Pounds (2.64%), ledger
credit 40,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Beam mein yarn | Ends × Length × 1.0936 ÷ (840 × Count) |
| Size pickup % | (Beam wazan − beam mein yarn) ÷ beam mein yarn × 100 |
| Wastage (close par) | Bheja − is aur pehli receipts ke saare beams mein yarn − saara wapas |
| Wastage % | Wastage ÷ Bheja × 100 |
| Charged quantity | Aaye beams (per beam), ya beams ka yarn + wapas + wastage (per Pound) |
| Expected bill | Rate × charged quantity |
| Claim amount (khali) | Wapas na aaye Pounds × lot cost per Pound |

##### Saare checks (source: `SizingOutput.build`, `beam_rows`, `_claim`)
| Check | Message |
|---|---|
| Order open ho | `input_id: <no> is closed: everything has been received` |
| Beam ho ya close | `beams_in: add a beam, or close the order` |
| Bheje se zyada nahi | `returned: yarn in beams and returned is more than was sent` |
| Beam number naya ho | `beam_no: beam <no> is already used: add a suffix, such as <free>` |
| Claim ke liye wastage | `claim_unreturned: there is no unreturned yarn to claim: close the order with wastage` |
| Cost na maloom ho to amount | `claim_amount: type the amount to claim` |
| Warnings | wastage `sizing_wastage_alert_pct` se upar; bill expected se alag; order `sizing_open_alert_days` se zyada open; beams par weaving checks |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `sizing_output` | `private.doc_sizing_output` `supabase/migrations/20270125000000_sizing_claim.sql:3` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Movements (source `sizing_out`): At sizing −, har beam par Beams ready +1, Tana store + (wapas), Waste + (sizing).
Bill aur supplier ledger credit; pehle ke advance lagte hain, claim rok kar. Views `beam` aur `sizing_order`.

#### 9. Technical Mapping (code se taluq)
`SPECS["sizing_output"]`, `SizingOutputPage`, `SizingOutputTabs`; `services/ops/sizing.py` (`SizingOutput`,
`beam_rows`, `_claim`); server `private.doc_sizing_output`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; views `beam`, `sizing_order`. Permission `operations.sizing_output`. Purani entries ke liye legacy
Client Beams form bhi hai.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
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

#### 10. Module Dependencies (doosre modules se taluq)
Sizing Input se order leta hai. Beam Loading ko beam, Payables ko bill, Inventory ko waste deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Band order [R] | `SI-001 is closed: everything has been received` |
| Na beam na close [S] | `add a beam, or close the order` |
| Beam aur wapas yarn bheje se zyada [S] | `yarn in beams and returned is more than was sent` |
| Wastage ke baghair claim [S] | `there is no unreturned yarn to claim: close the order with wastage` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Do units ka same beam number | Khali suffix bata kar inkaar | [S] |
| PC ko rate nahi mila | Bill server par nikalta hai | [S] |
| Order par kai lots | Istemal, wapas aur waste wazan lot ba lot, pehli line pehle | [S] |
| Band karne wali receipt | Order ki pehli receipts lock | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Sab beam aayen: order Closed. Do mein se ek: khula, wastage nahi. Bill badlen: warning. Duplicate beam number: refuse.
Jis receipt ka beam loom par hai usay cancel: refuse.

#### 14. Known Issues (maloom masail)
Neeche defect P2 baad mein mila. Verify nahi: runtime par claim, alert list, server upload.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Sizing Output: beams receive karke save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Sizing Output Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
Beam ki keys view `beam`, Beam Loading, Production, Doffing, Beam Finished (beam-end wazan `yarn_lbs` se) ko jati hain.
Close wali receipt usi order ki pichli receipts lock kar deti hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Claim flow chala kar; alert list ki shakal; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Poori receipt aur closed order [R] |
| Server, printing, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |
