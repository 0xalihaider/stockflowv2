#### 1. Business purpose
When a physical count differs from the book, the Owner corrects the book and records why.

#### 2. Screens [U]
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Step-by-step workflow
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

#### 4. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | According to the place |
| Counted Quantity | Manual | Must differ from system |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 5. Buttons and actions
Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
System quantity is the balance of exactly that item at that place for its owner. The owner of the item is kept.

#### 7. Dependencies and change impact
All stock views, sales availability, processor statements (place At processor).

#### 8. Errors and exceptions
See section 3.

#### 9. Technical mapping
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` passed [R]. `tests/test_bug13_processor_adjustment.py` and
`tests/test_closed_issue_adjustment.py` cover At processor adjustments and passed on 29-12-2026 [R].

#### 11. Findings
**F1 [R]**, recorded as open question PD-99. The program now warns before it saves such an edit, but it still calculates the
difference against today's stock. Whether an edit should keep the original difference is a business decision. [NV]

#### 12. Needs Verification [NV]
At processor, printed, packed, fents and waste adjustments on screen; server behaviour on the same edit; server
upload.
