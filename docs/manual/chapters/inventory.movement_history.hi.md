#### 1. Business Purpose (maqsad)
Har stock figure ka saboot: har plus aur minus, kab, kahan, kis entry se aur kis ne.

#### 2. UI Overview (screen ka taaruf)
![Movement History](screenshots/inv_movement_history.png)

#### 3. Field-by-Field Explanation (har field)
Owner, Lot, Quality, Count, From, Up to.

#### 4. Buttons and Actions (buttons aur kaam)
Row click ya Enter source entry kholta hai. Search, Columns, Excel, PDF, Print screen par load rows par kaam karte
hain; export mein saari filtered rows aati hain ya nahi, yeh [NV] hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** balance ki wajah samajhna ("yeh lot 2 Pounds kam kyun hai?").

**Shuru karne se pehle:** lot, quality ya date ka arsa maloom ho.

1. **Inventory > Stock Movement History** kholein. Nayi movements upar; movements ki tadad dikhti hai.
2. **Owner**, **Lot**, **Quality**, **Count**, **From**, **Up to** se filter karein. Kisi aur stock view ki tile ya
   row par double click se bhi yahan aa sakte hain; filter badalne par wo had khatam ho jati hai [S].
3. Row parhein: *Date*, *Place*, *Lot / Beam / Than*, *Quality*, *Owner*, *+ / − Quantity*, *Unit*, *Source* (entry
   ki qism), *Reference No*, *User*.
4. Row par click karein to banane wali entry khulti hai. Role ijazat de to wahan edit ya cancel kar sakte hain.
5. Edit ya cancel ka reversal source ke baad "(reversal)" ke saath dikhta hai. Kuch delete nahi hota.

**Amli misaal** [R]: opening entries ke baad sab se nayi rows Waste +15 (OPN-005), Packed +20 (OPN-004), Grey
cloth +80 (OPN-003), Beams ready +1 (OPN-002), Tana store +200 (OPN-001) thin.

**Saved data:** kuch nahi.

**Exceptions:** bari history scroll ke saath 500 rows ek waqt mein load hoti hai [S].

#### 6. Business Logic (kaam ke rules)
`stock.movements()` `stock_movement_live` ko date, phir time ke hisab se parhta hai, naya pehle. Edit purani
movement ka reversal aur nayi movement ki soorat mein dikhta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Tarteeb | Sab se nayi date aur time pehle |
| + / − Quantity | Post hui movement apne nishan ke saath |
| Reversal | Edit ya cancel ulti row add karta hai |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count, From, Up to |
| 2. Parhna | `stock.movements()` `stock_movement_live` se ek dafa 500 rows |
| 3. Source kholna | Row click us entry ko kholta hai jis ne post kiya |

#### 9. Technical Mapping (code se taluq)
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Module Dependencies (doosre modules se taluq)
Har stock posting. Entry ki nayi qism ko `SOURCES` list mein naam chahiye, warna internal code dikhega.

#### 11. Error Handling (errors)
Read only.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Fent entry | Regrade ke naam se | [R] |
| Waste sale | Sale ke naam se | [R] |
| User sync na hua | Naam ki jagah identifier | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_stock_movements.py` pass [R].

#### 14. Known Issues (maloom masail)
"Mark as Fent" entry source "Regrade" ke saath listed hoti hai [R]. Waste sale source "Sale" ke saath [R].

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Stock post karne wali nayi entry | `SOURCES` list, warna code dikhega |
| Movement ke columns | Har stock view aur export |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Bohat lambi filtered history ka export; bare data par speed; server sync ke baad user names (test user apne
identifier se dikhta hai).

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
