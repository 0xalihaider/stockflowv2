#### 1. Business Purpose
A lot is bought as warp (Tana) or weft (Bana). Sometimes a factory must use some of it for the other purpose. This
entry moves the weight between the two stores and keeps the lot's identity and owner.

##### When to use it, before you start and common mistakes

- **When to use it:** Tana yarn will be used as bana, or the other way round.
- **Before you start:** The lot has enough yarn in the store.
- **Example (DEMO DATA):** 50 Pounds of lot T-031 become bana.

Common mistakes:

- Using this to correct a wrong lot number or weight. Edit the Bora Entry, or make a Stock Adjustment.

#### 2. UI Overview
![Yarn Use Change](screenshots/inv_yarn_use_change.png)
![Saved entry](screenshots/inv_yarn_use_change_entry.png)
![Detail View](screenshots/inv_yarn_use_change_detail.png)
![Dropdown](screenshots/inv_yarn_use_change_dropdown.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Lot | Dropdown | Required |
| Move to | Dropdown | Default Tana store |
| Quantity (Pounds) | Manual | Above 0, not above the "from" store |
| Reason | Manual | Required |

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Change of use | Filled by the app, can be changed | Date | Date of the entry |
| **Lot** | Change of use | Yes | Choose from the list | Yarn lot |
| **Move to** | Change of use | Yes | Choose from the list: Tana store, Bana store | Store it goes to |
| **Quantity (Pounds)** | Change of use | Yes | Number | Weight moved |
| **Reason** | Change of use | Yes | Text | Why |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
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

#### 6. Business Logic
Owner and owner party are taken from the lot, so client yarn stays the client's. The entry also marks the lot as
usable in the new store (`used_as`).

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Limit | Not above the lot's balance in the from store |
| From store | Always the other one than Move to |
| Checks | `change_reason: required`; `lbs: only <n> lbs of this lot are in the <use> store` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `use_change` | `private.doc_use_change` `supabase/migrations/20270167000000_than_tools.sql:54` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["use_change"]`, `UseChangePage`; `services/ops/than_tools.py` (`UseChange`); server
`private.doc_use_change`. Permission `inventory.yarn_use_change`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `use_change` | Date | `date` | - | Confirmed from source |
| `use_change` | Lot | `lot_id` | - | Confirmed from source |
| `use_change` | Move to | `to_use` | - | Confirmed from source |
| `use_change` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `use_change` | Reason | `change_reason` | - | Confirmed from source |

#### 10. Module Dependencies
Yarn Stock, Sizing Input, Daily Production, Bana Issue, Waste reuse, Stock Adjustment.

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Client lot | Stays the client's | [S] |
| Moved yarn already used | Cancel expected to be refused | [NV] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py` passed [R].

#### 14. Known Issues
None.

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| Lot use rules (`used_as`) | Sizing lot list, bana lot list, waste reuse, adjustment |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Cancel after the moved yarn was used; client lot; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
