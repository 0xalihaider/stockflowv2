#### 1. Business purpose
Sends tana (warp) yarn to an outside sizing unit and records the order: how many beams, what length, at what rate.

#### 2. Screen [U]
List on the left; form with yarn-lot grid on the right. A saved entry adds **Print challan** (Sizing Challan).

![With data](screenshots/sizing_input_data.png)
![Detail View](screenshots/sizing_input_detail.png)
![Dropdown](screenshots/sizing_input_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Order age |
| Sizing Party | Dropdown | Role Sizing Unit | Bill later |
| Quality | Dropdown | Required | Ends, crimp |
| Total Ends | Manual; blank = quality's ends | Above 0 | Yarn needed |
| Beam Length (m) | Manual | Above 0 | Yarn needed, expected cloth |
| No. of Beams | Manual | Whole number above 0 | Closing the order |
| Sizing Rate | Manual; blank = party default rate | 0 or more | Expected bill |
| Rate Basis | Per beam (default) / Per Pound | | Bill method |
| Job Work Order | Optional; taken from the lots if one | Open, same client | Job work |
| Vehicle No, Driver | Manual | Text | Challan |
| Yarn Lot | Line dropdown | Tana lot, no repeats; same count, yarn type, owner | Stock |
| Bags Sent | Line | 0 or more | Default weight |
| Weight (Pounds, part bags) | Line; blank = bags × Pounds/Bag | Above 0, not above lot balance | Stock moved |

Calculated: Count, Yarn Type, Owner, Total Bags and other summary rows.

#### 4. Workflow
Choose Sizing Party and Quality, enter length, beams and rate, Add line per lot, Save, Print challan.

#### 5. Add line [S]
Each line is one tana lot, stored in `document.data.lines[]`. All lines must share count, yarn type and owner. Later
use and wastage are taken from the first line first; the last line takes any remainder.

#### 6. Business logic [S]
- Yarn needed = yarn in one beam (ends, length, count) × beams. Spare = weight − needed. Short yarn warns.
- Expected cloth = beam length reduced by the quality's tana crimp.
- Expected bill = beams × rate, or Pounds × rate.
- Stock: Tana store −, At sizing +. No money is posted here.

Runtime [R]: 500 Pounds, 2 beams of 1080 m, 4788 ends, rate 20,000 per beam → yarn needed 448.81 Pounds, spare 51.19,
expected cloth 1000 m, expected bill 40,000.

#### 7. Technical mapping
`SPECS["sizing_input"]`, `SizingInputPage`; `services/ops/sizing.py` (`SizingInput`, `_lots`); server
`private.doc_sizing_input`; tables `document`, `stock_movement`, `outbox`; view `sizing_order`. Permission
`operations.sizing_input`.

#### 8. Dependencies
Gets lots (Bora Entry, client yarn), Quality, Parties. Gives the open order to Sizing Output.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Weight above balance [R] | `weight: more than the lot balance (0.00 lbs)` |
| Bana lot [S] | `only tana yarn is sized` |
| Same lot twice [S] | `lot <no> is entered twice` |
| Mixed count/type/owner [S] | `the lots must have the same count, yarn type and owner` |
| Fractional beams [S] | `beams: a whole number` |
| Not a Sizing Unit [S] | `party_id: choose a Sizing Unit` |

#### 10. Change impact
Sizing Output reads `count`, `ends`, `rate`, `rate_basis`, `lines`, `quality_id` from this entry. Changing any of them
affects wastage, sizing bill, claims and Stock at sizing.

#### 11. Test cases
Send 500 Pounds: Tana −500, At sizing +500. Send above balance: refused. Two counts: refused. Cancel before any receipt:
yarn returns to Tana store.

#### 12. Needs Verification [NV]
Challan print; party default rate fill on screen; server upload.
