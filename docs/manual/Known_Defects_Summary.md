# StockFlow known defects

Status on 27-12-2026: **every defect below is open. None has been fixed.** No application behaviour was changed by the
documentation work. Hinglish copy: `Known_Defects_Summary_Hinglish.md`.

Evidence tags: **[R]** run on a throwaway local database, **[S]** read in source code, **[U]** seen on screen,
**[NV]** not verified. **None of these cases was run against the server.** "Workaround: none verified" means no way
round the defect has been tested.

## Index

| ID | Short description | Module | Status | Waiting for |
|---|---|---|---|---|
| P1 | Internal ID shown instead of a processed lot number | Processing, Inventory, Sales | Known Defect | Developer |
| P2 | Cancelled entry's Effects tab shows internal IDs | Operations, Inventory | Known Defect | Developer |
| PD-98 | Same supplier invoice saved twice without warning | Operations | Known Defect | Pending Client Approval |
| PD-99 (F1) | Editing an old Stock Adjustment changes stock | Inventory | Known Defect | Pending Client Approval |
| F2 | Sold waste missing from Sold lbs | Inventory | Known Defect | Developer |
| F3 | Opening yarn in no movement column | Inventory | Known Defect | Pending Client Approval |
| F4 | Processed, split and fent thans show Adjusted out | Inventory | Known Defect | Pending Client Approval |
| F5 | Sold waste appears in the cloth Where-Is view | Inventory | Known Defect | Pending Client Approval |
| F6 | Client's opening waste stored as Own | Inventory | Known Defect | Pending Client Approval |
| F7 | Two Opening Stock tabs numbered 3 | Inventory | Known Defect | Developer |

## P1: internal ID shown instead of a processed lot number

| Item | Detail |
|---|---|
| Affected screens | Unpack / Re-process (Detail View: Summary, Lines), In-house Packing (Lines), Stock Adjustment of printed, packed or fent lots (Summary). Similar codes on Sales Invoice and Dispatch Gatepass lines. |
| Description | A long internal ID appears where the lot number should be. |
| Steps to reproduce | 1. Unpack / Re-process: open a packed lot and save. 2. Click the entry in the list. 3. Read Summary and Lines. |
| Technical evidence | `_NAMED` in `services/detail_service.py` has no `processed_lot`, so `_name` returns the ID. Line tabs also print the stored key (`packed_lot_id`). [R] [S] |
| Business impact | The user cannot tell from those places which lot it was. Stored data is correct. |
| Workaround | On Unpack the Summary also has a 'Lot no' row. No verified workaround elsewhere. |
| Status | Open. Print and PDF not checked. Cause on the Sales screens not investigated. |
| Developer action | Add the lot name in the display. Tried in memory only: Unpack, In-house Packing and Stock Adjustment cleared; hidden-field rules not tested. |

## P2: cancelled entry's Effects tab shows internal IDs

| Item | Detail |
|---|---|
| Affected screens | Cancelled Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams (Detail View: Effects) |
| Description | The Item column of Stock movements shows internal IDs after the entry is cancelled. |
| Steps to reproduce | 1. Save a Bora Entry. 2. Cancel it with a reason. 3. Open it again, Effects tab. |
| Technical evidence | The number is looked up in views (`yarn_lot`, `beam`) that no longer return cancelled lots or beams. [R] [S] |
| Business impact | The history of a cancelled entry cannot be read by lot or beam number. No effect on stock figures was seen. |
| Workaround | None verified. |
| Status | Open. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. 19 entry types were never made in the check. |
| Developer action | Fix the display lookup, then check the entry types not tried. |

## PD-98: same supplier invoice saved twice without warning

| Item | Detail |
|---|---|
| Affected screens | Operations: Bora Entry |
| Description | The same supplier and Invoice No saves again with no warning. Rule SYNC-25 asks for a warning on the same supplier bill. |
| Steps to reproduce | 1. Save a Bora Entry with Invoice No `INV-77`. 2. Save a second one for the same supplier and number. |
| Technical evidence | BE-0001 and BE-0002 were both created, each with its own bill [R]. `invoice_no` is never searched (`services/ops/purchase.py`, `services/duplicates.py`) [S]. |
| Business impact | A supplier can be paid twice and yarn stock can be overstated. |
| Workaround | Precaution, not tested: search the Bora Entry list and check the supplier's statement before saving. |
| Status | Open. Server behaviour [NV]. |
| Pending decision | Warn, block, or keep accepting (`Client_Business_Decisions.md`, PD-98). |
| Developer action | After the answer: check in the local service and the server function; review entries already duplicated. |

## PD-99 (F1): editing an old Stock Adjustment changes stock

| Item | Detail |
|---|---|
| Affected screens | Inventory: Stock Adjustment |
| Description | Saving an edit works out the difference again from today's stock, even if only the reason text changed. |
| Steps to reproduce | 1. Save an adjustment with difference -2 lbs. 2. Add 5 lbs to the same lot. 3. Edit the adjustment, change only the reason, save. |
| Technical evidence | The difference became -7 lbs [R]. `StockAdjustment.build` reads the current balance on every save [S]. |
| Business impact | A wording correction can silently change stock. |
| Workaround | Precaution: do not edit old adjustments; make a new one. |
| Status | Open. Server behaviour [NV]. |
| Pending decision | Keep the original difference, warn and recalculate, or block editing (PD-99). |
| Developer action | After the answer: local service, screen and server function. |

