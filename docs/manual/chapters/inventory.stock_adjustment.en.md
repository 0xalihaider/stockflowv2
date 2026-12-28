#### 1. Business Purpose
When a physical count differs from the book, the Owner corrects the book and records why.

#### 2. UI Overview
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | According to the place |
| Counted Quantity | Manual | Must differ from system |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 4. Buttons and Actions
Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
**What you are trying to do:** make the book equal to what you counted, without hiding the difference.

**Before you start:** count or weigh the item. Know the reason. Make sure all entries of the day are saved first,
or the difference will include them.

1. **Date.**
2. **Stock Place** — Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, or At processor. The form
   then asks only for the item of that place:

| Place | Item asked |
|---|---|
| Tana or Bana store | Lot |
| Grey cloth | Than |
| Waste | Waste Source (Sizing, Bana, Beam ends) |
| Printed, Packed, Fents | Printed / Packed / Fent Lot |
| At processor | Processing Issue, and the Than / Lot Sent |

3. **Counted Quantity** — what you found. Type the total, **not** the difference.
4. The form shows **System Quantity** and **Difference** = counted − system. Check them before saving.
5. **Reason** — required.
6. **Save.** Number ADJ-001. One movement of the difference is written. For waste shortage, the oldest waste is
   reduced first.

**After saving:** every stock view includes the difference; Movement History shows source "Adjustment". No money,
bill or ledger entry is made [S].

**Practical examples** [R]
- Bana lot B-032, system 275, counted 273, "Year-end count" → difference −2.
- Than TH-0009, system 100 m, counted 98, "Re-measured" → difference −2 m.

**Exceptions** [R]
- *"adjust_reason: required"*
- *"counted: is the same as the system quantity; nothing to adjust"*
- *"lot_id: is not a lot of this store"*
- Manager: *"Your role cannot add Stock Adjustment"*

**Edit: read this first (F1).** Opening a saved adjustment shows System Quantity and Difference calculated against
**today's** stock, not the values saved. Saving the edit posts the new difference. Example [R]: ADJ-001 was saved
with difference −2. Later 5 Pounds were reused into the lot. Editing only the wording of the reason saved
system 280, difference −7, and the balance went to 273: the later 5 Pounds were removed by the edit. To correct an old
count, make a **new** adjustment instead of editing.

**Cancel** reverses the adjustment; accepted at runtime [R].

#### 6. Business Logic
System quantity is the balance of exactly that item at that place for its owner. The owner of the item is kept.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Difference | Counted − system quantity |
| System quantity | Balance of that item, place and owner, calculated at save time |
| Waste shortage | Taken from the oldest waste first |
| Checks | `adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `stock_adjustment` | `private.doc_stock_adjustment` `supabase/migrations/20270168000000_adjust_places.sql:10` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `stock_adjustment` | Date | `date` | - | Confirmed from source |
| `stock_adjustment` | Stock Place | `place` | - | Confirmed from source |
| `stock_adjustment` | Lot | `lot_id` | - | Confirmed from source |
| `stock_adjustment` | Than | `than_id` | - | Confirmed from source |
| `stock_adjustment` | Waste Source | `waste_source` | - | Confirmed from source |
| `stock_adjustment` | Printed / Packed / Fent Lot | `processed_lot_id` | - | Confirmed from source |
| `stock_adjustment` | Processing Issue | `issue_id` | - | Confirmed from source |
| `stock_adjustment` | Than / Lot Sent | `item_id` | - | Confirmed from source |
| `stock_adjustment` | Counted Quantity | `counted` | - | Confirmed from source |
| `stock_adjustment` | Reason | `adjust_reason` | - | Confirmed from source |

#### 10. Module Dependencies
All stock views, sales availability, processor statements (place At processor).

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Editing an old entry | Difference is recalculated against today (F1, PD-99) | [R] |
| Not the Owner | Refused | [R] |
| Counted equals system | Refused | [R] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` passed [R]. No test covers an edit after
later movements.

#### 14. Known Issues
**F1 [R]**, recorded as open question PD-99. Whether an edit should keep the original difference is a business
decision. [NV]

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

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new stock place | Place list, system-quantity filters, server function |
| Edit behaviour | Needs a business decision first (PD-99) |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** At processor, printed, packed, fents and waste adjustments on screen; server behaviour on the same edit; server
upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
