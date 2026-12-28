#### 1. Business Purpose (maqsad)
Apna yarn supplier ko wapas bhejta hai aur factory ka udhaar kam karta hai. Client ka yarn yahan se wapas nahi hota;
Job Work Order par Return yarn to client use karen.

##### Asal zindagi mein maqsad
Yarn aane ke baad kharab, ghalat count ka ya faltu nikle to gari par wapas jata hai. Ek hi entry mein store se
wazan kam ho aur supplier ke khate se us ki value ghate, aur maal ke saath challan jaye.

#### 2. UI Overview (screen ka taaruf)
Baayen filters wali list; daayen form jisme Save, New, Cancel entry aur saved entry par challan print.

![Data ke sath](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| List | Saved returns, Search, date, party aur status filters ke saath |
| Form | Teen jure dropdowns (Supplier → Bora Entry → Lot), phir quantity aur reason |
| Calculated rows | Wapas wazan, rate, amount |
| Print challan | Saved entry par aata hai |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Stock aur ledger date |
| Supplier | Dropdown | Bora Entry wala supplier ho | Ledger |
| Against Bora Entry | Dropdown | Zaroori; sirf apne yarn ki entry | Lot aur bill |
| Lot | Dropdown | Usi entry ka lot | Store, rate |
| Bags Returned | Haath se, ikhtiyari | 0 ya zyada | Pounds Returned ka default |
| Pounds Returned | Haath se; khali = bags × Pounds/Bag | 0 se zyada, stock se zyada nahi | Stock out, raqam |
| Reason | Haath se | Zaroori | Record |
| Vehicle No, Driver | Haath se, ikhtiyari | Text | Challan |
| Weight Returned (Pounds), Rate per Pound, Return Amount | Calculate hote hain | Lot ka bill wala rate | Ledger |

##### Jure hue fields ka behaviour
Pehle **Supplier** chunein. Phir **Against Bora Entry** us supplier ki entries dikhata hai, aur **Lot** chuni hui
entry ke lots. Upar wala field badalne se neeche ki choices saaf ho jati hain. **Bags Returned** sahulat hai: Pounds
Returned khali chhorein to Pounds = bags × lot ka Pounds/Bag. Adhe bags ke liye Pounds seedha likhein.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi: ek entry mein ek lot. Zyada lots ke liye alag entries. [S]

| Control | Natija |
|---|---|
| Print challan | Saved entry ka return challan print |
| Save | Validation, warnings, posting |
| Cancel entry | Yarn store mein wapas; ledger debit aur bill allocation ulta |
| New | Khali form |

Lines nahi hain. Ek entry ek lot se wapsi karti hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
1. Supplier, phir Against Bora Entry, phir Lot chunen.
2. Bags ya Pounds aur Reason likhen. Save karen.

##### Walk-through [R]
**Maqsad:** weft lot B-032 ke 50 Pounds wapas bhejna.

**Shuru karne se pehle:** supplier, woh Bora Entry jis par yarn aaya, wazan aur wajah maloom ho.

1. **New** dabayein, date rakhein, supplier chunein.
2. Bora Entry chunein, phir lot B-032.
3. Pounds Returned mein 50 likhein. Rate (300) aur amount (15,000) khud nikalte hain.
4. Reason likhein; challan ke liye vehicle aur driver dalein.
5. **Save**, phir **Print challan**.

Save ke baad: Bana store −50 Pounds; supplier ledger debit 15,000; Bora bill ka baqaya 15,000 kam.

#### 6. Business Logic (kaam ke rules)
- Raqam = Pounds × lot ka rate per Pound.
- Stock lot ke Use ke mutabiq Tana ya Bana store se nikalta hai.
- Supplier ke ledger mein debit; raqam usi Bora Entry ke bill par lagti hai. Jo bill mein na samaye woh supplier
  advance rehta hai, warning ke sath.
- Is PC par yarn cost na aayi ho to warning aati hai ke raqam server par nikalegi.

Runtime [R]: B-032 se 50 Pounds → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Pounds (khali ho to) | Bags × lot ka Pounds/Bag |
| Return Amount | Pounds × billed rate per Pound |
| Bill ke khilaf lagna | Return Amount aur bill balance mein se chhota |

##### Saare checks (source: `YarnReturn.build`)
| Check | Message |
|---|---|
| Bora Entry chuni ho | `entry_id: choose a Bora Entry` |
| Apna yarn ho | `entry_id: is client yarn: use the Job Work yarn return` |
| Isi supplier ki ho | `entry_id: is not this supplier's entry` |
| Lot usi entry ka ho | `lot_id: choose a lot of this Bora Entry` |
| Wazan 0 se upar aur store mein ho | `lbs: only <n> lbs of lot <no> are in store` |
| Reason likha ho | `return_reason: required` |
| Warning: cost is PC par nahi | `the return amount is worked out on the server` |
| Warning: baqaye se zyada | `this is more than the bill still has to be paid; the rest is a supplier advance` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `yarn_return` | `private.doc_yarn_return` `supabase/migrations/20270156000000_yarn_return.sql:35` | `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Ek stock movement (source `purchase_return`, minus), aur amount 0 se upar ho to supplier ledger debit aur bill
allocation. Cash nahi hilta: paise mein refund mile to woh alag finance entry hai [kaunsi screen, NV].

#### 9. Technical Mapping (code se taluq)
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `yarn_return` | Date | `date` | - | Confirmed from source |
| `yarn_return` | Supplier | `party_id` | - | Confirmed from source |
| `yarn_return` | Against Bora Entry | `entry_id` | - | Confirmed from source |
| `yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `yarn_return` | Bags Returned | `bags` | - | Confirmed from source |
| `yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `yarn_return` | Driver | `driver_name` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Bora Entry se lots aur bills leta hai. Yarn Stock, Party Ledger, Payables ko deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Bora Entry nahi chuni [S] | `entry_id: choose a Bora Entry` |
| Client ka yarn [S] | `is client yarn: use the Job Work yarn return` |
| Store se zyada [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Reason khali [S] | `return_reason: required` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Lot ka hissa sizing ja chuka | Sirf store mein bacha hua wapas ho sakta hai | [S] |
| Bill poora ada ho chuka | Allocation nahi; poori raqam supplier ke paas advance | [S] |
| Lot ka rate na ho | Paisa post nahi hota | [S] |
| Cost ka haq na rakhne wala user | Amount server post karta hai, warning ke saath | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
50 Pounds return: stock −50, debit 50 × rate. Stock se zyada: refuse. Baqi bill se zyada return: warning, baqi advance.
Cancel: stock aur balance wapas.

| # | Kya karein | Kya ho |
|---|---|---|
| 1 | 2 bags wapas, Pounds khali, 100 Pounds/Bag | 200 Pounds bahar |
| 2 | Client ki entry chunein | Refuse |
| 3 | Poori payment ke baad return | Warning; advance |

#### 14. Known Issues (maloom masail)
Is screen mein koi defect nahi mila. Verify nahi: kaghaz par challan ka layout.

#### 15. Change-Impact Analysis (badlao ka asar)
Rate ka rule supplier balance aur Payables par asar karta hai. Yeh Bora line se `rate_per_lb` (ya `rate_per_10`) parhta
hai, isliye naam badalne se purani entries ke return toot jayenge. `private.doc_yarn_return` sath badlen.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Challan print ka layout; bill se zyada wali warning chala kar; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Main case aur stock limit [R] |
| Server, printing, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |
