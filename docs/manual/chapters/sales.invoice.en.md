#### 1. Business Purpose

Sales Invoice sells your own cloth: grey, printed, packed or fents (cut pieces). One Save takes the cloth out of stock, raises the bill on the buyer and, if the buyer pays at once, records the money.

##### When to use it

- A buyer agrees to buy cloth that is in your stock.
- Use **Other Sales** for yarn, waste and fents sold as by-products. Use **Job Work Delivery** for cloth that belongs to a client.

##### Before you start

- The buyer exists in **Masters > Parties** with a credit limit and credit days.
- The cloth is in stock (**Inventory > Cloth Stock**).
- For Received Now, a cash or bank account exists.

##### Example (DEMO DATA)

Demo Buyer A takes than TH-0001 of 100 m at Rs 250 per meter. Discount is Rs 500 and freight Rs 1,000. Amount = 100 × 250 = Rs 25,000. Total = 25,000 − 500 + 1,000 = Rs 25,500. The buyer pays Rs 10,000 now, so Rs 15,500 stays receivable.

#### 2. UI Overview

The list of invoices is on the left, the form is in the middle and the quality details of the first cloth line are on the right.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Sale** | Date, Party, Delivery Address | Open |
| **Money** | Discount, Freight, Other Charges, Received Now, Into Account | Open |
| **Credit limit override** | Credit Override Reason | Closed. Click the heading to open it |
| **Transport and notes** | Vehicle No, Driver, Notes | Open |

List columns (Sales Invoice):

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
| **Party** | Yes | Choose from the list | The buyer who will owe the money | Demo Buyer A | Must be an active party. The credit check uses this party | Receivables, Party Ledger, sales reports |
| **Delivery Address** | No | Text | Where the cloth goes | Demo Market, Shop 4 | May stay empty | Printed invoice |
| **Discount** | No | Number | Rupees taken off the whole invoice | 500 | Empty = 0. Cannot be more than the amount of the lines | Total, tax, gross profit |
| **Freight** | No | Number | Transport charged to the buyer | 1000 | Empty = 0. 0 or more | Total |
| **Other Charges** | No | Number | Any other charge to the buyer, such as loading | 0 | Empty = 0. 0 or more | Total |
| **Received Now** | No | Number | Money the buyer hands over with the sale | 10000 | Empty = 0. Cannot be more than the total | Makes a real Receive Payment entry |
| **Into Account** | Only if received | Choose from the list | The cash or bank account that takes Received Now | Demo Cash | Needed when Received Now is above 0 | Cash and Bank Book |
| **Credit Override Reason** (closed group) | No | Text | Why you allow a sale past a party's Block limit | Owner agreed by phone | Needed only when the party's action is Block and you have the right to override | Kept on the invoice |
| **Vehicle No** | No | Text | Vehicle that takes the cloth | LEA-1234 | Not stored while the Dispatch Gatepass feature is on, because the gatepass holds the vehicle | Printed invoice when the feature is off |
| **Driver** | No | Text | Name of the driver | Demo Driver | Same rule as Vehicle No | Printed invoice when the feature is off |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Item** | Choose from the list | The than or lot sold. Only your own cloth in stock is offered | TH-0001 | Required. The same item cannot be on two lines | Stock, cost, dispatch |
| **Quantity (empty = all)** | Number | How much of the item is sold, in the unit of the item | 100 | Empty takes all that is in stock. Must be above 0 and not above the stock | Stock and amount |
| **Rate** | Number | Price for one unit | 250 | Empty takes the standard rate (see section 7). Must be above 0 | Amount, sales reports |
| **Amount** | Calculated or linked, read only. Added up under the grid | Quantity × rate | 25,000 | Calculated | Total |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Amount** | Sum of the line amounts |
| **Total** | Amount − discount + freight + other charges + sales tax |
| **Due** | Date + credit days of the party |
| **Cost of Goods** | Cost of the items sold. Blank if the cost of any item is unknown. Seen only with the right "See costs and profit" |
| **Cost Basis** | Provisional or final. It is final when all the costs can no longer change |
| **Gross Profit** | Amount − discount − cost of goods. Seen only with the right "See costs and profit" |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Credit limit override** | Heading of a closed group. Click it to open or close the group |
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |
| **Print** | Shown on a saved entry. Prints it with the factory name and logo |
| **Save, buyer collects now** | Saves the invoice and opens the Dispatch Gatepass for it at once. Shown only on a new invoice while the Dispatch Gatepass feature is on |

#### 5. Step-by-Step Workflow

