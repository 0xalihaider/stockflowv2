#### 1. Business Purpose (maqsad)
Grey ya printed kapra factory mein pieces mein pack karta hai, aur packers ko per piece ujrat deta hai.

##### Asal zindagi mein maqsad
Factory ke apne packing wale kapre ko tay lambai ke pieces mein kaat-te hain. Yeh entry meters wale rolls ko pieces
mein gine jane wala stock banati hai aur wages ke liye har packer ka kaam likhti hai.

#### 2. UI Overview (screen ka taaruf)
List; kapre ki grid wala form; packer lines.

![Data ke sath](screenshots/inhouse_packing_data.png)
![Detail View](screenshots/inhouse_packing_detail.png)
![Dropdown](screenshots/inhouse_packing_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Header | Date, packing spec, piece length, pieces, unit, fents, material |
| Cloth grid | Liye gaye thans ya printed lots |
| Packer grid | Kis ne kitne pieces pack kiye |
| Calculated rows | Liye aur istemal hue meters, loss, costs |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Kapra banne se pehle nahi |
| Packing Spec | Ikhtiyari | Piece length aur pieces per pack bharta hai |
| Piece Length (m), Pieces per Pack | Haath se ya spec se | 0 se zyada |
| Pieces Packed | Haath se | Poora number |
| Count the Lot in | Pieces (default), packs, cartons, bales | Pieces ke ilawa ke liye `multi_unit_packed` switch; pieces se poore unit banen |
| Fents (m), Packing Material Cost, Carton / Bale Nos, Notes | Haath se | |
| Than / Lot, Meters (blank = all) | Line | Stock mein ho; grey than poora pack hota hai |
| Packer, Pieces | Line | Har worker ek dafa; total pieces se zyada nahi |

Calculate hone wale: Meters Taken, Meters Used, Loss, Cloth Cost, Lot Cost per Meter aur per Piece.

##### Dhyan wale fields
- **Piece Length** tay karti hai pieces ko kitna kapra chahiye. Spec se bharti hai.
- **Pieces Packed** pieces ki kul ginti hai, chahe lot cartons mein gina jaye.
- **Fents** kaam ke chhote sire hain; baqi jo kam ho woh loss.
- **Packer lines** sirf wages tay karti hain; stock nahi badaltin.

#### 4. Buttons and Actions (buttons aur kaam)
Kapre ki lines `document.data.lines[]`; sab ki quality, owner, design, colour way aur order ek ho. Packer lines
`packers[]` hain aur sirf kamai par asar karti hain.

| Button | Natija |
|---|---|
| Add line / Remove line (cloth) | Fi line ek cloth item |
| Add line / Remove line (packers) | Fi line ek worker |
| Save | Kapra bahar, packed lot aur fents andar, earnings |
| Cancel entry | Sab ulta, jab tak lot istemal na hua ho |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Spec chunen, kapre ki lines, pieces aur fents likhen, packers jorein, Save.

##### Walk-through [R]
1. New; packing spec chunein (piece 2.5 m).
2. Printed lot ke 200 m ki cloth line.
3. Pieces 78, fents 4.
4. Packers aur un ke pieces.
5. Save karein. Printed −200; Packed +78 pieces; Fents +4; loss 1 m.

#### 6. Business Logic (kaam ke rules)
- Loss = liye meters − (pieces × piece length + fents). Minus nahi ho sakta.
- Cost per meter = (kapre ki cost + material) ÷ (packed meters + fents).
- `PK-` lot aur fents ka `-F` lot banta hai.
- Packer ki kamai = pieces × piece rate (`contract_pay` switch; piece-basis worker ke liye rate card zaroori).
- Kuch pieces kisi packer ko na diye hon to warning.

Runtime [R]: 200 m printed, 2.5 m ke 78 pieces, 4 m fents → Printed −200, Packed +78 pcs, Fents +4, loss 1 m.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Used | Pieces × piece length + fents |
| Loss | Liye meters − istemal meters |
| Lot cost per meter | (Cloth cost + material) ÷ istemal meters |
| Lot cost per piece | Lot cost per meter × piece length |
| Packer earning | Pieces × piece rate |

##### Saare checks (source: `InhousePacking.build`)
| Check | Message |
|---|---|
| Poore number | `pieces: whole numbers only`; `packers: whole numbers only` |
| Poore units | `do not make whole <unit>: <n> pieces each` |
| Kuch pack hua | `pieces: enter the pieces packed or the fents` |
| Kapra kaafi | `the pieces and fents need more than the <n> m taken` |
| Unit | `output_unit: choose pieces, packs, cartons or bales`; multi-unit off; spec mein packs per carton ho |
| Cloth lines | chuni hui, do dafa nahi, stock mein, balance ke andar, grey than poora, client ki ijazat, ek quality, owner, design aur colour way |
| Packers | `a worker is listed twice`; pack se zyada pieces; `no rate for <name> ... add a rate in Contract Rate Card` |
| Warning | `<n> pieces are not given to any packer` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `inhouse_packing` | `private.doc_inhouse_packing` `supabase/migrations/20270162000000_inhouse_packing.sql:37` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Grey ya Printed se kapra bahar, packed lot `PK-` aur fents lot `-F` andar, loss movement, packer earnings. Bill
nahi.

#### 9. Technical Mapping (code se taluq)
`SPECS["inhouse_packing"]`, `InhousePackingPage`; `services/ops/packing.py` (`InhousePacking`),
`services/ops/earnings.py`; server `private.doc_inhouse_packing`; view `processed_lot`. Permission
`processing.inhouse_packing`; switch `in_house_packing`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `inhouse_packing` | Date | `date` | - | Confirmed from source |
| `inhouse_packing` | Packing Spec | `packing_spec_id` | - | Confirmed from source |
| `inhouse_packing` | Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `inhouse_packing` | Pieces per Pack | `pieces_per_pack` | - | Confirmed from source |
| `inhouse_packing` | Pieces Packed | `pieces` | - | Confirmed from source |
| `inhouse_packing` | Count the Lot in | `output_unit` | - | Confirmed from source |
| `inhouse_packing` | Fents (m) | `fents` | - | Confirmed from source |
| `inhouse_packing` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `inhouse_packing` | Carton / Bale Nos | `carton_nos` | - | Confirmed from source |
| `inhouse_packing` | Notes | `notes` | - | Confirmed from source |
| `inhouse_packing` | Than / Lot (line) | `item_id` | - | Confirmed from source |
| `inhouse_packing` | Meters (blank = all) (line) | `meters` | - | Confirmed from source |
| `inhouse_packing` | Stage (line) | `stage` | - | Confirmed from source |
| `inhouse_packing` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Kapre ke lots, Packing Specs, Employees, Rate Card leta hai. Sales aur Unpack ko packed lots; Payroll ko kamai.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Pieces ke liye kapra kam | `the pieces and fents need more than the 10.00 m taken` |
| Kuch pack nahi | `pieces: enter the pieces packed or the fents` |
| Packers ke pieces zyada | `the packers have 9 pieces, only 4 were packed` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Sirf fents, pieces nahi | Ijazat | [S] |
| Contract pay off | Na earnings, na rate ki zaroorat | [S] |
| Salary wala packer | Piece rate zaroori nahi | [NV] |

#### 13. Testing Scenarios (test ke tareeqe)
Fents ke sath pack; meters se zyada; do quality (refuse); bina rate piece worker (refuse); cancel karke stock dekhen.

#### 14. Known Issues (maloom masail)
Neeche defect P1 baad mein mila. Verify nahi: runtime par multi-unit packing aur earning amounts.

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Lines tab ke *Sources* column mein `printed_lot_id: <ID> · meters: 200`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Printed lot number, misaal PL-0001, parhne layak label ke saath. |
| Dobara paida karne ke steps | 1. In-house Packing: printed lot pack karke save karein. 2. Entry par click karein. 3. Lines tab kholein. |
| Jin views par asar | In-house Packing Detail View: Lines. |
| User par asar | Us column se packed lot ka source lot nahi parha ja sakta. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
Lot ke unit ya cost rules se Sales quantity, Unpack aur stock value par asar parta hai. Rate card se ujrat badalti hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Multi-unit packing; kamai ki raqam; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Fents ke saath packing, inkaar [R] |
| Multi-unit, earning amounts, server | Verify nahi hua |
| Fully Verified | **Nahi** |
