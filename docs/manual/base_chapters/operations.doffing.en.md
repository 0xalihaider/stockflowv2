#### 1. Business purpose
Takes woven cloth off the loom as a **than** (roll), puts it into grey cloth stock and records who earns for it.

#### 2. Screen [U]
List and form; a saved than adds **Print label**.

![With data](screenshots/doffing_data.png)
![Detail View](screenshots/doffing_detail.png)
![Dropdown](screenshots/doffing_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the beam was loaded |
| Loom; Beam (two-beam loom) | Dropdown | Loom has a beam |
| Previous beam (than crosses a beam change) | Optional | The beam just before; same quality, owner, order |
| Meters from previous beam | With previous beam | Above 0 and below Meters |
| Meters | Manual | Above 0 |
| Grade | List, default A | |
| Fault Notes | Text | |
| Weight (kg) | Optional | Gives Measured GSM (switch `than_weight_check`) |
| Split Method | By shift meters / Equal / Manual % | |
| Reason for a 0 share | Manual % only | |
| Shares: Worker, Share % | Manual % only | |

#### 4. Workflow
Choose Loom, enter Meters and Grade, check the share split, Save, Print label.

#### 5. Add line [S]
The share grid appears only for Manual %. Each line is a worker and a percentage, stored with the than.

#### 6. Business logic [S]
- Cloth goes to Grey cloth stock (than, quality, grade). Its bana leaves On loom bana.
- Tana is posted by Daily Production; Doffing posts only what was not already posted.
- More than the cloth left on the beam (plus tolerance) is refused; only the Owner may confirm it.
- Warnings: doffed above Daily Production meters; GSM off by more than `gsm_alert_pct`; no weaver recorded.
- Contract earnings are created from the split (contract pay on, rate card required).

Runtime [R]: 25 m grade A → Grey cloth +25 m, On loom bana −4.88 Pounds, split `Akram 100%`.

#### 7. Technical mapping
`SPECS["doffing"]`, `DoffingPage`, `ui/label.py`; `services/ops/weaving.py` (`Doffing`, `_tana`),
`services/ops/earnings.py`; server `private.doc_doffing`; view `than`. Permission `operations.doffing`.

#### 8. Dependencies
Gets load, Daily Production meters, weavers, rate card. Gives thans to Cloth Stock, Sales, Processing; earnings to
Payroll.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Above Daily Production [R] | Popup `75.00 m doffed from beam BM-0101, but Daily Production has only 30.00 m` |
| Above beam, not Owner [S] | `more than the cloth left on beam ... only the Owner can confirm it` |
| Previous meters too big [S] | `must be less than the than's meters` |
| Cancel a than used later [R] | `cannot change: already used by BT-001` |

#### 10. Change impact
Than keys feed cloth stock, sales, processing, gatepass, label and contract pay. Changing the split changes wages.

#### 11. Test cases
Doff 25 m: stock +25. Above production: popup. Manual % split totalling 100. Than across two beams.

#### 12. Needs Verification [NV]
Label print on a label printer; crossed-beam and manual split at runtime; earning amounts; server upload. Three
`test_doffing_v3.py` tests failed on 27-12-2026 because of the new weaving warnings.
