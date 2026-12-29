#### 1. Business Purpose

The Dispatch Gatepass is the paper that lets sold cloth leave the factory. It is the only gatepass in StockFlow. The second tab, Left Gate, records that the vehicle has gone.

##### When to use it

- A vehicle loads cloth from one or more saved sales or job work deliveries.
- The guard sees the vehicle leave: use the **Left Gate** tab.

##### Before you start

- The sale or delivery is saved and its status is not Dispatched.
- The feature **Dispatch Gatepass** is on in Feature Control.

##### Example (DEMO DATA)

Vehicle LEA-1234 takes than TH-0001 (100 m) of invoice SI-0001. The office saves gatepass DG-0001 and prints it. At 16:40 the guard records Left Gate. The numbers here are DEMO DATA and your prefixes may differ.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Gatepass

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Vehicle** | Date, Vehicle No, Driver, Driver Phone, Notes | Open |
| **Transporter and loading details** | Driver CNIC, Transporter, Bilty / LR No, Packages, Loaded By, Checked By | Closed. Click the heading to open it |

List columns (Dispatch Gatepass):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

##### Tab: Left Gate

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Gate** | Date, Gatepass, Left at (HH:MM) | Open |

List columns (Left Gate):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Gatepass: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Vehicle No** | Yes | Text | Number plate of the vehicle | LEA-1234 | Required | Gatepass Register, printed gatepass |
| **Driver** | No | Text | Name of the driver | Demo Driver | May stay empty | Gatepass Register |
| **Driver Phone** | No | Text | Phone of the driver | 0300-0000000 | May stay empty | Printed gatepass |
| **Driver CNIC** (closed group) | No | Text | Identity card number of the driver | 00000-0000000-0 | May stay empty | Printed gatepass |
| **Transporter** (closed group) | No | Text | The transport company | Demo Transport | Free text | Printed gatepass |
| **Bilty / LR No** (closed group) | No | Text | Number of the transport receipt (bilty) | B-778 | May stay empty | Printed gatepass |
| **Packages** (closed group) | No | Text | How many packages are loaded | 12 | Text box, but type only a number: the dispatch register adds the packages up | Printed gatepass, Gate: Daily Dispatch Register |
| **Loaded By** (closed group) | No | Text | Who loaded the vehicle | Demo Helper | May stay empty | Printed gatepass |
| **Checked By** (closed group) | No | Text | Who counted the load | Demo Guard | May stay empty | Printed gatepass |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### Gatepass: the lines

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Item Waiting** | Choose from the list | A sold item that has not left yet | SI-0001, TH-0001 | Required. The same item only once | Status of the sale |
| **Quantity (empty = all)** | Number | How much goes on this vehicle | 100 | Empty takes all that waits. Not above the waiting quantity | Partly dispatched or Dispatched |

##### Left Gate: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Gatepass** | Yes | Choose from the list | The saved gatepass whose vehicle leaves | DG-0001 | Required. A gatepass that already left is refused | Gatepass Register |
| **Left at (HH:MM)** | Yes | Text | Clock time when the vehicle passed the gate, 24 hours | 16:40 | Required, as HH:MM | Gatepass Register, Pending Exits report |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Transporter and loading details** | Gatepass | Heading of a closed group. Click it to open or close the group |
| **Add line** | Gatepass | Adds an empty line |
| **Remove line** | Gatepass | Removes the selected line from the form |
| **Save** | Gatepass | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Gatepass | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Gatepass | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |
| **Print** | Gatepass | Shown on a saved entry. Prints it with the factory name and logo |
| **Save** | Left Gate | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Left Gate | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Left Gate | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Sales > Dispatch Gatepass**, tab **Gatepass**, and press **New**.
2. Type the **Vehicle No** and the driver.
3. Press **Add line** for each item that is loaded and choose it under **Item Waiting**. There is also a choice that takes everything waiting for a sale.
4. Open **Transporter and loading details** if you use bilty, packages or checker names.
5. Press **Save**, open the entry and press **Print**. Give the paper to the driver.
6. When the vehicle leaves, open the tab **Left Gate**, choose the gatepass, type the time and press **Save**.

##### Change, cancel or delete

- **Gatepass:** it can be changed or cancelled with a reason until Left Gate is recorded. After that it is locked.
- **Left Gate:** it cannot be edited. Only the Owner can cancel it, with a reason. Then the gatepass can be changed again.
- **Delete:** not possible.

##### Common mistakes

- Saving the gatepass before the vehicle is loaded, then loading something else. Change the gatepass first.
- Forgetting Left Gate. The gatepass stays under Pending Exits.
- Trying to correct a sale that is on a gatepass. Cancel the gatepass first.

#### 6. Business Logic

- One gatepass can carry items of several sales, and one sale can leave on several gatepasses.
- Saving takes the quantity out of "sold, awaiting dispatch". Money does not change.
- Job work deliveries wait here in the same way as sales.
- Left Gate only adds the time. It moves no stock.

#### 7. Calculations and Validations

- Still waiting = sold quantity − quantity on earlier gatepasses.
- The gatepass date cannot be before the date of the sale it carries.
- The Left Gate date cannot be before the gatepass date.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Stock | Quantity leaves "sold, awaiting dispatch" |
| Sale status | Changes to Partly dispatched or Dispatched |
| Money books | No change |
| Gatepass Register | A new row. Left Gate fills its last column |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.dispatch_gatepass` |
| Entry types | `dispatch_gatepass`, `gate_left` |
| Rules | `src/stockflow/services/ops/sales.py` (`DispatchGatepass`, `GateLeft`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`DispatchPage`) |
| Local tables | `document`, `stock_movement` |
| Tests that use it | `tests/test_ops_delivery.py`, `tests/test_accept_s12.py` |

#### 10. Module Dependencies

- **Needs:** Sales Invoice, Other Sales or Job Work Delivery and Conversion Bill.
- **Feeds:** Gatepass Register, Sales Return (only dispatched cloth can come back), Reports > Stock.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `add what goes on the vehicle` | Add at least one line |
| `nothing of that is waiting to leave` | The item already left, or the sale was cancelled |
| `only … are waiting` | Type a smaller quantity |
| `is before the sale it carries` | Correct the date |
| `has already left` | Left Gate was recorded for this gatepass |
| `Only the Owner cancels Left Gate` | Ask the Owner |

#### 12. Edge Cases

- With the Dispatch Gatepass feature off, sales leave stock at Save and nothing waits here.
- Old version 2 gatepasses are not on this screen. See the register.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Load half of a sold than | The sale shows Partly dispatched |
| Load the rest on a second gatepass | The sale shows Dispatched |
| Record Left Gate twice for one gatepass | The second is refused |

#### 14. Known Issues

- Loaded By, Checked By and Transporter are plain text. They are not linked to workers or parties.

#### 15. Change-Impact Analysis

A change here affects the status of sales, the sales return limit, the Gatepass Register and the three Gate reports.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
