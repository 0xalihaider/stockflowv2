#### 1. Business Purpose

Advances and Loans records money given to a worker before it is earned, and how it is taken back.

##### When to use it

- A worker asks for money before pay day (Advance) or a larger sum over months (Loan).
- The Owner gives up money that a worker will not repay (Write-off).

##### Before you start

- The worker and the account exist.
- With Payment Authorization on, an approved payment invoice of the category Advance is needed.

##### Example (DEMO DATA)

Demo Weaver 1 gets a Loan of Rs 10,000 from Demo Cash, with an instalment of Rs 2,000 for each pay. After two pay sheets the outstanding amount is Rs 6,000.

#### 2. UI Overview

The tab Outstanding lists all advances with what is still open. The tab Write-off is shown only to the Owner.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Advance / Loan

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Advance** | Date, Worker, Type, Amount, Paid From | Open |
| **Recovery** | Recovery Plan (blank = by type), Instalment, Reason / Notes | Open |

List columns (Advance / Loan):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

##### Tab: Outstanding

List columns (Advances and Loans):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Day it was given |
| **Worker** | Who got it |
| **Type** | Advance or Loan |
| **Amount** | Rupees given |
| **Recovered** | Taken back so far |
| **Outstanding** | Amount − Recovered − written off |
| **Status** | Open, Recovered or Written off |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Worker, Type, Status, Columns, Excel, PDF and Print.

##### Tab: Write-off

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Write-off** | Date, Advance, Reason | Open |

List columns (Advance Write-off):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Advance / Loan: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Worker** | Yes | Choose from the list | Who gets the money | Demo Weaver 1 | Required | Worker Ledger |
| **Type** | No | Choose from the list: Advance, Loan. Starts filled | Advance = short, Loan = longer | Loan | Starts as Advance | Recovery plan, Worker Ledger |
| **Amount** | Yes | Number | Rupees given | 10000 | Required. Above 0. A large amount may need approval | Cash Book, outstanding |
| **Paid From** | Yes | Choose from the list | Account that pays | Demo Cash | Required | Cash and Bank Book |
| **Recovery Plan (blank = by type)** | Filled by the app, can be changed | Choose from the list: Full at next pay, Fixed instalment per pay, Manual | How it is taken back | Fixed instalment per pay | Empty = Full at next pay for an Advance, Fixed instalment for a Loan. Manual = nothing is suggested | Pay sheets |
| **Instalment** | Only for instalments | Number | Rupees taken at each pay | 2000 | Required for a fixed instalment | Pay sheets |
| **Reason / Notes** | No | Text | Why it was given | School fees | May stay empty | Detail View |

##### Write-off: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Advance** | Yes | Choose from the list | The advance that is given up | ADV-0001, Demo Weaver 1 | Required. It must still be open | Worker Ledger |
| **Reason** | Yes | Text | Why it is given up | Worker left the city | Required | Audit Log |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Written off** | Amount still open on the chosen advance |
| **Expense Head** | Bad debts – workers |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Save** | Advance / Loan | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Advance / Loan | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Advance / Loan | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |
| **Save** | Write-off | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Write-off | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Write-off | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Advances and Loans**, tab **Advance / Loan**, and press **New**.
2. Choose Worker, Type, Amount and Paid From.
3. For a loan type the **Instalment**.
4. Press **Save**. Read the warnings before you answer.
5. See the tab **Outstanding** for what is still open.
6. To give up an advance (Owner): open **Write-off**, choose the advance, type a reason and save.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Giving the money as a Daily Expense. It would never be taken back.
- Choosing Manual and then forgetting to type the deduction on the pay sheet.

#### 6. Business Logic

- The pay sheet suggests the deduction from the plan. The oldest advance is taken back first.
- An advance above the setting "Advance needs approval above (Rs)" posts nothing until it is approved.
- A write-off moves no cash. It becomes the expense "Bad debts – workers".

#### 7. Calculations and Validations

- Outstanding = amount − recoveries − write-off.
- Warnings: above the limit for one worker, more than the average earnings of one pay cycle, account below zero.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cash or bank | Money out for an advance or loan |
| Worker Ledger | The worker owes you the amount |
| Write-off | Worker Ledger is cleared and the cost goes to Bad debts – workers |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.advances` |
| Entry types | `advance`, `advance_write_off` |
| Rules | `src/stockflow/services/ops/worker_advances.py` |
| Screen | `src/stockflow/ui/pages/advances.py` |
| Local tables | `document`, `cash_line`, `worker_line` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_approval_requests.py` |

#### 10. Module Dependencies

- **Needs:** Employees, Cash and Bank Accounts, Payment Approval (optional feature).
- **Feeds:** Salary Sheet, Contract Pay Sheet, Pay Worker, Worker Ledger, Reports > Payroll.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `advance receivable from … would be …, above the limit of … (warning)` | Go on only if the Owner agrees |
| `more than …'s average earnings for one pay cycle (warning)` | Give less, or accept |
| `needs approval: nothing is posted until it is approved (warning)` | Save, then ask an approver |
| `Only the Owner writes off an advance` | Ask the Owner |
| `nothing is outstanding on this advance` | It is already recovered |
| `cannot be before the advance` | Correct the write-off date |

#### 12. Edge Cases

- An advance that a pay sheet or payment already recovered cannot be changed until that entry is cancelled.
- Paying a worker more than is due makes a new advance by itself.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Give an advance of 3,000 with the plan Full at next pay | The next pay sheet suggests a deduction of 3,000 |
| Write off a part-recovered loan | Outstanding becomes 0 and no cash moves |

#### 14. Known Issues

- The average earnings warning appears only for a worker who already has earnings.

#### 15. Change-Impact Analysis

A change here affects cash, worker balances and the net pay of the next sheet.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
