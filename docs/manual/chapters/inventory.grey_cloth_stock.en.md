#### 1. Business Purpose
All finished-side stock: grey cloth, printed cloth, packed goods, fents (rags and remnants), and one table that
shows where each quality is.

##### When to use it, before you start and common mistakes

- **When to use it:** You answer a buyer or look for a than.
- **Before you start:** Cloth exists from Doffing, processing or Opening Stock.
- **Example (DEMO DATA):** Q-01 grade A: 5 thans, 376 m.

Common mistakes:

- Reading the column Meters under **By Item** as free stock. A than that left still has its row. Read **Status** too.

#### 2. UI Overview
![Grey by quality](screenshots/inv_grey_cloth_stock.png)
![Printed](screenshots/inv_grey_cloth_stock_printed.png)
![Packed](screenshots/inv_grey_cloth_stock_packed.png)
![Fents](screenshots/inv_grey_cloth_stock_fents.png)
![Where-Is](screenshots/inv_grey_cloth_stock_where_is.png)

#### 3. Field-by-Field Explanation
Owner, Quality, Up to (date).

##### Columns

Columns of **By Item**: for grey cloth **Than No**, Quality, Grade, Owner, Meters, Loom, Beam, **Doffed On**, Days in Stock and
Status. For printed cloth, packed goods and fents **Lot No**, Quality, Design, Grade, Owner, Quantity, Unit, Source, **Made On**, Days in
Stock and Status.

#### 4. Buttons and Actions
| Action | Result |
|---|---|
| Tabs | Grey, Printed, Packed, Fents, Where-Is |
| Double click a By Quality or Where-Is row | Movement History for that quality |
| Click a than (By Item) | Than Detail View |
| Columns / Excel / PDF / Print / Search | Act on the list shown |

#### 5. Step-by-Step Workflow
**What you are trying to do:** answer a buyer ("how many meters of A grade are free?") or trace a client's cloth.

**Before you start:** grey cloth comes from Doffing or Opening Stock; printed and packed goods from Processing.

**Grey cloth**
1. Open **Inventory > Cloth Stock**. The **Grey** tab opens on **By Quality**: one row per quality, grade and
   owner, with the number of thans and total meters.
2. Double click a row to see its movements.
3. Open **By Item** for one row per than: meters as made, loom, beam, doffing date, days in stock and status.
4. Click a than to open its Detail View.

**Printed, Packed, Fents** (only when Processing is on)
1. Each tab has **By Quality** (lots, quantity, unit) and **By Item** (one row per processed lot, with source,
   date made, days and status).

**Where-Is**
1. One row per quality and owner. Columns follow the journey: *Grey in Factory*, *Grey at Printers*, *Printed in
   Factory*, *Printed at Packers*, *Packed (pcs)*, *Fents*, *Sold Awaiting Dispatch*.
2. Example use: a client asks where their cloth is. Choose the client in **Owner** and read one row.

**Filters:** Owner, Quality, Up to.

**Calculation** [S]: By Quality adds meters of movements at Grey cloth; the than count includes only thans with
meters left.

**Practical example** [R]: after re-grading one than to B, the screen showed grade A: 5 thans, 376 m; grade B: 1
than, 100 m; total 476 m.

**Than status** [S]: *In stock*, *Returned*, *At processor*, *Sent for processing*, *Split*, *Marked fent*, *Packed*,
*Sold*, *Delivered*, *Adjusted out*. *At processor* changes to *Sent for processing* when nothing of the than is left there.

**Saved data:** nothing is saved. Sales, Processing and Job Work Delivery take from these balances.

**Exceptions:** *Value* is empty for grey cloth: than cost is expected from the Cost Sheet [S].

#### 6. Business Logic
`stock.grey_cloth_by_quality`, `stock.grey_cloth_by_than` with `than_status`; `cloth.by_quality`, `cloth.by_item`,
`cloth.where_is` for processed stages.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| By Quality meters | Sum of Grey cloth movements per quality, grade, owner |
| Than count | Only thans with meters left |
| Where-Is columns | Balance of each processing stage per quality and owner |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Choose tab and filter | Owner, Quality, Up to |
| 2. Read | `stock.py` and `cloth.py` read thans, lots and movements |
| 3. Show | Tables; double click opens history; no write |

#### 9. Technical Mapping
`stock_page.CLOTH_BY_QUALITY`, `CLOTH_BY_THAN`, `PRINTED_VIEWS`, `PACKED_VIEWS`, `FENT_VIEWS`, `WHERE_IS`;
`services/inventory/stock.py`, `services/inventory/cloth.py`. One permission for all tabs:
`inventory.grey_cloth_stock`.

#### 10. Module Dependencies
Doffing, Than Tools, Processing (all entries), Sales Invoice, Sales Return, Dispatch Gatepass, Job Work Delivery,
Stock Adjustment, Opening Stock.

#### 11. Error Handling
Read only. With the Processing feature off, the Printed, Packed and Fents tabs are not shown [S].

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Processed, split or fent than | Shows Sent for processing, Split or Marked fent | [R] |
| Sold waste | Not shown in Where-Is, because it is not cloth | [R] |
| Processing off | Only grey views | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py`, `test_inventory_pages.py`, `test_stock_movements.py` passed [R].

#### 14. Known Issues
None open. Two defects of older versions are fixed in version 0.2.0 [R]: processed, split and fent thans no longer show
**Adjusted out** (F4), and sold waste no longer appears in **Where-Is** (F5).

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new movement that takes cloth | `than_status`, or the than shows Adjusted out |
| Grades | By Quality grouping, sales pickers |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** By Item tabs for processed lots and Where-Is for client cloth on screen; statuses Sold and Delivered; large lists.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
