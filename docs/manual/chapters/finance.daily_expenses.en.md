#### 1. Business Purpose

Daily Expenses records running costs of the factory, such as diesel, tea or repairs, paid at once or on credit.

##### When to use it

- You pay a cost from cash or bank.
- You buy something small on credit and want it in the same place. A formal supplier bill can also go in Payables > Purchase Bills.

##### Before you start

- The head exists in **Masters > Expense Heads**.
- With Payment Authorization on, an expense paid from an account needs an approved payment invoice.

##### Example (DEMO DATA)

Diesel for the generator, Rs 8,000, paid from Demo Cash on 29-12-2026: Head = Generator diesel, Amount = 8000, Paid From = Demo Cash.

#### 2. UI Overview

Below the form a line shows the total of all expenses of the chosen date.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Expense** | Date, Head, Description, Paid To, Amount, Paid From (blank = on credit) | Open |
| **Cost month and loom** | For Month (YYYY-MM), Loom | Closed. Click the heading to open it |
| **On credit** | Party (on credit), Credit Days | Open |

List columns (Expense):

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
| **For Month (YYYY-MM)** (closed group) | No | Text | Month whose cost it belongs to | 2026-12 | Empty = month of the date | Monthly Cost Sheet |
| **Head** | Yes | Choose from the list | The kind of cost | Generator diesel | Required | Cost Sheet, Expenses by Head |
| **Description** | No | Text | What was bought | 30 liters | May stay empty | Detail View |
| **Paid To** | No | Text | Name of the shop or person | Demo Pump | May stay empty | Detail View |
| **Amount** | Yes | Number | Rupees | 8000 | Required. Above 0. A large amount may need approval | Cost Sheet, Cash Book |
| **Paid From (blank = on credit)** | No | Choose from the list | Account that pays | Demo Cash | Empty means on credit, and then a party is required | Cash and Bank Book |
| **Party (on credit)** | Only if on credit | Choose from the list | Who gave the credit | Demo Spare Parts Shop | Required when Paid From is empty | Payables, Party Ledger |
| **Credit Days** | No | Number | Days until you must pay | 7 | Empty = credit days of the party. Used only on credit | Due date |
| **Loom** (closed group) | No | Choose from the list | The loom the cost was for | Loom 5 | May stay empty | Detail View |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Cost month and loom** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Daily Expenses** and press **New**.
2. Choose the **Head** and type the **Amount**.
3. Choose **Paid From**, or leave it empty and choose **Party (on credit)**.
4. Open **Cost month and loom** if the cost belongs to another month or to one loom.
5. Attach a photo of the receipt if you want and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Leaving Paid From empty by accident. StockFlow then asks for a party.
- Entering wages here. Use Pay Worker, or the cost counts twice.
- Using a wrong head. The Cost Sheet is only as good as the heads.

#### 6. Business Logic

- Paid from an account: money leaves at Save.
- On credit: a payable bill is made. Pay it later in Make Payment.
- Above the setting "Large expense above (Rs)", the entry waits for approval or only warns, as chosen in Settings.

#### 7. Calculations and Validations

- Total for the date = sum of the active expenses of that date.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cash or bank | Money out, when Paid From is filled |
| Payable bill and party ledger | A bill and a credit, when on credit |
| Monthly Cost Sheet | The amount under its head, if the head counts in the cost |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.daily_expenses` |
| Entry type | `expense` |
| Rules | `src/stockflow/services/ops/finance.py` (`Expense`) |
| Screen | `src/stockflow/ui/pages/finance.py` (`ExpensePage`) |
| Local tables | `document`, `cash_line`, `bill`, `ledger_line` |
| Tests that use it | `tests/test_books.py`, `tests/test_approval_requests.py`, `tests/test_payment_auth.py` |

#### 10. Module Dependencies

- **Needs:** Expense Heads, Cash and Bank Accounts, Parties (on credit), Looms.
- **Feeds:** Cash and Bank Book, Payables, Monthly Cost Sheet, Dashboard, Reports > Finance.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `party_id required` | Choose a party, or fill Paid From |
| `… would go below zero (warning)` | Check the account |
| `a large expense, above … (warning)` | Go on if it is right |
| `needs approval: nothing is posted until it is approved (warning)` | Save, then ask an approver |
| `no approved payment invoice for this recipient and amount …` | Create one in Payment Invoices |

#### 12. Edge Cases

- An expense waiting for approval posts nothing and is not in the Cost Sheet yet.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save an expense on credit | A bill appears in Payables and cash does not change |
| Save an expense above the limit as Accountant | It waits for approval, if the setting asks for it |

#### 14. Known Issues

- The loom is only stored with the entry. No report adds up expenses by loom.

#### 15. Change-Impact Analysis

A change of the head or month moves cost between months and changes the cost per meter.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
