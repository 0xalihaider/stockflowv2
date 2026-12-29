#### 1. Business Purpose

The Monthly Cost Sheet adds up all costs of one month and divides them by the meters you wove. The result is the cost of one meter. Here the Owner also locks a month.

##### When to use it

- After the end of a month, when all bills, expenses and salaries are entered.

##### Before you start

- Bills and expenses have the right **For Month**.
- Salary sheets of the month are posted.
- Your role has the right "See costs and profit".

##### Example (DEMO DATA)

In the month you wove 10,000 m of your own cloth and the total cost is Rs 2,400,000. Cost per meter = 2,400,000 ÷ 10,000 = Rs 240.

#### 2. UI Overview

The sheet opens on the last month that ended. Above the list it shows the meters made, the total cost, the cost per meter for grey, printed and packed cloth, and the month before. Below it shows the cost per meter by quality and a profit estimate.

List columns (Monthly Cost Sheet):

| Column | What it shows |
|---|---|
| **Where the money went** | The cost line: warp yarn, weft yarn, sizing, contract labour, staff salaries and each expense head that counts in the cost |
| **Rs** | Rupees of the line |
| **Per meter** | Rs ÷ own meters of the month |
| **Share** | Part of the total in percent |

Tools above the list: search box, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Lock month** | Only for the Owner and only for a month that has ended. Locks the month. On a locked month the button reads Unlock month |

#### 5. Step-by-Step Workflow

1. Open **Finance > Monthly Cost Sheet** and choose the **Month**.
2. Compare each line with last month. A missing line often means a missing entry.
3. Enter what is missing on its own screen and open the sheet again.
4. When the figures are right, the Owner presses **Lock month**.

##### Change, cancel or delete

The sheet itself is never typed over. Correct the entries behind it. A lock is undone with Unlock, only by the Owner. A lock entry cannot be cancelled.

##### Common mistakes

- Locking before salaries are posted. The cost per meter is then too low.
- Reading the profit estimate as an accountant's profit. It is a quick estimate.

#### 6. Business Logic

- Only expense heads with "Include in Cost per Meter" count.
- Job work meters are shown apart and are not in the cost per meter.
- Pay per beam and per day is added when the setting "Cost Sheet includes per-beam and per-day pay" is on.
- The figures of a month are kept as they stood when it was locked.

#### 7. Calculations and Validations

- Per meter = line ÷ own doffed meters of the month.
- Profit estimate = sales − cost of goods sold + other income.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Reading the sheet | No change |
| Lock month | Entries of that month can no longer be added, changed or cancelled |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.cost_sheet` |
| Entry type | `month_lock` |
| Rules | `src/stockflow/services/reports/`, `src/stockflow/services/month_lock.py`, `src/stockflow/services/ops/finance.py` (`MonthLock`) |
| Screen | `src/stockflow/ui/pages/finance.py` (`CostSheetPage`) |
| Tests that use it | `tests/test_cost_privacy.py`, `tests/test_accept_pf.py` |

#### 10. Module Dependencies

- **Needs:** Daily Expenses, Payables, Salary Sheet, Contract Earnings, Doffing, Yarn Stock, Expense Heads.
- **Feeds:** Quality Master (Latest Cost per Meter), Dashboard, Reports > Cost and Profit.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `Only the Owner locks and unlocks a month` | Ask the Owner |
| `only a month that has ended can be locked` | Wait for the end of the month |
| `… is already locked / open` | Nothing to do |
| `… is locked; the Owner must unlock it first` | Seen on other screens when their date is in a locked month |

#### 12. Edge Cases

- A month with no doffed meters shows "-" for the cost per meter.
- With the feature Month Lock off, the button is not shown.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Add an expense for the month | Its line and the cost per meter rise |
| Lock the month, then add an expense dated in it | Refused |

#### 14. Known Issues

- Figures of an open month are provisional.

#### 15. Change-Impact Analysis

A change in one cost line changes the cost of stock, gross profit and the profit reports.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
