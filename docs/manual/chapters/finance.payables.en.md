#### 1. Business Purpose

Payables shows every bill you still have to pay. The second tab, Purchase Bills, records a bill for goods or services that have no screen of their own, such as electricity or spare parts.

##### When to use it

- To see who must be paid and when.
- To enter a supplier bill that is not yarn, sizing or processing. Those bills are made by Bora Entry, Sizing Output, Direct Beam Receipt and Receive from Processing.

##### Before you start

- The supplier exists in **Masters > Parties** with the role Supplier.
- The cost type exists in **Masters > Expense Heads**.

##### Example (DEMO DATA)

Demo Electric Company sends a bill of Rs 60,000 for December with 15 credit days. Enter it as a Purchase Bill dated 29-12-2026 with the head Electricity. It is due on 13-01-2027 and appears in the Payables tab.

#### 2. UI Overview

The line above the list shows Total Payable, Due in 7 days and Overdue.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Payables

List columns (Payables):

| Column | What it shows |
|---|---|
| **Bill No** | Number of the entry that made the bill |
| **Party** | The supplier, sizing unit or processor |
| **Bill Date** | Date of the bill |
| **Due Date** | Day the bill must be paid |
| **Bill Total** | Full amount of the bill |
| **Paid** | Payments, advances and debit notes already set against it |
| **Balance** | Bill Total − Paid |
| **Days Overdue** | Days since the due date. Empty or 0 while it is not late |
| **Status** | Unpaid, Partly Paid, Paid or Overdue |

Tools above the list: search box, Columns, Excel, PDF and Print.

##### Tab: Purchase Bills

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Bill** | Date, Supplier, Supplier Invoice No, Expense Head, Description, Amount | Open |
| **Cost month and credit days** | For Month (YYYY-MM), Credit Days | Closed. Click the heading to open it |

List columns (Purchase Bill):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Purchase Bills: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **For Month (YYYY-MM)** (closed group) | No | Text | The month whose cost this bill belongs to | 2026-12 | Empty = month of the date. Must have the form YYYY-MM | Monthly Cost Sheet |
| **Supplier** | Yes | Choose from the list | Who sent the bill | Demo Electric Company | Required. Only parties with the role Supplier | Party Ledger, Make Payment |
| **Supplier Invoice No** | No | Text | The number printed on the supplier's paper | INV-778 | May stay empty, but it helps to find a repeat | Search |
| **Expense Head** | Yes | Choose from the list | The kind of cost | Electricity | Required | Monthly Cost Sheet, Expenses by Head |
| **Description** | No | Text | What was bought | December meter reading | May stay empty | Detail View |
| **Amount** | Yes | Number | The total of the bill in rupees | 60000 | Required. Above 0 | Payables, Party Ledger, Cost Sheet |
| **Credit Days** (closed group) | No | Number | Days until you must pay | 15 | Empty = credit days of the party | Due Date |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Due Date** | Date + credit days |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Pay** | Payables | Opens Make Payment for the selected bill with the party filled in and this bill first |
| **Cost month and credit days** | Purchase Bills | Heading of a closed group. Click it to open or close the group |
| **Save** | Purchase Bills | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Purchase Bills | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Purchase Bills | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Payables**. The tab **Payables** opens first.
2. Filter by Party, Status or due dates (Due from, to).
3. Select a bill and press **Pay** to pay it, or double-click it to see the entry behind it.
4. To enter a bill, open the tab **Purchase Bills** and press **New**.
5. Choose Supplier and Expense Head, type the Amount and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Entering a yarn bill here. Bora Entry already made it, so it would count twice.
- Entering the same paper twice. StockFlow warns with "looks like a repeat".
- Forgetting **For Month** when a January paper is for December. The cost then falls in the wrong month.

#### 6. Business Logic

- A Purchase Bill is always on credit. Money moves only in Make Payment. For a cost paid at once use Daily Expenses.
- Money paid to the supplier earlier and not yet used is applied to the new bill at Save.
- A row for a debit note lowers what you owe. It cannot be paid.

#### 7. Calculations and Validations

- Balance = total − everything allocated to the bill.
- Overdue = balance above 0 and due date before today.
- Due in 7 days = balances due from today to seven days ahead.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Payable bill | One new bill for the amount |
| Party ledger | Credit for the amount. You owe the supplier more |
| Monthly Cost Sheet | The amount is added to its head and month, if the head counts in the cost |
| Cash and bank | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.payables` |
| Entry type | `purchase_bill` |
| Rules | `src/stockflow/services/ops/finance.py` (`PurchaseBill`), list in `src/stockflow/services/ops/finance_queries.py` |
| Screen | `src/stockflow/ui/pages/payables.py` |
| Local tables | `document`, `bill`, `ledger_line`, `allocation` |
| Tests that use it | `tests/test_ops_purchase.py`, `tests/test_money_visible.py` |

#### 10. Module Dependencies

- **Needs:** Parties, Expense Heads.
- **Gets bills from:** Bora Entry, Sizing Output, Direct Beam Receipt, Receive from Processing, Daily Expenses (on credit).
- **Feeds:** Make Payment, Party Ledger, Monthly Cost Sheet, Reports > Finance.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `choose a Supplier` | Pick a party with the role Supplier |
| `required` | Fill the marked box |
| `looks like a repeat: … (warning)` | Compare with the entry it names. Save only if both bills are real |
| `… is locked; the Owner must unlock it first` | The month is closed. Use an open date or ask the Owner |

#### 12. Edge Cases

- A bill that was paid cannot be changed until the payment is cancelled.
- The opening balance of a party is in the ledger and not in this list, unless you entered the open bills one by one.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save a Purchase Bill | The bill is in the Payables tab with the right due date |
| Pay a part of it | Status changes to Partly Paid |
| Enter the same supplier, date and amount again | The repeat warning appears |

#### 14. Known Issues

- If the Owner hides the money amount from a role, that role's totals can be incomplete. The Owner sees a warning when making such a rule. In the current version the program refuses to hide money from the Manager or the Accountant.

#### 15. Change-Impact Analysis

A change in how a bill is made affects Make Payment, supplier balances, the Cost Sheet and the Payable Aging report.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
