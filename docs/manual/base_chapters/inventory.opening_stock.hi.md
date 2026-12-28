#### 1. Business purpose
Software shuru karte din factory ke paas pehle se yarn, beams aur kapra hota hai. Opening Stock inhein dalta hai
taake baad ki entries in se le sakein. Yeh sirf Owner karta hai.

#### 2. Screens [U]
![Yarn](screenshots/inv_opening_stock.png)
![Beams](screenshots/inv_opening_stock_2__beams.png)
![Grey cloth](screenshots/inv_opening_stock_3__grey_cloth.png)
![Printed, packed, fents](screenshots/inv_opening_stock_3__printed__packed__fents.png)
![Waste](screenshots/inv_opening_stock_4__waste.png)
![Parties](screenshots/inv_opening_stock_5__parties_and_bills.png)
![Cash and bank](screenshots/inv_opening_stock_6__cash_and_bank.png)
![Workers](screenshots/inv_opening_stock_7__workers.png)

#### 3. Step-by-step workflow
**Aap kya karna chahte hain:** ek chune hue din ki position, ek baar, dalna.

**Shuru karne se pehle:** start date tay karein. Sab ginein aur tolein. Lot, beam aur than numbers, grades aur
costs paas rakhein. Masters mein pehle clients, parties aur qualities banayein.

**Har tab mein:** **Date**; **Owner** Own ya Client (phir **Client** chunein). Har tab apni entry save karta hai,
number OPN-001 waghera.

**1. Yarn** — har lot ke liye **Add line**: *Lot No* (naya, pehle istemal na hua), *Yarn Type*, *Count*,
*Tana / Bana*, *Pounds*, *Cost / Pound* (maloom na ho to 0). Save: har lot banta hai aur wazan apne store mein jata hai.

**2. Beams** — **Quality** ek baar chunein, phir har beam ki ek line: *Beam No*, *Ends*, *Meters Left*, *Weight*,
*Count*. Save: har beam Ready. Loom par charha hua beam yahan dalein aur phir Beam Loading se load karein.

**3. Grey Cloth** — **Quality** chunein, phir har than ki line: *Than No*, *Meters*, *Grade*, *Cost / m*.

**3. Printed, Packed, Fents** — **Quality** aur **Kind** chunein, phir har lot ki line: *Lot No*, *Quantity*
(meters, ya packed ke liye pieces), *Colour Way*, *Grade* (fents hamesha "Fent"), *Cost / Unit*. Packed goods ke
liye **Piece Length (m)** se baad mein unpack ho sakta hai.

**4. Waste** — **Waste Source** (Sizing, Bana, Beam ends) aur **Quantity (Pounds)**. Lines nahi.

**5, 6, 7** — yeh tabs sirf batate hain ke paise ke openings kahan type karne hain: party par, cash ya bank account
par, employee par. Open bills apni dates ke saath Finance mein dalte hain.

**Khatam hone par:** Settings mein **opening stock closed** on karein. Koi month lock hone par khud bhi band ho
jata hai [S].

**Amli misalein** [R]: yarn OP-T1 200 Pounds Tana 300 par → OPN-001; beam OP-BM1 900 m → OPN-002; than OP-TH1 80 m →
OPN-003; packed lot OP-PK1 20 pcs, piece 2.5 m → OPN-004; bana waste 15 Pounds → OPN-005.

**Exceptions** [R]
- *"lines: add at least one line"*
- *"lot_no: OP-T1 is already used"*
- Manager: *"Your role cannot add Opening Yarn"*
- Band hone ke baad: *"opening stock is closed"* [S]

**Cancel:** ghair istemal shuda opening yarn entry ka cancel qabool hua [R].

**Data kahan jata hai:** source "Opening" wali movements aur aam lots, beams aur thans, har module ke liye
istemal ke qabil.

#### 4. Fields [S]
| Tab | Header | Line columns |
|---|---|---|
| Yarn | Date, Owner, Client | Lot No, Yarn Type, Count, Tana / Bana, Pounds, Cost / Pound |
| Beams | Date, Owner, Client, Quality | Beam No, Ends, Meters Left, Weight, Count |
| Grey Cloth | Date, Owner, Client, Quality | Than No, Meters, Grade, Cost / m |
| Printed, Packed, Fents | Date, Owner, Client, Quality, Kind, Piece Length | Lot No, Quantity, Colour Way, Grade, Cost / Unit |
| Waste | Date, Owner, Client, Waste Source, Quantity | koi nahi |

#### 5. Buttons aur actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
Koi bill, ledger ya cash entry nahi banti. Cost 0 ka matlab "cost maloom nahi"; aisa stock value mein nahi gina
jata.

#### 7. Dependencies aur change impact
Masters (quality, parties), Month Lock, Settings. Istemal ho chuki opening entry cancel nahi honi chahiye [NV].

#### 8. Errors aur exceptions
Section 3 dekhein.

#### 9. Technical mapping
`OpeningStockPage`; `services/ops/opening.py` (`OpeningYarn`, `OpeningBeams`, `OpeningThans`, `OpeningLots`,
`OpeningWaste`); server `private.doc_opening`. Permission `inventory.opening_stock`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 11. Findings
- **F6 [R][S]:** Waste tab par Owner = Client qabool hota hai magar waste **Own** book hota hai.
- **F3 [R]:** opening yarn ka Yarn Stock mein column nahi.
- **F7 [U]:** do tabs ka number "3." hai.

#### 12. Needs Verification [NV]
Istemal ke baad cancel; clients ke opening beams aur lots; server upload; screen par closing setting.
