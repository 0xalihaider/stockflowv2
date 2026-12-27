#### 1. Business Purpose (maqsad)
Doffing ke baad than ko naya grade chahiye ho sakta hai, tukron mein katna par sakta hai, ya itna kharab ho ke
fent (rag) ban jaye. Than Tools yeh record karta hai taake stock, grade aur history sahi rahein.

#### 2. UI Overview (screen ka taaruf)
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | Than se pehle nahi |
| Tool | Dropdown | Default Regrade |
| Than | Dropdown | Required, stock mein |
| New Grade (regrade) | Dropdown (grade list) | Regrade par required |
| Cut Loss (split) | Manual | Default 0 |
| Reason | Manual | Required |
| Piece Meters (split) | Grid | Do ya zyada, har ek 0 se upar |

Sirf dikhaye jate hain: Meters, Grade Before.

#### 4. Buttons and Actions (buttons aur kaam)
Add line, Remove line, Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** hamare grey cloth stock ke ek than ko badalna.

**Shuru karne se pehle:** than number, wajah, aur split ke liye har tukre ki napi hui lambai aur katne mein zaya
lambai.

1. **Date** — than banne se pehle ki nahi.
2. **Tool** — Regrade, Split, ya Mark as Fent / Rag.
3. **Than** — list stock wale thans dikhati hai. Bahar bheja gaya than nahi badal sakta.
4. **Reason** — har tool ke liye zaroori, kyun ke grade aur lambai price par asar dalte hain.

**Regrade**
5. **New Grade** — maujooda grade se alag.
6. **Save.** Meters purane grade se nikal kar naye mein jate hain. Contract pay on ho aur aap pay dekh sakte hon
   to dono grade rates ka farq har weaver ki earnings mein jura ya ghataya jata hai, doffing date ke rates par [S].

**Split**
5. Har tukre ke liye **Add line** dabayein aur *Piece Meters (split)* mein meters likhein. **Remove line** ghalat
   row hatata hai. Grid ke neeche total jurta hai.
6. **Cut Loss** — katne mein zaya meters; na ho to 0.
7. Tukre + cut loss bilkul than ke meters ke barabar hon.
8. **Save.** Purana than nikalta hai; naye thans bante hain, *TH-0007-1*, *TH-0007-2*, wohi quality, grade, loom,
   beam aur doffing date. Cost per meter har tukre par jati hai.

**Mark as Fent / Rag**
5. **Save.** Saare baqi meters grey cloth se nikal kar fent lot *TH-0008-F* (grade "Fent") ban jate hain.

**Saved data:** entry number TT-001 waghera. Naye tukre Cloth Stock mein aate hain aur process, sell ya adjust ho
sakte hain.

**Amli misalein** [R]:
- TH-0006 (100 m) A se B regrade, "Reed mark" → −100 A, +100 B.
- TH-0007 (100 m) ko 60 aur 38 mein split, cut loss 2, "Hole" → −100, +60, +38. 2 m stock se gaye.
- TH-0008 fent → grey cloth −100, fents +100.

**Exceptions** [R]
- *"pieces: pieces and cut loss must add up to 100.00 m"*
- *"pieces: a split makes two or more pieces"*
- *"new_grade: is the grade it already has"*
- *"than_id: TH-0001 is not in stock"*
- Aisa split cancel karna jis ka tukra baad mein istemal hua: *"cannot change: already used by TT-004"*. Pehle
  baad wali entry cancel karein.

Ghair istemal shuda regrade aur fent ka cancel qabool hua [R].

#### 6. Business Logic (kaam ke rules)
Har tool ka movement source type: `regrade` ya `split` (fent `regrade` ke tor par post hota hai, is liye History
fent ke liye "Regrade" dikhati hai [R]). Split tukre ke apne weaver shares nahi, is liye tukre ka baad mein
regrade earnings nahi badalta.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Split ka jama | Pieces + cut loss = stock ke meters |
| Piece ki cost | Than cost per meter × piece meters |
| Regrade pay | Naye grade ki pay − purane ki, doffing date ke rates par |
| Checks | `choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `than_tool` | `private.doc_than_tool` `supabase/migrations/20270167000000_than_tools.sql:93` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `than_tool` | Date | `date` | - | Confirmed from source |
| `than_tool` | Tool | `tool` | - | Confirmed from source |
| `than_tool` | Than | `than_id` | - | Confirmed from source |
| `than_tool` | New Grade (regrade) | `new_grade` | `than.g`, `than.g` | Confirmed from source |
| `than_tool` | Cut Loss (split) | `cut_loss` | - | Confirmed from source |
| `than_tool` | Reason | `tool_reason` | - | Confirmed from source |
| `than_tool` | Piece Meters (split) (line) | `meters` | `than.meters` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Doffing (thans banata hai), Contract pay, Cloth Stock, Processing, Sales. Tukra kahin istemal ho jaye to split lock
ho jata hai.

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Than ka hissa bahar | Sirf stock mein bache meters par amal | [S] |
| Split piece ka regrade | Earnings nahi badaltin: us ke shares nahi | [S] |
| Piece baad mein istemal | Split cancel nahi hota | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 14. Known Issues (maloom masail)
**F4 [R]:** split ya fent ke purane than ka status Cloth Stock mein "Adjusted out" aata hai.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Piece numbering | Labels, sales pickers, history |
| Grade pay rules | Contract Rate Card, Worker Ledger |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Contract pay ke saath regrade par earning amounts, screen par; tukron ke labels print; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
