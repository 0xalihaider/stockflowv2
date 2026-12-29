#### 1. Business Purpose

Sales Return takes back cloth that a buyer returns. It puts the cloth in stock again and lowers what the buyer owes.

##### When to use it

- A buyer sends back dispatched cloth because of a fault, short length or wrong item.
- If the cloth never left the factory, do not use a return. Cancel or change the invoice.

##### Before you start

- The invoice is saved and the item is dispatched.
- For a refund, a cash or bank account exists. With Payment Authorization on, an approved payment invoice for the refund is also needed.

##### Example (DEMO DATA)

Demo Buyer A returns 20 m of TH-0001 sold at Rs 250 without discount or tax. Return amount = 20 × 250 = Rs 5,000. The buyer still owed Rs 15,500, which becomes Rs 10,500.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Return** | Date, Reason, If already paid, Refund From, Notes | Open |

List columns (Sales Return):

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
| **Reason** | Yes | Choose from the list: Weaving fault, Print fault, Short length, Wrong item, Other. Starts filled | Why the cloth came back | Weaving fault | Required. Starts as Other | Weaver charge (if the setting is on), reports |
| **If already paid** | No | Choose from the list: Keep as advance, Refund. Starts filled | What to do with the part the buyer has already paid | Keep as advance | Starts as Keep as advance | Party Ledger or Cash Book |
| **Refund From** | Only for a refund | Choose from the list | Account that pays the refund | Demo Cash | Needed for Refund when money goes back | Cash and Bank Book |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Invoice Item** | Choose from the list | One item of one saved invoice | SI-0001, TH-0001 | Required. All lines must be of the same invoice | Bill and stock |
| **Quantity (empty = all)** | Number | How much came back | 20 | Empty takes all that can return. Not above the dispatched quantity minus earlier returns | Return amount |
| **Return Grade** | Text | Grade of the cloth when it returns to stock | B | Empty keeps the grade it was sold with | Cloth Stock, later sale rate |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Return Amount** | Quantity × invoice rate, after the share of the discount, with the tax of the invoice |
| **Refund** | Part paid back in money. It is 0 when the open invoice absorbs the return |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Sales > Sales Return** and press **New**.
2. Choose the **Reason**.
3. Press **Add line**, choose the **Invoice Item** and type the quantity.
4. Type the **Return Grade** if the cloth is worse than when it was sold.
5. If the invoice was already paid, choose **Keep as advance** or **Refund**. For a refund choose **Refund From**.
6. Check the Return Amount and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Mixing items of two invoices. Make one return for each invoice.
- Leaving the old grade on damaged cloth. It would be sold again as good cloth.
- Trying to return waste. Waste comes back only through Stock Adjustment.

#### 6. Business Logic

- The return first lowers the open balance of its own invoice. Only the rest becomes an advance or a refund.
- The cloth goes back to its own stock place with the Return Grade.
- If the setting "Charge sales returns to the weaver" is on, a return can take back contract earnings of the weaver.

#### 7. Calculations and Validations

- Highest quantity = dispatched − already returned.
- Return amount = quantity × rate, lowered by the share of the invoice discount, plus the tax share.
- The date cannot be before the invoice date.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Stock | Returned quantity enters stock again |
| Party ledger | Credit for the return amount. The party owes less |
| Bill | Balance of the invoice goes down |
| Cash or bank | Money out, only for a refund |
| Reports | Sales figures are lowered by the return |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.return` |
| Entry type | `sales_return` |
| Rules | `src/stockflow/services/ops/sales.py` (`SalesReturn`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`SalesReturnPage`) |
| Local tables | `document`, `stock_movement`, `ledger_line`, `allocation`, `cash_line` |
| Tests that use it | `tests/test_ops_delivery.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Sales Invoice or Other Sales, and Dispatch Gatepass.
- **Feeds:** Cloth Stock, Receivables, Party Ledger, Cash and Bank Book, Contract Earnings (optional weaver charge).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `add what came back` | Add at least one line |
| `one return is for one invoice` | Make a second return for the other invoice |
| `only … can return` | The rest was not dispatched or was already returned |
| `choose each invoice item once` | Remove the second line of the same item |
| `is before the invoice` | Correct the date |
| `waste is not returned; adjust the stock instead` | Use Stock Adjustment |
| `no approved payment invoice for this recipient and amount …` | Payment Authorization is on. Create the payment invoice for the refund and have it approved |

#### 12. Edge Cases

- A returned than can be sold again and can be returned again after that.
- A return used by a later sale cannot be cancelled until that sale is cancelled.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Return part of an unpaid invoice | The balance falls and no cash moves |
| Return a paid item with Refund | Money leaves the chosen account |
| Return more than was dispatched | Refused with "only … can return" |

#### 14. Known Issues

- Return Grade is typed as text. Use the same grade names as in Masters > Lists.

#### 15. Change-Impact Analysis

A change here affects stock by grade, receivables, sales reports and, with the weaver setting on, worker balances.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
