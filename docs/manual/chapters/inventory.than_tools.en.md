#### 1. Business Purpose
After doffing, a than may need a new grade, may have to be cut into pieces, or may be so damaged that it becomes a
fent (rag). Than Tools records this so that stock, grade and history stay true.

##### When to use it, before you start and common mistakes

- **When to use it:** A than must be split, graded again or marked as fent.
- **Before you start:** The whole than is in grey stock.
- **Example (DEMO DATA):** A than of 100 m is split into 60 m and 40 m.

Common mistakes:

- Splitting without counting the cut loss. The parts and the loss must add up to the than.

#### 2. UI Overview
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Field-by-Field Explanation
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

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Than | Filled by the app, can be changed | Date | Date of the entry |
| **Tool** | Than | Yes | Choose from the list: Regrade, Split, Mark as Fent / Rag | Regrade, split or mark as fent |
| **Than** | Than | Yes | Choose from the list | Than in stock |
| **New Grade (regrade)** | Than | No | Choose from the list: A, B, Rag, Fent | Grade after re-inspection |
| **Cut Loss (split)** | Than | No | Number | Meters lost in cutting |
| **Reason** | Than | Yes | Text | Why |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Piece Meters (split)** | Number | Meters on the than |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Add line, Remove line, Save, New, Cancel entry, list tools [U].

#### 5. Step-by-Step Workflow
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

#### 6. Business Logic
One stock movement source type per tool: `regrade` or `split` (fent posts as `regrade`, so History shows
"Regrade" for a fent [R]). A split piece has no weaver shares of its own, so a later regrade of a piece changes no
earnings.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Split sum | Pieces + cut loss = meters in stock |
| Piece cost | Than cost per meter × piece meters |
| Regrade pay | New grade pay − old grade pay, at doffing date rates |
| Checks | `choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `than_tool` | `private.doc_than_tool` `supabase/migrations/20270167000000_than_tools.sql:93` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

#### 9. Technical Mapping
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `than_tool` | Date | `date` | - | Confirmed from source |
| `than_tool` | Tool | `tool` | - | Confirmed from source |
| `than_tool` | Than | `than_id` | - | Confirmed from source |
| `than_tool` | New Grade (regrade) | `new_grade` | `than.g`, `than.g` | Confirmed from source |
| `than_tool` | Cut Loss (split) | `cut_loss` | - | Confirmed from source |
| `than_tool` | Reason | `tool_reason` | - | Confirmed from source |
| `than_tool` | Piece Meters (split) (line) | `meters` | `than.meters` | Confirmed from source |

#### 10. Module Dependencies
Doffing (makes thans), Contract pay, Cloth Stock, Processing, Sales. Once a piece is used elsewhere, the split is
locked.

#### 11. Error Handling
See section 5.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Than partly sent out | Only meters still in stock are acted on | [S] |
| Regrade of a split piece | No earnings change: it has no shares | [S] |
| Piece used later | Split cannot be cancelled | [R] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
None open. The old than of a split now shows status **Split**, and a fent shows **Marked fent** [R].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| Piece numbering | Labels, sales pickers, history |
| Grade pay rules | Contract Rate Card, Worker Ledger |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Earning amounts on regrade with contract pay, on screen; printing labels for pieces; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
