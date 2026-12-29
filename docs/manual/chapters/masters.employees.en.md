#### 1. Business Purpose

Employees keeps one record for each worker: name, job, pay type and pay. All payroll screens use these records.

##### When to use it

- A person starts to work, changes pay or leaves.

##### Before you start

- The job name exists in **Masters > Lists** (list Job).
- For contract workers, the feature **Contract Pay** is on.
- Pay boxes are shown only to users with the right "See salaries and pay rates".

##### Example (DEMO DATA)

Demo Weaver 1 is a Weaver with Pay Type Contract and Contract Basis "Per meter of cloth". Demo Guard is a Guard with Pay Type Salary, Monthly Salary Rs 30,000 and 30 working days.

#### 2. UI Overview

Some boxes appear only for one pay type: Monthly Salary, Working Days and Overtime Rate Factor for Salary; Contract Basis and Personal Rate Override for Contract.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Employee** | Name, Phone, Job, Joining Date | Open |
| **Personal details, pay overrides and opening balance** | Father's Name, CNIC, Address, Working Days per Month, Overtime Rate Factor, Personal Rate Override, Pay Cycle, Leaving Date, Opening Balance (+ payable, - receivable), Opening As Of, Linked App User | Closed. Click the heading to open it |
| **Pay** | Pay Type, Monthly Salary, Contract Basis, Change Effective From, Reason for Change | Open |

List columns (employees):

| Column | What it shows |
|---|---|
| **Code** | Number of the worker, given by the app |
| **Name** | Name of the worker |
| **Job** | The job |
| **Looms and Shift** | Looms and shifts where the worker is entered as weaver |
| **Pay Type** | Salary or Contract |
| **Monthly Salary** | Pay per month. Hidden without the right to see pay |
| **Current Balance** | + you owe the worker, − the worker owes you |
| **Pay History** | Earlier rates with their dates |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Name** | Yes | Text | Full name of the worker | Demo Weaver 1 | Required | All payroll screens |
| **Father's Name** (closed group) | No | Text | Name of the father | Demo Father | May stay empty | Detail View |
| **CNIC** (closed group) | No | Text | Identity card number | 00000-0000000-0 | May stay empty | Detail View |
| **Phone** | No | Text | Phone number | 0300-0000000 | May stay empty | Detail View |
| **Address** (closed group) | No | Text | Home address | Demo Street 2 | May stay empty | Detail View |
| **Job** | Yes | Choose from the list | The work of the person | Weaver | Required. From the Job list | Contract Rate Card, worker lists |
| **Pay Type** | Yes | Choose from the list: Salary, Contract | Salary = fixed monthly pay. Contract = pay for finished work | Contract | Required | Decides which pay sheet is used |
| **Monthly Salary** | No | Number | Rupees for a full month | 30000 | For Salary. Without it no salary sheet can be made for the worker | Salary Sheet |
| **Working Days per Month** (closed group) | No | Number, starts at 30 | Days that make a full month | 30 | For Salary. Starts from Settings | Salary Sheet |
| **Overtime Rate Factor** (closed group) | No | Number, starts at 1.0 | How much an overtime hour counts | 1.0 | For Salary. Starts from Settings. 2 means double pay | Salary Sheet |
| **Contract Basis** | No | Choose from the list: Per meter of cloth, Per piece packed, Per beam fitted, Per day | What the worker is paid for | Per meter of cloth | For Contract. May stay empty | Information. The rate comes from the rate card |
| **Personal Rate Override** (closed group) | No | Number | A rate only for this worker, instead of the rate card | 2.60 | For Contract. Only the Owner can set it | Contract Earnings |
| **Pay Cycle** (closed group) | No | Choose from the list: Weekly, Fortnightly, Monthly, On demand | How often the worker is paid | Weekly | May stay empty | Advance warning, information |
| **Change Effective From** | No | Date, may be empty | First day of the new pay | 01-01-2027 | Shown only when editing. Empty = today | Pay history |
| **Joining Date** | No | Date, may be empty | First working day | 01-12-2026 | May stay empty. Salary before this day is not counted | Salary Sheet |
| **Leaving Date** (closed group) | No | Date, may be empty | Last working day | — | Not before the joining date. Final Settlement fills it | Salary Sheet |
| **Opening Balance (+ payable, - receivable)** (closed group) | No | Number | What you owed the worker at the start (+), or the worker owed you (−) | -2000 | Empty = 0. Needs the right for manual ledger entries | Worker Ledger |
| **Opening As Of** (closed group) | No | Date, may be empty | Date of the opening balance | 01-12-2026 | Empty = today when a balance is typed | Worker Ledger |
| **Reason for Change** | No | Text | Why the opening balance changes | Old book checked again | Required when a saved opening balance changes | Audit Log |
| **Linked App User** (closed group) | No | Choose from the list | The StockFlow user who is this worker | — | Lists only people who signed in on this PC | Information |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Personal details, pay overrides and opening balance** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Employees** and press **New**.
2. Type **Name**, choose **Job** and **Pay Type**.
3. For Salary type **Monthly Salary**. For Contract choose **Contract Basis**.
4. Open **Personal details, pay overrides and opening balance** for the other boxes.
5. Attach a photo if you want and press **Save**.
6. To change pay later: click the row, press **Edit**, type the new pay and **Change Effective From**, and save.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Changing the salary without **Change Effective From**. The change then starts today.
- Typing the opening balance with the wrong sign. Plus means you owe the worker.
- Making a worker inactive who still has a balance. Do the Final Settlement first.

#### 6. Business Logic

- Pay changes are kept with their dates, so old months keep the old pay.
- A salary that changes in the middle of a month is counted by days.
- A worker is never deleted. An inactive worker stays in the Worker Ledger.

#### 7. Calculations and Validations

- Current balance = earned + adjustments − advances − paid − deductions, with the opening balance.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Employee record | Name, job and pay are stored |
| Worker Ledger | An opening line, when an opening balance is typed |
| Pay history | A new row for each change of pay |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.employees` |
| Record type | `employee` (pay in `employee_pay`) |
| Rules | `src/stockflow/services/masters.py` (`EMPLOYEE`, `_before_employee`) |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_masters.py`, `tests/test_accept_py.py` |

#### 10. Module Dependencies

- **Needs:** Lists (Job), Feature Control (Contract Pay).
- **Feeds:** Contract Rate Card, Attendance, Contract Earnings, Advances and Loans, Salary Sheet, Contract Pay Sheet, Pay Worker, Worker Ledger, Looms.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `choose a job from the list` | Add the job in Masters > Lists, or choose another |
| `choose Salary or Contract` | The old pay types of version 2 cannot be used for new workers |
| `only the Owner sets a personal rate` | Ask the Owner |
| `say why the opening balance changes` | Type the Reason for Change |
| `this worker's balance is not zero; do the Final Settlement first` | Settle the worker in Pay Worker |
| `cannot be before the joining date` | Correct the Leaving Date |

#### 12. Edge Cases

- Two workers may have the same name. Use the code to tell them apart.
- With Contract Pay off, the pay type Contract is not offered.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Change a salary from the first of next month | The sheet of this month still uses the old salary |
| Deactivate a worker with a balance | Refused |

#### 14. Known Issues

- Linked App User here and Linked Employee in Admin > Users are two separate boxes and can disagree (PD-95).
- Pay is hidden on screen from roles without the right, but the database file on the PC is not encrypted (EQ-07).

#### 15. Change-Impact Analysis

Pay type, pay and dates decide the salary, the contract earnings and the final settlement.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
