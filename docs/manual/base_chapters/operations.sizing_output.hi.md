#### 1. Business maqsad
Sizing unit se tayyar beam (aur bacha yarn) wapas leta hai, wastage nikalta hai, aur sizing bill record karta hai.

#### 2. Screen [U]
List aur beam grid wala form; purane khule orders form ke neeche alert ke taur par dikhte hain.

![Data ke sath](screenshots/sizing_output_data.png)

#### 3. Fields [S]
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

#### 4. Workflow
Sizing Input chunen, har aaye beam ki ek line, wapas yarn aur bill likhen, aur kuch na aana ho to Close tick, Save.

#### 5. Add line [S]
Har line ek asal beam hai, `document.data.beams_in[]` mein; view `beam` isi se banta hai. Duplicate number refuse hota
hai aur suffix tajweez hota hai (jaise `BM-0101-2`).

#### 6. Business logic [S]
- Beam mein yarn ends, length aur count se nikalta hai; size pickup % likhe wazan se.
- Aaye beam No. of Beams tak pahunchen to order band, jab tak box haath se set na ho.
- Wastage (sirf close par) = bheja − sab beams ka yarn − wapas. `sizing_wastage_alert_pct` se zyada par warning.
- Bill: per beam = aaye beam × rate; per Pound = (beams + wapas + wastage) Pounds × rate. Alag bill par warning.
- `sizing_open_alert_days` se purane order par, aur (switch `weaving_checks`) ends quality se alag ya beam apne yarn se
  bohat bhari hone par bhi warning.
- Stock: At sizing −, har beam Beams ready +1, wapas yarn Tana store, wastage Waste (source sizing).

Runtime [R]: 2 beam, 38 Pounds wapas, close → At sizing −500, do beam ready, Tana +38, waste 13.19 Pounds (2.64%), ledger
credit 40,000.

#### 7. Technical mapping
`SPECS["sizing_output"]`, `SizingOutputPage`, `SizingOutputTabs`; `services/ops/sizing.py` (`SizingOutput`,
`beam_rows`, `_claim`); server `private.doc_sizing_output`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; views `beam`, `sizing_order`. Permission `operations.sizing_output`. Purani entries ke liye legacy
Client Beams form bhi hai.

#### 8. Dependencies
Sizing Input se order leta hai. Beam Loading ko beam, Payables ko bill, Inventory ko waste deta hai.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Band order [R] | `SI-001 is closed: everything has been received` |
| Na beam na close [S] | `add a beam, or close the order` |
| Beam aur wapas yarn bheje se zyada [S] | `yarn in beams and returned is more than was sent` |
| Wastage ke baghair claim [S] | `there is no unreturned yarn to claim: close the order with wastage` |

#### 10. Change ka asar
Beam ki keys view `beam`, Beam Loading, Production, Doffing, Beam Finished (beam-end wazan `yarn_lbs` se) ko jati hain.
Close wali receipt usi order ki pichli receipts lock kar deti hai.

#### 11. Test cases
Sab beam aayen: order Closed. Do mein se ek: khula, wastage nahi. Bill badlen: warning. Duplicate beam number: refuse.
Jis receipt ka beam loom par hai usay cancel: refuse.

#### 12. Needs Verification [NV]
Claim flow chala kar; alert list ki shakal; server upload.
