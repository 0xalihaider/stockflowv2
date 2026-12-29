#### 1. Business Purpose

Cash and Bank Accounts lists every place where you keep money: cash box, bank account or mobile wallet.

##### When to use it

- At the start, before the first payment.
- When you open a new account.

##### Before you start

- You know the balance on the day you start.

##### Example (DEMO DATA)

Demo Cash, type Cash, opening balance Rs 20,000 on 01-12-2026. Demo Bank, type Bank, opening balance Rs 500,000.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Account** | Account Name, Type, Opening Balance, Opening Date | Open |
| **Bank details** | Bank, Account No, IBAN | Closed. Click the heading to open it |

List columns (accounts):

| Column | What it shows |
|---|---|
| **Account Name** | Name |
| **Type** | Cash, Bank or Mobile wallet |
| **Bank** | Name of the bank |
| **Opening Balance** | Start amount |
| **Current Balance** | Opening + money in − money out |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Account Name** | Yes | Text | Name you see in the lists | Demo Cash | Required. Unique | All money screens |
| **Type** | Yes | Choose from the list: Cash, Bank, Mobile wallet | Kind of account | Cash | Required | Usual payment mode, dashboard cards |
| **Bank** (closed group) | No | Text | Name of the bank | Demo Bank Ltd | May stay empty | Detail View |
| **Account No** (closed group) | No | Text | Account number | 0000-0000 | May stay empty | Detail View |
| **IBAN** (closed group) | No | Text | International account number | PK00DEMO0000000000000000 | May stay empty | Detail View |
| **Opening Balance** | No | Number, starts at 0 | Money in the account on the opening date | 20000 | Starts at 0 | Cash and Bank Book |
| **Opening Date** | No | Date, starts on today | Day of the opening balance | 01-12-2026 | Starts on today | Cash and Bank Book |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Bank details** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Cash and Bank Accounts** and press **New**.
2. Type the name and choose the type.
3. Type **Opening Balance** and **Opening Date**.
4. Open **Bank details** for bank name and numbers.
5. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Typing today's balance and then entering old payments too. They would count twice.

#### 6. Business Logic

- The current balance is never typed. A difference is found with Daily Cash Closing.

#### 7. Calculations and Validations

- Current balance = opening + in − out.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Account record | Name, type and opening balance |
| Cash and Bank Book | Starts with the opening balance |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.accounts` |
| Record type | `account` |
| Rules | `src/stockflow/services/masters.py` |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_masters.py`, `tests/test_books.py` |

#### 10. Module Dependencies

- **Feeds:** Make Payment, Receive Payment, Daily Expenses, Pay Worker, Advances and Loans, Cash and Bank Book, Dashboard.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | Choose another name |
| `must be 0 or more` | Correct the opening balance |

#### 12. Edge Cases

- Transfers between accounts are made in Cash and Bank Book > Account Transfer.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save an account with 20,000 and receive 5,000 | Current Balance is 25,000 |

#### 14. Known Issues

- StockFlow does not connect to a bank. Compare the book with the bank statement yourself.

#### 15. Change-Impact Analysis

A changed opening balance changes every later balance of the account.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
