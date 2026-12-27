#### 1. Business purpose
Packs grey or printed cloth in the factory into pieces, and pays the packers per piece.

#### 2. Screen [U]
List; form with a cloth grid; packer lines.

![With data](screenshots/inhouse_packing_data.png)
![Detail View](screenshots/inhouse_packing_detail.png)
![Dropdown](screenshots/inhouse_packing_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the cloth was made |
| Packing Spec | Optional | Fills piece length and pieces per pack |
| Piece Length (m), Pieces per Pack | Manual or from spec | Above 0 |
| Pieces Packed | Manual | Whole number |
| Count the Lot in | Pieces (default), packs, cartons, bales | Other than pieces needs switch `multi_unit_packed`; pieces must make whole units |
| Fents (m), Packing Material Cost, Carton / Bale Nos, Notes | Manual | |
| Than / Lot, Meters (blank = all) | Line | In stock; a grey than is packed whole |
| Packer, Pieces | Line | Each worker once; total not above pieces |

Calculated: Meters Taken, Meters Used, Loss, Cloth Cost, Lot Cost per Meter and per Piece.

#### 4. Workflow
Choose spec, add cloth lines, enter pieces and fents, add packers, Save.

#### 5. Add line [S]
Cloth lines are `document.data.lines[]`; all must share quality, owner, design, colour way and order. Packer lines are
`packers[]` and only affect earnings.

#### 6. Business logic [S]
- Loss = meters taken − (pieces × piece length + fents). Never negative.
- Cost per meter = (cloth cost + material) ÷ (packed meters + fents).
- Creates lot `PK-` and `-F` for fents.
- Packer earning = pieces × piece rate (switch `contract_pay`; rate card needed for piece-basis workers).
- Warns when some pieces are given to no packer.

Runtime [R]: 200 m printed, 78 pieces of 2.5 m, 4 m fents → Printed −200, Packed +78 pcs, Fents +4, loss 1 m.

#### 7. Technical mapping
`SPECS["inhouse_packing"]`, `InhousePackingPage`; `services/ops/packing.py` (`InhousePacking`),
`services/ops/earnings.py`; server `private.doc_inhouse_packing`; view `processed_lot`. Permission
`processing.inhouse_packing`; switch `in_house_packing`.

#### 8. Dependencies
Gets cloth lots, Packing Specs, Employees, Rate Card. Gives packed lots to Sales and Unpack; earnings to Payroll.

#### 9. Errors [R]
| Case | Message |
|---|---|
| Pieces need too much | `the pieces and fents need more than the 10.00 m taken` |
| Nothing packed | `pieces: enter the pieces packed or the fents` |
| Packers above pieces | `the packers have 9 pieces, only 4 were packed` |

#### 10. Change impact
Lot unit or cost rules affect Sales quantities, Unpack and stock value. Rate card changes affect wages.

#### 11. Test cases
Pack with fents; exceed meters; two qualities (refused); piece worker with no rate (refused); cancel and check stock.

#### 12. Needs Verification [NV]
Multi-unit packing; earning amounts; server upload.
