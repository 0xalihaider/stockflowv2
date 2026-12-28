#### 1. Business purpose
Jab physical count book se alag ho, Owner book theek karta hai aur wajah record karta hai.

#### 2. Screens [U]
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Step-by-step workflow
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

#### 4. Fields [S]
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | Place ke mutabiq |
| Counted Quantity | Manual | System se alag honi chahiye |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 5. Buttons aur actions
Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
System quantity bilkul usi item ka, usi jagah, usi owner ka balance hai. Item ka owner wohi rehta hai.

#### 7. Dependencies aur change impact
Saare stock views, sales availability, processor statements (place At processor).

#### 8. Errors aur exceptions
Section 3 dekhein.

#### 9. Technical mapping
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` pass [R]. Baad ki movements ke baad edit
ka koi test nahi.

#### 11. Findings
**F1 [R]**, open question PD-99 ke tor par record. Edit asal difference rakhe ya nahi, yeh business faisla hai.
[NV]

#### 12. Needs Verification [NV]
At processor, printed, packed, fents aur waste adjustments screen par; isi edit par server ka behaviour; server
upload.
