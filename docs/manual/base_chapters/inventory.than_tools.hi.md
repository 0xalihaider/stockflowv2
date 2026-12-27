#### 1. Business purpose
Doffing ke baad than ko naya grade chahiye ho sakta hai, tukron mein katna par sakta hai, ya itna kharab ho ke
fent (rag) ban jaye. Than Tools yeh record karta hai taake stock, grade aur history sahi rahein.

#### 2. Screens [U]
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Step-by-step workflow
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

#### 4. Fields [S]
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

#### 5. Buttons aur actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
Har tool ka movement source type: `regrade` ya `split` (fent `regrade` ke tor par post hota hai, is liye History
fent ke liye "Regrade" dikhati hai [R]). Split tukre ke apne weaver shares nahi, is liye tukre ka baad mein
regrade earnings nahi badalta.

#### 7. Dependencies aur change impact
Doffing (thans banata hai), Contract pay, Cloth Stock, Processing, Sales. Tukra kahin istemal ho jaye to split lock
ho jata hai.

#### 8. Errors aur exceptions
Section 3 dekhein.

#### 9. Technical mapping
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 11. Findings
**F4 [R]:** split ya fent ke purane than ka status Cloth Stock mein "Adjusted out" aata hai.

#### 12. Needs Verification [NV]
Contract pay ke saath regrade par earning amounts, screen par; tukron ke labels print; server upload.
