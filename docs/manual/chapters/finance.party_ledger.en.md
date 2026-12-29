#### 1. Business Purpose

The Party Ledger is the account book of one party. It lists every sale, bill, payment and correction with a running balance. The second tab, Manual Entry, corrects a balance by hand.

##### When to use it

- A party asks for a statement, or your figure and theirs differ.
- A manual entry is used only when no normal screen fits, for example an agreed rounding.

##### Before you start

- For a manual entry your role needs the right "Manual Ledger Entry" (menu key `finance.manual_ledger`).

##### Example (DEMO DATA)

Demo Buyer A: opening 0, invoice SI-0001 Debit 25,500, receipt Credit 10,000. Closing balance 15,500 Dr. Dr (debit) means the party owes you. Cr (credit) means you owe the party.

#### 2. UI Overview

The Statement tab has the boxes Party, From and To. A line above the list shows opening and closing balance, credit limit, credit days, advance held and available credit.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Statement

List columns (Party Ledger):

| Column | What it shows |
|---|---|
| **Date** | Date of the entry |
| **Type** | Kind of entry, for example sale, payment, bill or manual entry |
| **Reference** | Number of the entry |
| **Description** | Short text about it |
| **Debit** | Amount that raises what the party owes you |
| **Credit** | Amount that lowers it, or raises what you owe |
| **Balance** | Running balance after the line |
| **Dr/Cr** | Dr = receivable from the party, Cr = payable to the party |

Tools above the list: search box, Columns, Excel, PDF and Print.

##### Tab: Manual Entry

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Entry** | Date, Party, Debit or Credit, Amount, Reason | Open |

List columns (Manual Ledger Entry):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Manual Entry: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Party** | Yes | Choose from the list | The party whose balance is corrected | Demo Buyer A | Required | Party Ledger |
| **Debit or Credit** | Yes | Choose from the list: Debit, Credit. Starts filled | Debit raises what the party owes you. Credit raises what you owe the party | Credit | Required. Starts as Debit | Balance |
| **Amount** | Yes | Number | Rupees of the correction | 100 | Required. Above 0 | Balance |
| **Reason** | Yes | Text | Why the correction is made | Rounding agreed by phone | Required | Statement, Audit Log |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Save** | Manual Entry | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Manual Entry | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Manual Entry | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Party Ledger** and choose the **Party**.
2. Set **From** and **To** if you want one period.
3. Double-click a line to open the entry behind it.
4. Press **Print** or **PDF** for a statement.
5. For a correction open the tab **Manual Entry**, fill the four boxes and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Using a manual entry for a payment. Cash would not change. Use Make Payment or Receive Payment.
- Mixing up Debit and Credit. Remember: Debit = they owe us more.

#### 6. Business Logic

- The ledger is a list of postings. Its lines are never typed over. A correction is a new entry.
- A manual entry changes only the ledger. It makes no bill, so Payables and Receivables stay the same.

#### 7. Calculations and Validations

- Balance = sum of debits − sum of credits. A positive balance means the party owes you.
- Available credit = credit limit − the size of the balance. A balance you owe also uses the limit.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Statement tab | Reads only |
| Manual Entry | One ledger line, debit or credit |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.party_ledger` |
| Entry type | `ledger_entry` |
| Rules | `src/stockflow/services/ops/finance.py`, `src/stockflow/services/ops/finance_queries.py` |
| Screen | `src/stockflow/ui/pages/finance.py` |
| Local tables | `ledger_line`, `party`, `document` |
| Tests that use it | `tests/test_books.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Parties.
- **Gets lines from:** Bora Entry, Sizing Output, Receive from Processing, Payables, Make Payment, Sales Invoice, Other Sales, Sales Return, Receive Payment, Cheque Register, Daily Expenses.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `required` | Fill Party, Amount and Reason |
| `Amount must be above 0` | Type a positive number and choose the right side |

#### 12. Edge Cases

- The opening balance of the party is the first line.
- A bounced cheque appears as a new line. The first line stays.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save a manual Credit of 100 | The balance falls by 100 |
| Set From to a later date | Earlier lines are added up in the opening balance |

#### 14. Known Issues

- If a money field is hidden from a role, that role's statement may miss lines.

#### 15. Change-Impact Analysis

Every screen with a party amount writes here. A wrong side in one of them makes the balance wrong.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
