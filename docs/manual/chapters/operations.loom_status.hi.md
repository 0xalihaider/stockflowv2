#### 1. Business Purpose (maqsad)
Har loom ek nazar mein dikhata hai aur record karta hai ke loom kab band hua, repair par gaya ya dobara chala.

##### Asal zindagi mein maqsad
Supervisor ko ek nazar mein dekhna hota hai kaunse looms chal rahe hain, kaunse khare hain aur kyun. Har rukawat
waqt aur wajah ke saath likhne se downtime napa ja sakta hai.

#### 2. UI Overview (screen ka taaruf)
Loom tiles ka board, buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, aur
history ke sath status form.

![Board](screenshots/loom_status_data.png)

##### Board
Har loom ki ek tile us ke beam aur state ke saath; status buttons chuni hui tile par chalte hain; form aur history
board ke saath.

#### 3. Field-by-Field Explanation (har field)
| Field | Rules |
|---|---|
| Date | Sahi date |
| Time | HH:MM |
| Loom | Zaroori |
| State | Running, Stopped, Repair |
| Stop Reason | List se; Running par nahi |
| Notes | Text |

##### Dhyan wale fields
**Time** woh waqt hai jab badlao asal mein hua, HH:MM mein. Downtime isi se napa jata hai. **Stop Reason** Stopped
aur Repair ke liye zaroori hai, Running ke liye istemal nahi hota.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Button | Asar |
|---|---|
| Stopped / Repair / Running | Chune loom ke liye us state ke saath status form |
| Beam Transfer | Loom ka transfer form |
| Bana Issue to Loom | Weft issue form |
| Save | Status record save |
| Cancel entry | Downtime hisaab se nikalta hai; record rehta hai |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Loom tile chunen, Stopped, Repair ya Running dabayen, date, time aur reason dekhen, Save. Beam Transfer aur Bana Issue
chune hue loom ka form kholte hain.

##### Walk-through [R]
1. Loom tile par click. 2. **Repair** dabayein. 3. Date check, 09:30 likhein, "Power cut" chunein. 4. **Save**
(LS-0001).
5. Theek hone par **Running**, waqt likhein, Save: ab downtime minutes pakke ho gaye.

#### 6. Business Logic (kaam ke rules)
Stock ya paisa post nahi hota. Downtime Stopped ya Repair record se us loom ke agle record tak ginti hai. Repair wale
loom par beam nahi charh sakta (load ya transfer).

Runtime [R]: Repair record LS-0001, time 09:30, reason Power cut ke sath save hua.

#### 7. Calculations and Validations (hisaab aur checks)
| Hisaab ya check | Rule |
|---|---|
| Downtime | Stopped ya Repair record se loom ke agle record tak; tab tak "still open" |
| Time format | `time: enter the time as HH:MM` |
| State | Running, Stopped ya Repair |
| Reason | Running na ho to Stop Reason list se |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `loom_state` | `private.doc_loom_state` `supabase/migrations/20270136000000_loom_status_form.sql:29` | koi nahi: sirf `document` row save hoti hai |

Sirf `document` row aur upload queue. Na stock, na paisa, na earnings.

#### 9. Technical Mapping (code se taluq)
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `loom_state` | Date | `date` | - | Confirmed from source |
| `loom_state` | Time | `time` | - | Confirmed from source |
| `loom_state` | Loom | `loom_id` | - | Confirmed from source |
| `loom_state` | Status | `state` | - | Confirmed from source |
| `loom_state` | Reason (not for Running) | `stop_reason` | - | Confirmed from source |
| `loom_state` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Looms, loads, stop reasons leta hai. Beam Loading, Beam Transfer, production warnings, downtime report par asar.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| Stopped/Repair bina reason [S] | `stop_reason must be one of ...` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Loom Repair mein | Us par load aur transfer refuse; production entry warning | [S] |
| Loom Stopped | Beam phir bhi load ho sakta hai | [S] |
| Purane build ka record bina time ya reason | Sync Conflicts mein | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Repair mark karke beam load (refuse); Running mark karke downtime minutes dekhen; khuli entry "still open" dikhaye.

#### 14. Known Issues (maloom masail)
Bohat looms aur do beams ke saath board tiles aankh se check nahi hui; history paged nahi (project status file).

#### 15. Change-Impact Analysis (badlao ka asar)
State ke naam beam rules, weaving checks aur server mein use hote hain; nayi state teeno mein jorni hogi.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Zyada loom aur do beam ke sath tile layout; history paging (project status ke mutabiq nahi hai); server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Repair record, ghalat time [R] |
| Bare scale par board layout, server | Verify nahi hua |
| Fully Verified | **Nahi** |
