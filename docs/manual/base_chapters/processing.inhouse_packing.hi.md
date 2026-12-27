#### 1. Business maqsad
Grey ya printed kapra factory mein pieces mein pack karta hai, aur packers ko per piece ujrat deta hai.

#### 2. Screen [U]
List; kapre ki grid wala form; packer lines.

![Data ke sath](screenshots/inhouse_packing_data.png)
![Detail View](screenshots/inhouse_packing_detail.png)
![Dropdown](screenshots/inhouse_packing_dropdown.png)

#### 3. Fields [S]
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

#### 4. Workflow
Spec chunen, kapre ki lines, pieces aur fents likhen, packers jorein, Save.

#### 5. Add line [S]
Kapre ki lines `document.data.lines[]`; sab ki quality, owner, design, colour way aur order ek ho. Packer lines
`packers[]` hain aur sirf kamai par asar karti hain.

#### 6. Business logic [S]
- Loss = liye meters − (pieces × piece length + fents). Minus nahi ho sakta.
- Cost per meter = (kapre ki cost + material) ÷ (packed meters + fents).
- `PK-` lot aur fents ka `-F` lot banta hai.
- Packer ki kamai = pieces × piece rate (`contract_pay` switch; piece-basis worker ke liye rate card zaroori).
- Kuch pieces kisi packer ko na diye hon to warning.

Runtime [R]: 200 m printed, 2.5 m ke 78 pieces, 4 m fents → Printed −200, Packed +78 pcs, Fents +4, loss 1 m.

#### 7. Technical mapping
`SPECS["inhouse_packing"]`, `InhousePackingPage`; `services/ops/packing.py` (`InhousePacking`),
`services/ops/earnings.py`; server `private.doc_inhouse_packing`; view `processed_lot`. Permission
`processing.inhouse_packing`; switch `in_house_packing`.

#### 8. Dependencies
Kapre ke lots, Packing Specs, Employees, Rate Card leta hai. Sales aur Unpack ko packed lots; Payroll ko kamai.

#### 9. Errors [R]
| Halat | Message |
|---|---|
| Pieces ke liye kapra kam | `the pieces and fents need more than the 10.00 m taken` |
| Kuch pack nahi | `pieces: enter the pieces packed or the fents` |
| Packers ke pieces zyada | `the packers have 9 pieces, only 4 were packed` |

#### 10. Change ka asar
Lot ke unit ya cost rules se Sales quantity, Unpack aur stock value par asar parta hai. Rate card se ujrat badalti hai.

#### 11. Test cases
Fents ke sath pack; meters se zyada; do quality (refuse); bina rate piece worker (refuse); cancel karke stock dekhen.

#### 12. Needs Verification [NV]
Multi-unit packing; kamai ki raqam; server upload.
