# PRD v2 → v3 delta

Made 21 December 2026 from [StockFlow-PRD-v3.md](StockFlow-PRD-v3.md) (PDF wins), the archived [v2](archive/StockFlow-PRD-v2.md), the [High-Level Field Guide v2.0](StockFlow-FieldGuide-v2.md), the root rule files, `OPEN_QUESTIONS.md`, `docs/plan/ROADMAP.md` and the code as of commit `9856a56` (branch `phase-3-6`). This file lists differences only. It decides nothing. Contradictions are listed in section D and are **not** resolved here.

**How to read the tables**

- **v3 §**: v3 renumbered the Parts (Operations is Part 6, Processing 7, Inventory 8, Sales 9, Finance 10, Payroll 11, Masters 12, Reports 13, Admin 14, Formulas 16, Corner cases 17, Integrity 18, Open questions 20). Inside a Part, v3 keeps the menu numbers (2.x Operations, 3.x Processing, 4.x Inventory, 5.x Sales, 6.x Finance, 7.x Payroll, 8.x Masters, 10.x Admin). So "P6 §2.1" means PRD v3 Part 6, section 2.1. **v2 §** is given as "v2 P5 §2.1". "—" = not in v2.
- **Rule IDs** are from the root rule files as they stand today (they still describe v2). "no rule" = the rule files have nothing for it yet.
- **Code**: paths under `src/stockflow/`. `loc NNNN` = `src/stockflow/infrastructure/db/migrations/NNNN_*.sql`. `srv YYYYMMDD` = `supabase/migrations/YYYYMMDD000000_*.sql`. Migrations are append-only (CLAUDE.md rule 10): every "extend" that touches a released migration means a **new** migration, never an edit.
- **DONE steps**: roadmap steps already DONE whose code or tests the item touches. TODO steps that v3 re-scopes are named in the Action column or in section E.
- **Action**: **keep** (built or planned behaviour already matches v3) · **extend** (built or planned, v3 adds or changes something) · **retire behind a switch** (v3 drops it; per the owner's flexibility rule it stays reachable and its saved data stays readable) · **new** (nothing built or planned).

---

## A. Itemised delta

### A1. Structure and platform rules (Parts 3, 4)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Menu tree: 10 modules. **Processing** (3) and **Workers and Payroll** (7) added; **Gate** module removed (gatepass moves into Sales); Employees move from Masters to Payroll; Finance loses Staff Salaries, Weaver Wages, Advances; many sub-menus renamed or added (see A3 to A11) | P3 §3.1, §3.2 (v2 P3 §3.1, §3.2) | PERM-01, PERM-12 | `domain/menu.py`; `ui/main_window.py`; role_permission seed rows per sub-menu in srv 20261218, srv 20261219; `tests/test_ui_smoke.py` (expects 9 modules) | P0-01, P1-01, P1-02, P1-13 | extend |
| 2 | Four books: **Worker Ledger (khata)** added beside stock, party ledger, cash and bank. Balance = Σ earned − Σ advances − Σ paid − Σ deductions; positive = we owe the worker. One Save may write all four | P3 §3.4 (v2 P3 §3.4 "three engines") | BR-01, FIN-44 | `services/posting.py` (Posting writes three books), `services/books.py`; no worker table | P3-08 | new (book) + extend (posting helper, server posting srv 20270107) |
| 3 | Suggested code folders: one package per feature that registers screens, fields, stock places and postings with a core; the core never imports feature code | P3 §3.3, P4 §4.3 "How switches are built" (v2 P3 §3.3) | none | current layout `domain/ services/ ui/` (ADR-0001, ADR-0003) | — | extend (needs an ADR on a feature registry; folder names are only "suggested") |
| 4 | **Detail View**: every row of every list opens a read-only view with tabs Summary, Lines, Effects, Linked entries, Attachments, History; Prev/Next within the filtered list; red CANCELLED band; follows Field Visibility; works offline with "last synced"; "viewed by" logged for sensitive screens (setting) | P4 §4.1 (—) | BR-06, BR-09, INV-09, PERM-01 | `ui/main_window.py` `_open_source` (opens the source entry), `ui/pages/document_page.py` | P6-10 | new |
| 5 | **Field Visibility**: each field Editable / View only / Hidden per role, with per-user exceptions; hidden fields still calculated; required fields need a default to be hidden; totals that reveal a hidden value are hidden too; enforced in the database | P4 §4.2; P14 §10.3 (v2 only hid cost, profit and salary columns by flag) | PERM-01, PERM-02, PERM-09, PERM-E3, BR-52, FIN-42, FIN-56 | setting `cost_fields` (`domain/settings.py`) and server strip in srv 20270112 (`cost_privacy`); separate pay-rate table loc 0018 / srv 20270110 | P5-44, P1-07, P4-08 to P4-10 | new (P5-44 `cost_fields` becomes one input to it: extend) |
| 6 | **Feature Control**: 16 switches (Waste tracking, Dispatch Gatepass, Processing, In-house Packing, Job work, Direct Beam Receipt, Contract pay, Attendance, Daily Production entry, Pick counter, Than weight/GSM, Cheques, Credit limits, Month lock, Minimum wage check, Multi-unit packed goods), each with a defined off-behaviour and a "can it be turned off while records are open" check; parent/child dependency; Owner only; audited | P4 §4.3; P14 §10.4 (—) | BR-14 (settings), no rule for switches | none (settings exist: `domain/settings.py`, srv 20270102) | — | new |
| 7 | **Field Help ⓘ** on every field, column header, filter, card and setting; F1 opens an English + Urdu pop-up (RTL, Nastaliq); Owner edits, versioned, reset to default; works offline; tooltip = first English sentence; build fails if any field lacks English or Urdu text | P4 §4.4; P14 §10.5; P12 §8.2; P19 (—) | no rule | shared form widgets `ui/` (P3-12) | P3-12 | new |
| 8 | Common list behaviour on every list: search, date range, filters, column chooser, sort, totals row, Excel and PDF export, print, row → Detail View, paged loading | P4 §4.5 (v2: reports only, P11) | BR-90, INV-09 | `ui/pages/stock_page.py`, `ui/pages/payables.py`, `ui/pages/master_page.py`, `ui/pages/parties.py` | P6-02 to P6-12, P8-02, P4-04 | extend |
| 9 | Entries never deleted; an edit or cancel that would break a later entry is blocked and names it | P4 §4.6 (v2 P12 §9.2) | BR-06, BR-07, INV-E3 | `services/ops/service.py` (PD-38 default) | P5-05 and every edit/cancel step to P6-21 | keep |
| 10 | Approval requests: large expense (6.8), large advance (7.5), processor over-receipt (3.2), credit override (5.1) go to an Owner queue on the dashboard; approve or reject with reason, audited | P14 §10.2 "Approvals"; CC-71 (v2: large expense only, P8 §5.8) | FIN-16, PERM-07 | the existing `approval` tables (loc 0007, srv 20261231) are for entries of inactive authors (P2-16), not these | P2-16 (different purpose) | new |
| 11 | Per-user language: labels English / Urdu / both, help order English-first or Urdu-first | P4 §4.4 rule 3; P14 §10.1, §10.8 (—) | no rule | none | — | new |

### A2. Dashboard (Part 5; v2 Part 4)

All dashboard steps (P10-01 to P10-09) are TODO, so nothing built changes; the plan does.

| # | Item | v3 § (v2 §) | Rule IDs | Built code | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 12 | Cards follow Field Visibility and Feature Control; money cards "V (setting)" also for Manager | P5; P14 §10.2 (v2 P4: Manager V) | PERM-12, PD-08 | none | — | extend (P10-07) |
| 13 | Sales This Month split Grey / Printed / Packed | P5 (v2 P4) | — | none | — | extend (P10-03) |
| 14 | Expenses This Month = expenses + salaries + **contract earnings**; needs view_salaries | P5 (v2 P4: + wages) | PD-08, FIN-42 | none | — | extend (P10-09) |
| 15 | Meters This Month = Σ **doffed** meters (v2: Σ Daily Production meters) | P5 (v2 P4) | FIN-51 | none | — | extend (P10-03) |
| 16 | New cards: Cloth Where-Is, At Processor Too Long (15 days), Owed to Workers, Advances Outstanding, Awaiting Dispatch, Integrity Alerts (Owner) | P5 (—) | no rule | none | — | new |
| 17 | "Pending Sales" (thans > 30 days) becomes Unsold Stock > 30 days **per stage** | P5 (v2 P4) | — | none | — | extend (P10-04) |
| 18 | v2 cards **Today's Gatepasses** and **Pending Exits** are gone from the card table; the v2 who-owes-us / we-owe lists with Pay / Receive buttons are not mentioned | P5 (v2 P4) | BR-73 | none | — | retire behind a switch (P10-05, P10-06; see D-16) |

### A3. Operations (Part 6; v2 Part 5)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 19 | **No Operations screen creates a gatepass.** Vehicle No and Driver stay as plain fields and print on the entry's challan | P6 intro, §2.1, §2.3, §2.4; P9 §5.2 "What no longer has a gatepass" (v2 P5 §2.1–2.3, P9) | BR-22, BR-23, BR-24, BR-70, BR-72, INV-08 | `services/ops/purchase.py` (BoraEntry `gatepass_in`), `services/ops/sizing.py` (SizingInput `gatepass_out` returnable, SizingOutput `gatepass_in`), `services/gatepass.py`, `services/posting.py` `p.gatepass`, `services/ops/queries.py` `gatepass_status`, `services/ops/service.py` (series `seen`), `ui/pages/operations.py`; loc 0014, 0016, 0019; srv 20270106, 20270107, 20270111 | P3-07, P5-01 to P5-03, P5-08 to P5-10, P5-12 to P5-14 | retire behind a switch (stop creating; old gatepass rows stay readable) |
| 20 | Bora Entry: **Bill lbs** (Bags × lbs per bag) and **Weighed lbs** (default = Bill lbs); stock added at Weighed lbs; Short/Excess = Weighed − Bill (F-36); warn when the difference is above the Settings tolerance (1%) | P6 §2.1; CC-01 (v2 P5 §2.1 single Total lbs) | BR-20, BR-21, INV-07, FIN-01, F-11, F-12 | `services/ops/purchase.py` BoraEntry; `domain/formulas.py` `bora_total_lbs`, `bora_amount`; new setting | P5-02, P5-03, P3-11 | extend |
| 21 | Bora Entry: lot cost per lb = bill amount ÷ weighed lbs when the weights differ | P6 §2.1 After Submit 1 (v2: rate per lb) | INV-R1, FIN-52 | `services/ops/purchase.py`; `services/inventory/stock.py` (value at lot rate) | P5-02, P6-01, P6-03 | extend |
| 22 | Bora Entry: tick "Claim from supplier" → **debit note** for Short lbs × rate (ledger Debit to supplier); debit notes show as negative lines in Payables and as a Party Ledger type | P6 §2.1 After Submit 5; P10 §6.1, §6.5 (—) | FIN-04, FIN-18 | none | — | new |
| 23 | Bora Entry: Driver Name **/ Phone**; block "Owner = Own and Rate = 0"; Job Work Order field (PD-25) and Paid Now needing payment permission (PD-07) unchanged | P6 §2.1 (v2 P5 §2.1) | BR-20, FIN-11 | `services/ops/purchase.py` | P5-02, P5-06, P5-41 | keep (phone field: extend) |
| 24 | **Yarn Purchase Return** (YR-): against a Bora Entry and lot; −lbs from store; Return Amount = lbs × lot rate (F-37) as ledger Debit; reduces the bill; if the bill is paid, becomes a supplier advance or is refunded via Receive Payment; blocked for client yarn | P6 §2.2; CC-02 (—) | FIN-07, INV-05 | none | — | new |
| 25 | Sizing Input accepts **several lots** of the same count and owner; beams link to all of them | P6 §2.3; CC-04 (v2 P5 §2.2 one lot) | BR-23, INV-R2 | `services/ops/sizing.py` SizingInput (single `lot_id`); loc 0019 `sizing_order` view; srv 20270111 | P5-08, P5-09, P5-10 | extend |
| 26 | Sizing Input prints a **Sizing Challan**; status Open / Partly received / Closed | P6 §2.3 (v2: returnable gatepass) | BR-72 | `services/ops/sizing.py` | P5-09 | extend (print) |
| 27 | Sizing Output: explicit **Close Sizing Input?** checkbox (default ticked when all ordered beams are in); wastage only at close; wastage to Waste (sizing) **or automatic write-off** when Waste tracking is off; warn when an order is open more than 15 days (Settings) | P6 §2.4; CC-05, CC-06 (v2 P5 §2.3) | BR-24, F-08, INV-R2 | `services/ops/sizing.py` SizingOutput; `ui/pages/sizing_output.py` | P5-13, P5-14, P5-16 | extend |
| 28 | **Direct Beam Receipt** (DB-, switch): beams from a job-work client **or bought ready** (from a supplier or sizing unit); bought beams create a supplier bill; optional Job Work Order | P6 §2.5; CC-07 (v2: none; PD-15) | BR-30 | `services/ops/sizing.py` ClientBeams (client only, numbered in the SO- series, PD-36), client beams tab in `ui/pages/operations.py` | P5-42 | extend |
| 29 | Beam Loading: **Fitter (Knotter)** earns per beam when on contract; **Weaver(s) by shift** recorded for the doffing split | P6 §2.6 (v2 P5 §2.4 one Fitter, no weavers) | BR-25 | `services/ops/weaving.py` BeamLoading; `ui/pages/operations.py` BeamLoadingPage | P5-18, P5-19 | extend |
| 30 | **Beam Transfer** (button): partly woven beam moves to another loom; records from/to loom, meters left, reason; no stock leaves On loom | P6 §2.6; CC-09 (—) | BR-25 | none | — | new |
| 31 | **Beam Finished**: unwoven tana is **beam-end yarn** (F-50) and the user chooses **Waste** or a **reusable "BE-yarn" lot** in the Tana store (v2: always Waste); bana reconciliation for the beam runs at the same moment; block while thans woven on it are not doffed (a last-than doffing is prompted) | P6 §2.6; CC-10, CC-11 (v2 P5 §2.4) | BR-26, INV-R3, INV-R4, INV-R6 | `services/ops/weaving.py` BeamFinish, `bana_waste_due` | P5-21, P5-27 | extend |
| 32 | Double-beam looms: a loom carries one beam, two only if marked double-beam | P6 §2.6 Checks; P12 §8.3 (—) | BR-84 | loom table loc 0018, srv 20270110; `services/masters.py` | P4-11 to P4-13, P5-18 | extend |
| 33 | Daily Production becomes a **switch**. Bana issued moves from Bana store to a new place **On loom (bana)** and becomes cloth at doffing or waste at Beam Finished (v2: bana left the store for good at the entry) | P6 §2.7; P4 §4.3; P8 §4.1 "Bana on Looms" (v2 P5 §2.5) | BR-27, INV-05, INV-R3 | `services/ops/weaving.py` Production (posts −bana_store only); place CHECK in loc 0011 and srv 20270103 has no bana-on-loom place | P5-22 to P5-24, P3-03 | extend |
| 34 | Daily Production **no longer pays** anyone: "Picks for Pay" becomes "Picks" (for conversion bills only); the weaver is kept only to split a than between shifts | P6 §2.7 (v2 P5 §2.5 → Weaver Wages) | FIN-43, F-19, F-20 | `services/ops/weaving.py` | P5-23 | retire behind a switch (production-based pay stays possible: Settings "Contract earning event", Part 20 Q11) |
| 35 | Bana over-use warning is no longer a Daily Production check; it is judged per beam at **Beam Finished** against the 5% alert, using **doffed** meters × F-04 (v2: production meters) | P6 §2.6, §2.7 Checks; P14 §10.8; F-18 (v2 P5 §2.5 Checks) | BR-27, F-18, PD-01 | `services/ops/weaving.py` (over-use check in Production.save, ~lines 216–227); `domain/formulas.py` `bana_wastage_pct` | P5-25 | extend (move the check; keep the per-beam scope) |
| 36 | Bana wastage is posted at Beam Finished (CC-11 "fixes PD-06"); the per-entry and at-doffing options are not in v3 | P6 §2.6; CC-11 (v2 open) | INV-R6, PD-06 | setting `bana_wastage_posting` (`domain/settings.py`), `services/ops/weaving.py` | P5-27 | keep default `beam_finished`; the other two values: retire behind a switch |
| 37 | **Bana Issue to Loom** simple form (date, loom, lot, lbs) when Daily Production is off; efficiency then not calculated | P6 §2.7; P4 §4.3 (—) | INV-05 | none | — | new |
| 38 | Doffing: Grade list adds **Fent** (A / B / Rag / Fent) | P6 §2.8 (v2 P5 §2.6 A/B/Rag) | BR-28 | `services/ops/weaving.py` `GRADES`; `ui/pages/operations.py` DoffingPage | P5-30, P5-31 | extend (grades become the Lists master, row 104) |
| 39 | Doffing: a than that crosses a beam change links to **both** beams; tana used split by meters | P6 §2.8; CC-14 (v2: one beam) | BR-28, INV-R4, INV-R8 | `services/ops/weaving.py` Doffing; loc 0019 `than` view | P5-30 | extend |
| 40 | Doffing creates **contract earnings**: rows per contract worker on the loom; share by shift meters since the last doff (default), Equal or Manual %; Earning = Than Meters × Share × Rate (F-38, F-39); block a missing rate; block shares not totalling 100%; Doffing date = earning date | P6 §2.8; P11 §7.4 (—) | no rule (FIN-43 is the v2 pick-wage rule) | none | — | new |
| 41 | Doffing: edit, cancel or regrade **after its earning was paid** writes an **earning adjustment** in the Worker Ledger; the payment is untouched | P6 §2.8; CC-17, CC-20 (—) | BR-06 | `services/ops/service.py` (edit/cancel by reversal) | P5-32 | extend |
| 42 | Doffing: Than Cost is **provisional** (meters × latest cost per meter) and becomes **final at month lock** | P6 §2.8; P10 §6.9 Lock Month (v2 P5 §2.6; PD-04) | FIN-55 | `services/ops/weaving.py` (empty until the Cost Sheet exists) | P5-30 | extend (P8-59 already plans the copy at lock) |
| 43 | Doffing: warn if Meters > beam's expected cloth left + 3% (Owner may confirm); Weight and GSM under the "Than weight / GSM check" switch | P6 §2.8; CC-16 (v2: GSM warning only) | BR-28 | `services/ops/weaving.py` | P5-30 | extend |
| 44 | Doffing: bana for the than moves from On loom (bana) into the cloth | P6 §2.8 After Submit (—) | INV-R3 | `services/ops/weaving.py` | P5-30 | extend |
| 45 | Loom Status Board: weavers per shift and **cloth on loom since last doff**; tile opens the loom's Detail View; Stopped/Repair recorded on a **Loom Status form** (date, time, status, reason) with start and end for downtime | P6 §2.9; CC-21 (v2 P5 §2.7) | BR-29 | `services/ops/queries.py` `loom_board`, `ui/pages/loom_board.py`, `services/ops/weaving.py` LoomState | P5-34 to P5-36 | extend |
| 46 | Job Work Orders: switch; basis adds **per meter** (besides per pick per meter / per yard); **Processing by us allowed?** checkbox; **Client Yarn Return** form (lot, lbs, vehicle, reason); order cannot be Closed until Yarn Still Held = 0 | P6 §2.10 (v2 P5 §2.8; PD-37) | BR-30, INV-R7, F-35 | `services/ops/weaving.py` JobOrder, `services/ops/queries.py` `job_reconciliation` | P5-37 to P5-41, P5-43 | extend (return form: new) |

### A4. Processing (Part 7; new module, switch)

Nothing is built. The rule files have no processing rules and `INVENTORY_RULES.md` has no processing places.

| # | Item | v3 § | Rule IDs | Built code | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 47 | Stages and stock places: Grey → **At processor (party)** → **Printed** → **At packer** → **Packed**; plus **Fents** and a **process loss** movement; grey may go straight to packing | P7 §7.0 | no rule | place and `source_type` CHECKs in loc 0011 / srv 20270103 allow only tana_store, bana_store, at_sizing, beams_ready, on_loom, grey_cloth, waste | P3-03 | new (needs a new local and server migration) |
| 48 | Identity: printed lots **PL-**, packed lots **PK-** (cartons / bales inside); every processed lot links back to its thans or lots | P7 §7.0 | BR-09 | none | — | new |
| 49 | Process Types master drives input/output stage, unit, allowed loss %, normal days, charge basis, bill per issue or receipt (Printing 6% per meter received; Packing 1% per piece) | P7 §7.0; P12 §8.4 | no rule | none | — | new |
| 50 | **Send for Processing** (PI-): thans or printed lots out of their stage to At processor; Design, Colour way, Output spec; Cost Sent (hidden without view_costs_profit); Expected back date; prints a Processing Challan; client cloth only if the order allows it | P7 §3.1; CC-30, CC-31, CC-35 | BR-05, INV-04 | none | — | new |
| 51 | **Receive from Processing** (PR-P-): four buckets (good, rejected, returned unprocessed, fents) + loss at close (F-44, F-45); over-receipt up to 3% warns, above needs Owner approval; claim loss above allowance by debit note; processor bill per issue (default) or per receipt; processed lot cost F-46 | P7 §3.2; CC-23 to CC-29 | no rule | none | — | new |
| 52 | **In-house Packing** (IP-, switch): one entry; pieces, fents, loss; packing material cost; packers earn per piece (rate card) | P7 §3.3; CC-32, CC-36 | no rule | none | — | new |
| 53 | **Unpack / Re-process / Repack** | P7 §3.4; CC-34 | no rule | none | — | new |
| 54 | **Stock at Processors and Reconciliation**; printable Processor Statement; rule Sent = Good + Rejected + Returned + Fents + Loss + Still at processor | P7 §3.5; P18; CC-37 | no rule | none | — | new |

### A5. Inventory (Part 8; v2 Part 6)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 55 | Stock Summary cards added: Bana on Looms, Grey at Processors, Printed, Printed at Packers, Packed (pieces), Fents, Sold Awaiting Dispatch; Waste by type; formulas now include purchase returns, use changes, regrade/split | P8 §4.1 (v2 P6 §3.1) | BR-40, INV-R1, INV-R3, INV-R5, INV-R6 | `services/inventory/stock.py` `summary`; `ui/pages/stock_page.py` SummaryPage | P6-01, P6-02 | extend |
| 56 | Stock Value (Own) = Σ quantity × unit cost **at every place** | P8 §4.1 (v2 P6 §3.1; PD-40) | INV-09, FIN-56 | `services/inventory/stock.py` (yarn only, marked Partial) | P6-01 | extend |
| 57 | Yarn Stock columns add Purchase return and Use change | P8 §4.2 (v2 P6 §3.2) | INV-R1 | `services/inventory/stock.py` `yarn_stock` | P6-03, P6-04 | extend |
| 58 | Beam Stock adds **Source** (Sizing Output / Direct Receipt) | P8 §4.3 (v2 P6 §3.3) | INV-R4 | `services/inventory/stock.py` `beam_stock` | P6-05, P6-06 | extend |
| 59 | **Grey Cloth Stock → Cloth Stock** with tabs Grey / Printed / Packed / Fents (by quality/design and by item) and a **Where-Is** tab; item statuses add At processor, Sold awaiting dispatch, Dispatched | P8 §4.4 (v2 P6 §3.4) | INV-R5, INV-R8 | `services/inventory/stock.py` `grey_cloth_by_quality`, `grey_cloth_by_than`; `ui/pages/stock_page.py` StockTabs | P6-07, P6-08 | extend |
| 60 | Waste types: Sizing waste, Bana waste, Beam-end yarn, Loom sweep (jhoot), Processing loss (non-physical), Cloth cut / rag, each with a default action (v2: sizing, bana, beam ends) | P8 §4.5; P12 §8.7 (v2 P6 §3.5) | INV-R6 | `waste_source` CHECK (`sizing`, `bana`, `beam_ends`) in loc 0011 / srv 20270103; `services/inventory/stock.py` `waste_by_source` | P6-11, P6-12 | extend |
| 61 | **Waste Sale (WS-) is replaced by Waste Disposal (WD-)** with actions Sell · Reuse · Give away · Write off · Return to client; Sell creates an **Other Sale** (5.6) that leaves on a Dispatch Gatepass; client waste only returned or written off | P8 §4.5; P9 §5.6; CC-49 (v2 P6 §3.5) | BR-42, INV-R6, FIN-E1, FIN-53 | `services/ops/inventory.py` WasteSale (WS-, auto gatepass out, Paid Now); srv 20270113 (`doc_waste_sale`); prefix `waste_sale` in `domain/settings.py`; `tests/test_ops_inventory.py`, `tests/test_inventory_pages.py` | P6-13 to P6-17 | retire behind a switch (saved WS- documents stay readable and cancellable); Waste Disposal: new |
| 62 | **Waste tracking switch off**: wastage still calculated, then written off automatically with reason "Waste tracking off" (one Disposal per source entry) | P8 §4.5; P4 §4.3 (—) | INV-R6 | none | — | new |
| 63 | **Than Tools**: Regrade (reason; earning adjustment if rates differ by grade), Split (TH-0501-1, -2; meters add up, cut loss typed), Mark as Fent / Rag | P8 §4.6; CC-17, CC-18, CC-19 (—) | INV-R8 | none | — | new |
| 64 | **Yarn Use Change** (Tana ↔ Bana), lot keeps cost and history | P8 §4.7; CC-03 (—) | INV-R1 | none | — | new |
| 65 | Stock Adjustment places extended: Printed, Packed, Fents, At processor (after agreeing a statement) | P8 §4.8 (v2 P6 §3.6: Tana, Bana, Grey, Waste) | BR-41, INV-06, PERM-08 | `services/ops/inventory.py` StockAdjustment; `ui/pages/operations.py` StockAdjustmentPage; srv 20270113 | P6-18 to P6-21 | extend |
| 66 | **Opening Stock (go-live) wizard**, Owner only, re-openable until the first month is locked: 1 yarn lots, 2 beams (ready and on loom with meters left), 3 cloth by stage incl. cloth at processors as open issues, 4 waste by type, 5 party openings and open bills/invoices with dates, 6 cash and bank openings, 7 worker opening balances | P8 §4.9; CC-64, CC-65 (v2: none; PD-22, PD-41) | INV-01, BR-12, BR-81, BR-87 | none (P6-22 is TODO; party opening balance exists in `services/party_service.py`, account opening in `services/masters.py`) | P4-03, P4-18 | extend (P6-22 scope grows from "yarn, beams, cloth, waste, advances") |
| 67 | Movement History sources added: Purchase Return, Beam Receipt, Beam Transfer, Beam Finish, Bana Issue, Process Issue, Process Receipt, In-house Packing, Unpack, Regrade, Split, Use Change, Dispatch, Waste Disposal, Opening | P8 §4.10 (v2 P6 §3.7) | INV-02, INV-03 | `source_type` CHECK in loc 0011 / srv 20270103; `services/inventory/stock.py` `movements` | P6-09, P6-10 | extend |

### A6. Sales and the gatepass (Part 9; v2 Parts 7 and 9)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 68 | Sales Invoice lines have a **Sale Type** (Grey / Printed / Packed / Fent); items are thans, printed lots or rolls, packed lots or cartons, fent lots; part lots allowed; unit per type; rate defaults from the quality's or design's standard rate for that type | P9 §5.1; CC-39 (v2 P7 §4.1 grey thans only) | BR-50, BR-51, F-22 | none (P7-01 to P7-11 TODO) | — | extend (re-scope P7-01 to P7-11) |
| 69 | Invoice saves stock to **Sold, awaiting dispatch** (still counted, not sellable); **no gatepass at save**; Dispatch Status (Not / Partly / Dispatched) and Dispatch Method (Later on gatepass / Buyer collects now) | P9 §5.1; CC-40, CC-44 (v2: −grey and gatepass out at save) | BR-51, INV-05, INV-R5, F-49 | none | — | new |
| 70 | Invoice adds Delivery Address and **Other Charges**; Invoice Total = Σ Amount − Discount + Freight + Other | P9 §5.1; F-22 (v2: − Discount + Freight) | F-22 | `domain/formulas.py` `invoice_total` | P3-11 | extend |
| 71 | Cost of Goods = Σ **item cost** (not meters × cost per meter); Gross Profit = Total − Cost | P9 §5.1 (v2 P7 §4.1) | BR-52, FIN-56 | none | — | extend (P7-05) |
| 72 | Credit check unchanged but under the "Credit limits" switch; party overdue-days value wins over Settings | P9 §5.1; CC-50 (v2 P7 §4.1) | FIN-30 to FIN-35, PERM-07 | none | — | keep (P7-04, P7-08) |
| 73 | **Dispatch Gatepass** (GP-, switch) is the only gatepass: one vehicle may carry several invoices (also Job Work Deliveries and Other Sales), one invoice may go in several vehicles; Vehicle No required; Driver CNIC; Transporter and Bilty/LR No; Packages; Loaded By; Checked By; Left Gate with time; photo; cancel returns items to awaiting dispatch (after Left Gate only the Owner, with reason); Pending Exits until Left Gate; switch off → dispatched at invoice save | P9 §5.2; CC-41 to CC-43, CC-48 (v2 P9 §6.2 outward gatepass) | BR-70, BR-73, INV-08 | `services/gatepass.py` and the `gatepass` / `gatepass_event` tables (loc 0014, srv 20270106) were built for IN/OUT, returnable and hand-made passes | P3-07 | new document (whether it reuses the gatepass tables is a design choice for the plan) |
| 74 | **Gatepass Register** lists dispatch gatepasses only; filters incl. not yet left gate; printable daily gate report | P9 §5.3 (v2 P9 §6.3 incl. inward and returnables) | BR-73 | none | — | extend (P9-07, P9-08) |
| 75 | **Inward gatepasses, non-sales outward gatepasses, hand-made "repair part" passes and returnable tracking are removed** | P9 §5.2; P3 §3.2 (v2 P9 §6.1, §6.2) | BR-71, BR-72, INV-08 | `services/gatepass.py` `return_status`; prefixes `gatepass_in` GP-IN-, `gatepass_out` GP-OUT- | P3-07 | retire behind a switch (P9-01 to P9-06, P9-10 TODO: drop or re-plan; Part 20 Q1 still open) |
| 76 | Sales Return: goods go back to **the stage they were sold from**; Return Grade; part quantity of lots; reason list (Weaving fault, Print fault, Short length, Wrong item, Other); optional **Charge to weaver** (Worker Ledger deduction, setting, default off); only dispatched items (undispatched → edit or cancel the invoice); **no gatepass**; on a paid invoice the user chooses buyer advance or refund | P9 §5.4; CC-45 to CC-47 (v2 P7 §4.2: gatepass in) | BR-53, FIN-07 | none | — | extend (P7-12 to P7-16) |
| 77 | Job Work Delivery: thans go to **Sold, awaiting dispatch (client)** and leave on a Dispatch Gatepass; optional Processing charges (processor bills + margin) when we printed or packed the client's cloth; picks × 1.0936 when per yard | P9 §5.5 (v2 P7 §4.3: −client grey and gatepass out at save) | BR-54, F-21 | `services/ops/inventory.py` JobWorkDelivery (removes grey and posts gatepass_out at save); srv 20270114; `tests/test_ops_delivery.py` | P7-17, P7-18, P5-43 | extend |
| 78 | **Other Sales** (OS-): Sale Type Waste (lbs, by waste type), Yarn (lot, lbs) or Fent (meters); same layout as the invoice; waste sale created by Waste Disposal → Sell; leaves on a Dispatch Gatepass | P9 §5.6; CC-49 (v2: Waste Sale in Inventory) | BR-42, FIN-53 | none (WasteSale is the nearest, row 61) | P6-13 to P6-17 | new |

### A7. Finance (Part 10; v2 Part 8)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 79 | Payables sources add Direct Beam Receipt (bought beams) and **Process Receipt** (printer and packer bills); debit notes as negative lines; "We Owe" includes printers and packers | P10 §6.1 (v2 P8 §5.1) | FIN-01 to FIN-05 | `services/ops/queries.py` `payables`; `ui/pages/payables.py` | P8-01, P8-02 | extend |
| 80 | Purchase Bill: **For Month** (default month of Date) feeds the Cost Sheet of that month | P10 §6.1 (v2 P8 §5.1; PD-09) | FIN-03 | none (P8-03 to P8-06 TODO) | — | keep (planned default matches) |
| 81 | Make Payment unchanged (modes Cash, Bank transfer, Cheque, Online; oldest-first allocation; advance) | P10 §6.2 (v2 P8 §5.2) | FIN-06 to FIN-09, F-28 | `services/ops/purchase.py` Payment, `MODES` | P8-07 to P8-09 | keep |
| 82 | Receive Payment: a cheque moves money only when Cleared, into **Deposited To** | P10 §6.4 (v2 P8 §5.4; PD-18) | FIN-10, FIN-12 | none | — | keep (planned default matches) |
| 83 | Party Ledger types add Processing bill, Debit note, Purchase return, Conversion bill, Other sale, Cheque bounced; header adds "advance held" | P10 §6.5 (v2 P8 §5.5) | FIN-18 | none (P8-21 TODO); `ledger_line` loc 0012 / srv 20270104 | P3-04 | extend |
| 84 | Cheque Register under the "Cheques" switch (switch-off only when no cheque is Pending); optional bounce charge | P10 §6.6; CC-72 (v2 P8 §5.6; PD-27) | FIN-12 | none | — | extend (switch) |
| 85 | Cash and Bank Book sources add **Contract pay** and **Advance** (worker) | P10 §6.7 (v2 P8 §5.7) | FIN-13 | `cash_line` loc 0012 / srv 20270104 | P3-05 | extend |
| 86 | Daily Expenses: a Manager's expense above the limit is **Pending approval** until the Owner approves (rejected → cancelled with reason); heads add **Packing material** | P10 §6.8; CC-71 (v2 P8 §5.8; PD-17) | FIN-16 | expense heads seeded in loc 0018 / srv 20270110 | P4-14 | extend (P8-39 default changes from "warn only"; seed list gains a head) |
| 87 | Staff Salaries, Weaver Wages and Advances leave Finance for the Workers and Payroll module | P10 intro; P3 §3.2 (v2 P8 §5.9–5.11) | FIN-40 to FIN-44 | none built (P8-40 to P8-53 TODO) | — | retire (re-plan as Payroll, A8) |
| 88 | Monthly Cost Sheet: weaving labour = **contract earnings by doffing date**; salaries = earned salaries of the month; a **processing section** (printed cost per meter, packed cost per piece, F-46); Sales by type; **Cost of goods sold = item cost of dispatched sales**; Profit = Sales − COGS + Other income; Lock Month also recalculates processed-lot costs from the final grey cost. Example now 789,980 ÷ 3,000 = **263.33** (v2 754,460 ÷ 3,000 = 251.49) | P10 §6.9 (v2 P8 §5.12) | FIN-50 to FIN-56, F-32, F-33 | `domain/formulas.py` `cost_per_meter`, `profit_estimate` (v2 F-33: meters sold × cost per meter) | P3-11 | extend |
| 89 | Other Income = conversion income + waste **and other sales** (yarn, fents) | P10 §6.9 (v2: waste sales) | FIN-53 | none | — | extend |

### A8. Workers and Payroll (Part 11; new module)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 90 | Employees move to Payroll. **Pay Type = Salary / Contract** (v2: Monthly salary / Per pick / Per meter / Daily); Job list adds Packer, Driver and "Fitter / Knotter"; new fields: Photo, Working Days, **Overtime Rate Factor** (PD-20), Contract Basis, Personal Rate Override (Owner), Default Looms and Shift, Pay Cycle, Pay type history with effective date, Opening Balance, Current Balance (worker ledger); one pay type per date; cannot deactivate with a non-zero balance | P11 §7.1; CC-56 (v2 P10 §7.4) | BR-85, BR-07, FIN-42, PERM-09, PERM-E3 | `employee` table with `pay_type` CHECK ('Monthly salary','Per pick','Per meter','Daily') and the protected pay table in loc 0018 / srv 20270110; `services/masters.py`; `ui/pages/master_page.py`; `tests/test_masters.py`, `tests/test_master_pages.py` | P4-08 to P4-10 | extend (new migration to widen the CHECK and add fields; old values stay readable) |
| 91 | **Contract Rate Card** (RC-, switch "Contract pay"): Job, Basis (per meter of cloth / per piece packed / per beam fitted / per day), Quality, Grade, Loom type, Rate, Effective From/To; most specific valid row wins; no row → Doffing blocks; old earnings never rewritten | P11 §7.2; CC-54, CC-55, CC-63 (—) | no rule | none | — | new |
| 92 | **Attendance** (switch): daily grid for salary workers; feeds Days Present and Overtime; off → typed on the sheet | P11 §7.3 (—) | FIN-40 | none | — | new |
| 93 | **Contract Earnings** list (from Doffing, In-house Packing, Beam Loading, per day) and the **Earning Adjustment** form (Owner or Accountant; automatic on than edit/cancel/regrade after posting and on sales returns charged to the weaver); an earning is never edited | P11 §7.4 (—) | no rule | none | — | new |
| 94 | **Advances and Loans** (ADV-): Type Advance / Loan; Recovery Plan (full at next pay / fixed instalment / manual); Recovered, Outstanding, Status; Owner approval above Rs 20,000; warn above the per-worker limit (Rs 50,000) or above average earnings; not an expense; write-off by the Owner becomes expense "Bad debts – workers" | P11 §7.5; CC-52, CC-53, CC-57 (v2 P8 §5.11 deduction from salary only) | FIN-44 | none (P8-40 to P8-43 TODO). Note: `services/ops/advances.py` is the **party** advance on bills, not worker advances | — | extend (re-plan P8-40 to P8-43) |
| 95 | **Salary Sheet** (SAL-YYYY-MM): pro-rata salary if changed mid-month; Overtime = hours × (salary ÷ working days ÷ 8) × OT factor; Advance Deduction defaults to the recovery plan (max = Gross); Post Sheet writes Gross to each Worker Ledger and the Cost Sheet; pay at once or in parts | P11 §7.6 (v2 P8 §5.9) | FIN-40, FIN-41, F-30, F-31, PD-32 | none (P8-44 to P8-48 TODO) | — | extend |
| 96 | **Contract Pay Sheet** (CPS-) for any period with suggested deduction, Pay now, Carry forward, signature column; **Minimum wage check** (switch, Rs 40,000, warning only) | P11 §7.7; CC-59, CC-60 (v2 P8 §5.10 Weaver Wages from production) | FIN-43 | none (P8-49 to P8-53 TODO) | — | extend (replaces Weaver Wages) |
| 97 | **Pay Worker** (PW-): net payable = positive worker balance; pay less → rest stays owed; pay more → new advance; advances recovered oldest first; pay slip English/Urdu; **Final Settlement** on leaving | P11 §7.0, §7.8; CC-51, CC-58, CC-61, CC-62 (—) | no rule | none | — | new |
| 98 | **Worker Ledger** (khata): types Opening, Earned, Adjustment, Advance, Loan, Paid, Deduction, Write-off; printable English/Urdu | P11 §7.9 (—) | no rule | none | — | new |
| 99 | B-grade deduction (v2 PD-28 option) is replaced by grade-wise rates on the Rate Card (B 15, Rag 0) plus regrade adjustments | P11 §7.2; P8 §4.6 (v2: none; PD-28) | — | none (P8-53 TODO) | — | retire behind a switch |
| 100 | Payroll privacy: needs View Salaries; a Manager sees name, job and loom only, unless Field Visibility allows more | P11 intro; P14 §10.2 | PERM-09, FIN-42, PERM-E3 | protected pay table loc 0018 / srv 20270110 | P4-09 | keep (extend with Field Visibility) |

### A9. Masters (Part 12; v2 Part 10)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 101 | Parties: Roles add **Printer, Packer, Other Processor**; Default Rates per type (sizing per beam, sale per meter by type, printing per meter, packing per piece, conversion per pick); several **Delivery Addresses**; **Cloth Held** (processors) | P12 §8.1 (v2 P10 §7.1) | BR-80, BR-81, BR-82 | `services/party_service.py`; party table loc 0017 (roles JSON); `ui/pages/parties.py` | P4-01 to P4-04 | extend |
| 102 | Quality Master: new fields Weave, Reed Count, Ends per Dent, **Selvedge Ends** (Total Ends = EPI × Width **+ Selvedge**, F-01), Standard Than Length, Standard Sale Rate Grey / Printed / Packed, Conversion Rate, Contract Rates (linked), Expected Meters per Day per loom type; English and Urdu help per field; **Quality Info panel** wherever a quality is chosen; checks: EPI/PPI 20–200, count 6–120 warn, duplicate recipe blocked, cannot deactivate with stock | P12 §8.2 (v2 P10 §7.2) | BR-83, F-01 to F-06 | `services/masters.py`; quality table loc 0018 / srv 20270110; `domain/formulas.py` `total_ends`; formula oracle | P4-05 to P4-07, P3-11 | extend |
| 103 | Looms: **Double beam?** and **Weavers by shift** (v2: Default Weaver) | P12 §8.3 (v2 P10 §7.3) | BR-84 | loom table `default_weaver_id` loc 0018 / srv 20270110 | P4-11 to P4-13 | extend |
| 104 | **Lists** master: Shifts (name, hours), Stop Reasons, Grades (A, B, Rag, Fent, with sale-rate % of A), Yarn Types, Units, Waste Types (default disposal action), Jobs; add, rename, deactivate, never delete a used item | P12 §8.7 (v2: shifts in Settings, others fixed) | BR-07, BR-14 | `GRADES`, `STOP_REASONS` constants in `services/ops/weaving.py`; setting `shifts` in `domain/settings.py` | P5-23, P5-30 | new |
| 105 | **Process Types**, **Designs**, **Packing Specs** | P12 §8.4 (—) | no rule | none | — | new |
| 106 | Expense Heads, Cash and Bank Accounts unchanged | P12 §8.5, §8.6 (v2 P10 §7.5, §7.6) | BR-86, BR-87 | `services/masters.py` | P4-14 to P4-19 | keep |

### A10. Reports (Part 13; v2 Part 11)

All report steps (P11-01 to P11-17) are TODO.

| # | Item | v3 § (v2 §) | Rule IDs | Built code | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 107 | Reports follow Field Visibility and Feature Control; every row → Detail View | P13 (v2 P11) | BR-90, BR-91 | none | — | extend (P11-01) |
| 108 | Production: Weaver Performance adds B-grade % and earnings; Beam Report adds beam-end yarn and loom(s) | P13 9.1 (v2 P11) | — | none | — | extend (P11-04, P11-05) |
| 109 | Stock: Cloth Stock by stage, Where-Is | P13 9.2 | — | none | — | extend (P11-06, P11-07) |
| 110 | Wastage: Beam-end Yarn, Waste Disposal by action | P13 9.3 | INV-R6 | none | — | extend (P11-08, P11-09) |
| 111 | **Processing reports** (new group): Cloth at Processors (aged), Issue vs Receipt, Loss % by processor and design, Processor Statement, Processing Cost per Meter | P13 9.4 (—) | no rule | none | — | new |
| 112 | Finance adds Debit Notes; Salaries and Wages move to Payroll | P13 9.5 (v2 P11) | BR-92 | none | — | extend (P11-14) |
| 113 | **Payroll reports** (new group): Worker Balances, Contract Earnings by worker/quality/grade, Salary Register, Advances Outstanding and Ageing, Pay Register (signature, English/Urdu), Minimum Wage Check | P13 9.6 (—) | FIN-42 | none | — | new |
| 114 | Cost and Profit adds Printed/Packed cost, Sales by Type, Profit by sale type | P13 9.7 (v2 P11) | FIN-56 | none | — | extend (P11-15, P11-16) |
| 115 | Gate reports become Daily Dispatch Register, Pending Exits, Awaiting Dispatch | P13 "Gate" row (v2: gatepass register) | BR-73 | none | — | extend |

### A11. Admin and Settings (Part 14; v2 Part 12)

| # | Item | v3 § (v2 §) | Rule IDs | Built code and migrations | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 116 | Users add **Linked Employee** and **Language** | P14 §10.1 (v2 P12 §9.1) | PERM-03, PERM-04 | `services/user_admin_service.py`, `ui/pages/users.py`, srv 20261223 | P1-10, P1-11, P1-18 | extend |
| 117 | Permission table rows changed: Dashboard money cards Manager "V (setting)"; new row Dashboard cost/salary/worker cards (O V, A V); new rows Processing, Than Tools + Yarn Use Change, Opening Stock (with Stock Adjustment), Waste Disposal (was Waste Sale), Other Sales (with Sales), Dispatch Gatepass (was Gate); Payroll rows (Employees: Manager V, Viewer —; pay data: Manager "— (setting)"; Rate Card: Accountant V only); Masters row adds Process Types, Designs; "credit limits, **rates**" Owner-only edit; Reports adds processing, payroll; Admin adds Field Visibility, Feature Control, Field Help, Integrity Check. Rows for cheques, cash and bank, expenses, cost sheet, manual ledger say "as v2" | P14 §10.2 (v2 P12 §9.2) | PERM-01 to PERM-12, PERM-E6 | `domain/permissions.py`; seed and RPCs in srv 20261218, srv 20261219, srv 20261224; `ui/pages/roles.py`; `tests/test_roles_page.py` | P1-02 to P1-04, P1-12, P1-13 | extend |
| 118 | New special flags **approve_advance**, **manage_features**, **manage_fields**, **edit_field_help** | P14 §10.2 (v2: 5 flags) | PERM-12, PD-29 | `FLAGS` in `domain/permissions.py`; srv 20261218 | P1-02, P1-13 | extend |
| 119 | Guard custom role example now: add Dispatch Gatepasses and tick Left Gate | P14 §10.2 (v2: gatepasses) | PERM-01 | custom roles srv 20261219 | P1-04 | keep (P9-09 re-scoped) |
| 120 | Audit actions add Rejected, Field visibility change, Feature switch, Help text change, Viewed sensitive | P14 §10.6 (v2 P12 §9.3) | BR-10, PERM-10, PERM-11 | srv 20261222 (`audit`) | P1-09 | extend |
| 121 | **Integrity Check** screen: the Part 18 equations, nightly and on demand, Pass/Fail with the records; failures on the Owner's dashboard; never fixes data | P14 §10.7; P18 (v2: none; rules INV-R1..R9, FIN-E4) | INV-R1 to INV-R9, FIN-E4 | `services/reconciliation.py` | P3-10 | extend |
| 122 | Settings added: weighed vs bill tolerance 1%; sizing open-order alert 15 days; bana wastage alert used **by Beam Finished**; contract earning split method; contract earning event (At Doffing); minimum wage 40,000; advance approval 20,000 / limit 50,000; OT factor 1.0; processing alert days 15, over-receipt 3%, bill per issue; awaiting dispatch alert 3 days; rounding per unit; labels language / help order. Pick rate unit now "Conversion" only (v2: wages and conversion) | P14 §10.8 (v2 P12 §9.4) | BR-14 | `domain/settings.py` `DEFAULTS`; srv 20270102; `services/settings_service.py` | P3-01 | extend |
| 123 | Number series: add **YR-, DB-, PI-, PR-P-, IP-, GP-, OS-, WD-, CPS-, PW-** (and ADJ-, which v2 lacked); v2 **WG-, GP-IN-, GP-OUT-** are gone; WS- (built, PD-31) is not in v3 | P14 §10.8 (v2 P12 §9.4) | BR-08, PD-31 | `PREFIXES` in `domain/settings.py`; `services/number_series.py`; loc 0010, srv 20270102 | P3-02, P6-14 | extend (new prefixes) and retire behind a switch (old prefixes stay valid for saved numbers) |

### A12. Formulas (Part 16; v2 Part 14)

Code: `domain/formulas.py`, `.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py`, `FORMULAS_REFERENCE.md`. DONE step: P3-11 (and every step whose tests use these values).

| # | Formula | v3 (v2) | Action |
| --- | --- | --- | --- |
| 124 | F-01 | Total Ends = EPI × Width **(+ Selvedge Ends)** (v2 without selvedge) | extend |
| 125 | F-08 | Sizing wastage **at close** = Sent − Σ In beams − Σ Returned (v2 one receipt) | keep (P5-16 already does this) |
| 126 | F-11, F-12 | "Bora Total lbs" renamed **Bill lbs**; Amount uses Bill lbs; stock uses Weighed lbs (F-36) | extend |
| 127 | F-18 | Bana wastage **per beam, at Beam Finished** = Σ Issued on beam − Σ **doffed** meters × F-04 (v2: per entry, production meters) | extend |
| 128 | F-19 | "Picks for pay" renamed **Picks** (× 1.0936 if per yard) | extend (rename) |
| 129 | F-20 | Per-pick weaver wage kept only as an **optional rate-card basis** | retire behind a switch |
| 130 | F-22 | Sale line Amount = **Quantity** × Rate; Total = Σ Amount − Discount + Freight **+ Other**; example 254,100 (v2 180,000) | extend |
| 131 | F-24 to F-27 | Same formulas; examples changed (F-25 154,100; F-26, F-27 examples dropped) | keep |
| 132 | F-32 | **Grey** cost per meter = Total weaving cost ÷ Meters; 789,980 ÷ 3,000 = 263.33 (v2 754,460 ÷ 3,000 = 251.49) | extend (example and inputs) |
| 133 | F-33 | Profit = Sales − **Cost of goods sold** + Other income (v2: Sales − Meters sold × cost per meter + Other income) | extend |
| 134 | F-36, F-37 | Short/excess at receipt; purchase return amount | new |
| 135 | F-38 to F-43 | Contract earning per meter; worker share by shift meters; per piece/beam/day; worker balance; net payable = max(0, balance); advance outstanding | new |
| 136 | F-44 to F-49 | Process loss; loss %; processed cost per unit; packing meters used; still at processor; awaiting dispatch | new |
| 137 | F-50 | Beam-end yarn lbs = meters left × Yarn in Beam ÷ Beam Length (v2 had it in §2.4 text only) | extend (built in BeamFinish as waste) |

### A13. Corner cases, balances and the golden scenario (Parts 15, 17, 18; v2 Part 13)

| # | Item | v3 § (v2 §) | Rule IDs | Built code | DONE steps | Action |
| --- | --- | --- | --- | --- | --- | --- |
| 138 | **74 corner cases CC-01 to CC-74**, each with a rule; "IDs are used in tests" | P17 (—) | spread over BR, INV, FIN, PERM, SYNC | none tagged | — | new (tests need CC tags) |
| 139 | Part 18 balances (14 equations): yarn per lot incl. opening, returns, use changes, sold; bana per beam; beam length = tana in doffed cloth + beam-end yarn; cloth per quality across stages; processing per issue; packed lots; sold vs dispatched; waste per type incl. disposals; party = open balances − advances; cash; worker; earnings vs doffing; never negative | P18 (v2: rules INV-R1..R9 only) | INV-R1 to INV-R9, FIN-E4 | `services/reconciliation.py` | P3-10 | extend |
| 140 | Golden scenario changes: BE-0045 has no gatepass; SI-012 prints a challan; contract earnings 20,000 on TH-0501…0510; new processing chain PI-0007, PR-P-0010, PR-P-0011 (474 A + 6 B, loss 20), IP-0004 (78 pcs + 4 m fents, loss 1 m, Bilal 1,170); SA-0033 = 900 m grey + 78 pcs packed = **254,100** (v2 180,000); GP-0205; RCV-0051 cheque 100,000 cleared → balance 154,100; ADV-021 and PW-0102 for Akram; v2's sales return TH-0509 is not in v3's chain | P15 (v2 P13) | — | `tests/` golden steps not built (P13 TODO) | — | extend (re-scope P13-01 to P13-06) |
| 141 | CC-69 version check: second edit of the same entry refused with "changed by X at time" | P17 CC-69 | SYNC-03, SYNC-12 | sync conflict handling (`services/conflict_service.py`, sync engine) | P2-05, P2-18 | keep (check the local edit path does the same) |
| 142 | CC-70 offline: numbers reserved per device; stock never goes negative on sync without an alert | P17 CC-70 | SYNC-*, EQ-02, EQ-03 | `services/number_series.py` (device code), server re-check | P3-02, P3-13 | keep |

---

## B. OPEN_QUESTIONS and ROADMAP "Flexible options" that v3 answers

"Matches?" compares v3 with what is **built by default** (or planned, for TODO steps).

| Item | v3 answer (where) | Built / planned default | Matches? |
| --- | --- | --- | --- |
| OQ-01 sizing per beam or per lb | Still open (P20 Q2): "Both supported; default per beam" | Both, per Sizing Input Rate Basis | Yes |
| OQ-02 pick rate per meter or yard | Still open (P20 Q3): setting; Settings default per pick per meter | Per pick per meter | Yes |
| OQ-03 shifts | Still open (P20 Q4): default 2 × 12 h | Morning and Night, 12 h | Yes |
| OQ-04 Manager payments | Still open (P20 Q5): default off | Manager cannot record payments | Yes |
| OQ-05 Viewer money cards | Still open (P20 Q6): default no | No | Yes |
| OQ-06 warn or block | Still open (P20 Q7): default warn | Warn | Yes |
| OQ-07 overheads by meters or picks | Still open (P20 Q8): default meters | Meters | Yes |
| OQ-08 GST | Still open (P20 Q9), no default stated | Tax off | n/a |
| OQ-09 companies | Still open (P20 Q10): default one | One | Yes |
| PD-01 bana warning scope | Answered: per beam, at Beam Finished (F-18; §10.8 "5% (per beam), Beam Finished") | Per beam, warned at each production entry (P5-25) | Scope yes; **timing no** (row 35) |
| PD-02 / EQ-01 rounding | Answered: full precision; round only at display and final totals; money 2, lbs 2, meters 1, pieces 0 (§10.8, P16) | Full precision, show 2 places | Partly: meters 1 and pieces 0 places differ |
| PD-03 cost sheet uses actual movements | Answered (§6.9 note) | Actual movements | Yes |
| PD-04 than cost | Answered: provisional from latest cost per meter, final at month lock (§2.8, §6.9) | Latest Cost Sheet, blank before the first; "updated on lock" was the other option | Partly: v3 wants **both** |
| PD-05 doffing weight unit | Answered: kg (§2.8) | kg | Yes |
| PD-06 bana waste posting time | Answered: at Beam Finished (CC-11) | Beam Finished | Yes |
| PD-07 Paid Now permission | Answered: needs payment permission (§2.1) | Follows payment permission | Yes |
| PD-08 cost / expense cards | Answered: view_costs_profit / view_salaries (P5; §10.2 row "Dashboard: cost, salary, worker cards") | Same flags | Yes |
| PD-09 purchase bill month | Answered: For Month, default month of Date (§6.1) | Same (planned P8-57) | Yes |
| PD-10 wage month split | Answered: contract earnings belong to the **doffing date** month (CC-59, §6.9) | "Wages by production date" (planned P8-56) | **No** (production pay is gone) |
| PD-11 partial sizing wastage | Answered: at close (§2.4, CC-05) | At close | Yes |
| PD-12 overdue days | Answered: party value wins (§8.1, CC-50) | Party overrides Settings | Yes |
| PD-13 supplier warning threshold | Not answered; v3 only warns over the supplier limit (§2.1) | Threshold off | Yes (consistent) |
| PD-14 return on a paid invoice | Answered: buyer advance **or** refund, user chooses (§5.4, CC-46) | Advance by default, refund as option (planned P7-16) | Partly: the user must be asked each time |
| PD-15 client beams | Answered: Direct Beam Receipt incl. bought beams (§2.5) | Client beam receipt (P5-42) | Partly: bought beams with a bill missing |
| PD-16 who finishes beams / sets Stopped | Answered: Manager or Owner (§2.9; Operations row Manager A V) | Owner and Manager | Yes |
| PD-17 large expense approval | Answered: Pending approval until the Owner approves (§6.8, CC-71) | Warn only (planned P8-39) | **No** |
| PD-18 cheque Into Account | Answered: money in at Cleared to Deposited To (§6.4) | Same | Yes |
| PD-19 Meezan example | Not addressed | — | n/a |
| PD-20 OT factor | Answered: per employee, default from Settings 1.0 (§7.1, §10.8) | Settings value only (planned P8-48) | Partly: per-employee field missing |
| PD-21 User Name sign-in | Not addressed (§10.1 lists User Name and Email / Phone) | User Name or email | Consistent |
| PD-22 opening stock | Answered: Opening Balances wizard, 7 steps, Owner only (§4.9) | Owner-only opening screen (P6-22 TODO) | Yes in kind; **scope larger** |
| PD-23 print layouts | Not answered; v3 adds challans (Sizing, Processing), pay slips, Processor Statement, gatepass print | Simple default templates | Consistent |
| PD-24 waste sale Paid Now | Answered indirectly: waste is sold as an Other Sale, which has Received Now (§5.6) | Optional Paid Now on Waste Sale | Yes in effect |
| PD-25 job work order on Bora | Answered: field on Bora Entry and Direct Beam Receipt (§2.1, §2.5) | Optional field | Yes |
| PD-26 who adds purchase bills, transfers, closing | Not answered ("as v2") | Owner and Accountant | n/a |
| PD-27 bounce charge | Answered: optional (§6.6) | Optional, default 0 | Yes |
| PD-28 B-grade deduction | Superseded: grade-wise contract rates and regrade adjustments (§7.2, §4.6) | B-grade deduction off (P8-53) | Retire (row 99) |
| PD-29 flag defaults | Partly: new flags added; defaults only implied (Owner "everything") | Owner all; Accountant costs and salaries | Partly |
| PD-30 custom role managing users | Answered: only the Owner manages users (§10.1) | Owner only | Yes |
| PD-31 WS- / ADJ- prefixes | Answered: ADJ- listed; no WS- (waste sale is OS-; disposal WD-) | WS-, ADJ- | Partly (WS- retired) |
| PD-32 sheet numbering | Partly: SAL-2026-12 example; CPS- prefix for contract pay sheets | Month plus a letter | Partly |
| PD-33 party opening balance permission | Not answered | Needs manual-ledger permission | n/a |
| PD-34 RPM defaults | Not answered (Part 1 repeats ~144, 144–210, up to 1,000) | Automatic 144, Air Jet typed | Consistent |
| PD-35 Manager and accounts | Not answered | Manager sees no accounts | n/a |
| PD-36 client beam numbering | Answered: DB- series (§2.5, §10.8) | SO- series | **No** |
| PD-37 client yarn returned unwoven | Answered: Client Yarn Return form on the order (§2.10; §2.2 Checks) | No screen | **No** (new work) |
| PD-38 editing an entry used later | Answered: blocked, later entry named (§4.6) | Blocked | Yes |
| PD-39 cost fields | Superseded by Field Visibility per field, role and user (§4.2, §10.3) | Setting `cost_fields` | Partly (becomes a default of Field Visibility) |
| PD-40 stock value beyond yarn | Answered: every place at unit cost (§4.1) | Yarn only, marked Partial | Partly |
| PD-41 opening worker advances | Answered: wizard step 7 and Employee Opening Balance post to the Worker Ledger (§4.9, §7.1) | Kept on the Opening Stock document until P8-40 | **No** |
| EQ-02 offline numbers | Supported: "number reserved per device" (CC-70) | No device code by default; device code option | Consistent |
| EQ-03 several PCs offline | Supported (CC-70) | Several PCs, server re-checks | Yes |
| EQ-04 aging basis | Not answered (F-34 "Invoice (or Due) Date") | From invoice date | n/a |
| EQ-05 to EQ-12 | Not addressed (EQ-06 already decided) | — | n/a |

---

## C. Part 20 questions

**Still open from v2 (1 to 10).** Q1 is new wording for the gatepass decision; Q2–Q10 are the v2 questions OQ-01 to OQ-09 with defaults now stated (section B).

| v3 Q | Topic | Existing item | Default in v3 |
| --- | --- | --- | --- |
| 1 | Should cloth sent to a printer or packer get a gatepass? | none (new) | No gatepass; Processing Challan |
| 2 | Sizing per beam or per lb | OQ-01 | Both supported; per beam |
| 3 | Per-pick rates per meter or per yard | OQ-02 | Setting |
| 4 | Shifts and hours | OQ-03 | 2 × 12 h |
| 5 | Manager records payments and receipts | OQ-04 | Off |
| 6 | Viewer sees money cards and finance reports | OQ-05 | No |
| 7 | Over-limit buyers warn or block | OQ-06 | Warn |
| 8 | Overheads by meters or picks | OQ-07 | Meters |
| 9 | Sales tax | OQ-08 | none stated |
| 10 | More than one company or location | OQ-09 | One |

**New in v3 (11 to 19)** — none of these is in `OPEN_QUESTIONS.md` yet.

| v3 Q | Question | Default in v3 | Built code it touches |
| --- | --- | --- | --- |
| 11 | Is contract pay earned at Doffing or from Daily Production meters? | At Doffing (setting "Contract earning event") | `services/ops/weaving.py` Production / Doffing |
| 12 | Do contract rates differ by grade? by loom type? | By quality and grade | none |
| 13 | Are helpers, knotters or packers on contract, and on which basis? | (none stated; rate card supports per piece, per beam, per day) | none |
| 14 | Advances recovered in full at the next payment or in instalments? | Full for advances, instalments for loans | none |
| 15 | Printer charge basis and allowed length loss % | Per meter received, 6% | none |
| 16 | Packing in-house, outside or both; pack sizes | (none stated) | none |
| 17 | Default waste action: sell, reuse, give away or write off | (none stated) | `services/ops/inventory.py` WasteSale |
| 18 | Field labels in Urdu, English or both | English labels, help in both | none |
| 19 | Charge a weaving-fault sales return to the weaver? | Off | none |

---

## D. Contradictions and gaps (not resolved)

### D1. Inside PRD v3

| # | Where | What disagrees |
| --- | --- | --- |
| D-1 | P3 §3.1 tree vs §2.7, §4.3 | The menu tree does not mark 2.7 Daily Production "(switch)"; the §2.7 heading and the §4.3 switch table do. |
| D-2 | P3 §3.1 tree vs §4.4 | Tree: "Cloth Stock (Grey / Printed / Packed tabs)". §4.4: four tabs incl. **Fents**, plus a fifth **Where-Is** tab. |
| D-3 | P3 §3.1 tree vs §5.6 and the Part 9 tree | Tree: "Other Sales (waste, surplus yarn)". §5.6 and the Part 9 tree also sell **fents**. |
| D-4 | P3 §3.1 tree vs Part 12 tree and §8.7 | The §3.1 Lists line has no **Jobs**; Part 12 and §8.7 include Jobs. |
| D-5 | §4.3 vs §2.8 step 2 vs CC-15 | Daily Production off: §4.3 says earnings are split "by manual % at doffing"; §2.8 says the loom's default weaver gets 100% unless the user types a split; CC-15 says the split falls back to the loom's default weaver**s**. |
| D-6 | §3.4 and §7.1 vs F-41 and Part 18 | Worker balance in §3.4 and §7.1 omits adjustments (Σ earned − Σ advances − Σ paid − Σ deductions); F-41 and the Part 18 "Worker" check add Σ Adjustments. |
| D-7 | Part 15 steps 6 and 15, balances check; §7.0 | Step 6 posts 20,000 of earnings on TH-0501…0510 (doffed 11-12) to Akram and Nadeem; step 15 and the balances check say Akram is −2,000 + 10,000 − 8,000 = 0 "(week of 14-12)", where the 10,000 comes from TH-0521…0530 (§7.0). Akram's share of TH-0501…0510 is never paid, so his ledger would not be 0; the check is only for one week. |
| D-8 | §10.8 prefixes | **PR-** (Daily Production, PR-2201) is the leading part of **PR-P-** (Process Receipt, PR-P-0011). The built validator (`domain/settings.py` `_prefixes`) only checks that prefixes differ, so both are accepted, but any search or parse by prefix can mix them. |
| D-9 | §10.8 prefixes vs the field tables | Numbers used or needed but not in the Settings list: RC- (Rate Card, RC-0004 in §7.2), PL- / PK- (processed lots), and no series at all for Beam Transfer, Loom Status, Bana Issue to Loom, Yarn Use Change, Than Tools, Unpack / Repack, Client Yarn Return, Earning Adjustment, Debit note, Account Transfer, Daily Cash Closing, Final Settlement. (Gap.) |
| D-10 | §10.2 permission table | "Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger — as v2" points to the archived v2 table, where these were five rows with different values. v3 also drops the v2 row "Masters: Expense Heads, Accounts" and has no row for Lists, Packing Specs, Gatepass Register, Attendance, Earning Adjustment (§7.4 says Owner or Accountant only) or approval requests. |
| D-11 | §10.2 "Masters: credit limits, rates — E (Owner only)" vs §8.1 and §8.2 | A Manager may add parties and qualities (A V), but party Default Rates and quality standard rates would be Owner-only to edit. Which "rates" are meant is not said. |
| D-12 | §10.2 Manager text vs flags | "Cannot see salaries, costs or profit unless allowed in **Field Visibility**", while the same section keeps the flags view_costs_profit and view_salaries. Which one wins is not stated. |
| D-13 | F-46 vs §6.9 example | F-46 divides by "Good + Rejected output units, fents in meters". For packing, output units are pieces; the §6.9 example instead divides by meters (62,030 ÷ 199 m, pieces converted at 2.5 m, fents in meters) and then converts to a piece cost. The in-house "packing charge" in the example (78 × 15 = 1,170) is the packer's contract earning; the optional Packing Material Cost (§3.3) is not in the example. |
| D-14 | Part 5 vs §10.2 "Approvals" | §10.2 says approval requests are "visible to the Owner on the dashboard"; the Part 5 card table has no Approvals card (the Field Guide does). |
| D-15 | §2.2 Return Amount row | The PDF prints the formula in "What it means" and the posting in "Formula / example", with "After Submit" empty (one column shifted). Copied as printed. |
| D-16 | Part 5 vs §5.2, Part 13 | v2's "Pending Exits" dashboard card is not in the v3 card table, though §5.2 and the Gate reports still use "Pending Exits" and the Field Guide shows it as a card. |
| D-17 | §4.9 step 7 and §7.1 Opening Balance; §4.9 step 5 and §8.1 | Worker opening balances can be entered in the wizard and on the Employee; party openings "already in Parties" and also step 5. Two entry points each; which one is the source is not said. §4.9 also calls every line "a movement with source Opening", though money openings are ledger and cash lines. |
| D-18 | §2.7 Bana Expected vs F-18 | Daily Production still shows Bana Expected = production meters × bana lbs/m; F-18 now judges wastage on doffed meters. Two different "expected" figures for the same beam. |

### D2. PRD v3 vs Field Guide v2.0 (the PRD wins)

| # | Field Guide | PRD v3 |
| --- | --- | --- |
| D-19 | 7.9 Worker Ledger types: Opening · Earned · Adjustment · Advance · Paid · Deduction · Write-off | §7.9 also has **Loan** |
| D-20 | 7.1 Job list: "Weaver, Helper, Knotter, Packer, Supervisor, Guard …" | §7.1 "Fitter / Knotter", plus Store Keeper, Manager, Accountant, Driver, Other |
| D-21 | 4.5 Waste types: Sizing, Bana, Beam-end yarn, Loom sweep, Cloth cut | §4.5 also "Processing loss (non-physical)" |
| D-22 | 10.1 Special flags: override credit, view costs, view salaries, approve expense, approve advance, lock month | §10.2 also **manage_features, manage_fields, edit_field_help** |
| D-23 | 10.4 switch name "Multi-unit packing" | §4.3 "Multi-unit packed goods" |
| D-24 | 10.5 example Urdu label "پی پی آئی" | §4.4 pop-up title "پی پی آئی (فی انچ پک)" (title vs label; may be intended) |
| D-25 | 1 Dashboard: cards "Awaiting Dispatch / Pending Exits" and "Approvals and Integrity Alerts" | Part 5: no Pending Exits card, no Approvals card (see D-14, D-16) |
| D-26 | 10.8 Number Series "BE-, SI-, SO-, PI-, PR-P-, SA-, GP-, PW-, ADV- …" (abbreviated) | §10.8 full list of 27 prefixes |
| D-27 | 8.3 Loom example: width 72", RPM 140 | Part 1: Normal Power Loom about 144 RPM (example only; built default 144, PD-34) |

---

## E. DONE roadmap steps touched by v3

| Step(s) | What changes | Rows |
| --- | --- | --- |
| P0-01, P1-01 | Menu: 10 modules, sub-menus renamed and added | 1 |
| P1-02, P1-03, P1-04, P1-12, P1-13 | Permission rows and four new flags | 117, 118 |
| P1-07, P4-08 to P4-10, P5-44 | Column hiding becomes Field Visibility | 5, 100 |
| P1-09 | New audit actions | 120 |
| P1-10, P1-11, P1-18 | Users: Linked Employee, Language | 116 |
| P3-01 | New settings | 122 |
| P3-02, P6-14 | Prefixes added and retired | 123 |
| P3-03 | New stock places, waste types and source types (new migration) | 33, 47, 60, 67 |
| P3-07 | Gatepass: IN/OUT/returnable/hand-made retired; dispatch only | 19, 73, 75 |
| P3-08 | Posting writes a fourth book | 2 |
| P3-10 | Reconciliation grows into Integrity Check | 121, 139 |
| P3-11 | F-01, F-11/F-12, F-18, F-19, F-20, F-22, F-32, F-33 change; F-36 to F-50 new | 124–137 |
| P3-12 | Every field gets an ⓘ help icon | 7 |
| P4-01 to P4-04 | Party roles, default rates, delivery addresses | 101 |
| P4-05 to P4-07 | Quality fields, selvedge, info panel | 102 |
| P4-11 to P4-13 | Loom double beam, weavers by shift | 32, 103 |
| P4-14 | Expense head seed adds Packing material | 86 |
| P5-01 to P5-03 | Bora: no gatepass; bill vs weighed lbs; lot cost | 19, 20, 21 |
| P5-08 to P5-10 | Sizing Input: no gatepass; several lots | 19, 25 |
| P5-12 to P5-14, P5-16 | Sizing Output: no gatepass; close checkbox; auto write-off | 19, 27 |
| P5-17 to P5-19 | Beam Loading: weavers by shift; fitter earning | 29 |
| P5-21, P5-27 | Beam Finished: beam-end choice; bana reconciliation | 31, 36 |
| P5-22 to P5-25 | Daily Production: switch; bana to On loom; no wages; warning moves | 33, 34, 35 |
| P5-29 to P5-32 | Doffing: Fent grade; two beams; contract earnings; adjustments; provisional cost | 38–44 |
| P5-34 to P5-36 | Loom board and status form | 45 |
| P5-37 to P5-41, P5-43 | Job work: per-meter basis; processing allowed; yarn return; close rule | 46 |
| P5-42 | Client beams become Direct Beam Receipt (DB-, bought beams) | 28 |
| P6-01 to P6-12 | Stock screens: new places, stages, tabs, values | 55–60, 67 |
| P6-13 to P6-17 | Waste Sale retired behind a switch; Waste Disposal and Other Sales | 61, 78 |
| P6-18 to P6-21 | Stock Adjustment: more places | 65 |
| P7-17, P7-18 | Job Work Delivery: awaiting dispatch instead of gatepass at save | 77 |
| P8-01, P8-02 | Payables: more sources, debit notes | 79 |
| P8-07 to P8-09 | Make Payment: unchanged | 81 |
| P2-05, P2-18 | Version check on concurrent edit (CC-69): confirm | 141 |

**TODO steps that v3 re-scopes** (for the plan): P6-22 (opening wizard); P7-01 to P7-16 (typed lines, awaiting dispatch, returns by stage); P8-39 (approval); P8-40 to P8-53 (Payroll module instead of salaries, weaver wages, advances, B-grade deduction); P8-54 to P8-60 (cost sheet processing section, COGS); P9-01 to P9-11 (dispatch gatepass only); P10-01 to P10-09 (cards); P11-01 to P11-17 (new groups); P12-01 to P12-07 (Field Visibility, Feature Control, Field Help, Integrity Check); P13-01 to P13-06 (new golden chain).

**Rule files that are out of date with v3**: `BUSINESS_RULES.md` (BR-01 three books; BR-22 to BR-24, BR-42, BR-51, BR-53, BR-54, BR-70 to BR-73 gatepass and waste sale; BR-80 party roles; BR-85 pay types), `INVENTORY_RULES.md` (places, INV-03 sources, INV-08, INV-R3 to INV-R6), `FINANCIAL_RULES.md` (FIN-40 to FIN-44, FIN-52, FIN-53), `FORMULAS_REFERENCE.md` (F-01, F-11, F-18 to F-22, F-32, F-33; F-36 to F-50 missing), `PERMISSIONS_REFERENCE.md` (table, flags, PERM-11 actions), and no rule file covers processing, payroll, dispatch, feature switches, field visibility or field help.

---

## F. Limits of this comparison

- Built code was read by file and function name and by targeted reads (`services/ops/*.py`, `domain/settings.py`, `domain/menu.py`, `domain/permissions.py`, loc 0011, 0018, 0019); not every line was traced. Server SQL was matched by migration name, not read line by line.
- Roadmap step IDs are taken from `docs/plan/ROADMAP.md` as of 18 December 2026.
- Urdu in the v3 Markdown was typed from page images and is not machine-checked; see the note at the top of [StockFlow-PRD-v3.md](StockFlow-PRD-v3.md).
