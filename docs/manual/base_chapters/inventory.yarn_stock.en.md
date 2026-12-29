#### 1. Business purpose
Shows, lot by lot, how much yarn came in, where it went and how much is left.

#### 2. Screen [U]
![Yarn Stock](screenshots/inv_yarn_stock.png)

#### 3. Step-by-step workflow
**What you are trying to do:** answer "how much of lot T-031 is left?" or "which lots are old?".

**Before you start:** lots are created by Bora Entry, by job work yarn receipts, or by Opening Stock.

1. Open **Inventory > Yarn Stock**. Each row is one lot.
2. Narrow the list with **Owner**, **Lot**, **Count** (yarn count, for example 30) and **Up to**.
3. Read the row from left to right: *Yarn Type*, *Opening* (from Opening Stock), *Received Pounds*, *Sent to Sizing*, *Returned* (came back from sizing),
   *Issued to Looms*, *Purchase Return* (given back to the supplier or client), *Use Change* (moved between Tana
   and Bana), *Adjusted* (count corrections), *Balance Pounds*.
4. Users with cost rights also see *Rate per Pound* and *Value* = balance × rate.
5. *Days in Stock* counts from the lot's date to today.
6. Click a row to open the lot's Detail View.
7. **Search**, **Columns**, **Excel**, **PDF** and **Print** work on the list shown; they change no data.

**Calculation** [S]: Balance = the sum of all movements of the lot in the Tana and Bana stores. Yarn that is at
sizing is not in this balance.

**Practical example** [R]: lot T-031 received 500 Pounds, sent 500 to sizing, got 38 back: balance 38. Lot B-032
received 500, issued 205 to looms: balance 295.

**Saved data and later use:** the screen saves nothing. Sizing Input, Daily Production and Bana Issue take from
the same balances.

**Exceptions:** a negative balance is shaded red [S]. A lot with no cost has an empty value.

#### 4. Fields (filters) [S]
| Field | Meaning |
|---|---|
| Owner | All, Own or one client |
| Lot | One lot |
| Count | Yarn count |
| Up to | Position on that date |

#### 5. Buttons and actions [S]
| Action | Result |
|---|---|
| Click or Enter on a row | Lot Detail View |
| Columns | Show or hide columns |
| Excel / PDF / Print | Export the list shown |

#### 6. Business logic [S]
`stock.yarn_stock()` groups movements by lot and by the kind of entry that made them. "Received" adds Bora,
beam-finished and doffing returns, and waste reused into the lot.

#### 7. Dependencies and change impact
Bora Entry, Sizing Input and Output, Daily Production, Bana Issue, Yarn Purchase Return, Yarn Use Change, Stock
Adjustment, Waste Disposal (Reuse), Opening Stock. A new kind of yarn movement must also be given a column here,
or the columns will not add up (see section 11).

#### 8. Errors and exceptions
Read only, so no validation errors.

#### 9. Technical mapping
`stock_page.YARN`, `services/inventory/stock.py` (`yarn_stock`, `lot_cost`), view `stock_movement_live`, table
`yarn_lot`. Permission `inventory.yarn_stock`.

#### 10. Testing
`tests/test_inventory.py` passed [R]. The findings below have no test.

#### 11. Findings
Opening yarn now has its own column **Opening** (F3, fixed in version 0.2.0) [R].

**Still open [S]:** no column shows yarn that was sold. The sale lowers *Balance*, so for a lot with a sale the columns do not
add up to the balance. A yarn sale was not run here [NV].

**Also [S]:** waste reused into a lot is counted under *Received Pounds*. Lot B-032 showed 505 after 5 Pounds of waste
were reused into it [R].

#### 12. Needs Verification [NV]
Columns after a yarn sale; client lots on screen; the screen for other roles; large lists.
