**Evidence tags used in this module:** [R] run on a throw-away database (`tools/docs_scenarios.py`), [S] read in
source code, [U] seen on screen, [NV] Needs Verification.

#### Module overview
Operations records the factory floor: yarn comes in, goes to sizing, returns as beams, is loaded on looms, woven,
and doffed as cloth rolls (thans).

```mermaid
flowchart LR
  BE[Bora Entry] --> SI[Sizing Input] --> SO[Sizing Output] --> BL[Beam Loading] --> DP[Daily Production] --> DF[Doffing]
  BE --> YR[Yarn Purchase Return]
  DBR[Direct Beam Receipt] --> BL
  BL --> BF[Beam Finished]
  LS[Loom Status Board] -.repair blocks.-> BL
  JW[Job Work Orders] -.client yarn.-> BE
```

#### How every Operations save works [S]
Source: `services/ops/service.py`, `DocumentService.save`.

1. A new form gets a fixed `post_id`, so pressing Save twice stores one entry.
2. Role permission and feature switch are checked. Hidden or view-only fields are cleaned (`Locks`).
3. The entry type's `build` method validates and calculates.
4. One SQLite transaction writes `document`, stock (`stock_movement`), money (`ledger_line`, `bill`,
   `bill_allocation`, `cash_line`), the upload queue (`outbox`) and the audit log.
5. Stock may not go below zero (cloth on a loom may overrun).
6. With warnings, nothing is stored until the user answers **Save anyway?** with Yes.
7. Upload calls server function `sf_save_document`, which dispatches to `private.doc_<type>`.

**Edit** reverses the old postings and posts new ones; **Reason for change** is required. **Cancel entry** reverses
and keeps the record. Both are refused if a later entry uses this one [R], if it is already cancelled, or if the server
refused it (settle it in Sync Conflicts first). A Manager may edit their own entry of today when the setting
`manager_edit_own_same_day` is on.

#### Common error messages [S]
| Message | Meaning | What to do |
|---|---|---|
| `<field>: required` | A mandatory value is blank | Fill it |
| `<field> must be above 0` / `0 or more` | Zero or negative number | Correct the number |
| `<field>: not found` / `is not active` | Master record missing or deactivated | Pick an active one |
| `changed by <user> at <time>; reload and try again` | A newer version was saved | Reopen the entry |
| `this would leave less than nothing in <place>` | Stock would go negative | Check quantities and earlier entries |
| `cannot change: already used by <numbers>` | Later entries depend on it | Cancel those first |

<!-- module-extension -->

#### Submodules of this module
| Submodule | Purpose | Gets from | Gives to |
|---|---|---|---|
| Bora Entry | Receive yarn bags into stock | Parties, Job Work Orders | Yarn Stock, payables |
| Yarn Purchase Return | Send yarn back to the supplier | Bora Entry | Yarn Stock, ledger |
| Sizing Input | Send warp yarn to sizing | Yarn Stock | Sizing Output |
| Sizing Output | Receive beams, wastage and bill | Sizing Input | Beam Stock, Waste, payables |
| Direct Beam Receipt | Bought or client beams | Parties, Quality | Beam Stock, payables |
| Beam Loading | Load, move, feed and finish beams | Beam Stock | Production, Doffing |
| Daily Production | Meters, weft and stops per shift | Beam Loading | Efficiency, wages |
| Doffing | Cut cloth off as thans | Beam Loading | Cloth Stock, wages |
| Loom Status Board | Running, stopped, repair | Looms | Downtime, load checks |
| Job Work Orders | Client weaving orders | Parties, Quality | Bora, Sizing, delivery |

#### Who can do what (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Applies to every submenu of this module (`domain/permissions.py`) [S]. The Owner may change these. Only the Owner screens were run [R].

#### Defect register (27-12-2026)

Open defects. No application code was changed.

##### bora_entry

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Bora Entry: save a lot. 2. Cancel the entry with a reason. 3. Open it again, Effects tab. |
| Affected views | Cancelled Bora Entry Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

![P2](screenshots/bora_entry_cancelled_effects.png)

##### sizing_output

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Sizing Output: receive beams and save. 2. Cancel the entry before a beam is used. 3. Effects tab. |
| Affected views | Cancelled Sizing Output Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |

##### direct_beam_receipt

**Defect P2: a cancelled entry's Effects tab shows internal IDs**

| Item | Detail |
|---|---|
| Actual behaviour | After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID. |
| Expected outcome (wanted result, not a confirmed business rule) | The lot or beam number, as before the cancel. |
| Steps to reproduce | 1. Direct Beam Receipt: save a beam. 2. Cancel the entry before the beam is used. 3. Effects tab. |
| Affected views | Cancelled Direct Beam Receipt Detail View: Effects. |
| User impact | The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected. |
| Technical cause | The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` returns the ID. |
| Source evidence | `_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel. |
| Code change required | Yes, in the display. No fix was tried. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. Other entry types: not tested. [S] |
