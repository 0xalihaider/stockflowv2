#### 1. Business purpose
Receives sized beams (and left-over yarn) back from the sizing unit, works out wastage, and records the sizing bill.

#### 2. Screen [U]
List and form with a beam grid; old open orders are shown as alerts under the form.

![With data](screenshots/sizing_output_data.png)

#### 3. Fields [S]
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Bill, stock |
| Sizing Input | Dropdown of open orders | Not Closed | Party, rate, lots |
| Returned Yarn (Pounds) | Manual | 0 or more | Back to Tana store |
| Close Sizing Input? | Checkbox; set automatically when all beams are in | | Wastage posting |
| Claim unreturned yarn | Checkbox | Needs wastage (closing) | Debit Note |
| Claim Amount | Manual; blank = yarn at lot cost | Above 0 | Debit Note |
| Sizing Bill | Manual; blank = expected | 0 or more | Payable |
| Due Date | Optional; blank = party credit days | A date | Payable |
| Vehicle No | Manual | Text | Record |
| Beam lines: beam number, ends, length, weight | Line grid | Number unused; ends and length above 0 | Beam stock |

Calculated: Wastage (Pounds), Wastage %, Expected Bill and other summary rows.

#### 4. Workflow
Choose Sizing Input, add one line per beam received, enter returned yarn and the bill, tick Close when nothing more
will come, Save.

#### 5. Add line [S]
Each line is a physical beam, stored in `document.data.beams_in[]`; view `beam` is built from it. A duplicate number is
refused with a suggested suffix (such as `BM-0101-2`).

#### 6. Business logic [S]
- Yarn in a beam is calculated from ends, length and count; size pickup % from the typed weight.
- Order closes when beams received reach No. of Beams, unless the box is set by hand.
- Wastage (only on close) = sent − yarn in all beams − returned. Above `sizing_wastage_alert_pct` warns.
- Bill: per beam = beams received × rate; per Pound = Pounds (beams + returned + wastage) × rate. A different bill warns.
- Warnings also for an order older than `sizing_open_alert_days`, and (switch `weaving_checks`) ends different from the
  quality or a beam much heavier than its yarn.
- Stock: At sizing −, Beams ready +1 each, returned to Tana store, wastage to Waste (source sizing).

Runtime [R]: 2 beams, 38 Pounds returned, closed → At sizing −500, two beams ready, Tana +38, waste 13.19 Pounds (2.64%),
ledger credit 40,000.

#### 7. Technical mapping
`SPECS["sizing_output"]`, `SizingOutputPage`, `SizingOutputTabs`; `services/ops/sizing.py` (`SizingOutput`,
`beam_rows`, `_claim`); server `private.doc_sizing_output`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; views `beam`, `sizing_order`. Permission `operations.sizing_output`. A legacy Client Beams form exists
for old entries.

#### 8. Dependencies
Gets the order from Sizing Input. Gives beams to Beam Loading, bill to Payables, waste to Inventory.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Closed order [R] | `SI-001 is closed: everything has been received` |
| No beam and not closing [S] | `add a beam, or close the order` |
| Beams plus returned above sent [S] | `yarn in beams and returned is more than was sent` |
| Claim without wastage [S] | `there is no unreturned yarn to claim: close the order with wastage` |

#### 10. Change impact
Beam keys feed view `beam`, Beam Loading, Production, Doffing, Beam Finished (beam-end weight uses `yarn_lbs`). A
closing receipt locks earlier receipts of the same order.

#### 11. Test cases
Receive all beams: order Closed. Receive one of two: stays open, no wastage. Change bill: warning. Duplicate beam
number: refused. Cancel a receipt whose beam is loaded: refused.

#### 12. Needs Verification [NV]
Claim flow at runtime; alert list appearance; server upload.
