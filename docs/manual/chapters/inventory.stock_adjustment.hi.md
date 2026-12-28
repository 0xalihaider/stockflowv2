#### 1. Business Purpose (maqsad)
Jab physical count book se alag ho, Owner book theek karta hai aur wajah record karta hai.

#### 2. UI Overview (screen ka taaruf)
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | Place ke mutabiq |
| Counted Quantity | Manual | System se alag honi chahiye |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 4. Buttons and Actions (buttons aur kaam)
Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** book ko apne count ke barabar karna, farq chhupaye baghair.

**Shuru karne se pehle:** item ginein ya tolein. Wajah maloom ho. Pehle us din ki saari entries save karein, warna
farq mein wo bhi shamil hongi.

1. **Date.**
2. **Stock Place** — Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, ya At processor. Phir form
   sirf us jagah ka item poochhta hai:

| Place | Kaunsa item |
|---|---|
| Tana ya Bana store | Lot |
| Grey cloth | Than |
| Waste | Waste Source (Sizing, Bana, Beam ends) |
| Printed, Packed, Fents | Printed / Packed / Fent Lot |
| At processor | Processing Issue, aur Than / Lot Sent |

3. **Counted Quantity** — jo aap ne paaya. Poora total likhein, farq **nahi**.
4. Form **System Quantity** aur **Difference** = counted − system dikhata hai. Save se pehle check karein.
5. **Reason** — zaroori.
6. **Save.** Number ADJ-001. Farq ki ek movement likhi jati hai. Waste kam ho to sab se purana waste pehle ghatta
   hai.

**Save ke baad:** har stock view mein farq shamil; Movement History source "Adjustment" dikhati hai. Koi paisa,
bill ya ledger entry nahi banti [S].

**Amli misalein** [R]
- Bana lot B-032, system 275, counted 273, "Year-end count" → difference −2.
- Than TH-0009, system 100 m, counted 98, "Re-measured" → difference −2 m.

**Exceptions** [R]
- *"adjust_reason: required"*
- *"counted: is the same as the system quantity; nothing to adjust"*
- *"lot_id: is not a lot of this store"*
- Manager: *"Your role cannot add Stock Adjustment"*

**Edit: pehle yeh parhein (F1).** Saved adjustment kholne par System Quantity aur Difference **aaj ke** stock se
calculate hote hain, saved values se nahi. Edit save karne par naya difference post hota hai. Misaal [R]: ADJ-001
difference −2 ke saath save hua. Baad mein lot mein 5 Pounds reuse hue. Sirf reason ke alfaz edit karne par system
280, difference −7 save hua, aur balance 273 ho gaya: baad wale 5 Pounds edit ne hata diye. Purana count theek karne
ke liye edit ke bajaye **nayi** adjustment banayein.

**Cancel** adjustment ulta karta hai; runtime par qabool hua [R].

#### 6. Business Logic (kaam ke rules)
System quantity bilkul usi item ka, usi jagah, usi owner ka balance hai. Item ka owner wohi rehta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Difference | Counted − system quantity |
| System quantity | Us item, jagah aur owner ka balance, save ke waqt |
| Waste ki kami | Sab se purane waste se pehle |
| Checks | `adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `stock_adjustment` | `private.doc_stock_adjustment` `supabase/migrations/20270168000000_adjust_places.sql:10` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `stock_adjustment` | Date | `date` | - | Confirmed from source |
| `stock_adjustment` | Stock Place | `place` | - | Confirmed from source |
| `stock_adjustment` | Lot | `lot_id` | - | Confirmed from source |
| `stock_adjustment` | Than | `than_id` | - | Confirmed from source |
| `stock_adjustment` | Waste Source | `waste_source` | - | Confirmed from source |
| `stock_adjustment` | Printed / Packed / Fent Lot | `processed_lot_id` | - | Confirmed from source |
| `stock_adjustment` | Processing Issue | `issue_id` | - | Confirmed from source |
| `stock_adjustment` | Than / Lot Sent | `item_id` | - | Confirmed from source |
| `stock_adjustment` | Counted Quantity | `counted` | - | Confirmed from source |
| `stock_adjustment` | Reason | `adjust_reason` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Saare stock views, sales availability, processor statements (place At processor).

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Purani entry edit karna | Difference aaj ke stock se dobara (F1, PD-99) | [R] |
| Owner nahi | Refuse | [R] |
| Counted aur system barabar | Refuse | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` pass [R]. Baad ki movements ke baad edit
ka koi test nahi.

#### 14. Known Issues (maloom masail)
**F1 [R]**, open question PD-99 ke tor par record. Edit asal difference rakhe ya nahi, yeh business faisla hai.
[NV]

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot number, misaal PL-0001. |
| Dobara paida karne ke steps | 1. Stock Adjustment: Stock Place Printed, lot chunein, ginti aur reason likhein, save karein. 2. Entry par click karein. |
| Jin views par asar | Printed, packed ya fent lot ki Stock Adjustment Detail View: Summary. |
| User par asar | User nahi parh sakta ke kaunsa lot adjust hua. Parhne layak lot number wali row nahi mili. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Nayi stock jagah | Place list, system quantity filters, server function |
| Edit ka behaviour | Pehle business faisla chahiye (PD-99) |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** At processor, printed, packed, fents aur waste adjustments screen par; isi edit par server ka behaviour; server
upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
