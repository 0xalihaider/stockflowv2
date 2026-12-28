#### 1. Business purpose
Records yarn bags (bora) arriving at the factory: own yarn bought from a supplier, or a job-work client's yarn. It
creates the yarn **lots** that later steps draw from, and for own yarn the supplier's bill.

#### 2. Screen [U]
Left: saved entries with Search, From, To, Party and Status filters, Columns, Excel, PDF, Print. Right: form **New Bora
Entry** / **Edit Bora Entry**: header fields, line grid with Add line and Remove line, totals, photo, and Save, New,
Cancel entry. A click on a list row opens the Detail View: tabs Summary, Lines, Effects, Linked entries, Attachments,
History; buttons Prev, Next, Print / PDF, Edit, Cancel entry.

![With saved entries](screenshots/bora_entry_data.png)
![Detail View](screenshots/bora_entry_detail.png)
![Dropdown](screenshots/bora_entry_dropdown.png)
![Warning popup](screenshots/save_anyway_popup.png)

#### 3. Fields [S]
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today by default | A date | Bill, due date, stock date |
| Supplier | Dropdown from Parties | Own: Supplier or Job Work Client. Client: Job Work Client only | Bill, ledger, lot |
| Owner | Own (default) / Client (job work) | Decides whether rate and bill exist | Stock ownership |
| Job Work Order | Optional dropdown | Open, Owner = Client, same client | Job reconciliation |
| Invoice No, Vehicle No, Driver Name, Driver Phone, Notes | Manual, optional | Free text, no duplicate check | Reference |
| Credit Days | Manual; blank = party's days | 0 or more | Due Date = Date + Credit Days |
| Paid Now | Manual, optional | Not above the bill | Creates a payment |
| Paid From | Accounts dropdown | Required when Paid Now > 0 | Cash/bank |
| Claim from supplier | Checkbox | Only if own yarn is short | Creates a Debit Note |
| Yarn Type | Line dropdown | Cotton, PC, Polyester, Other | Lot |
| Count | Line, manual | Above 0 | Lot; must match quality later |
| Use | Line dropdown | Tana or Bana | Tana or Bana store |
| Lot No | Line, manual or blank | Blank = next T-### / B-###; unused | Lot identity |
| Bags | Line, manual | Above 0 | Bill Pounds |
| Pounds/Bag | Line; blank = setting `weight_per_bag_lbs` (100) | Above 0 | Bill Pounds |
| Bill Pounds | Calculated | Bags × Pounds/Bag | Bill amount |
| Weighed Pounds | Line; blank = Bill Pounds | Above 0 | Weight that enters stock |
| Short / Excess | Calculated | Weighed − Bill (negative = short) | Warning, claim |
| Rate per 10 Pounds | Line, manual | Required for Own; 0 for Client | Bill and lot cost |

Calculated summary rows: Total Bags, Total Weight (Pounds), Short / Excess (Pounds), Bill Amount, Claim, Debit Note, Due
Date, Gatepass (filled only while `legacy_gatepasses` is on).

#### 4. Workflow
1. Open Operations → Bora Entry. Press New if an old entry is shown.
2. Set Date, Supplier, Owner; for client yarn choose the Job Work Order.
3. Add line for each lot: Yarn Type, Count, Use, Bags, Rate per 10 Pounds, and Weighed Pounds if weighed.
4. Optionally enter Paid Now with Paid From, or tick Claim from supplier.
5. Attach a photo if needed, press Save, answer the warning popup if shown.
6. The entry gets a number (BE-0001), shows as Saved, and uploads when online.

#### 5. Add line [S][R]
Add line adds an empty row; Remove line removes the selected one. At least one line is required. Each line is one lot
with its own `id`, stored in `document.data.lines[]`; view `yarn_lot` is built from these lines. Stock is posted per
line; the bill is the sum of line amounts. A lot number cannot repeat in the form or the database.

#### 6. Business logic [S]
- Bill Pounds = Bags × Pounds/Bag. Amount = Bill Pounds ÷ 10 × Rate per 10 Pounds (billed, never weighed weight).
- Lot cost per Pound = Amount ÷ Weighed Pounds, so short weight makes the yarn dearer.
- Warning when |Short / Excess| is above `weight_tolerance_pct` (default 1%) of Bill Pounds.
- Claim = short Pounds × rate ÷ 10, over short lines only.
- Bill and ledger credit only when the bill is above 0. With Paid Now = 0, earlier supplier advances are applied.
- Paid Now makes a real Make Payment entry; any part above the bill balance is an advance. With setting
  `paid_now_needs_payment_permission`, users who cannot make payments do not see the two fields.
