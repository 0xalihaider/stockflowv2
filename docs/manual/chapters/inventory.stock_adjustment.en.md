#### 1. Business Purpose
When a physical count differs from the book, the Owner corrects the book and records why.

##### When to use it, before you start and common mistakes

- **When to use it:** A real count differs from the program.
- **Before you start:** You are the Owner, or have the right. Count first, and write the count on paper.
- **Example (DEMO DATA):** The program shows 275 Pounds and you count 273. Type 273. The difference is −2.

Common mistakes:

- Typing the difference instead of the counted quantity.
- Editing an old adjustment. Make a new one.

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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Count | Filled by the app, can be changed | Date | Date of the entry |
| **Stock Place** | Count | Yes | Choose from the list: Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, At processor | Store or stage where the stock was counted |
| **Lot** | Count | No | Choose from the list | One batch of yarn from one bill |
| **Than** | Count | No | Choose from the list | Roll of grey cloth |
| **Waste Source** | Count | No | Choose from the list: Sizing, Bana, Beam ends | Kind of waste counted |
| **Printed / Packed / Fent Lot** | Count | No | Choose from the list | Printed, packed or fent lot |
| **Processing Issue** | Count | No | Choose from the list | Issue the cloth is out on |
| **Than / Lot Sent** | Count | No | Choose from the list | Than or lot on that issue |
| **Counted Quantity** | Count | Yes | Number | Quantity found by counting |
| **Reason** | Count | Yes | Text | Why the count differs |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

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
| At processor, cloth was received on the issue later | Edit and cancel are refused: `cannot change: already used by ...; cancel that receipt first` | [R] |
| At processor, the issue is closed | A new adjustment is refused: `... is closed; cancel the receipt that closed it first` | [R] |
| Not the Owner | Refused | [R] |
| Counted equals system | Refused | [R] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` passed [R]. `tests/test_bug13_processor_adjustment.py` and
`tests/test_closed_issue_adjustment.py` cover At processor adjustments and passed on 29-12-2026 [R].

#### 14. Known Issues
**F1 [R]**, recorded as open question PD-99. The program now warns before it saves such an edit, but it still calculates the
difference against today's stock. Whether an edit should keep the original difference is a business decision. [NV]

**Fixed in version 0.2.0 (P1)** [R]: older versions showed an internal ID in the Detail View where the number of a printed,
packed or fent lot belongs. The number is now shown.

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
