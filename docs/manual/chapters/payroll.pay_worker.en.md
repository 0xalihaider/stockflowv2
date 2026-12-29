#### 1. Business Purpose

Pay Worker gives money to one worker and prints a pay slip. The button Final Settlement closes the account of a worker who leaves.

##### When to use it

- To pay one worker without a sheet, or to pay the rest of a sheet.
- A worker leaves (**Final Settlement**).

##### Before you start

- Your role has the right "See salaries and pay rates".
- The worker has something unpaid.
- With Payment Authorization on, an approved payment invoice of the category Salary is needed.

##### Example (DEMO DATA)

Demo Weaver 1 has unpaid earnings of Rs 5,500 and an open loan. Leave Pay Amount empty and StockFlow pays the net payable. Type 3,000 to pay only a part.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Payment** | Date, Worker, From Account, Pay Amount (blank = net payable) | Open |
| **Deduction** | Other Deduction, Deduction Reason, Notes | Open |

List columns (Pay Worker):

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
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Worker** | Yes | Choose from the list | Who is paid | Demo Weaver 1 | Required | Worker Ledger |
| **From Account** | Yes | Choose from the list | Account that pays | Demo Cash | Required. A warning appears if it would go below zero | Cash and Bank Book |
| **Pay Amount (blank = net payable)** | Filled by the app, can be changed | Number | Rupees handed over | 3000 | Empty = the whole net payable. Above 0 | Worker Ledger, Cash Book |
| **Other Deduction** | No | Number | A cut made at this payment | 0 | Empty = 0. Not above what is unpaid | Worker Ledger |
| **Deduction Reason** | Only if deducted | Text | Why the cut is made | Lost shuttle | Required when Other Deduction is above 0 | Pay slip |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Unpaid Earnings** | Everything earned and not paid yet |
| **Advances Outstanding** | What the worker still owes from advances |
| **Net Payable** | Balance of the worker − other deduction, not below 0 |
| **Advance Recovered** | Part of the advances that this payment settles, oldest first |
| **New Advance** | Part of the amount that is more than the unpaid earnings |
| **Balance after payment** | Balance of the worker after Save |

##### The Final Settlement window

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks |
|---|---|---|---|---|---|
| **Leaving Date** | Yes | Date | Last working day | 29-12-2026 | Starts on today |
| **Worker** | Yes | List | Who leaves | Demo Guard | Required |
| **Days Present (blank = by dates)** | No | Number | Days worked in the last month | 28 | Empty = counted from the dates. Salary workers only |
| **Overtime Hours** | No | Number | Extra hours in the last month | 0 | Empty = 0 |
| **Bonus** | No | Number | Extra pay | 0 | Empty = 0 |
| **Other Deduction** | No | Number | A last cut | 0 | Not above what is unpaid |
| **Deduction Reason** | Only with a deduction | Text | Why | Lost card | Required with Other Deduction |
| **Cash received from worker** | No | Number | Money the worker pays back | 1000 | Only when the worker owes you, and not above it |
| **Write off what is still receivable** | No | Tick box | Give up the rest that the worker owes | Not ticked | Only the Owner |
| **Write-off Reason** | Only with a write-off | Text | Why it is given up | Left the city | Required with a write-off |
| **Account (paid from / received into)** | Only when money moves | List | Account for the money | Demo Cash | Required when money is paid or received |
| **Notes** | No | Text | Remark | — | May stay empty |

The window shows these calculated values: Monthly Salary, Salary to Leaving Date, Overtime Amount, Ledger Balance before, Advances Outstanding, To Pay Worker, Written off, and Balance after (− = receivable from worker).

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Pay** | Checks and saves the payment |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |
| **Print slip** | Shown on a saved payment. Prints the pay slip in English or Urdu |
| **Final Settlement** | Opens the settlement window. Shown only with the right to see pay |
| **Print** | Shown on a saved entry. Prints it with the factory name and logo |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Pay Worker** and press **New**.
2. Choose the **Worker**. The unpaid entries are listed below the form.
3. Choose **From Account**.
4. Leave **Pay Amount** empty to pay all, or type a part.
5. Check Net Payable and Balance after payment, then press **Pay**.
6. Open the payment and press **Print slip**.

For a worker who leaves:

1. Press **Final Settlement**, choose the worker and the leaving date.
2. Check the values and press **Settle**.
3. Open the saved settlement and press **Make worker inactive**. The button appears only when the balance is 0.

##### Change, cancel or delete

- **Change:** a payment is never edited. Cancel it with a reason and enter it again.
- **Cancel:** open the payment, press **Cancel entry** and type a reason. The money and recoveries are reversed.
- **Delete:** not possible.

##### Common mistakes

- Typing more than is due by accident. The extra becomes a new advance.
- Paying from a sheet with Pay all and then again here.
- Making the worker inactive before the settlement.

#### 6. Business Logic

- The payment first fills the oldest open pay sheets of the worker.
- A payment that uses all unpaid earnings also settles advances.
- A new advance that is made by overpaying can need approval, like any other advance.

#### 7. Calculations and Validations

- Net Payable = worker balance − other deduction, but not below 0.
- New Advance = amount − unpaid earnings, but not below 0.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cash or bank | Money out |
| Worker Ledger | Paid line, a deduction line and a new advance if there is one |
| Salary or Contract Pay Sheet | Its status changes to Partly paid or Paid |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.pay_worker` |
| Entry types | `pay_worker`, `final_settlement` |
| Rules | `src/stockflow/services/ops/pay_worker.py`, `src/stockflow/services/ops/final_settlement.py` |
| Screen | `src/stockflow/ui/pages/pay_worker.py`, `src/stockflow/ui/pages/final_settlement.py` |
| Local tables | `document`, `cash_line`, `worker_line` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_accept_py_pages.py`, `tests/test_payment_auth.py` |

#### 10. Module Dependencies

- **Needs:** Employees, Contract Earnings, Salary Sheet, Contract Pay Sheet, Advances and Loans, Cash and Bank Accounts.
- **Feeds:** Worker Ledger, Cash and Bank Book, Reports > Payroll.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `nothing is payable to …` | The worker has no unpaid earnings. Use Advances and Loans to give money |
| `say why it is deducted` | Type the Deduction Reason |
| `not above what is unpaid` | Lower the deduction |
| `… is more than is unpaid: it is kept as a new advance (warning)` | Go on only if you want an advance |
| `… is above the net payable: it stays in the advances of … (warning)` | The advances are then not recovered in full |
| `Only the Owner writes off a worker's receivable` | Ask the Owner |
| `there is nothing to settle for …` | No Final Settlement is needed |

#### 12. Edge Cases

- A worker with a minus balance after the settlement cannot be made inactive.
- If the salary of the leaving month is already on a posted sheet, no salary is added again. A warning says so.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Pay a part of the net amount | The rest stays unpaid and is on the next sheet |
| Cancel a payment | The sheet returns to Unpaid or Partly paid |

#### 14. Known Issues

- The Urdu text of the slip still needs a check by a native reader.

#### 15. Change-Impact Analysis

A change here affects cash, worker balances, advances and the status of the pay sheets.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