- An edit keeps the old Bill Pounds if Bags and Pounds/Bag did not change.

Runtime [R]: 2 lines of 5 bags at 3000 → 500 Pounds Tana, 500 Pounds Bana, supplier credit 300,000. Weighed 480 against 500
with claim → stock 480, bill 150,000, claim 6,000, Debit Note DN-001.

#### 7. Technical mapping
| Part | Location |
|---|---|
| Screen | `ui/pages/operations.py`: `SPECS["bora_entry"]`, `BoraPage`; base `ui/pages/document_page.py` |
| Rules | `services/ops/purchase.py`: `BoraEntry.build`, `next_lot_no` |
| Formulas | `domain/formulas.py`: `bora_bill_lbs`, `bora_amount`, `short_excess`, `due_date` |
| Server | `sf_save_document` → `private.doc_bora_entry` |
| Tables | `document`, `stock_movement`, `bill`, `ledger_line`, `bill_allocation`, `outbox`; view `yarn_lot` |
| Permission | `operations.bora_entry` |

#### 8. Dependencies
Gets: Parties, Accounts, Job Work Orders, Settings. Gives: lots to Sizing Input, Daily Production, Bana Issue, Yarn
Purchase Return and Yarn Stock; bills to Payables; ledger lines to Party Ledger.

#### 9. Errors and edge cases [R]
| Case | Result |
|---|---|
| No lines | `lines: add at least one line` |
| Lot already used | `lot_no: lot T-031 is already used` |
| Own yarn, rate 0 | `rate_per_10: our own yarn needs a rate` |
| Paid Now above bill | `paid_now: cannot be more than the bill (150,000.00)` |
| Short weight | Popup `lot T-092: weighed 480 lbs against 500 billed, short 20 lbs` |
| Cancel after lot was used | `entry: cannot change: already used by ...` |

##### Duplicate supplier invoice risk
**Confirmed** [S][R]: saving Invoice No `INV-77` twice for one supplier created BE-0001 and BE-0002, two bills of
150,000 and twice the stock, with no warning.

- `services/ops/purchase.py` stores `invoice_no` as plain text and never searches it.
- `services/duplicates.py` has rules for `payment` and `purchase_bill` only, none for `bora_entry`.
- No unique constraint on `bill` in SQLite (`0013_bills.sql`) or on the server (`20270105000000_bills.sql`).
- The bill is numbered with the Bora number (BE-), so the supplier's invoice number is not on the bill.
- Purchase Bill's warning compares supplier, total and date, not the supplier invoice number.
- Rule SYNC-25 asks for a possible-duplicate warning on the same supplier bill. Bora Entry does not do it.

**Possible consequences:** supplier balance overstated, the same bill paid twice, yarn stock that is not in the store,
wrong lot cost, and sizing or returns drawn from stock that does not exist.

**May a repeat be legitimate?** [NV] Possibly: one invoice delivered in several lorries and entered per lorry, or a
supplier who restarts numbering each year. The client must decide: warn, block, or allow (OPEN_QUESTIONS PD-98).
The application was not changed.

**Until decided:** before saving, search the Bora Entry list and check the supplier's statement.

#### 10. Change impact
A line key change affects view `yarn_lot` (local migrations), the server function, edit/reload of old entries, stock
reports and lot cost. An amount formula change affects bills, ledger, claims, purchase returns and sizing claim values.
Change the Python and server SQL together and regenerate `zz_parity_test.sql`.

#### 11. Test cases
| # | Do | Expect |
|---|---|---|
| 1 | Own, 5 bags × 100 at 3000 | Stock +500 Pounds, bill 150,000 |
| 2 | Weighed 480 | Warning; stock 480; bill unchanged |
| 3 | Same, claim ticked | Debit Note 6,000 |
| 4 | Client owner with a rate | Refused: `job work yarn has no rate` |
| 5 | Paid Now 10,000 | Payment entry, cash out, bill part paid |
| 6 | Cancel unused entry | Stock and ledger return |

Automated tests: `tests/test_bora_v3.py`.

#### 12. Needs Verification [NV]
Upload to the real server; photo upload; list Print output; screen behaviour for Manager, Accountant and Viewer;
export content with hidden cost fields.
