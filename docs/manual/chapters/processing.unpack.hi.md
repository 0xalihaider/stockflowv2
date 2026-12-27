#### 1. Business Purpose (maqsad)
Packed pieces dobara kholta hai, khula bechne ya doosri length mein pack karne ke liye.

##### Asal zindagi mein maqsad
Customer ko doosri piece length ya khula kapra chahiye. Packed pieces khole jate hain. Stock "pieces" se wapas
meters mein, ya naye packed lot mein jaye, aur asal rolls tak ka trace na toote.

#### 2. UI Overview (screen ka taaruf)
![Data ke sath](screenshots/unpack_data.png)
![Detail View](screenshots/unpack_detail.png)
![Dropdown](screenshots/unpack_dropdown.png)

##### Screen ke hisse
List; lot, ginti aur reason wala form; repack fields jo sirf **Pack again now** tick ho to matter karte hain; packer
lines.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Lot banne se pehle nahi |
| Packed Lot | Dropdown | Zaroori |
| Pieces / Packs to Open | Haath se | Poora number, stock se zyada nahi |
| Reason | Haath se | Zaroori |
| Pack again now | Checkbox | |
| New Piece Length (m), New Pieces Packed, Fents (m), Packing Material Cost | Repack par | Khole gaye meters se zyada nahi |
| Notes; Packer, Pieces (sirf repack) | Haath se | |

Calculate hone wale: Meters Opened, Loss, Lot Cost per Meter aur per Piece.

##### Dhyan wale fields
- **Pieces / Packs to Open** lot ki unit mein hai.
- **Reason** lazmi hai aur history mein dikhta hai.
- **New Piece Length** aur **New Pieces Packed** khole hue meters mein samane chahiye.

#### 4. Buttons and Actions (buttons aur kaam)
Sirf packer lines, repack par.

| Button | Natija |
|---|---|
| Pack again now | Repack fields chalu |
| Add line / Remove line | Repack ke packers |
| Save | Kholna (aur repack) |
| Cancel entry | Asal lot bahaal, jab tak naya stock istemal na hua ho |

![Cancel entry reason prompt](screenshots/unpack_cancel_prompt.png)

#### 5. Step-by-Step Workflow (qadam ba qadam)
Lot, kitne kholne hain aur reason; chahen to Pack again now tick karke naye pieces; Save.

##### Walk-through [R]
**Sirf kholna:** lot chunein → 8 pieces → reason → Save. Packed −8, Printed +20 m (PL-0004).

**Kholna aur repack:** Pack again now bhi tick → length 2 m, pieces 9, fents 1 → Save. Loss 1 m.

#### 6. Business Logic (kaam ke rules)
- Bina repack: process hua kapra naya printed lot banta hai; grey se seedha pack hua kapra apne thans mein wapas.
- Repack: naya packed lot aur fents; farq loss hai.
- Contract pay on ho to packers ko dobara kamai.

Runtime [R]: PK-0001 ke 8 khole → Packed −8, Printed +20 m (PL-0004). 8 khol kar 2 m ke 9 pieces, 1 m fents →
Packed −8, +9, Fents +1, loss 1 m.

Runtime [R], grey se seedha pack hua kapra: 8 pieces kholne par Packed −8, Grey cloth +20 m than mein wapas.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Opened | Units × lot ki fi unit meters |
| Loss | Khole meters − (naye pieces × nayi length + fents) |
| Naye lot ki cost | (Khole kapre ki cost + material) ÷ bahar aaye meters |

##### Saare checks (source: `Unpack.build`)
| Check | Message |
|---|---|
| Lot | `lot_id: choose a packed lot`; `date: is before <no> was made` |
| Ginti | `units: whole numbers only`; `<no> has only <n> <unit>` |
| Reason | `unpack_reason: required` |
| Repack | `pieces: enter the pieces packed or the fents`; `the pieces and fents need more than the <n> m opened` |
| Thans mein wapsi | `a than of this lot is no longer there`; `more meters than the lot took from its thans` |
| Lot number | `lot <no> is already used` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `unpack` | `private.doc_unpack` `supabase/migrations/20270163000000_unpack.sql:48` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Packed −. Phir ya printed lot, ya source thans mein wapsi, ya naya packed lot, fents aur loss movement. Repack ho
aur contract pay on ho to earnings.

#### 9. Technical Mapping (code se taluq)
`SPECS["unpack"]`, `UnpackPage`; `services/ops/unpack.py` (`Unpack`); server `private.doc_unpack`; view
`processed_lot`. Permission `processing.unpack`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `unpack` | Date | `date` | - | Confirmed from source |
| `unpack` | Packed Lot | `lot_id` | - | Confirmed from source |
| `unpack` | Pieces / Packs to Open | `units` | - | Confirmed from source |
| `unpack` | Reason | `unpack_reason` | - | Confirmed from source |
| `unpack` | Pack again now | `repack` | - | Confirmed from source |
| `unpack` | New Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `unpack` | New Pieces Packed | `pieces` | - | Confirmed from source |
| `unpack` | Fents (m) | `fents` | - | Confirmed from source |
| `unpack` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `unpack` | Notes | `notes` | - | Confirmed from source |
| `unpack` | Packer (repack only) (line) | `employee_id` | `worker_line.employee_id` | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `unpack` | Pieces (line) | `pieces` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Packed lots leta hai. Kapra Grey ya Printed stock mein wapas, ya naye packed lots.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Reason nahi [R] | `unpack_reason: required` |
| Zyada [R] | `units: PK-0001 has only 78.00 pcs` |
| Repack ke liye kam [S] | `the pieces and fents need more than the 20 m opened` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Grey se seedha pack hua lot | Kapra apne thans mein wapas | [R] |
| Source than kahin aur istemal ho chuka | Refuse | [S] |
| Client ka lot | Client ka hi rehta hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Khula nikalen; chhoti length mein repack; stock se zyada kholen; cancel karke asal lot wapas dekhen.

#### 14. Known Issues (maloom masail)
Neeche defect P1 baad mein mila. Verify nahi: client ke lots.

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Packed Lot* mein `b249d548-ce64-49ff-9cee-a65906ff8f24` jaisa ID; Lines tab ke *Sources* column mein `packed_lot_id: <ID>`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Dono jagah packed lot number, misaal PK-0001. |
| Dobara paida karne ke steps | 1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. 3. Summary aur Lines parhein. |
| Jin views par asar | Unpack Detail View: Summary aur Lines. |
| User par asar | User un jaghon se nahi parh sakta ke kaunsa lot khola gaya. Summary mein *Lot no* row mein number bhi hai. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

![P1](screenshots/unpack_detail.png)

#### 15. Change-Impact Analysis (badlao ka asar)
Lot tracing (`source_thans`), stock aur ujrat par asar.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client ke lots; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Kholna, repack, grey wapsi, inkaar [R] |
| Client lots, server | Verify nahi hua |
| Fully Verified | **Nahi** |
