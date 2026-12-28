#### 1. Business Purpose (maqsad)
Software shuru karte din factory ke paas pehle se yarn, beams aur kapra hota hai. Opening Stock inhein dalta hai
taake baad ki entries in se le sakein. Yeh sirf Owner karta hai.

#### 2. UI Overview (screen ka taaruf)
![Yarn](screenshots/inv_opening_stock.png)
![Beams](screenshots/inv_opening_stock_2__beams.png)
![Grey cloth](screenshots/inv_opening_stock_3__grey_cloth.png)
![Printed, packed, fents](screenshots/inv_opening_stock_3__printed__packed__fents.png)
![Waste](screenshots/inv_opening_stock_4__waste.png)
![Parties](screenshots/inv_opening_stock_5__parties_and_bills.png)
![Cash and bank](screenshots/inv_opening_stock_6__cash_and_bank.png)
![Workers](screenshots/inv_opening_stock_7__workers.png)

#### 3. Field-by-Field Explanation (har field)
| Tab | Header | Line columns |
|---|---|---|
| Yarn | Date, Owner, Client | Lot No, Yarn Type, Count, Tana / Bana, Pounds, Cost / Pound |
| Beams | Date, Owner, Client, Quality | Beam No, Ends, Meters Left, Weight, Count |
| Grey Cloth | Date, Owner, Client, Quality | Than No, Meters, Grade, Cost / m |
| Printed, Packed, Fents | Date, Owner, Client, Quality, Kind, Piece Length | Lot No, Quantity, Colour Way, Grade, Cost / Unit |
| Waste | Date, Owner, Client, Waste Source, Quantity | koi nahi |

#### 4. Buttons and Actions (buttons aur kaam)
Add line, Remove line, Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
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

#### 6. Business Logic (kaam ke rules)
Koi bill, ledger ya cash entry nahi banti. Cost 0 ka matlab "cost maloom nahi"; aisa stock value mein nahi gina
jata.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Kaun | `Only the Owner enters opening stock` |
| Kab | Koi month locked na ho aur `opening_stock_closed` off |
| Numbers | Lot, beam, than number naye hon |
| Lines | `add at least one line` |
| Cost 0 | Matlab na maloom; value mein nahi |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `opening_yarn` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_beams` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_than` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_lot` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_waste` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`OpeningStockPage`; `services/ops/opening.py` (`OpeningYarn`, `OpeningBeams`, `OpeningThans`, `OpeningLots`,
`OpeningWaste`); server `private.doc_opening`. Permission `inventory.opening_stock`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `opening_yarn` | Date | `date` | - | Confirmed from source |
| `opening_yarn` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `opening_yarn` | Client | `party_id` | - | Confirmed from source |
| `opening_yarn` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `opening_yarn` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `opening_yarn` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `opening_yarn` | Tana / Bana (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `opening_yarn` | Pounds (line) | `total_lbs` | `yarn_lot.total_lbs` | Confirmed from source |
| `opening_yarn` | Cost / Pound (line) | `cost_per_lb` | `yarn_lot.cost_per_lb` | Confirmed from source |
| `opening_beams` | Date | `date` | - | Confirmed from source |
| `opening_beams` | Owner | `owner` | `beam.owner` | Confirmed from source |
| `opening_beams` | Client | `party_id` | - | Confirmed from source |
| `opening_beams` | Quality | `quality_id` | `beam.quality_id` | Confirmed from source |
| `opening_beams` | Beam No (line) | `beam_no` | `beam.beam_no` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Ends (line) | `ends` | `beam.ends` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Meters Left (line) | `length` | `beam.length` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Weight (line) | `weight` | `beam.weight` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Count (line) | `count` | `beam.count` | Confirmed from source |
| `opening_than` | Date | `date` | - | Confirmed from source |
| `opening_than` | Owner | `owner` | `than.owner` | Confirmed from source |
| `opening_than` | Client | `party_id` | - | Confirmed from source |
| `opening_than` | Quality | `quality_id` | `than.quality_id` | Confirmed from source |
| `opening_than` | Than No (line) | `than_no` | - | Confirmed from source |
| `opening_than` | Meters (line) | `meters` | `than.meters` | Confirmed from source |
| `opening_than` | Grade (line) | `grade` | `than.grade`, `than.grade` | Confirmed from source |
| `opening_than` | Cost / m (line) | `cost_per_m` | - | Confirmed from source |
| `opening_lot` | Date | `date` | - | Confirmed from source |
| `opening_lot` | Owner | `owner` | `processed_lot.owner` | Confirmed from source |
| `opening_lot` | Client | `party_id` | - | Confirmed from source |
| `opening_lot` | Quality | `quality_id` | `processed_lot.quality_id` | Confirmed from source |
| `opening_lot` | Kind | `kind` | `processed_lot.kind` | Confirmed from source |
| `opening_lot` | Piece Length (m), packed | `piece_length_m` | - | Confirmed from source |
| `opening_lot` | Lot No (line) | `lot_no` | `processed_lot.lot_no` | Confirmed from source |
| `opening_lot` | Quantity (line) | `quantity` | `processed_lot.quantity` | Confirmed from source |
| `opening_lot` | Colour Way (line) | `colour_way` | `processed_lot.colour_way` | Confirmed from source |
| `opening_lot` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |
| `opening_lot` | Cost / Unit (line) | `cost_per_unit` | `processed_lot.cost_per_unit` | Confirmed from source |
| `opening_waste` | Date | `date` | - | Confirmed from source |
| `opening_waste` | Owner | `owner` | - | Confirmed from source |
| `opening_waste` | Client | `party_id` | - | Confirmed from source |
| `opening_waste` | Waste Source | `waste_source` | - | Confirmed from source |
| `opening_waste` | Quantity (Pounds) | `lbs` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Masters (quality, parties), Month Lock, Settings. Istemal ho chuki opening entry cancel nahi honi chahiye [NV].

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Opening waste Owner = Client | Own ke naam book (F6) | [R] |
| Beam pehle se loom par | Yahan likhein, phir Beam Loading | [S] |
| Ghalat entry istemal ho chuki | Cancel refuse hona chahiye | [NV] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 14. Known Issues (maloom masail)
- **F6 [R][S]:** Waste tab par Owner = Client qabool hota hai magar waste **Own** book hota hai.
- **F3 [R]:** opening yarn ka Yarn Stock mein column nahi.
- **F7 [U]:** do tabs ka number "3." hai.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Opening Stock: opening yarn ya beams save karein. 2. Entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Opening Yarn aur Opening Beams Detail Views: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Lots, beams, thans ka naya field | Us ka opening tab aur server function |
| Band hone ke rules | Month Lock aur Settings |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Istemal ke baad cancel; clients ke opening beams aur lots; server upload; screen par closing setting.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
