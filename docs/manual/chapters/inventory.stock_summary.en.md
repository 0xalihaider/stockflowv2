#### 1. Business Purpose
One look at everything the factory holds: one tile for each stock place. The Owner uses it to see where material
is stuck (for example, much yarn at sizing, or much cloth at processors).

##### When to use it, before you start and common mistakes

- **When to use it:** You want the whole stock on one page.
- **Before you start:** Nothing is entered here. Opening Stock and the daily entries fill it.
- **Example (DEMO DATA):** The tile for Tana shows 38 Pounds. Open it to see the lots.

Common mistakes:

- Adding tiles with different units, such as Pounds and meters.

#### 2. UI Overview
![Stock Summary](screenshots/inv_stock_summary.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Meaning |
|---|---|---|
| Owner | Dropdown, optional | All owners, Own, or one client |
| Up to | Date, optional | Position on that date |

#### 4. Buttons and Actions
| Action | Result |
|---|---|
| Change a filter | Tiles are calculated again |
| Double click a tile | Stock Movement History opens with that place |
| Point at Stock Value (Own) | A note explains what is counted |

#### 5. Step-by-Step Workflow
**What you are trying to do:** read the position of stock today, or on an earlier date.

**Before you start:** nothing to type. The figures come from entries already saved.

1. Open **Inventory > Stock Summary**. Each tile shows a name, a quantity and its unit.
2. **Owner** (optional). "All owners" adds our stock and clients' stock. Choose "Own" to see only our property, or
   a client name to answer "what of theirs do we hold?".
3. **Up to** (optional date). Empty means now. A date counts only movements on or before that day, for example the
   position at month end.
4. Double click a tile. **Stock Movement History** opens, limited to that place, so you can see which entries made
   the figure.

**Buttons:** there is no Save, Add or Delete. The screen only reads.

**How the tiles are calculated** [S]
- A tile is the sum of movements at its place.
- *Ready Beams* shows two numbers: how many beams, and their total length in meters.
- *Beams on Looms* is the meters of warp not yet woven.
- Processing tiles (Grey at Processors, Printed, Packed, Fents) appear only when the Processing feature is on.
- Packed goods are counted by unit; separate tiles appear for packs, cartons and bales when there are any.
- *Waste* has one total tile and one tile for each waste source that has stock.
- *Stock Value (Own)* appears only to a user who may see cost. It is own yarn at its lot rate plus own cloth whose
  cost is known. When some stock has no cost yet, the tile says **(yarn only)**. Read it as a minimum, not as the
  full value.

**Practical example** [R]: before the test entries the screen showed Tana 38 Pounds, Bana 295 Pounds, 1 ready beam, grey
cloth 500 m, waste 22.98 Pounds. After the Inventory entries of this chapter set, including opening stock, it showed
Tana 258 Pounds, Bana 278 Pounds, 2 ready beams, grey cloth 476 m, waste 27.98 Pounds.

**After saving:** nothing is saved.

**If something is unusual:** a negative tile is coloured red [S]; open its movements to find the cause.

#### 6. Business Logic
Read only. `stock.summary()` adds `stock_movement_live` rows by place. Cancelled and refused entries are not
counted.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Tile quantity | Sum of live movements at the place, after Owner and Up to filters |
| Stock Value (Own) | Own yarn at lot rate + own cloth with known cost |
| Negative tile | Shown red |

#### 8. Data Flow
| Step | What happens |
|---|---|
| 1. Open or filter | `SummaryPage` calls `stock.summary()` |
| 2. Read | Local SQLite view `stock_movement_live` only |
| 3. Show | Tiles are drawn; nothing is written or uploaded |

#### 9. Technical Mapping
`ui/pages/stock_page.py` (`SummaryPage`), `services/inventory/stock.py` (`summary`, `_stock_value`,
`_cloth_value`), filters in `services/inventory/filters.py`. Read locally; no server function. Permission
`inventory.stock_summary`. Full table: `Technical_Mapping.md`.

#### 10. Module Dependencies
Depends on every entry that moves stock. A wrong figure is corrected in the source entry, or by Stock Adjustment,
never here. Changing how an entry posts movements changes these tiles.

#### 11. Error Handling
A role without the view right cannot open the screen. A user without cost rights does not get the value tile.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| No stock at a place | Zero or no tile | [S] |
| Some cost unknown | Value tile says yarn only | [S] |
| Date in the past | Only movements up to that date | [S] |

#### 13. Testing Scenarios
`tests/test_inventory.py` and `tests/test_inventory_pages.py` passed with the other Inventory test files (96 passed,
27-12-2026) [R].

#### 14. Known Issues
None specific to this screen. The tiles are widely spaced on a 1366-pixel screen [U].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new stock place | Tiles, Movement History `PLACES`, adjustment places |
| Cost rules | Value tile and who may see it |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** The screen for Manager, Accountant and Viewer; the processing-off layout; speed with large data.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
