#### 1. Business purpose
A lot is bought as warp (Tana) or weft (Bana). Sometimes a factory must use some of it for the other purpose. This
entry moves the weight between the two stores and keeps the lot's identity and owner.

#### 2. Screens [U]
![Yarn Use Change](screenshots/inv_yarn_use_change.png)
![Saved entry](screenshots/inv_yarn_use_change_entry.png)
![Detail View](screenshots/inv_yarn_use_change_detail.png)
![Dropdown](screenshots/inv_yarn_use_change_dropdown.png)

#### 3. Step-by-step workflow
**What you are trying to do:** make some yarn of a lot available to the other store.

**Before you start:** the lot number, the weight and the reason.

1. **Date.**
2. **Lot** — choose the lot.
3. **Move to** — Tana store or Bana store. The "from" store is the other one, so it is not asked.
4. **Quantity (Pounds)** — not more than the lot has in the "from" store.
5. **Reason** — required, because warp and weft yarn are not always interchangeable.
6. **Save.**

**After saving:** number YU-001; two movements: minus in the old store, plus in the new one. The lot can now be
chosen wherever the new store's lots are used (for example, a Bana lot moved to Tana can be sent to sizing) [S].
The *Use Change* column of Yarn Stock shows the net effect on the two stores together.

**Practical example** [R]: move 20 Pounds of B-032 to Tana, "Short of warp" → Bana store −20, Tana store +20.

**Exceptions** [R]
- *"change_reason: required"*
- *"Pounds: only 295.00 Pounds of this lot are in the Bana store"*

**Edit or cancel:** open the entry; give a reason; Save, or Cancel entry. Cancel of an unused move was accepted
[R]. When the moved yarn was already used, the app is expected to refuse [NV].

**Add line:** none; one lot per entry.

#### 4. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Lot | Dropdown | Required |
| Move to | Dropdown | Default Tana store |
| Quantity (Pounds) | Manual | Above 0, not above the "from" store |
| Reason | Manual | Required |

#### 5. Buttons and actions
Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
Owner and owner party are taken from the lot, so client yarn stays the client's. The entry also marks the lot as
usable in the new store (`used_as`).

#### 7. Dependencies and change impact
Yarn Stock, Sizing Input, Daily Production, Bana Issue, Waste reuse, Stock Adjustment.

#### 8. Errors and exceptions
See section 3.

#### 9. Technical mapping
`SPECS["use_change"]`, `UseChangePage`; `services/ops/than_tools.py` (`UseChange`); server
`private.doc_use_change`. Permission `inventory.yarn_use_change`.

#### 10. Testing
`tests/test_ops_inventory.py` passed [R].

#### 11. Findings
None.

#### 12. Needs Verification [NV]
Cancel after the moved yarn was used; client lot; server upload.
