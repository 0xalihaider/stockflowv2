#### 1. Business maqsad
Har loom ek nazar mein dikhata hai aur record karta hai ke loom kab band hua, repair par gaya ya dobara chala.

#### 2. Screen [U]
Loom tiles ka board, buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, aur
history ke sath status form.

![Board](screenshots/loom_status_data.png)

#### 3. Fields [S]
| Field | Rules |
|---|---|
| Date | Sahi date |
| Time | HH:MM |
| Loom | Zaroori |
| State | Running, Stopped, Repair |
| Stop Reason | List se; Running par nahi |
| Notes | Text |

#### 4. Workflow
Loom tile chunen, Stopped, Repair ya Running dabayen, date, time aur reason dekhen, Save. Beam Transfer aur Bana Issue
chune hue loom ka form kholte hain.

#### 5. Add line
Line grid nahi. [S]

#### 6. Business logic [S]
Stock ya paisa post nahi hota. Downtime Stopped ya Repair record se us loom ke agle record tak ginti hai. Repair wale
loom par beam nahi charh sakta (load ya transfer).

Runtime [R]: Repair record LS-0001, time 09:30, reason Power cut ke sath save hua.

#### 7. Technical mapping
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

#### 8. Dependencies
Looms, loads, stop reasons leta hai. Beam Loading, Beam Transfer, production warnings, downtime report par asar.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| Stopped/Repair bina reason [S] | `stop_reason must be one of ...` |

#### 10. Change ka asar
State ke naam beam rules, weaving checks aur server mein use hote hain; nayi state teeno mein jorni hogi.

#### 11. Test cases
Repair mark karke beam load (refuse); Running mark karke downtime minutes dekhen; khuli entry "still open" dikhaye.

#### 12. Needs Verification [NV]
Zyada loom aur do beam ke sath tile layout; history paging (project status ke mutabiq nahi hai); server upload.
