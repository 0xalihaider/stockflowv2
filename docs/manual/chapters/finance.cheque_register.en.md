#### 1. Business Purpose

The Cheque Register follows each cheque, yours and the buyers', until the bank clears it. The tab Change Status records what happened at the bank.

##### When to use it

- A received cheque is deposited, cleared or bounced.
- Your own cheque is cleared from your account.

##### Before you start

- The cheque was entered with mode Cheque in Make Payment or Receive Payment.
- The feature **Cheques** is on.

##### Example (DEMO DATA)

Cheque 445566 of Demo Buyer A for Rs 15,500 is Pending. On 05-01-2027 choose it, status Deposited, account Demo Bank. On 07-01-2027 save Cleared. The bank balance goes up on that day.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Cheques

List columns (Cheque Register):

| Column | What it shows |
|---|---|
| **Cheque No** | Number printed on the cheque |
| **Direction** | Received or issued (given) |
| **Party** | Who gave or gets the cheque |
| **Bank** | Bank written on a received cheque |
| **Amount** | Rupees of the cheque |
| **Cheque Date** | Date on the cheque |
| **Status** | Pending, Deposited, Cleared, Bounced or Cancelled |
| **Status Date** | Day of the last change |
| **Deposited To** | Account of the deposit |
| **Days to Cheque Date** | Days until the date on the cheque. Negative when it is past |

Tools above the list: search box, Columns, Excel, PDF and Print.

##### Tab: Change Status

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Cheque** | Status Date, Cheque, New Status, Deposited To, Bounce Charge, Notes | Open |

List columns (Cheque Status):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Change Status: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Status Date** | Filled by the app, can be changed | Date, starts on today | Day the status changed | 07-01-2027 | Not before the last status of the cheque | Date of the bank entry |
| **Cheque** | Yes | Choose from the list | The cheque that changed | 445566, Demo Buyer A | Required. Only cheques that can still change | Register |
| **New Status** | Yes | Choose from the list: Deposited, Cleared, Bounced, Cancelled. Starts filled | What happened | Cleared | Required. Starts as Cleared. See the allowed steps in section 6 | Money, ledger |
| **Deposited To** | Only if deposited | Choose from the list | Account that a received cheque goes into | Demo Bank | Empty keeps the account of the receipt. It is used when the status is Cleared | Cash and Bank Book |
| **Bounce Charge** | Only if bounced | Number | Bank fee that you charge to the buyer | 500 | Only for a received cheque that bounced | Party Ledger |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Cheque No** | Number of the chosen cheque |
| **Amount** | Amount of the chosen cheque |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Save** | Change Status | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Change Status | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Change Status | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Cheque Register**. Filter by **Status** to see pending cheques.
2. Open the tab **Change Status** and press **New**.
3. Choose the **Cheque** and the **New Status**.
4. For a deposit choose **Deposited To**. For a bounce type the **Bounce Charge** if any.
5. Press **Save**.

##### Change, cancel or delete

- **Change:** a status entry cannot be edited.
- **Cancel:** only the Owner (or a role with the Cancel right on this menu) cancels a status, with a reason. The cheque returns to the status before.
- **Delete:** not possible.

##### Common mistakes

- Marking Cleared before the bank confirms it. The book then shows money you do not have.
- Forgetting to record a bounce. The invoice would look paid.

#### 6. Business Logic

- Allowed steps: Pending to Deposited, Cleared, Bounced or Cancelled. Deposited to Cleared, Bounced or Cancelled. Cleared to Bounced.
- Money moves only at Cleared.
- The party ledger already changed when the receipt or payment was saved. Only the account waits for Cleared.
- A bounce or a cancelled cheque opens the invoices or bills again and puts the amount back in the ledger. The bounce charge is added to what the buyer owes.

#### 7. Calculations and Validations

- Days to Cheque Date = cheque date − today.
- The status date cannot be before the last status.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cleared | Money in or out of the account |
| Bounced or Cancelled | Ledger and allocations are reversed. Money goes back if the cheque was already cleared |
| Bounce charge | Debit on the buyer |
| Deposited | Only the status and account change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.cheque_register` |
| Entry type | `cheque_status` |
| Rules | `src/stockflow/services/ops/finance.py` (`ChequeStatus`) |
| Screen | `src/stockflow/ui/pages/finance.py` |
| Local tables | `cheque`, `cash_line`, `ledger_line`, `allocation` |
| Tests that use it | `tests/test_books.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Make Payment, Receive Payment, Cash and Bank Accounts.
- **Feeds:** Cash and Bank Book, Party Ledger, Receivables, Payables, Dashboard.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `choose a cheque` | Pick one from the list |
| `a … cheque cannot become …` | Follow the allowed steps |
| `cannot be before the cheque's last status` | Correct the date |
| `is only for a received cheque that bounced` | Empty the Bounce Charge |

#### 12. Edge Cases

- A cheque can bounce even after Cleared.
- With the feature Cheques off, new cheques cannot be entered.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Clear a received cheque | The bank balance rises on the status date |
| Bounce it with a charge of 500 | The invoice opens again and the buyer owes 500 more |

#### 14. Known Issues

- That only the Owner may cancel a status is a decision to confirm with the client (PD-97).

#### 15. Change-Impact Analysis

A change here affects bank balances, invoices and party balances at the same time.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
