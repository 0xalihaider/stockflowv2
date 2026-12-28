### Inventory: the module in one story

The Inventory module answers one question: **what do we have, where is it, and whose is it?**

The app never keeps a "current stock" number that someone can type over. Every entry in Operations, Processing,
Sales or Inventory writes **stock movements**: plus or minus a quantity, at a place, for an owner. A stock screen
is the sum of those movements (rule INV-01). So if a figure looks wrong, **Stock Movement History** shows which
entry made it.

**Places** stock can be: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on looms, Grey cloth, At
processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", or a job work client. Client stock is in our building but is not our property.

#### Two kinds of screens
| Kind | Screens | What they do |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Show figures; change nothing |
| Entries (change stock) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Save, edit and cancel entries |

#### Which entry to use
| You want to | Use |
|---|---|
| Start using the software with the stock you already have | Opening Stock |
| Get rid of waste, or use it again | Waste Disposal |
| Change a than's grade, cut it, or mark it as rag | Than Tools |
| Use warp yarn as weft, or the reverse | Yarn Use Change |
| Correct the book to match a physical count | Stock Adjustment |

#### Who can do what (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| The read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | No access |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | No access | View | No access |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. The Owner may change these. Only the Owner screens were run; the Manager
refusals for Stock Adjustment and Opening Stock were confirmed at runtime [R].

#### Evidence tags
[R] verified by running the app's code on a throw-away database (`tools/docs_inventory.py`); [S] read in source;
[U] seen on screen; [NV] Needs Verification.

#### Findings of this module, in one place
| # | Finding | Effect | Evidence |
|---|---|---|---|
| F1 | Editing a saved Stock Adjustment re-calculates the difference against today's stock (PD-99) | An edit of only the wording can change stock | [R] |
| F2 | Waste sold through Disposal is not in the "Sold Pounds" column | "Sold Pounds" shows 0 and "Received Pounds" is too low by the sold quantity | [R][S] |
| F3 | Opening yarn has no column in Yarn Stock | Balance is right, but the columns do not add up to it | [R][S] |
| F4 | Thans that were processed, split or marked fent show status "Adjusted out" | The status misleads; the meters are right | [R][S] |
| F5 | Where-Is shows a row with no quality and counts waste Pounds under "Sold Awaiting Dispatch" | A total mixes Pounds with meters and pieces | [R][U] |
| F6 | Opening Waste accepts Owner = Client but books the waste as Own | Client waste appears as ours | [R][S] |
| F7 | Opening Stock has two tabs numbered "3." | Cosmetic | [U] |

No application behaviour was changed while documenting.

<!-- module-extension -->

#### Defect register (audit of 27-12-2026)

F1 to F7, P1 and P2 are open. No application code was changed.

##### F1 (PD-99): editing an old Stock Adjustment changes stock

| Item | Detail |
|---|---|
| Defect ID | F1 / PD-99 |
| Module / submodule | Inventory / Stock Adjustment |
| Description | Saving an edit of an old adjustment recalculates the difference against today's stock. |
| Steps to reproduce | 1. Save an adjustment (system 275, counted 273). 2. Add 5 Pounds to the lot by waste reuse. 3. Open the adjustment, change only the reason text, Save. |
| Expected behaviour | Only the wording changes; the difference stays -2. |
| Actual behaviour | System becomes 280, difference -7, balance 273. The later 5 Pounds are removed (they were removed again after the test). |
| Business impact | A harmless text correction can silently change stock. |
| Data integrity impact | High: stock quantity changes without a new count. |
| Potentially affected modules | All stock views, Sizing, Production, sales availability, Stock at Processors |
| Known workaround | Do not edit old adjustments. Create a new adjustment instead, until the issue is investigated and resolved. |
| Technical investigation | `StockAdjustment.build` (`services/ops/inventory.py`) reads the current balance on every save, also on edit, and computes counted - system. The reopened form also shows current figures. |
| Verification status | Reproduced at runtime [R] |
| Business decision required | Yes: should an edit keep the original system quantity, recalculate, or be blocked? |

##### F2: waste sold through Disposal is missing from Sold Pounds

| Item | Detail |
|---|---|
| Defect ID | F2 |
| Module / submodule | Inventory / Waste (Waste Stock) |
| Description | Waste sold with action Sell is not counted in the Sold Pounds column. |
| Steps to reproduce | 1. Have 13.19 Pounds sizing waste. 2. Dispose 11 Pounds by write off, reuse and give away. 3. Sell 1 Pound with action Sell. 4. Open Waste Stock. |
| Expected behaviour | Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19. |
| Actual behaviour | Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19. |
| Business impact | Waste sales and waste received are under-reported. |
| Data integrity impact | Balance is correct; two report columns are wrong. |
| Potentially affected modules | Waste Stock, anyone reconciling waste with Other Sales |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `waste_by_source` (`services/inventory/stock.py`) counts only source `waste_sale`; a sale made by Disposal posts source `sale`, which is in no column. |
| Verification status | Reproduced at runtime [R] and read in source [S] |
| Business decision required | No: the column should include the sale. |

##### F3: opening yarn has no column in Yarn Stock