1. Open **Sales > Sales Invoice** and press **New**.
2. Choose the **Party**.
3. Press **Add line** and choose the **Item**. Leave the quantity empty to sell all of it.
4. Type the **Rate**, or leave it empty for the standard rate.
5. Add discount, freight and other charges if there are any.
6. If money is received, type **Received Now** and choose **Into Account**.
7. Check Total and Due, then press **Save**. If the vehicle is waiting, press **Save, buyer collects now**.
8. Open the saved invoice and press **Print** if the buyer wants a paper copy.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Choosing the wrong than. Read the than number, quality and grade before saving.
- Leaving Received Now empty for a party with credit limit 0. Such a party buys for cash only.
- Typing the freight you pay yourself in Freight. That box charges the buyer. Your own transport cost is a Daily Expense.
- Forgetting the gatepass. The cloth waits under "Awaiting Dispatch" until it is on a gatepass.

#### 6. Business Logic

- Only your own stock is offered. Client cloth is never sold here.
- With the Dispatch Gatepass feature on, sold cloth moves to the place "sold, awaiting dispatch". It leaves the factory books when the gatepass is saved. With the feature off, it leaves at Save.
- The status is Not dispatched, Partly dispatched or Dispatched.
- Credit check: limit 0 means cash only. Otherwise the new balance is compared with the limit, and old unpaid invoices are checked against "Block if overdue more than (days)".
- If the check fails and the party's action is **Warn**, you see a warning and may go on. If it is **Block**, a user with the override right must give a reason. For other users the invoice waits as **Pending approval** and posts nothing.
- Money received earlier and not yet used is applied to the new invoice when Received Now is empty.

#### 7. Calculations and Validations

- Line amount = quantity × rate.
- Sales tax = (amount − discount) × sales tax % in Settings. The tax row appears only when that setting is above 0. The percentage is kept on the invoice, so a later change of the setting does not alter it.
- Standard rate for grey cloth: the party's Grey Sale Rate, otherwise the grey rate of the quality. For printed and packed cloth: the rate of the quality. The party's own printed and packed rates are not used here. Fents have no standard rate, so the rate must be typed.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Stock | The sold quantity leaves its stock place, and enters "sold, awaiting dispatch" while the gatepass feature is on |
| Receivable bill | One bill for the total, due after the credit days |
| Party ledger | Debit for the total. The party owes you more |
| Cash or bank | Received Now is recorded as a separate receipt linked to the invoice |
| Reports | Sales by Type, Buyer and Quality, Profit by Month, dashboard Sales This Month |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.invoice` |
| Entry type | `sales_invoice` |
| Rules | `src/stockflow/services/ops/sales.py` (`SalesInvoice`, `_Sale`, `credit_problem`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`SalesInvoicePage`) |
| Local tables | `document`, `stock_movement`, `bill`, `ledger_line`, `cash_line`, `allocation` |
| Tests that use it | `tests/test_ops_delivery.py`, `tests/test_accept_s12.py`, `tests/test_golden.py` |

#### 10. Module Dependencies

- **Needs:** Parties, Quality Master, Cloth Stock, Cash and Bank Accounts.
- **Feeds:** Dispatch Gatepass, Sales Return, Receivables, Receive Payment, Party Ledger, Cash and Bank Book, Dashboard.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `add at least one item` | Press Add line and choose an item |
| `only … are in stock` | Type a smaller quantity, or leave it empty for all |
| `… is not in stock` | Another sale or entry took it. Choose another item |
| `the same item twice` | Remove one of the two lines |
| `more than the amount (Discount)` | Lower the discount |
| `cannot be more than the sale` | Lower Received Now. Record extra money in Receive Payment |
| `the party buys for cash only: receive the whole total now` | Type the whole total in Received Now, or give the party a credit limit |
| `…: say why you allow it` | Type the Credit Override Reason |
| `…; over-limit sales wait until online` | This PC is offline and the setting "Offline over-limit sale" is Block. Connect first |

#### 12. Edge Cases

- An invoice on a gatepass cannot be changed until that gatepass is cancelled.
- A part of a than can be sold. The rest stays in stock.
- With Processing switched off, printed and packed cloth cannot be sold.
- An invoice is refused if its month is locked.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Sell one than with an empty quantity | The whole than is taken and the amount is quantity × rate |
| Sell to a party with credit limit 0 and nothing received | Refused or warned with "the party buys for cash only" |
| Save, then open the invoice | Status is Not dispatched while the gatepass feature is on |
| Cancel the invoice with a reason | Stock, bill and ledger return to the earlier figures |

#### 14. Known Issues

- The party's Printed and Packed Sale Rates are stored on the party but this screen does not read them.
- Gross profit can stay provisional until the costs of the month are final.

#### 15. Change-Impact Analysis

A change in the rate, total or stock rule here also affects Receivables, Party Ledger, Dispatch Gatepass, Sales Return, the profit reports and the same posting function on the server.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** Printing on paper and saving through a real server were not repeated for this chapter.
