#### 1. Business Purpose

The Contract Pay Sheet collects the unpaid earnings of contract workers for a period and shows what to pay each one.

##### When to use it

- On each pay day, usually weekly or every two weeks.

##### Before you start

- The feature **Contract Pay** is on and your role may see pay.
- Doffing and the other work of the period is entered.

##### Example (DEMO DATA)

From 23-12-2026 to 29-12-2026 Demo Weaver 1 earned Rs 5,000, with an adjustment of +200 and an earlier balance of 300. The loan instalment is 2,000. Net payable = 5,000 + 200 + 300 − 2,000 = Rs 3,500. If Pay Now is 3,000, then 500 is carried forward.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Sheet** | Date, From, To | Open |

List columns (Contract Pay Sheet):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | Day of the sheet | 29-12-2026 | Not before the end of the period | Worker Ledger |
| **From** | Yes | Date, starts on six days ago | First day of the period | 23-12-2026 | Required. Starts six days before today | Earnings that are counted |
| **To** | Yes | Date, starts on today | Last day of the period | 29-12-2026 | Required. Not after the sheet date | Earnings that are counted |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Worker** | Choose from the list | A contract worker with unpaid earnings | Demo Weaver 1 | Required. Each worker once | Worker Ledger |
| **Meters / Pieces** | Linked, read only | Work done in the period | 2,000 m | Read only | Printed register |
| **Earnings** | Calculated or linked, read only. Added up under the grid | Unpaid earnings of the period | 5,000 | Read only | Net Payable |
| **Adjustments** | Calculated or linked, read only. Added up under the grid | Earning adjustments of the period | 200 | Read only | Net Payable |
| **Earlier Balance** | Calculated or linked, read only. Added up under the grid | Unpaid amount from before the period | 300 | Read only | Net Payable |
| **Advances Outstanding** | Calculated or linked, read only | What the worker still owes | 6,000 | Read only | — |
| **Suggested Deduction** | Number. Added up under the grid | Part of the advances taken back now | 2000 | Filled from the recovery plan. You can change it | Advances and Loans |
| **Other Deduction** | Number. Added up under the grid | Any other cut | 0 | Empty = 0. Not above the unpaid amount | Worker Ledger |
| **Deduction Reason** | Text | Why Other Deduction is made | Damaged cloth | Required when Other Deduction is above 0 | Printed register |
| **Net Payable** | Calculated or linked, read only. Added up under the grid | Unpaid total − both deductions | 3,500 | Read only | Pay Now |
| **Pay Now** | Number. Added up under the grid | What you want to pay now | 3000 | Empty = Net Payable. Not above it. It returns to the net amount when a deduction or the period changes | Amount of the payment |
| **Carry Forward** | Calculated or linked, read only. Added up under the grid | Net Payable − Pay Now | 500 | Read only | Earlier Balance of the next sheet |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Total Earnings** | Sum of Earnings |
| **Total Net Payable** | Sum of Net Payable |
| **Total Pay Now** | Sum of Pay Now |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Pay** | Shown on a posted sheet. Pays the selected worker from the account under **Paid From** |
| **Pay all** | Shown on a posted sheet. Pays every worker who still has something due |
| **Post Sheet** | Checks and saves the sheet |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Unpost sheet** | Shown on a posted sheet. Cancels it with a reason, if nothing was paid from it |
| **Create Pay Sheet** | Fills one line for every contract worker with unpaid earnings in the period |
| **Print** | Shown on a posted sheet. Prints the pay register in English or Urdu, as chosen beside the button |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Contract Pay Sheet** and set **From** and **To**.
2. Press **Create Pay Sheet**.
3. Check the deductions and **Pay Now** of each worker.
4. Press **Post Sheet** and open the posted sheet.
5. Press **Print** and let the workers check it.
6. Choose **Paid From** and press **Pay** or **Pay all**.

##### Change, cancel or delete

- **Change:** a posted sheet can be edited with a reason as long as no payment uses it.
- **Cancel:** press **Unpost sheet** and type a reason. Cancel its payments first.
- **Delete:** not possible.

##### Common mistakes

- Overlapping periods. A worker cannot be on two sheets for the same day.
- Making the sheet before all thans of the period are doffed.

#### 6. Business Logic

- The earnings are already in the Worker Ledger from the work entries. Posting the sheet adds only the other deduction.
- What is not paid now is not lost. It appears as Earlier Balance next time.
- Status: Unpaid, Partly paid or Paid.

#### 7. Calculations and Validations

- Net payable = earnings + adjustments + earlier balance − advance deduction − other deduction.
- A warning appears when a worker earned less in a full month than the minimum wage in Settings.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Worker Ledger | Only the other deduction |
| Advances and Loans | The deducted part is recovered |
| Cash and bank | No change until Pay |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.contract_sheet` |
| Entry type | `contract_sheet` |
| Rules | `src/stockflow/services/ops/contract_sheet.py` |
| Screen | `src/stockflow/ui/pages/contract_sheet.py`, payment buttons in `src/stockflow/ui/pages/pay_worker.py` (`SheetPay`) |
| Local tables | `document`, `worker_line` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_accept_py_pages.py` |

#### 10. Module Dependencies

- **Needs:** Contract Earnings, Contract Rate Card, Advances and Loans, Employees.
- **Feeds:** Pay Worker, Worker Ledger, Reports > Payroll (Pay Register).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `no contract worker has anything unpaid` | Check the period and the doffing entries |
| `… is already on … for some of these days` | Choose another period |
| `…: not above the net payable …` | Lower Pay Now |
| `is after the period end` | Correct From and To |
| `cannot be after the sheet date` | Correct To or the date |
| `…: say why it is deducted` | Type the Deduction Reason |

#### 12. Edge Cases

- A worker whose unpaid total is 0 or below is not on the sheet.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Pay less than the net amount | The rest is the Earlier Balance of the next sheet |
| Create a sheet for the same days again | Workers already on a sheet are left out |

#### 14. Known Issues

- The Urdu text of the printed register still needs a check by a native reader.

#### 15. Change-Impact Analysis

A change here affects payments, advances and the pay register.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
