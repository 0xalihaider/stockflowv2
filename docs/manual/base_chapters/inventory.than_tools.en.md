#### 1. Business purpose
After doffing, a than may need a new grade, may have to be cut into pieces, or may be so damaged that it becomes a
fent (rag). Than Tools records this so that stock, grade and history stay true.

#### 2. Screens [U]
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Step-by-step workflow
**What you are trying to do:** change one than that is in our grey cloth stock.

**Before you start:** the than number, the reason, and for a split the measured length of each piece and the
length lost in cutting.

1. **Date** — not before the than was made.
2. **Tool** — Regrade, Split, or Mark as Fent / Rag.
3. **Than** — the list offers thans in stock. A than already sent out cannot be changed.
4. **Reason** — required for every tool, because the grade and length affect the price.

**Regrade**
5. **New Grade** — different from the present grade.
6. **Save.** The meters go out of the old grade and into the new grade. If contract pay is on, and you may see pay,
   the difference between the two grade rates is added to or taken from each weaver's earnings, at the rates of the
   doffing date [S].

**Split**
5. Press **Add line** once for each piece and type its meters in *Piece Meters (split)*. **Remove line** takes a
   wrong row out. The total under the grid adds the rows.
6. **Cut Loss** — meters destroyed by cutting; 0 if none.
7. Pieces + cut loss must equal the than's meters exactly.
8. **Save.** The old than goes out; new thans are created, named *TH-0007-1*, *TH-0007-2*, with the same quality,
   grade, loom, beam and doffing date. Cost per meter is carried to each piece.

**Mark as Fent / Rag**
5. **Save.** All remaining meters leave grey cloth and become a fent lot *TH-0008-F* with grade "Fent".

**Saved data:** entry number TT-001 and so on. New pieces appear in Cloth Stock and can be processed, sold or
adjusted.

**Practical examples** [R]:
- Regrade TH-0006 (100 m) from A to B, "Reed mark" → −100 A, +100 B.
- Split TH-0007 (100 m) into 60 and 38 with cut loss 2, "Hole" → −100, +60, +38. The 2 m leave stock.
- Fent TH-0008 → grey cloth −100, fents +100.

**Exceptions** [R]
- *"pieces: pieces and cut loss must add up to 100.00 m"*
- *"pieces: a split makes two or more pieces"*
- *"new_grade: is the grade it already has"*
- *"than_id: TH-0001 is not in stock"*
- Cancelling a split whose piece was used later: *"cannot change: already used by TT-004"*. Cancel the later entry
  first.

Cancelling a regrade and a fent that were not used was accepted [R].

#### 4. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | Not before the than |
| Tool | Dropdown | Default Regrade |
| Than | Dropdown | Required, in stock |
| New Grade (regrade) | Dropdown (grade list) | Required for Regrade |
| Cut Loss (split) | Manual | Default 0 |
| Reason | Manual | Required |
| Piece Meters (split) | Grid | Two or more, each above 0 |

Shown, not typed: Meters, Grade Before.

#### 5. Buttons and actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
One stock movement source type per tool: `regrade` or `split` (fent posts as `regrade`, so History shows
"Regrade" for a fent [R]). A split piece has no weaver shares of its own, so a later regrade of a piece changes no
earnings.

#### 7. Dependencies and change impact
Doffing (makes thans), Contract pay, Cloth Stock, Processing, Sales. Once a piece is used elsewhere, the split is
locked.

#### 8. Errors and exceptions
See section 3.

#### 9. Technical mapping
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 11. Findings
None open. The old than of a split now shows status **Split**, and a fent shows **Marked fent** [R].

#### 12. Needs Verification [NV]
Earning amounts on regrade with contract pay, on screen; printing labels for pieces; server upload.
