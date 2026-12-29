#### 1. Business purpose
A factory already has yarn, beams and cloth on the day it starts using the software. Opening Stock enters them, so
that later entries can take from them. Only the Owner does this.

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
**What you are trying to do:** enter the position of one chosen day, once.

**Before you start:** choose the start date. Count and weigh everything. Have lot, beam and than numbers, grades
and costs. Add the clients, parties and qualities in Masters first.

**Common to every tab:** **Date**; **Owner** Own or Client (then choose the **Client**). Each tab saves its own
entry, numbered OPN-001 and so on.

**1. Yarn** — press **Add line** for each lot: *Lot No* (new, not used before), *Yarn Type*, *Count*,
*Tana / Bana*, *Pounds*, *Cost / Pound* (0 if unknown). Save: each lot is created and its weight enters its store.

**2. Beams** — choose **Quality** once, then one line per beam: *Beam No*, *Ends*, *Meters Left*, *Weight*,
*Count*. Save: each beam is Ready. A beam already on a loom is entered here and then loaded by Beam Loading.

**3a. Grey Cloth** — choose **Quality**, then one line per than: *Than No*, *Meters*, *Grade*, *Cost / m*.

**3b. Printed, Packed, Fents** — choose **Quality** and **Kind**, then one line per lot: *Lot No*, *Quantity*
(meters, or pieces for packed), *Colour Way*, *Grade* (fents are always "Fent"), *Cost / Unit*. For packed goods,
**Piece Length (m)** lets the pieces be unpacked later.

**4. Waste** — **Waste Source** (Sizing, Bana, Beam ends) and **Quantity (Pounds)**. No lines.

**5, 6, 7** — these tabs only explain where to type money openings: on the party, on the cash or bank account, on
the employee. Open bills are entered with their own dates in Finance.

**When you finish:** switch **opening stock closed** on in Settings. It also closes by itself once a month is
locked [S].

**Practical examples** [R]: yarn OP-T1 200 Pounds Tana at 300 → OPN-001; beam OP-BM1 900 m → OPN-002; than OP-TH1
80 m → OPN-003; packed lot OP-PK1 20 pcs, piece 2.5 m → OPN-004; bana waste 15 Pounds → OPN-005.

**Exceptions** [R]
- *"lines: add at least one line"*
- *"lot_no: OP-T1 is already used"*
- Manager: *"Your role cannot add Opening Yarn"*
- After closing: *"opening stock is closed"* [S]

**Cancel:** cancelling the unused opening yarn entry was accepted [R].

**Where it goes:** movements with source "Opening" and ordinary lots, beams and thans, usable by every module.

#### 4. Fields [S]
| Tab | Header | Line columns |
|---|---|---|
| Yarn | Date, Owner, Client | Lot No, Yarn Type, Count, Tana / Bana, Pounds, Cost / Pound |
| Beams | Date, Owner, Client, Quality | Beam No, Ends, Meters Left, Weight, Count |
| Grey Cloth | Date, Owner, Client, Quality | Than No, Meters, Grade, Cost / m |
| Printed, Packed, Fents | Date, Owner, Client, Quality, Kind, Piece Length | Lot No, Quantity, Colour Way, Grade, Cost / Unit |
| Waste | Date, Owner, Client, Waste Source, Quantity | none |

#### 5. Buttons and actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
No bill, ledger or cash entry is made. A cost of 0 means "cost not known"; such stock is not counted in value.

#### 7. Dependencies and change impact
Masters (quality, parties), Month Lock, Settings. An opening entry that has been used cannot be cancelled [NV].

#### 8. Errors and exceptions
See section 3.

#### 9. Technical mapping
`OpeningStockPage`; `services/ops/opening.py` (`OpeningYarn`, `OpeningBeams`, `OpeningThans`, `OpeningLots`,
`OpeningWaste`); server `private.doc_opening`. Permission `inventory.opening_stock`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 11. Findings
None open. Fixed in version 0.2.0: opening waste of a client is refused (F6), opening yarn has its own column
**Opening** in Yarn Stock (F3), and the two tabs with number 3 are now 3a and 3b (F7).

#### 12. Needs Verification [NV]
Cancel after use; opening beams and lots for clients; server upload; the closing setting on screen.
