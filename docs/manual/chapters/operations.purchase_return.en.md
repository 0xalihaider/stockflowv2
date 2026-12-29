#### 1. Business Purpose
Sends own yarn back to its supplier and reduces what the factory owes. Client yarn is not returned here; use Return
yarn to client on the Job Work Order.

##### Real-world purpose
Yarn is found defective, of the wrong count or surplus after it was received. It goes back on a vehicle. The store
must lose the weight and the supplier's account must be reduced by its value, in one entry, with a challan to travel
with the goods.

##### When to use it, before you start and common mistakes

- **When to use it:** Own yarn goes back to the supplier because it is faulty, wrong or too much.
- **Before you start:** The Bora Entry is saved and the lot still has enough yarn in the store.
- **Example (DEMO DATA):** 1 bag of lot T-031 (100 Pounds) goes back to Demo Yarn Supplier. Stock falls by 100 Pounds and Payable falls by its value.

Common mistakes:

- Using this screen for yarn of a client. Use **Return yarn to client** on the Job Work Order.
- Choosing the wrong lot when one Bora Entry has several lots.

#### 2. UI Overview
List with filters on the left; form on the right with Save, New, Cancel entry and, on a saved entry, a challan print.

![With data](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| List | Saved returns, with Search, date, party and status filters |
| Form | Three linked dropdowns (Supplier → Bora Entry → Lot), then quantity and reason |
| Calculated rows | Weight returned, rate, amount |
| Print challan | Appears on a saved entry |

#### 3. Field-by-Field Explanation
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

##### How the linked fields behave
Choose **Supplier** first. **Against Bora Entry** then lists that supplier's entries, and **Lot** lists the lots of
the chosen entry. Changing a field above clears the choices below it. **Bags Returned** is a convenience: if you
leave Pounds Returned blank, Pounds = bags × the lot's Pounds/Bag. Type Pounds directly for part bags.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Return | Filled by the app, can be changed | Date | Date of the entry |
| **Supplier** | Return | No | Choose from the list | Supplier the yarn goes back to |
| **Against Bora Entry** | Return | Yes | Choose from the list | Bora Entry the yarn came in on |
| **Lot** | Return | Yes | Choose from the list | Lot that is being returned |
| **Bags Returned** | Return | No | Number | Number of bags returned |
| **Pounds Returned** | Return | Filled by the app, can be changed | Number | Weight returned in pounds. Formula: Bags × Pounds per bag of the lot |
| **Reason** | Return | Yes | Text | Why the yarn goes back |
| **Vehicle No** | Transport | No | Text | Number of the vehicle that carried the goods |
| **Driver** | Transport | No | Text | Name of the vehicle driver |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
No line grid: one lot per entry. Several lots need several entries. [S]

| Control | Result |
|---|---|
| Print challan | Prints the return challan of the saved entry |
| Save | Validation, warnings, posting |
| Cancel entry | Yarn comes back to the store; the ledger debit and bill allocation are reversed |
| New | Empty form |

There are no lines. One entry returns from one lot.

#### 5. Step-by-Step Workflow
1. Choose Supplier, then Against Bora Entry, then Lot.
2. Enter bags or Pounds and the Reason. Save.

##### Walk-through [R]
**Goal:** send 50 Pounds of weft lot B-032 back.

**Before you start:** know the supplier, the Bora Entry it arrived on, the weight and why.

1. Press **New**, set the date, choose the supplier.
2. Choose the Bora Entry, then lot B-032.
3. Type 50 in Pounds Returned. The rate (300) and amount (15,000) are worked out.
4. Type the reason; add vehicle and driver for the challan.
5. **Save**, then **Print challan**.

After saving: Bana store −50 Pounds; supplier ledger debit 15,000; the Bora bill's unpaid amount falls by 15,000.

#### 6. Business Logic
- Amount = Pounds × rate per Pound of the lot.
- Stock leaves Tana or Bana store by the lot's Use.
- Ledger debit to the supplier; the amount is set against that Bora Entry's bill. What the bill cannot take remains
  a supplier advance, with a warning.
- If this PC was not sent the yarn cost, a warning says the amount is worked out on the server.

Runtime [R]: 50 Pounds of B-032 → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Pounds (when blank) | Bags × Pounds/Bag of the lot |
| Return Amount | Pounds × rate per Pound as billed |
| Set against the bill | The smaller of Return Amount and the bill balance |

##### All checks (source: `YarnReturn.build`)
| Check | Message |
|---|---|
| A Bora Entry is chosen | `entry_id: choose a Bora Entry` |
| It is own yarn | `entry_id: is client yarn: use the Job Work yarn return` |
| It is this supplier's | `entry_id: is not this supplier's entry` |
| Lot belongs to it | `lot_id: choose a lot of this Bora Entry` |
| Weight above 0 and in store | `lbs: only <n> lbs of lot <no> are in store` |
| Reason given | `return_reason: required` |
| Warning: cost not on this PC | `the return amount is worked out on the server` |
| Warning: more than unpaid | `this is more than the bill still has to be paid; the rest is a supplier advance` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `yarn_return` | `private.doc_yarn_return` `supabase/migrations/20270156000000_yarn_return.sql:35` | `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

One stock movement (source `purchase_return`, negative), and, when the amount is above 0, one supplier ledger debit
and a bill allocation. No cash moves: a refund received in money is a separate finance entry [NV for the screen used].

#### 9. Technical Mapping
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `yarn_return` | Date | `date` | - | Confirmed from source |
| `yarn_return` | Supplier | `party_id` | - | Confirmed from source |
| `yarn_return` | Against Bora Entry | `entry_id` | - | Confirmed from source |
| `yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `yarn_return` | Bags Returned | `bags` | - | Confirmed from source |
| `yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `yarn_return` | Driver | `driver_name` | - | Confirmed from source |

#### 10. Module Dependencies
Gets lots and bills from Bora Entry. Gives to Yarn Stock, Party Ledger, Payables.

#### 11. Error Handling
| Case | Result |
|---|---|
| No Bora Entry [S] | `entry_id: choose a Bora Entry` |
| Client yarn [S] | `is client yarn: use the Job Work yarn return` |
| More than in store [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Blank reason [S] | `return_reason: required` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Lot partly sent to sizing | Only what is still in the store can return | [S] |
| Bill already fully paid | No allocation; the whole amount is an advance with the supplier | [S] |
| Lot without a rate | No money is posted | [S] |
| User without cost rights | Amount is posted by the server, with a warning | [S] |

#### 13. Testing Scenarios
Return 50 Pounds: stock −50, debit 50 × rate. Return more than stock: refused. Return above the unpaid bill: warning,
rest is advance. Cancel: stock and balance restored.

| # | Do | Expect |
|---|---|---|
| 1 | Return 2 bags, Pounds blank, 100 Pounds/Bag | 200 Pounds out |
| 2 | Choose a client's entry | Refused |
| 3 | Return after full payment | Warning; advance |

#### 14. Known Issues
No defect was found in this screen. Not verified: challan layout on paper.

#### 15. Change-Impact Analysis
The rate rule affects supplier balance and Payables. It reads `rate_per_lb` (or `rate_per_10`) from the Bora line, so
renaming those breaks returns for old entries. Keep `private.doc_yarn_return` in step.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Printed challan layout; over-bill warning at runtime; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Main case and stock limit [R] |
| Server, printing, other roles | Not verified |
| Fully Verified | **No** |
