#### 1. Business Purpose

Receive Payment records money that a buyer or client pays you and sets it against the open invoices.

##### When to use it

- A buyer pays an invoice later, or pays in advance.
- Money received at the moment of the sale is typed in the sale itself (Received Now).

##### Before you start

- The party and the account exist.

##### Example (DEMO DATA)

Demo Buyer A owes Rs 15,500 on SI-0001 and brings a cheque of Rs 15,500 dated 05-01-2027. The entry stays pending in the Cheque Register until the bank clears it.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Receipt** | Date, Party, Amount Received, Into Account | Open |
| **How it was received** | Mode, Cheque No, Cheque Date, Cheque Bank, Reference, Notes | Open |

List columns (Receive Payment):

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
| **Party** | Yes | Choose from the list | Who pays | Demo Buyer A | Required | Party Ledger, Receivables |
| **Amount Received** | Yes | Number | Rupees received | 15500 | Required. Above 0 | Cash and Bank Book, ledger |
| **Into Account** | Yes | Choose from the list | Account that takes the money | Demo Bank | Required | Cash and Bank Book |
| **Mode** | Filled by the app, can be changed | Choose from the list: From account, Cash, Bank transfer, Cheque, Online | How it was paid | Cheque | "From account" means Cash for a cash account, otherwise Bank transfer | Cheque Register if Cheque |
| **Cheque No** | Only for cheques | Text | Number on the buyer's cheque | 445566 | Needed for the mode Cheque | Cheque Register |
| **Cheque Date** | Only for cheques | Date, may be empty | Date on the cheque | 05-01-2027 | Empty = date of the entry | Cheque Register |
| **Cheque Bank** | No | Text | Bank of the buyer | Demo Bank Ltd | May stay empty | Cheque Register, column Bank |
| **Reference** | No | Text | Slip or transfer number | TRX-60 | May stay empty | Search and Detail View |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Invoice No** | Linked, read only | An open invoice of the party | SI-0001 | Filled by the app, oldest first | Receivables |
| **Invoice Date** | Linked, read only | Date of that invoice | 29-12-2026 | Read only | — |
| **Balance** | Calculated or linked, read only | What is still open on it | 15,500 | Read only | — |
| **Receive** | Number. Added up under the grid | Part of this receipt for the invoice | 15500 | Suggested oldest first. Not above the balance, not below 0 | Balance of the invoice |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Allocated** | Sum of the Receive column |
| **Advance from Party** | Amount Received − Allocated. It is used by the next invoice |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Finance > Receive Payment** and press **New**, or press **Receive** in Receivables.
2. Choose the **Party** and type **Amount Received**.
3. Choose **Into Account**. For a cheque set **Mode** to Cheque and fill the cheque boxes.
4. Check the Receive column.
5. Attach a photo of the cheque or slip if you want, and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Recording money twice, once as Received Now in the sale and once here.
- Choosing the wrong account. The cash closing will then show a difference.

#### 6. Business Logic

- Cash and bank receipts add money at Save. A cheque adds money only when it is Cleared.
- If a cheque bounces, the invoices open again.
- An unused rest is kept as an advance of the party.

#### 7. Calculations and Validations

- Total of the Receive column cannot be above Amount Received.
- A warning appears when the amount is more than the receivable.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Cash or bank | Money in, or a pending cheque |
| Party ledger | Credit for the amount. The party owes less |
| Invoices | Balance falls by the Receive column |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.receive_payment` |
| Entry type | `receipt` |
| Rules | `src/stockflow/services/ops/finance.py` (`Receipt`) |
| Screen | `src/stockflow/ui/pages/finance.py` (`ReceiptPage`) |
| Local tables | `document`, `cash_line`, `cheque`, `ledger_line`, `allocation` |
| Tests that use it | `tests/test_accept_s12.py`, `tests/test_receipts.py` |

#### 10. Module Dependencies

- **Needs:** Receivables, Parties, Cash and Bank Accounts.
- **Feeds:** Party Ledger, Cheque Register, Cash and Bank Book, Dashboard.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `allocated is more than the amount` | Lower the Receive column |
| `more than the invoice still has to be paid` | Lower that line |
| `Cheques are switched off in Feature Control` | Choose another mode |
| `this is more than the receivable …; the rest is an advance (warning)` | Go on only if the party pays ahead |

#### 12. Edge Cases

- A receipt made by a sale (Received Now) is changed in that sale.
- A receipt whose cheque already changed status cannot be edited. Cancel the status first (Owner).
- A receipt picture can be opened from another PC. It is loaded when you ask for it, and afterwards it also opens offline.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Receive more than the invoices | The rest shows as Advance from Party |
| Receive by cheque | The bank balance changes only after Cleared |

#### 14. Known Issues

- A Manager's PC may not hold all balances while offline. Check large receipts online.

#### 15. Change-Impact Analysis

A change here affects invoice balances, the credit check in sales and the cash figures.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
