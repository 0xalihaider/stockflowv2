#### 1. Business Purpose

The Cash and Bank Book lists all money in and out of one account. Two more tabs move money between accounts and record the daily cash count.

##### When to use it

- To check the balance of an account.
- To record cash taken to the bank (**Account Transfer**).
- At the end of the day, to count the cash (**Daily Cash Closing**).

##### Before you start

- Accounts exist in **Masters > Cash and Bank Accounts** with an opening balance.

##### Example (DEMO DATA)

Demo Cash opened with Rs 20,000. In the day 10,000 came in and 2,500 went out. Expected closing is 27,500. You count 27,400. The difference −100 is kept as a note and posts nothing.

#### 2. UI Overview

The Book tab has the boxes Account, From and To.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Book

List columns (Cash and Bank Book):

| Column | What it shows |
|---|---|
| **Date** | Date of the money line |
| **Source** | Kind of entry, for example receipt, payment, expense or transfer |
| **Reference** | Number of the entry |
| **Party / Head / Worker** | Who or what the money was for |
| **Money In** | Rupees received |
| **Money Out** | Rupees paid |
| **Balance** | Running balance of the account |

Tools above the list: search box, Columns, Excel, PDF and Print.

##### Tab: Account Transfer

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Transfer** | Date, From Account, To Account, Amount, Notes | Open |

List columns (Account Transfer):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

##### Tab: Daily Cash Closing

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Closing** | Date, Account, Counted Cash, Notes | Open |

List columns (Daily Cash Closing):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Account Transfer: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **From Account** | Yes | Choose from the list | Account the money leaves | Demo Cash | Required. A warning appears if it would go below zero | Book of both accounts |
| **To Account** | Yes | Choose from the list | Account the money enters | Demo Bank | Required. Must be another account | Book of both accounts |
| **Amount** | Yes | Number | Rupees moved | 15000 | Required. Above 0 | Book of both accounts |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### Daily Cash Closing: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day that is closed | 29-12-2026 | One closing for each account and day | Closing list |
| **Account** | Yes | Choose from the list | The account that is counted | Demo Cash | Required | Closing list |
| **Counted Cash** | Yes | Number | The money you really counted | 27400 | Required. 0 or more | Difference |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Expected Closing** | Opening balance + all money in − all money out up to this date |
| **Difference** | Counted Cash − Expected Closing. Minus means cash is missing |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Save** | Account Transfer | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Account Transfer | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Account Transfer | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |
| **Save** | Daily Cash Closing | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Daily Cash Closing | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Daily Cash Closing | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Cash and Bank Book**, choose the **Account** and the dates.
2. For a transfer open **Account Transfer**, choose both accounts, type the amount and press **Save**.
3. For the daily count open **Daily Cash Closing**, choose the account, type **Counted Cash** and press **Save**.
4. If there is a difference, look for a missing entry. Correct the entry, not the closing.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Recording a bank deposit as an expense and a receipt. Use one transfer.
- Correcting a cash difference with a false expense.

#### 6. Business Logic

- The book is filled by other screens. You do not type lines into it.
- A closing is a record of the count. It never changes the balance.

#### 7. Calculations and Validations

- Balance = opening + in − out.
- A transfer needs two different accounts.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Account Transfer | Money out of one account and into the other |
| Daily Cash Closing | No book changes. Only the count and the difference are kept |
| Book | Reads only |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.cash_bank_book` |
| Entry types | `account_transfer`, `cash_closing` |
| Rules | `src/stockflow/services/ops/finance.py` (`AccountTransfer`, `CashClosing`, `expected_cash`) |
| Screen | `src/stockflow/ui/pages/finance.py` |
| Local tables | `cash_line`, `account`, `document` |
| Tests that use it | `tests/test_books.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Cash and Bank Accounts.
- **Gets lines from:** Make Payment, Receive Payment, Daily Expenses, Pay Worker, Advances and Loans, Cheque Register, Sales Return.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `choose a different account` | From and To are the same |
| `already closed by …` | Edit that closing instead |
| `counted cash differs from the book by … (warning)` | Count again, then save the true figure |
| `… would go below zero (warning)` | Check for a missing receipt |

#### 12. Edge Cases

- A cheque appears only on the day it is Cleared.
- If an old entry is changed after a closing, the saved closing keeps its old expected figure until it is opened and saved again.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Transfer 15,000 from cash to bank | One balance falls and the other rises |
| Close the same account twice on one day | The second is refused |

#### 14. Known Issues

- The closing lists show a Party column that is always empty here.

#### 15. Change-Impact Analysis

All money screens write into this book. A change of an account's opening balance changes every balance after it.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