## F2: sold waste missing from Sold lbs

| Item | Detail |
|---|---|
| Affected screens | Inventory: Waste Stock |
| Description | Waste sold with action Sell is not counted in Sold lbs, and Received lbs is short by the same amount. |
| Steps to reproduce | 1. Have 13.19 lbs sizing waste. 2. Dispose 11 lbs by write off, reuse and give away. 3. Sell 1 lb. 4. Open Waste Stock. |
| Technical evidence | Shows Received 12.19, Sold 0.00, Balance 1.19 [R]. `waste_by_source` counts only source `waste_sale`; Sell posts source `sale` (`services/inventory/stock.py`) [S]. |
| Business impact | Waste sales and waste received are under-reported. The balance is correct. |
| Workaround | None verified. |
| Status | Open |
| Developer action | Include the sale in the stock query. No business decision needed. |

## F3: opening yarn in no movement column

| Item | Detail |
|---|---|
| Affected screens | Inventory: Yarn Stock and its exports |
| Description | Yarn entered through Opening Stock is in Balance lbs but in no movement column. |
| Steps to reproduce | 1. Enter an opening yarn lot of 200 lbs. 2. Open Yarn Stock. |
| Technical evidence | Received 0.00, Balance 200 [R]. `yarn_stock` has no column for source `opening`, nor for `sale` (sale case not run) [S] [NV]. |
| Business impact | The row cannot be explained from its columns. The balance is correct. |
| Workaround | Stock Movement History lists the opening movement [R]. |
| Status | Open |
| Pending decision | Own columns, or counted in existing ones (F3). |
| Developer action | Stock query and column list after the answer. |

## F4: processed, split and fent thans show Adjusted out

| Item | Detail |
|---|---|
| Affected screens | Inventory: Cloth Stock (By Item) |
| Description | A than that came back from processing, was split or was marked fent shows 'Adjusted out'. |
| Steps to reproduce | 1. Send a than for processing and receive it, or split it, or mark it fent. 2. Open Cloth Stock, By Item. |
| Technical evidence | TH-0001, TH-0007, TH-0008 showed it with no adjustment [R]. `than_status` falls back to *Adjusted out* [S]. A than still at a processor shows *At processor* [S]. |
| Business impact | Staff may think stock was written off by hand. Meters are correct. |
| Workaround | The than's movements in Stock Movement History show the real cause [R]. |
| Status | Open |
| Pending decision | The status words (F4). |
| Developer action | Status calculation after the answer. |

## F5: sold waste appears in the cloth Where-Is view

| Item | Detail |
|---|---|
| Affected screens | Inventory: Cloth Stock (Where-Is) and its exports |
| Description | Waste sold but not dispatched appears as a row with no quality; its pounds are added beside meters and pieces. |
| Steps to reproduce | 1. Sell 1 lb of waste and do not make the gatepass. 2. Open Cloth Stock, Where-Is. |
| Technical evidence | 1.00 appeared in Sold Awaiting Dispatch [R] [U]. `where_is` includes every movement at that place (`services/inventory/cloth.py`) [S]. |
| Business impact | The total cannot be read as cloth. Stored data is correct. |
| Workaround | None verified. |
| Status | Open |
| Pending decision | Hide the waste there, or show it separately (F5). |
| Developer action | View query after the answer. |

## F6: client's opening waste stored as Own

| Item | Detail |
|---|---|
| Affected screens | Inventory: Opening Stock (Waste tab); also Waste Stock, Disposal, Stock Summary |
| Description | The tab accepts Owner = Client but stores the waste as Own. |
| Steps to reproduce | 1. Opening Stock, Waste tab. 2. Owner Client, choose the client. 3. Save. 4. Look at the waste owner. |
| Technical evidence | Stored owner was own [R]. `OpeningWaste.rows` posts the movement without the owner (`services/ops/opening.py`) [S]. |
| Business impact | Client property is shown as ours and could be sold. Wrong owner is stored. |
| Workaround | None verified. |
| Status | Open. High impact. |
| Pending decision | Allow client opening waste, or remove the Client choice (F6). |
| Developer action | Fix after the answer; review opening waste already saved. |

## F7: two Opening Stock tabs numbered 3

| Item | Detail |
|---|---|
| Affected screens | Inventory: Opening Stock |
| Description | 'Grey Cloth' and 'Printed, Packed, Fents' are both numbered 3. |
| Steps to reproduce | Open Opening Stock and read the tab names. |
| Technical evidence | Tab labels in `ui/pages/operations.py` [S] [U]. |
| Business impact | Minor confusion in training. No data effect. |
| Workaround | Use the tab name, not the number. |
| Status | Open |
| Developer action | Change the label. No business decision needed. |

## Not counted as defects here

- Unfinished, decided work (PD-40, PD-04) is in `Developer_Verification_Checklist.md`.
- Test failures from the uncommitted weaving checks, and the PDF export test, are in `Documentation_QA_Report.md`.