| Item | Detail |
|---|---|
| Defect ID | F3 |
| Module / submodule | Inventory / Yarn Stock |
| Description | Yarn entered by Opening Stock is in the balance but in no movement column. |
| Steps to reproduce | 1. Enter an opening yarn lot of 200 Pounds. 2. Open Yarn Stock. |
| Expected behaviour | The columns add up to the balance. |
| Actual behaviour | Received 0.00, Balance 200. |
| Business impact | The row cannot be explained from its columns. |
| Data integrity impact | Balance is correct; presentation is incomplete. |
| Potentially affected modules | Yarn Stock and its exports |
| Known workaround | Unresolved. No verified workaround. Stock Movement History does list the opening movement [R]. |
| Technical investigation | `yarn_stock` (`services/inventory/stock.py`) has no column for source `opening`, nor for `sale` (the sale case was not run [NV]). |
| Verification status | Opening case reproduced [R]; sale case source only [S] |
| Business decision required | Yes: which column, or a new one? |

##### F4: processed, split and fent thans show Adjusted out

| Item | Detail |
|---|---|
| Defect ID | F4 |
| Module / submodule | Inventory / Cloth Stock (By Item) |
| Description | A than that left grey stock by processing, split or fent shows status Adjusted out. |
| Steps to reproduce | 1. Send a than for processing and receive it, or split it, or mark it as fent. 2. Open Cloth Stock, By Item. |
| Expected behaviour | A status naming what happened. |
| Actual behaviour | Status Adjusted out although no adjustment was made (TH-0001, TH-0007, TH-0008). |
| Business impact | Staff may think stock was written off by hand. |
| Data integrity impact | Meters are correct; the status is misleading. |
| Potentially affected modules | Cloth Stock, than tracing, exports |
| Known workaround | Unresolved. No verified workaround. The than's movements in Stock Movement History show the real cause [R]. |
| Technical investigation | `than_status` (`services/inventory/stock.py`) returns At processor while a balance is there, then Sold or Delivered; anything else falls back to Adjusted out. |
| Verification status | Reproduced [R] and read in source [S] |
| Business decision required | Yes: what the status names should be. |

##### F5: Where-Is mixes sold waste into cloth

| Item | Detail |
|---|---|
| Defect ID | F5 |
| Module / submodule | Inventory / Cloth Stock (Where-Is) |
| Description | Sold waste awaiting dispatch appears in the cloth table. |
| Steps to reproduce | 1. Sell 1 Pound of waste and do not make the gatepass. 2. Open Cloth Stock, Where-Is. |
| Expected behaviour | Only cloth quantities. |
| Actual behaviour | A row with an empty quality; 1.00 (Pounds) is added to Sold Awaiting Dispatch. |
| Business impact | The total cannot be read as cloth. |
| Data integrity impact | No stored data is wrong; a total mixes units. |
| Potentially affected modules | Where-Is view and exports |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `where_is` (`services/inventory/cloth.py`) includes every movement at the sold-awaiting-dispatch place; waste movements have no quality. |
| Verification status | Reproduced [R], seen on screen [U] |
| Business decision required | Yes: hide waste there, or show it separately? |

##### F6: opening waste of a client is booked as Own

| Item | Detail |
|---|---|
| Defect ID | F6 |
| Module / submodule | Inventory / Opening Stock (Waste) |
| Description | The Waste tab accepts Owner = Client but stores the waste as Own. |
| Steps to reproduce | 1. Opening Stock, Waste tab. 2. Owner Client, choose the client. 3. Save. 4. Look at the waste owner. |
| Expected behaviour | Waste owned by the client, or the choice refused. |
| Actual behaviour | Stored owner is own. |
| Business impact | Client property is shown as ours and could be sold. |
| Data integrity impact | High: wrong owner on a stock movement. |
| Potentially affected modules | Waste Stock, Disposal, Stock Summary, job work reconciliation |
| Known workaround | Unresolved. No verified workaround. |
| Technical investigation | `OpeningWaste.rows` (`services/ops/opening.py`) sets owner own and calls `p.movement` without an owner. |
| Verification status | Reproduced [R] and read in source [S] |
| Business decision required | Yes: allow client opening waste, or remove the choice? |

##### F7: two Opening Stock tabs are numbered 3

| Item | Detail |
|---|---|
| Defect ID | F7 |
| Module / submodule | Inventory / Opening Stock |
| Description | Grey Cloth and Printed, Packed, Fents are both numbered 3. |
| Steps to reproduce | Open Opening Stock and read the tab names. |
| Expected behaviour | Each tab has its own number. |
| Actual behaviour | Two tabs start with 3. |
| Business impact | Minor confusion in training. |
| Data integrity impact | None. |
| Potentially affected modules | Opening Stock screen |
| Known workaround | Unresolved. No verified workaround. Use the tab name, not the number. |
| Technical investigation | Tab labels in `ui/pages/operations.py` both start with 3. |
| Verification status | Seen on screen [U] and in source [S] |
| Business decision required | No. |

**Defect P1: internal ID shown instead of a processed lot number**

| Item | Detail |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot number, for example PL-0001. |
| Steps to reproduce | 1. Stock Adjustment: Stock Place Printed, choose a lot, enter a counted quantity and reason, save. 2. Click the entry. |
| Affected views | Stock Adjustment Detail View of a printed, packed or fent lot: Summary. |
| User impact | The user cannot read which lot was adjusted. No readable lot number row was found. Print / PDF: not checked. |
| Technical cause | `services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`). |
| Source evidence | `_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in `migrations/0055_opening_stock.sql`. |
| Database relationship | The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to `processed_lot.id`; the number is `processed_lot.lot_no`. |
| Code change required | Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file was changed. The line-tab key names would remain. |
| Verification status | [R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S] |

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Opening Stock: save opening yarn or beams. 2. Cancel the entry. 3. Open it again, Effects tab. |
| Affected views | Cancelled Opening Yarn and Opening Beams Detail Views: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |
