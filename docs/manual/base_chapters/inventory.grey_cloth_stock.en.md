#### 1. Business purpose
All finished-side stock: grey cloth, printed cloth, packed goods, fents (rags and remnants), and one table that
shows where each quality is.

#### 2. Screens [U]
![Grey by quality](screenshots/inv_grey_cloth_stock.png)
![Printed](screenshots/inv_grey_cloth_stock_printed.png)
![Packed](screenshots/inv_grey_cloth_stock_packed.png)
![Fents](screenshots/inv_grey_cloth_stock_fents.png)
![Where-Is](screenshots/inv_grey_cloth_stock_where_is.png)

#### 3. Step-by-step workflow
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

**Than status** [S]: *In stock*, *Returned*, *At processor*, *Sold*, *Delivered*, *Adjusted out*. See section 11
before trusting "Adjusted out".

**Saved data:** nothing is saved. Sales, Processing and Job Work Delivery take from these balances.

**Exceptions:** *Value* is empty for grey cloth: than cost is expected from the Cost Sheet [S].

#### 4. Fields (filters) [S]
Owner, Quality, Up to (date).

#### 5. Buttons and actions [S]
| Action | Result |
|---|---|
| Tabs | Grey, Printed, Packed, Fents, Where-Is |
| Double click a By Quality or Where-Is row | Movement History for that quality |
| Click a than (By Item) | Than Detail View |
| Columns / Excel / PDF / Print / Search | Act on the list shown |

#### 6. Business logic [S]
`stock.grey_cloth_by_quality`, `stock.grey_cloth_by_than` with `than_status`; `cloth.by_quality`, `cloth.by_item`,
`cloth.where_is` for processed stages.

#### 7. Dependencies and change impact
Doffing, Than Tools, Processing (all entries), Sales Invoice, Sales Return, Dispatch Gatepass, Job Work Delivery,
Stock Adjustment, Opening Stock.

#### 8. Errors and exceptions
Read only. With the Processing feature off, the Printed, Packed and Fents tabs are not shown [S].

#### 9. Technical mapping
`stock_page.CLOTH_BY_QUALITY`, `CLOTH_BY_THAN`, `PRINTED_VIEWS`, `PACKED_VIEWS`, `FENT_VIEWS`, `WHERE_IS`;
`services/inventory/stock.py`, `services/inventory/cloth.py`. One permission for all tabs:
`inventory.grey_cloth_stock`.

#### 10. Testing
`tests/test_inventory.py`, `test_inventory_pages.py`, `test_stock_movements.py` passed [R].

#### 11. Findings
**F4 [R][S]:** a than sent for processing and received (TH-0001), a than that was split (TH-0007) and a than
marked as fent (TH-0008) all show status **Adjusted out**. No adjustment was made to them. The status code only
looks for sale, delivery and adjustment movements and uses "Adjusted out" when it finds none.

**F5 [R][U]:** after 1 Pound of waste was sold and not yet dispatched, **Where-Is** showed a row with an empty
quality, and the *Sold Awaiting Dispatch* total was 1.00, which is waste in Pounds inside a cloth table.

#### 12. Needs Verification [NV]
By Item tabs for processed lots and Where-Is for client cloth on screen; statuses Sold and Delivered; large lists.
