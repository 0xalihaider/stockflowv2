#### 1. Business purpose
Opens packed pieces again, to sell them loose or pack them to a different length.

#### 2. Screen [U]
![With data](screenshots/unpack_data.png)
![Detail View](screenshots/unpack_detail.png)
![Dropdown](screenshots/unpack_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the lot was made |
| Packed Lot | Dropdown | Required |
| Pieces / Packs to Open | Manual | Whole, not above stock |
| Reason | Manual | Required |
| Pack again now | Checkbox | |
| New Piece Length (m), New Pieces Packed, Fents (m), Packing Material Cost | When repacking | Cannot need more meters than opened |
| Notes; Packer, Pieces (repack only) | Manual | |

Calculated: Meters Opened, Loss, Lot Cost per Meter and per Piece.

#### 4. Workflow
Choose the lot, number to open and reason; optionally tick Pack again now and enter the new pieces; Save.

#### 5. Add line [S]
Packer lines only, used when repacking.

#### 6. Business logic [S]
- Without repack: processed cloth becomes a new printed lot; cloth packed straight from grey goes back to its thans.
- With repack: new packed lot and fents; the difference is loss.
- Packers earn again when contract pay is on.

Runtime [R]: open 8 of PK-0001 → Packed −8, Printed +20 m (PL-0004). Open 8 and repack as 9 × 2 m, 1 m fents →
Packed −8, +9, Fents +1, loss 1 m.

Runtime [R], cloth packed straight from grey: opening 8 pieces → Packed −8, Grey cloth +20 m back to the than.

#### 7. Technical mapping
`SPECS["unpack"]`, `UnpackPage`; `services/ops/unpack.py` (`Unpack`); server `private.doc_unpack`; view
`processed_lot`. Permission `processing.unpack`.

#### 8. Dependencies
Gets packed lots. Returns cloth to Grey or Printed stock, or makes new packed lots.

#### 9. Errors
| Case | Message |
|---|---|
| No reason [R] | `unpack_reason: required` |
| Too many [R] | `units: PK-0001 has only 78.00 pcs` |
| Repack needs too much [S] | `the pieces and fents need more than the 20 m opened` |

#### 10. Change impact
Affects lot tracing (`source_thans`), stock and wages.

#### 11. Test cases
Open loose; repack shorter; open more than stock; cancel and check the original lot returns.

#### 12. Needs Verification [NV]
Client-owned lots; server upload.
