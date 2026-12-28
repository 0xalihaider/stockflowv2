#### 1. Business purpose
The proof behind every stock figure: each plus and minus, when, where, by which entry and by whom.

#### 2. Screen [U]
![Movement History](screenshots/inv_movement_history.png)

#### 3. Step-by-step workflow
**What you are trying to do:** explain a balance ("why is this lot 2 Pounds short?").

**Before you start:** know the lot, quality or date period.

1. Open **Inventory > Stock Movement History**. Newest movements are on top; the count of movements is shown.
2. Filter by **Owner**, **Lot**, **Quality**, **Count**, **From**, **Up to**. You may also arrive here by double
   clicking a tile or row in another stock view; that narrowing ends when you change a filter [S].
3. Read a row: *Date*, *Place*, *Lot / Beam / Than*, *Quality*, *Owner*, *+ / − Quantity*, *Unit*, *Source* (the
   kind of entry), *Reference No*, *User*.
4. Click a row to open the entry that made it. There you may edit or cancel it, if your role allows.
5. A reversal (from an edit or cancel) is shown with "(reversal)" after the source. Nothing is deleted.

**Practical example** [R]: after the opening entries, the newest rows were Waste +15 (OPN-005), Packed +20
(OPN-004), Grey cloth +80 (OPN-003), Beams ready +1 (OPN-002), Tana store +200 (OPN-001).

**Saved data:** nothing.

**Exceptions:** large histories load 500 rows at a time as you scroll [S].

#### 4. Fields (filters) [S]
Owner, Lot, Quality, Count, From, Up to.

#### 5. Buttons and actions
Row click or Enter opens the source entry. Search, Columns, Excel, PDF, Print act on rows loaded on screen; whether
an export contains all filtered rows is [NV].

#### 6. Business logic [S]
`stock.movements()` reads `stock_movement_live` ordered by date, then time, newest first. An edit appears as the
old movement reversed and the new one posted.

#### 7. Dependencies and change impact
Every stock posting. A new kind of entry needs a name in the `SOURCES` list, or its internal code is shown.

#### 8. Errors and exceptions
Read only.

#### 9. Technical mapping
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Testing
`tests/test_stock_movements.py` passed [R].

#### 11. Findings
A "Mark as Fent" entry is listed with source "Regrade" [R]. A waste sale is listed with source "Sale" [R].

#### 12. Needs Verification [NV]
Export of a very long filtered history; speed with large data; user names after server sync (a test user shows as
its identifier).
