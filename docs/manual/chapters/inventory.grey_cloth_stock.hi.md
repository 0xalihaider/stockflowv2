#### 1. Business Purpose (maqsad)
Kapre wala saara stock: grey cloth, printed cloth, packed goods, fents (rag aur tukre), aur ek table jo dikhati
hai har quality kahan hai.

#### 2. UI Overview (screen ka taaruf)
![Grey by quality](screenshots/inv_grey_cloth_stock.png)
![Printed](screenshots/inv_grey_cloth_stock_printed.png)
![Packed](screenshots/inv_grey_cloth_stock_packed.png)
![Fents](screenshots/inv_grey_cloth_stock_fents.png)
![Where-Is](screenshots/inv_grey_cloth_stock_where_is.png)

#### 3. Field-by-Field Explanation (har field)
Owner, Quality, Up to (date).

#### 4. Buttons and Actions (buttons aur kaam)
| Action | Natija |
|---|---|
| Tabs | Grey, Printed, Packed, Fents, Where-Is |
| By Quality ya Where-Is row par double click | Us quality ki Movement History |
| Than par click (By Item) | Than Detail View |
| Columns / Excel / PDF / Print / Search | Dikhayi gayi list par |

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** buyer ko jawab dena ("A grade ke kitne meter free hain?") ya client ka kapra
dhoondna.

**Shuru karne se pehle:** grey cloth Doffing ya Opening Stock se; printed aur packed goods Processing se aate hain.

**Grey cloth**
1. **Inventory > Cloth Stock** kholein. **Grey** tab **By Quality** par khulta hai: har quality, grade aur owner ki
   ek row, thans ki tadad aur kul meters ke saath.
2. Row par double click karein to us ki movements.
3. **By Item** kholein to har than ki row: banate waqt ke meters, loom, beam, doffing date, days in stock aur
   status.
4. Than par click karein to Detail View.

**Printed, Packed, Fents** (sirf jab Processing on ho)
1. Har tab mein **By Quality** (lots, quantity, unit) aur **By Item** (har processed lot ki row, source, banne ki
   date, din aur status ke saath).

**Where-Is**
1. Har quality aur owner ki ek row. Columns safar ke hisab se: *Grey in Factory*, *Grey at Printers*, *Printed in
   Factory*, *Printed at Packers*, *Packed (pcs)*, *Fents*, *Sold Awaiting Dispatch*.
2. Misaal: client poochhta hai un ka kapra kahan hai. **Owner** mein client chunein aur ek row parhein.

**Filters:** Owner, Quality, Up to.

**Calculation** [S]: By Quality Grey cloth ki movements ke meters jorta hai; than count mein sirf wo thans jin mein
meters baqi hain.

**Amli misaal** [R]: ek than ko B grade karne ke baad screen ne grade A: 5 thans, 376 m; grade B: 1 than, 100 m;
total 476 m dikhaya.

**Than status** [S]: *In stock*, *Returned*, *At processor*, *Sold*, *Delivered*, *Adjusted out*. "Adjusted out"
par bharosa karne se pehle section 14 dekhein.

**Saved data:** kuch save nahi. Sales, Processing aur Job Work Delivery inhi balances se lete hain.

**Exceptions:** grey cloth ki *Value* khali hai: than cost Cost Sheet se aani hai [S].

#### 6. Business Logic (kaam ke rules)
`stock.grey_cloth_by_quality`, `stock.grey_cloth_by_than` with `than_status`; processed stages ke liye
`cloth.by_quality`, `cloth.by_item`, `cloth.where_is`.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| By Quality meters | Quality, grade, owner ke hisaab se Grey cloth movements ka jama |
| Than ki ginti | Sirf meters wale thans |
| Where-Is columns | Har quality aur owner ke har processing stage ka balance |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Tab aur filter | Owner, Quality, Up to |
| 2. Parhna | `stock.py` aur `cloth.py` thans, lots aur movements parhte hain |
| 3. Dikhana | Tables; double click se history; kuch likha nahi jata |

#### 9. Technical Mapping (code se taluq)
`stock_page.CLOTH_BY_QUALITY`, `CLOTH_BY_THAN`, `PRINTED_VIEWS`, `PACKED_VIEWS`, `FENT_VIEWS`, `WHERE_IS`;
`services/inventory/stock.py`, `services/inventory/cloth.py`. Saare tabs ki ek permission:
`inventory.grey_cloth_stock`.

#### 10. Module Dependencies (doosre modules se taluq)
Doffing, Than Tools, Processing (saari entries), Sales Invoice, Sales Return, Dispatch Gatepass, Job Work
Delivery, Stock Adjustment, Opening Stock.

#### 11. Error Handling (errors)
Read only. Processing feature off ho to Printed, Packed aur Fents tabs nahi dikhte [S].

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Process, split ya fent hua than | Adjusted out dikhta hai (F4) | [R] |
| Bika hua waste | Where-Is mein bina quality ki row (F5) | [R] |
| Processing off | Sirf grey views | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py`, `test_inventory_pages.py`, `test_stock_movements.py` pass [R].

#### 14. Known Issues (maloom masail)
**F4 [R][S]:** processing par bheja aur wapas aaya than (TH-0001), split kiya gaya than (TH-0007) aur fent mark
kiya gaya than (TH-0008) sab ka status **Adjusted out** aata hai. In par koi adjustment nahi hua. Status code
sirf sale, delivery aur adjustment movements dhoondta hai, aur kuch na mile to "Adjusted out" likhta hai.

**F5 [R][U]:** 1 Pound waste bech kar, dispatch se pehle, **Where-Is** mein khali quality wali row aayi, aur *Sold
Awaiting Dispatch* total 1.00 tha, jo kapre ki table mein waste ke Pounds hain.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Kapra lene wali nayi movement | `than_status`, warna than Adjusted out dikhega |
| Grades | By Quality grouping, sales pickers |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Processed lots ke By Item tabs aur client cloth ka Where-Is screen par; Sold aur Delivered status; bari lists.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
