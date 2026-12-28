#### 1. Business purpose
Har stock figure ka saboot: har plus aur minus, kab, kahan, kis entry se aur kis ne.

#### 2. Screen [U]
![Movement History](screenshots/inv_movement_history.png)

#### 3. Step-by-step workflow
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

#### 4. Fields (filters) [S]
Owner, Lot, Quality, Count, From, Up to.

#### 5. Buttons aur actions
Row click ya Enter source entry kholta hai. Search, Columns, Excel, PDF, Print screen par load rows par kaam karte
hain; export mein saari filtered rows aati hain ya nahi, yeh [NV] hai.

#### 6. Business logic [S]
`stock.movements()` `stock_movement_live` ko date, phir time ke hisab se parhta hai, naya pehle. Edit purani
movement ka reversal aur nayi movement ki soorat mein dikhta hai.

#### 7. Dependencies aur change impact
Har stock posting. Entry ki nayi qism ko `SOURCES` list mein naam chahiye, warna internal code dikhega.

#### 8. Errors aur exceptions
Read only.

#### 9. Technical mapping
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Testing
`tests/test_stock_movements.py` pass [R].

#### 11. Findings
"Mark as Fent" entry source "Regrade" ke saath listed hoti hai [R]. Waste sale source "Sale" ke saath [R].

#### 12. Needs Verification [NV]
Bohat lambi filtered history ka export; bare data par speed; server sync ke baad user names (test user apne
identifier se dikhta hai).
