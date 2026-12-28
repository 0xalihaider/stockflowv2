#### 1. Business Purpose (maqsad)
Us client ka order jo yarn khud deta hai aur bunai ki ujrat deta hai. Client ka yarn, beam, kapra aur wapsi sab is se
jurte hain.

##### Asal zindagi mein maqsad
Bohat bunai doosron ke liye hoti hai: client yarn bhejta hai, factory fee par bunti hai. Order muahida hai aur woh
folder jo client ka maal delivery ya wapsi tak hamare maal se alag rakhta hai.

#### 2. UI Overview (screen ka taaruf)
List aur form; saved order par **Return yarn to client** aata hai.

![Data ke sath](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

##### Screen ke hisse
Status wali order list; order form; saved order par **Return yarn to client**.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Sahi date |
| Client | Dropdown | Job Work Client |
| Quality | Dropdown | Zaroori |
| Meters Ordered | Haath se | 0 se zyada |
| Conversion Rate | Haath se | 0 ya zyada |
| Basis | Per pick per meter, per pick per yard, ya per meter; default setting se | |
| Allowed Wastage % | Haath se; khali = setting | 0 ya zyada |
| Processing by us allowed? | Checkbox | Off ho to Process Issue band |
| Closed | Checkbox | Sirf jab kuch baqi na ho |
| Notes | Text | |
| Return form: yarn lot, Pounds, reason | | Is order ka lot; Pounds stock se zyada nahi; reason zaroori |

##### Dhyan wale fields
- **Conversion Rate** aur **Basis** mil kar delivery bill tay karte hain. Per-pick rate quality ke PPI se zarb hota
  hai; per-meter nahi.
- **Allowed Wastage %** woh nuqsan hai jo client qabool karta hai.
- Client ka kapra print ya pack bhejne se pehle **Processing by us allowed?** tick hona chahiye.
- **Closed** sirf tab jab client ka kuch na bacha ho.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Control | Natija |
|---|---|
| Save | Order banata ya badalta hai (istemal mein hote hue bhi) |
| Return yarn to client | Is order ka return form |
| Cancel entry | Doosri entries order istemal kar lein to inkaar |
| New | Khali form |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Order banayen; Bora Entry se client yarn lein (Owner = Client, yeh order); sizing, bunai, doffing; Sales se delivery;
bacha yarn wapas; Closed tick.

##### Walk-through [R]
**Maqsad:** client ke liye 0.45 par 1,000 m bunna.

1. New; client aur quality, meters 1000, rate 0.45, basis. Save (JW-001).
2. Yarn aane par: Owner = Client aur is order ke saath Bora Entry.
3. Sizing ya beams, load, bunai, doff: sab client ka rehta hai.
4. Bill Job Work Delivery (Sales) se.
5. Bacha yarn wapas: order kholein, Return yarn to client, lot, Pounds, reason (100 Pounds se CYR-001 bana).
6. Kuch na bache to **Closed** tick.

#### 6. Business Logic (kaam ke rules)
Order khud koi stock ya paisa post nahi karta. Status Open, Partly delivered, Delivered ya Closed. Yarn ya kapra record
hone ke baad Client aur Quality nahi badalte. Use hone ke dauran bhi order edit ho sakta hai. Band karne ke liye client
ka yarn zero aur bina-delivery kapra zero ho. Band order mein kuch aur nahi jata.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn bina bill aaya; close refuse; 100 Pounds wapas (CYR-001,
Tana store −100).

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Status | Closed; warna delivered meters order tak pohanchen to Delivered; Partly delivered; Open |
| Wastage default | Setting `wastage_pct` |
| Basis default | `pick_` + setting `pick_rate_unit` |
| Istemal ke baad client fix | `party_id: yarn or cloth is already recorded on this order` |
| Khali hone par hi band | `closed: the order still holds <n> lbs of the client's yarn and <m> m of cloth not delivered` |
| Return | `lot_id: choose a yarn lot of this Job Work Order`; `lbs: only <n> lbs of lot <no> are in store`; reason zaroori |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `job_order` | `private.doc_job_order` `supabase/migrations/20270127000000_job_work_v3.sql:59` | koi nahi: sirf `document` row save hoti hai |
| `client_yarn_return` | `private.doc_client_yarn_return` `supabase/migrations/20270159000000_client_return_integrity.sql:60` | `stock_movement` (via `post_movement`) |

Order sirf apni `document` row save karta hai (view `job_order`). Return entry store se client ki malkiyat mein ek
stock movement bahar post karti hai.

#### 9. Technical Mapping (code se taluq)
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `job_order` | Date | `date` | - | Confirmed from source |
| `job_order` | Client | `party_id` | - | Confirmed from source |
| `job_order` | Quality | `quality_id` | `job_order.quality_id` | Confirmed from source |
| `job_order` | Meters Ordered | `meters` | `job_order.meters` | Confirmed from source |
| `job_order` | Conversion Rate | `rate` | `job_order.rate` | Confirmed from source |
| `job_order` | Basis | `rate_basis` | - | Confirmed from source |
| `job_order` | Allowed Wastage % | `wastage_pct` | `job_order.wastage_pct` | Confirmed from source |
| `job_order` | Processing by us allowed? | `processing_allowed` | - | Confirmed from source |
| `job_order` | Closed | `closed` | - | Confirmed from source |
| `job_order` | Notes | `notes` | - | Confirmed from source |
| `client_yarn_return` | Date | `date` | - | Confirmed from source |
| `client_yarn_return` | Job Work Order | `order_id` | - | Confirmed from source |
| `client_yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `client_yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `client_yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `client_yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Parties, Quality leta hai. Bora Entry, Sizing, Direct Beam Receipt, delivery aur Processing ise use karte hain.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Yarn baqi hote close [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Bina reason wapsi [R] | `return_reason: required` |
| Use ke baad client badalna [S] | `yarn or cloth is already recorded on this order` |
| Band order par entry [S] | `<order> is closed` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Processing allowed nahi | Is order ke kapre ka Process Issue refuse | [S] |
| Job work off | Order offer nahi hota; data mehfooz | [S] |
| Order closed | Baad ki entries jo is ka naam lein refuse | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Order banayen, yarn lein, close (refuse), yarn wapas, close, us par nayi Bora Entry (refuse).

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Har basis ki delivery billing Sales module mein likhi jayegi, abhi nahi likhi.

#### 15. Change-Impact Analysis (badlao ka asar)
Rate basis se job-work delivery ki billing chalti hai. `processing_allowed` processing rokta hai. Reconciliation queries
order ka naam lene wali har entry parhti hain.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Har basis par delivery billing (Sales module); delivery ke baad status chala kar; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Order, client yarn andar, close inkaar, return [R] |
| Delivery ke status, server | Verify nahi hua |
| Fully Verified | **Nahi** |
