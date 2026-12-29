#### 1. Business Purpose
Shows every loom at a glance and records when a loom stops, goes to repair or runs again.

##### Real-world purpose
A supervisor needs to see at once which looms are running, which stand idle and why. Recording each stop with a time
and reason makes downtime measurable.

##### When to use it, before you start and common mistakes

- **When to use it:** A loom stops, goes to repair or runs again.
- **Before you start:** The loom exists in **Masters > Looms**.
- **Example (DEMO DATA):** Loom 7 stops at 10:00 because there is no yarn. At 13:00 you press Running. The downtime is 3 hours.

Common mistakes:

- Not pressing Running later. The stop then keeps counting.

#### 2. UI Overview
A board of loom tiles with buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, and
a status form with its history.

![Board](screenshots/loom_status_data.png)

##### The board
One tile per loom with its beam and state; status buttons act on the selected tile; the form and its history sit with
the board.

#### 3. Field-by-Field Explanation
| Field | Rules |
|---|---|
| Date | A date |
| Time | HH:MM |
| Loom | Required |
| State | Running, Stopped, Repair |
| Stop Reason | From the list; not used for Running |
| Notes | Text |

##### Fields that need care
**Time** is the time the change really happened, typed as HH:MM. Downtime is measured from it. **Stop Reason** is
needed for Stopped and Repair and is ignored for Running.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Loom status | Filled by the app, can be changed | Date | Date of the entry |
| **Time** | Loom status | Yes | Text | Time the status changed |
| **Loom** | Loom status | Yes | Choose from the list | Loom number |
| **Status** | Loom status | Yes | Choose from the list: Stopped, Repair, Running | What the loom is doing now |
| **Reason (not for Running)** | Loom status | Only if not Running | Choose from the list: Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other | Why the loom stopped |
| **Notes** | Loom status | No | Text | Any remark you want to keep |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
No line grid. [S]

| Button | Effect |
|---|---|
| Stopped / Repair / Running | Opens the status form for the selected loom with that state |
| Beam Transfer | Transfer form for the loom |
| Bana Issue to Loom | Weft issue form |
| Save | Stores the status record |
| Cancel entry | Removes it from the downtime calculation; the record is kept |

#### 5. Step-by-Step Workflow
Select a loom tile, press Stopped, Repair or Running, check date, time and reason, Save. Beam Transfer and Bana Issue
open their forms for the selected loom.

##### Walk-through [R]
1. Click the loom tile. 2. Press **Repair**. 3. Check date, type 09:30, choose "Power cut". 4. **Save** (LS-0001).
5. When fixed, press **Running**, type the time, Save: the downtime minutes are now fixed.

#### 6. Business Logic
No stock or money is posted. Downtime runs from a Stopped or Repair record to the loom's next record. A loom in Repair
cannot receive a beam (load or transfer).

Runtime [R]: a Repair record saved as LS-0001 with time 09:30 and reason Power cut.

#### 7. Calculations and Validations
| Calculation or check | Rule |
|---|---|
| Downtime | From a Stopped or Repair record to the loom's next record; "still open" until then |
| Time format | `time: enter the time as HH:MM` |
| State | Must be Running, Stopped or Repair |
| Reason | Must be from the Stop Reason list when not Running |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `loom_state` | `private.doc_loom_state` `supabase/migrations/20270136000000_loom_status_form.sql:29` | none: stores only the `document` row |

Only the `document` row and the upload queue. No stock, money or earnings.

#### 9. Technical Mapping
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `loom_state` | Date | `date` | - | Confirmed from source |
| `loom_state` | Time | `time` | - | Confirmed from source |
| `loom_state` | Loom | `loom_id` | - | Confirmed from source |
| `loom_state` | Status | `state` | - | Confirmed from source |
| `loom_state` | Reason (not for Running) | `stop_reason` | - | Confirmed from source |
| `loom_state` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies
Gets looms, loads, stop reasons. Affects Beam Loading, Beam Transfer, production warnings, downtime report.

#### 11. Error Handling
| Case | Result |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| No reason for Stopped/Repair [S] | `stop_reason must be one of ...` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Loom in Repair | Load and transfer to it are refused; production entry warns | [S] |
| Loom Stopped | Beams can still be loaded | [S] |
| Record from an older build without time or reason | Goes to Sync Conflicts | [S] |

#### 13. Testing Scenarios
Mark Repair then try to load a beam (refused); mark Running and check downtime minutes; open entry shows "still open".

#### 14. Known Issues
Board tiles have not been checked by eye with many looms and two beams; history is not paged (project status file).

#### 15. Change-Impact Analysis
State names are used by beam rules, weaving checks and the server; adding a state needs all three.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Board tile layout with many looms and two beams; history paging (not present per project status); server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Repair record, bad time [R] |
| Board layout at scale, server | Not verified |
| Fully Verified | **No** |
