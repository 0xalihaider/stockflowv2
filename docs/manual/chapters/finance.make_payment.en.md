#### 1. Business Purpose

Make Payment records money you pay to a party and sets it against the open bills.

##### When to use it

- You pay a supplier, sizing unit, processor or transporter.
- You give a supplier money before the bill comes (an advance).
- Workers are paid in **Pay Worker**, and costs paid at once in **Daily Expenses**.

##### Before you start

- The party and the account exist.
- With Payment Authorization on, an approved payment invoice for the same party and amount exists.

##### Example (DEMO DATA)

You owe Demo Yarn Supplier Rs 30,000 on BE-0001 and Rs 40,000 on BE-0002. You pay Rs 50,000. StockFlow suggests 30,000 for the older bill and 20,000 for the newer one. BE-0002 then has a balance of Rs 20,000.

#### 2. UI Overview

After you choose the party, the grid lists its open bills and the form shows "Payable to this party".

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Payment** | Date, Party, Amount Paying, From Account | Open |
| **How it was paid** | Mode, Cheque No, Cheque Date, Reference, Notes | Open |

List columns (Make Payment):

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
| **Party** | Yes | Choose from the list | Who is paid | Demo Yarn Supplier | Required | Party Ledger, Payables |
| **Amount Paying** | Yes | Number | Rupees paid now | 50000 | Required. Above 0 | Cash and Bank Book, ledger |
| **From Account** | Yes | Choose from the list | Cash or bank account the money leaves | Demo Bank | Required. A warning appears if it would go below zero | Cash and Bank Book |
| **Mode** | Filled by the app, can be changed | Choose from the list: Cash, Bank transfer, Cheque, Online | How it is paid | Bank transfer | Empty = Cash for a cash account, otherwise Bank transfer | Cheque Register if Cheque |
| **Cheque No** | Only for cheques | Text | Number of your cheque | 000123 | Needed for the mode Cheque | Cheque Register |
| **Cheque Date** | Only for cheques | Date, may be empty | Date written on the cheque | 05-01-2027 | Empty = date of the entry | Cheque Register, Days to Cheque Date |
| **Reference** | No | Text | Bank slip or transfer number | TRX-55 | May stay empty | Search and Detail View |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Bill** | Calculated or linked, read only | An open bill of the party | BE-0001 | Filled by the app, oldest first | Payables |
| **Date** | Calculated or linked, read only | Date of the bill | 01-12-2026 | Read only | — |
| **Balance** | Calculated or linked, read only. Added up under the grid | What is still open on the bill | 30,000 | Read only | — |
| **Pay** | Number. Added up under the grid | Part of this payment for the bill | 30000 | Suggested oldest first. You can change it. Not above the balance, not below 0 | Balance of the bill |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Allocated** | Sum of the Pay column |
| **Unallocated (advance)** | Amount Paying − Allocated. It stays as an advance with the party |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Make Payment** and press **New**, or press **Pay** in Payables.
2. Choose the **Party** and type **Amount Paying**.
3. Choose **From Account** and, if needed, **Mode**.
4. For a cheque type **Cheque No** and **Cheque Date**.
5. Check the Pay column. Change it if the party wants another bill cleared first.
6. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Typing a cheque as Bank transfer. The money would leave the bank at once instead of when the cheque clears.
- Paying more than is owed by accident. The rest becomes an advance.
- Paying the same bill from two PCs that are offline.

#### 6. Business Logic

- Cash and bank payments move money at Save. A cheque moves money only when its status becomes Cleared in the Cheque Register.
- An advance is used by the next bill of the party.
- With Payment Authorization on, one approved payment invoice of the category Supplier payment, Contractor payment or Other is needed.

#### 7. Calculations and Validations

- Total of the Pay column cannot be above Amount Paying.
- Warnings (you may go on): more than the payable, account below zero, looks like a repeat.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cash or bank | Money out, or a pending cheque |
| Party ledger | Debit for the amount. You owe less |
| Bills | Balance falls by the Pay column |
| Payment invoice | Becomes Paid when the feature is on |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.make_payment` |
| Entry type | `payment` |
| Rules | `src/stockflow/services/ops/purchase.py` (`Payment`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`PaymentPage`) |
| Local tables | `document`, `cash_line`, `cheque`, `ledger_line`, `allocation` |
| Tests that use it | `tests/test_ops_purchase.py`, `tests/test_payment_auth.py` |

#### 10. Module Dependencies

- **Needs:** Payables, Parties, Cash and Bank Accounts, Payment Approval (optional feature).
- **Feeds:** Party Ledger, Cheque Register, Cash and Bank Book.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `allocated is more than the amount` | Lower the Pay column or raise the amount |
| `more than the bill still has to be paid` | Someone paid a part already. Lower that line |
| `Cheques are switched off in Feature Control` | Choose another mode |
| `this is more than the payable …; the rest is an advance (warning)` | Go on only if you want an advance |
| `… would go below zero (warning)` | Check the account or its opening balance |
| `no approved payment invoice for this recipient and amount …` | Create and approve one in Payment Invoices |

#### 12. Edge Cases

- A payment with no open bill is a full advance.
- A payment made by another entry (Paid Now in Bora Entry) is changed in that entry.
- Editing a payment with a cheque that already changed status is refused.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Pay less than the oldest bill | Only that bill gets a part payment |
| Pay more than all bills | The rest shows as Unallocated (advance) |
| Pay by cheque | The bank balance changes only after Cleared |

#### 14. Known Issues

- Two PCs that are offline can each use the same supplier advance on a new bill. The server does not refuse the second one yet.

#### 15. Change-Impact Analysis

A change here affects bills, party balances, cash figures and the payment authorization check.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
