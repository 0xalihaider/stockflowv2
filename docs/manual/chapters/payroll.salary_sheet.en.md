#### 1. Business Purpose

The Salary Sheet works out the monthly pay of all salary workers in one list. Posting it says what each worker earned. No money moves until you pay.

##### When to use it

- At the end of each month.

##### Before you start

- Salary workers have a monthly salary in **Employees**.
- Attendance of the month is entered, if you use it.
- Your role has the right "See salaries and pay rates".

##### Example (DEMO DATA)

Demo Guard: salary 30,000, 30 working days, 28 days present, 10 overtime hours, factor 1. Earned = 30,000 × 28 ÷ 30 = 28,000. Overtime = 10 × (30,000 ÷ 30 ÷ 8) × 1 = 1,250. Gross = 29,250. An advance deduction of 2,000 leaves a net salary of Rs 27,250.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Sheet** | Month | Open |

List columns (Salary Sheet):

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
| **Month** | Yes | Choose from the list. Starts filled | The month of the sheet | Dec 2026 | Required. Starts on this month. The last 24 months are offered | Monthly Cost Sheet |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Worker** | Choose from the list | A salary worker | Demo Guard | Required. Each worker once | Worker Ledger |
| **Monthly Salary** | Calculated or linked, read only | Salary from the worker's record | 30,000 | Read only | Earned |
| **Working Days** | Calculated or linked, read only | Days that make a full month | 30 | Read only | Earned |
| **Days Present** | Number | Days that are paid | 28 | Filled from Attendance, otherwise the full working days. Not above the days of the month | Earned |
| **Earned** | Calculated or linked, read only. Added up under the grid | Salary × days present ÷ working days | 28,000 | Read only | Gross |
| **Overtime Hours** | Number | Extra hours | 10 | Filled from Attendance | Overtime Amount |
| **Overtime Amount** | Calculated or linked, read only. Added up under the grid | Hours × salary per hour × factor | 1,250 | Read only. One day is 8 hours | Gross |
| **Bonus** | Number. Added up under the grid | Extra pay | 0 | Empty = 0 | Gross |
| **Gross** | Calculated or linked, read only. Added up under the grid | Earned + overtime + bonus | 29,250 | Read only | Worker Ledger, Cost Sheet |
| **Advances Outstanding** | Calculated or linked, read only | What the worker still owes from advances | 5,000 | Read only | — |
| **Advance Deduction** | Number. Added up under the grid | Part of the advances taken back now | 2000 | Filled from the recovery plan. Not above the outstanding amount or what is left of the gross | Advances and Loans |
| **Other Deduction** | Number. Added up under the grid | Any other cut, for example a fine | 0 | Empty = 0. Not above the gross | Worker Ledger |
| **Deduction Reason** | Text | Why Other Deduction is made | Broken tool | Required when Other Deduction is above 0 | Pay slip |
| **Net Salary** | Calculated or linked, read only. Added up under the grid | Gross − both deductions | 27,250 | Read only | Amount to pay |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Total Gross** | Sum of Gross |
| **Total Net Salary** | Sum of Net Salary |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Pay** | Shown on a posted sheet. Pays the selected worker from the account chosen under **Paid From** |
| **Pay all** | Shown on a posted sheet. Pays every worker who still has something due, one payment entry each |
| **Post Sheet** | Checks and saves the sheet. The earnings go to the Worker Ledger |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Unpost sheet** | Shown on a posted sheet. Cancels it with a reason, if nothing was paid from it |
| **Create Salary Sheet** | Fills one line for every salary worker of the chosen month |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Salary Sheet** and choose the **Month**.
2. Press **Create Salary Sheet**.
3. Check Days Present, Overtime Hours, Bonus and the deductions.
4. Press **Post Sheet**.
5. Open the posted sheet, choose **Paid From**, then press **Pay** for one worker or **Pay all**.

##### Change, cancel or delete

- **Change:** a posted sheet can be edited with a reason as long as no payment uses it. The month cannot change.
- **Cancel:** press **Unpost sheet** and type a reason. Cancel its payments first.
- **Delete:** not possible.

##### Common mistakes

- Posting before attendance is complete.
- Thinking that posting pays the workers. It does not.
- Entering salaries also as Daily Expenses. The cost would count twice.

#### 6. Business Logic

- One sheet for each worker and month. A second one is refused.
- A sheet is dated the last day of its month, or today while the month still runs.
- Status: Unpaid, Partly paid or Paid.
- Pay all stops at the first problem. Workers already paid stay paid, and the message says how many.

#### 7. Calculations and Validations

- Earned = salary × days present ÷ working days. A change of salary in the month is counted by days.
- Overtime = hours × (salary ÷ working days ÷ 8) × factor.
- Net = earned + overtime + bonus − advance deduction − other deduction.
- A warning appears when days present is more than working days.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Worker Ledger | Gross as earned, other deduction as deducted |
| Advances and Loans | The deducted part is recovered |
| Monthly Cost Sheet | Gross goes to staff salaries of that month |
| Cash and bank | No change until Pay |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.salary_sheet` |
| Entry type | `salary_sheet` |
| Rules | `src/stockflow/services/ops/salary_sheet.py`, formulas in `src/stockflow/domain/formulas.py` |
| Screen | `src/stockflow/ui/pages/salary_sheet.py` |
| Local tables | `document`, `worker_line` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_accept_py_pages.py` |

#### 10. Module Dependencies

- **Needs:** Employees, Attendance, Advances and Loans.
- **Feeds:** Pay Worker, Worker Ledger, Monthly Cost Sheet, Reports > Payroll.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `no salary to post` | Press Create Salary Sheet, or check that salary workers exist |
| `… has no salary on record` | Type the monthly salary in Employees |
| `… is already on …` | That sheet already pays this month |
| `… is not on salary in this month` | Remove the line |
| `…: the month has … days` | Lower Days Present |
| `…: say why it is deducted` | Type the Deduction Reason |
| `Your role does not see salaries` | Ask the Owner for the right |

#### 12. Edge Cases

- A worker who joined in the month is paid from the joining date.
- A worker who left is settled in Pay Worker > Final Settlement and is not added twice.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Post a sheet and look at Cash Book | No cash moved |
| Pay all, then try to unpost | Refused until the payments are cancelled |

#### 14. Known Issues

- With Payment Authorization on, each payment needs its own approved payment invoice.

#### 15. Change-Impact Analysis

Salary rules change worker balances, the cost per meter and the profit of the month.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
