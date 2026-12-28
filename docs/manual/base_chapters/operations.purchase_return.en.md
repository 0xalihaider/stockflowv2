#### 1. Business purpose
Sends own yarn back to its supplier and reduces what the factory owes. Client yarn is not returned here; use Return
yarn to client on the Job Work Order.

#### 2. Screen [U]
List with filters on the left; form on the right with Save, New, Cancel entry and, on a saved entry, a challan print.

![With data](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today | A date | Stock and ledger date |
| Supplier | Dropdown | Must be the Bora Entry's supplier | Ledger |
| Against Bora Entry | Dropdown | Required; own-yarn entry only | Lot and bill |
| Lot | Dropdown | A lot of that entry | Store, rate |
| Bags Returned | Manual, optional | 0 or more | Default for Pounds Returned |
| Pounds Returned | Manual; blank = bags × Pounds/Bag | Above 0, not above stock | Stock out, amount |
| Reason | Manual | Required | Record |
| Vehicle No, Driver | Manual, optional | Text | Challan |
| Weight Returned (Pounds), Rate per Pound, Return Amount | Calculated | Rate as billed on the lot | Ledger |

#### 4. Workflow
1. Choose Supplier, then Against Bora Entry, then Lot.
2. Enter bags or Pounds and the Reason. Save.

#### 5. Add line
No line grid: one lot per entry. Several lots need several entries. [S]

#### 6. Business logic [S]
- Amount = Pounds × rate per Pound of the lot.
- Stock leaves Tana or Bana store by the lot's Use.
- Ledger debit to the supplier; the amount is set against that Bora Entry's bill. What the bill cannot take remains
  a supplier advance, with a warning.
- If this PC was not sent the yarn cost, a warning says the amount is worked out on the server.

Runtime [R]: 50 Pounds of B-032 → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Technical mapping
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

#### 8. Dependencies
Gets lots and bills from Bora Entry. Gives to Yarn Stock, Party Ledger, Payables.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| No Bora Entry [S] | `entry_id: choose a Bora Entry` |
| Client yarn [S] | `is client yarn: use the Job Work yarn return` |
| More than in store [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Blank reason [S] | `return_reason: required` |

#### 10. Change impact
The rate rule affects supplier balance and Payables. It reads `rate_per_lb` (or `rate_per_10`) from the Bora line, so
renaming those breaks returns for old entries. Keep `private.doc_yarn_return` in step.

#### 11. Test cases
Return 50 Pounds: stock −50, debit 50 × rate. Return more than stock: refused. Return above the unpaid bill: warning,
rest is advance. Cancel: stock and balance restored.

#### 12. Needs Verification [NV]
Printed challan layout; over-bill warning at runtime; server upload.
