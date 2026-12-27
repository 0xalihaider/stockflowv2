#### 1. Business purpose
Shows every loom at a glance and records when a loom stops, goes to repair or runs again.

#### 2. Screen [U]
A board of loom tiles with buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, and
a status form with its history.

![Board](screenshots/loom_status_data.png)

#### 3. Fields [S]
| Field | Rules |
|---|---|
| Date | A date |
| Time | HH:MM |
| Loom | Required |
| State | Running, Stopped, Repair |
| Stop Reason | From the list; not used for Running |
| Notes | Text |

#### 4. Workflow
Select a loom tile, press Stopped, Repair or Running, check date, time and reason, Save. Beam Transfer and Bana Issue
open their forms for the selected loom.

#### 5. Add line
No line grid. [S]

#### 6. Business logic [S]
No stock or money is posted. Downtime runs from a Stopped or Repair record to the loom's next record. A loom in Repair
cannot receive a beam (load or transfer).

Runtime [R]: a Repair record saved as LS-0001 with time 09:30 and reason Power cut.

#### 7. Technical mapping
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

#### 8. Dependencies
Gets looms, loads, stop reasons. Affects Beam Loading, Beam Transfer, production warnings, downtime report.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| No reason for Stopped/Repair [S] | `stop_reason must be one of ...` |

#### 10. Change impact
State names are used by beam rules, weaving checks and the server; adding a state needs all three.

#### 11. Test cases
Mark Repair then try to load a beam (refused); mark Running and check downtime minutes; open entry shows "still open".

#### 12. Needs Verification [NV]
Board tile layout with many looms and two beams; history paging (not present per project status); server upload.
