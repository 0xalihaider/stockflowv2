#### 1. Business Purpose

Other Sales sells what is not main cloth: warp yarn (tana), weft yarn (bana), waste and fents. It works like Sales Invoice, with other items to choose from.

##### When to use it

- You sell surplus yarn, waste or cut pieces.

##### Before you start

- Your own yarn, waste or fents are in stock.
- The buyer exists in **Masters > Parties**.

##### Example (DEMO DATA)

Demo Waste Buyer takes 50 Pounds of sizing waste at Rs 40 per Pound. Amount = 50 × 40 = Rs 2,000. The buyer pays cash, so Received Now is 2,000 into Demo Cash.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Sale** | Date, Party, Delivery Address | Open |
| **Money** | Discount, Freight, Other Charges, Received Now, Into Account | Open |
| **Credit limit override** | Credit Override Reason | Closed. Click the heading to open it |
| **Transport and notes** | Vehicle No, Driver, Notes | Open |

List columns (Other Sales):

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
| **Party** | Yes | Choose from the list | The buyer | Demo Waste Buyer | Must be an active party. The credit check applies | Receivables, Party Ledger |
| **Delivery Address** | No | Text | Where the goods go | Demo Road 7 | May stay empty | Printed invoice |
| **Discount** | No | Number | Rupees taken off the whole sale | 0 | Empty = 0. Not above the amount | Total |
| **Freight** | No | Number | Transport charged to the buyer | 0 | Empty = 0 | Total |
| **Other Charges** | No | Number | Other charge to the buyer | 0 | Empty = 0 | Total |
| **Received Now** | No | Number | Money received with the sale | 2000 | Empty = 0. Not above the total | Makes a Receive Payment entry |
| **Into Account** | Only if received | Choose from the list | Account that takes the money | Demo Cash | Needed when Received Now is above 0 | Cash and Bank Book |
| **Credit Override Reason** (closed group) | No | Text | Why a sale past a Block limit is allowed | Cash promised tomorrow | Only for a Block party and a user with the override right | Kept on the entry |
| **Vehicle No** | No | Text | Vehicle that takes the goods | LEA-1234 | Not stored while the Dispatch Gatepass feature is on | Printed invoice when the feature is off |
| **Driver** | No | Text | Name of the driver | Demo Driver | Same rule as Vehicle No | Printed invoice when the feature is off |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Item** | Choose from the list | Yarn lot, waste type or fent lot with stock of your own | Sizing waste | Required. The same item only once | Stock |
| **Quantity (empty = all)** | Number | Pounds of yarn or waste, or meters of fents | 50 | Empty takes all. Not above the stock | Stock and amount |
| **Rate** | Number | Price for one Pound or meter | 40 | Must be typed. There is no standard rate for these goods | Amount |
| **Amount** | Calculated or linked, read only. Added up under the grid | Quantity × rate | 2,000 | Calculated | Total |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Amount** | Sum of the lines |
| **Total** | Amount − discount + freight + other charges + sales tax |
| **Due** | Date + credit days of the party |
| **Cost of Goods** | Cost of the yarn, waste or fents, if known. Needs the right "See costs and profit" |
| **Cost Basis** | Provisional or final |
| **Gross Profit** | Amount − discount − cost of goods. Needs the same right |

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

#### 5. Step-by-Step Workflow

1. Open **Sales > Other Sales** and press **New**.
2. Choose the **Party**.
3. Press **Add line**, choose the **Item**, then type quantity and rate.
4. Type **Received Now** and **Into Account** if money is received.
5. Press **Save**. Make a Dispatch Gatepass when the goods leave.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Leaving the rate empty. These goods have no standard rate.
- Looking for client yarn or client waste. Only your own stock can be sold.
- Recording a waste sale twice, here and as Sell in Waste Disposal. Use one of them.

#### 6. Business Logic

- Waste is taken from the oldest groups of that waste type first.
- Credit check, approval, gatepass, tax and advance rules are the same as in Sales Invoice.

#### 7. Calculations and Validations

- Line amount = quantity × rate. Total = amount − discount + freight + other charges + tax.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Stock | Yarn, waste or fents leave stock and wait for dispatch |
| Receivable bill and party ledger | Bill and debit for the total |
| Cash or bank | Received Now as a linked receipt |
| Reports | Other income in the profit reports |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.other_sales` |
| Entry type | `other_sale` |
| Rules | `src/stockflow/services/ops/sales.py` (`OtherSale`, `_Sale`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`OtherSalePage`) |
| Local tables | `document`, `stock_movement`, `bill`, `ledger_line`, `cash_line` |
| Tests that use it | `tests/test_ops_delivery.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Yarn Stock, Waste Stock and Waste Disposal, Cloth Stock (fents), Parties.
- **Feeds:** Dispatch Gatepass, Sales Return (not for waste), Receivables, Party Ledger.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `add at least one item` | Add a line |
| `only … are in stock` | Type a smaller quantity |
| `the same item twice` | Remove one line |
| `rate … required` | Type the rate |
| `cannot be more than the sale` | Lower Received Now |

#### 12. Edge Cases

- The old version 2 Waste Sale screen is retired. Its saved entries stay readable.
- A waste sale cannot be returned. Correct the stock in Stock Adjustment.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Sell part of a waste type | Waste Stock falls by that weight |
| Leave the rate empty | Refused |

#### 14. Known Issues

- Fents can be sold here and in Sales Invoice. Both take from the same stock.

#### 15. Change-Impact Analysis

The screen shares its rules with Sales Invoice, so a change in one changes both.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
