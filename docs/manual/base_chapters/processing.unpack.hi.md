#### 1. Business maqsad
Packed pieces dobara kholta hai, khula bechne ya doosri length mein pack karne ke liye.

#### 2. Screen [U]
![Data ke sath](screenshots/unpack_data.png)
![Detail View](screenshots/unpack_detail.png)
![Dropdown](screenshots/unpack_dropdown.png)

#### 3. Fields [S]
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

#### 4. Workflow
Lot, kitne kholne hain aur reason; chahen to Pack again now tick karke naye pieces; Save.

#### 5. Add line [S]
Sirf packer lines, repack par.

#### 6. Business logic [S]
- Bina repack: process hua kapra naya printed lot banta hai; grey se seedha pack hua kapra apne thans mein wapas.
- Repack: naya packed lot aur fents; farq loss hai.
- Contract pay on ho to packers ko dobara kamai.

Runtime [R]: PK-0001 ke 8 khole → Packed −8, Printed +20 m (PL-0004). 8 khol kar 2 m ke 9 pieces, 1 m fents →
Packed −8, +9, Fents +1, loss 1 m.

Runtime [R], grey se seedha pack hua kapra: 8 pieces kholne par Packed −8, Grey cloth +20 m than mein wapas.

#### 7. Technical mapping
`SPECS["unpack"]`, `UnpackPage`; `services/ops/unpack.py` (`Unpack`); server `private.doc_unpack`; view
`processed_lot`. Permission `processing.unpack`.

#### 8. Dependencies
Packed lots leta hai. Kapra Grey ya Printed stock mein wapas, ya naye packed lots.

#### 9. Errors
| Halat | Message |
|---|---|
| Reason nahi [R] | `unpack_reason: required` |
| Zyada [R] | `units: PK-0001 has only 78.00 pcs` |
| Repack ke liye kam [S] | `the pieces and fents need more than the 20 m opened` |

#### 10. Change ka asar
Lot tracing (`source_thans`), stock aur ujrat par asar.

#### 11. Test cases
Khula nikalen; chhoti length mein repack; stock se zyada kholen; cancel karke asal lot wapas dekhen.

#### 12. Needs Verification [NV]
Client ke lots; server upload.
