#### 1. Business Purpose
The proof behind every stock figure: each plus and minus, when, where, by which entry and by whom.

##### When to use it, before you start and common mistakes

- **When to use it:** You want to know why a stock figure changed.
- **Before you start:** Nothing is entered here.
- **Example (DEMO DATA):** Filter lot T-031 to see +500 from the Bora Entry and −500 to sizing.

Common mistakes:

- Forgetting a filter that is still set and then missing lines.

#### 2. UI Overview
![Movement History](screenshots/inv_movement_history.png)

#### 3. Field-by-Field Explanation
Owner, Lot, Quality, Count, From, Up to.

#### 4. Buttons and Actions
Row click or Enter opens the source entry. Search, Columns, Excel, PDF, Print act on rows loaded on screen; whether
an export contains all filtered rows is [NV].

#### 5. Step-by-Step Workflow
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

#### 6. Business Logic
`stock.movements()` reads `stock_movement_live` ordered by date, then time, newest first. An edit appears as the
old movement reversed and the new one posted.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Order | Newest date and time first |
| + / − Quantity | The signed movement as posted |
| Reversal | An edit or cancel adds an opposite row |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count, From, Up to |
| 2. Read | `stock.movements()` reads `stock_movement_live`, 500 rows at a time |
| 3. Open source | A row click opens the entry that posted it |

#### 9. Technical Mapping
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Module Dependencies
Every stock posting. A new kind of entry needs a name in the `SOURCES` list, or its internal code is shown.

#### 11. Error Handling
Read only.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Fent entry | Listed as Regrade | [R] |
| Waste sale | Listed as Sale | [R] |
| User not synced | Identifier shown instead of name | [R] |

#### 13. Testing Scenarios
`tests/test_stock_movements.py` passed [R].

#### 14. Known Issues
A "Mark as Fent" entry is listed with source "Regrade" [R]. A waste sale is listed with source "Sale" [R].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new entry that posts stock | `SOURCES` list, or its code is shown |
| Movement columns | Every stock view and export |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Export of a very long filtered history; speed with large data; user names after server sync (a test user shows as
its identifier).

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
