# StockFlow Roadmap

The single source of progress from the starter to a production release. Requirements: `docs/prd/StockFlow-PRD-v3.md` (PRD v3, 21 Dec 2026; the PDF wins; the PRD wins every conflict). The v2 → v3 map is `docs/prd/V3_DELTA.md`; decisions on adopting v3 are in ADR-0004. Open items: `OPEN_QUESTIONS.md`.

## How to use this file

- **Status:** TODO, IN PROGRESS, DONE, BLOCKED (OQ/PD/EQ id) or **Superseded by v3** (a TODO step v3 replaced; the Evidence column names the step that replaces it; never deleted). DONE only when "Done when" is proven; Evidence names files, test names or commit ids.
- **Every step also has to pass:** `uv run pytest -q`, ruff check and format, mypy, `uv run python -I tools/validate_pack.py`, and `tools/test_server_sql.sh` when server SQL changes.
- **Columns:** "v3 §" cites PRD v3 as "Part 6 §2.1" (CLAUDE.md conventions). Phases 0 to 6 were built against PRD v2: their "PRD section" column cites archived v2 sections, and V3_DELTA §E gives the v3 place. "CC" lists the Part 17 corner cases the step's tests must cover and tag.
- **Screen steps** follow `stockflow-feature-builder`: data (local + server migration, RLS, RPC, pull), service (one-transaction save, applier, tests), page (UI test, Detail View, Field Help keys, Field Visibility keys, feature switch), and edit/cancel (BR-06).
- **Order:** Phase 6R (rework of built work; P6R-01 makes the test suite green again) → Platform (PF) → Masters v3 (MS) → Workers and Payroll (PY, before Operations and Processing because Doffing and In-house Packing post contract earnings) → Operations v3 (OP) → Processing (PC) → Inventory v3 (IV) → Sales (7) → Finance (8) → Dashboard (10) → Reports (11) → Admin (12) → Golden scenario (13) → Packaging (14). Dependencies decide; the order is a guide. Old Phase 9 (Gate) is merged into Sales.
- **Blocked behaviour has its own row**, so the rest of a screen can go ahead. A new gap goes to `OPEN_QUESTIONS.md`, the flexible version is built and listed under Flexible options; BLOCKED only if no flexible version is possible.
- **Skills:** FB = `stockflow-feature-builder`, DE = `stockflow-domain-expert`, TI = `stockflow-transaction-integrity`, OS = `stockflow-offline-sync`, SE = `stockflow-security-engineer`, DA = `stockflow-desktop-architect`, QA = `stockflow-qa-engineer`, RE = `stockflow-release-engineer`, PE = `stockflow-performance-engineer`. Dependencies are step IDs.

## How to run a step with Sonnet

Code steps are built by a Sonnet subagent and checked by the main session (Opus). One step at a time (CLAUDE.md).

1. **Pick.** Opus reads `docs/plan/STATUS.md` and the step row. The step must be TODO with every dependency DONE. Mark it IN PROGRESS in ROADMAP and STATUS.
2. **Brief.** Opus starts one `Agent` with `model: "sonnet"` (pattern of `superpowers:subagent-driven-development`). The prompt holds:
   - the step row verbatim (ID, step, v3 §, rule IDs, Done when, CC ids);
   - the PRD v3 section text for that § (copied, not summarised) and its V3_DELTA row if the step reworks built code;
   - the SKILL.md paths for the step's Skills column, plus `references/platform-rules-v3.md` for any screen;
   - TDD: write the failing tests first (`superpowers:test-driven-development`), named with the CC ids, then the code;
   - limits: never edit a released migration (new numbered files only), no float, no literal business values, no commits or pushes, nothing applied to Supabase, no change to rule files or OPEN_QUESTIONS (report gaps instead);
   - the report: files changed, tests added, command output of the checks, and any open question found.
3. **Review.** Opus reads the diff against the row and the rules, then runs `uv run pytest -q`, `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy`, `uv run python -I tools/validate_pack.py`, and `tools/test_server_sql.sh` (plus `deno test supabase/functions/` if a function changed). Fixes go back to the same subagent (SendMessage). After two failed rounds Opus splits the step or finishes it itself.
4. **Close.** Only with every check green: Status DONE, Evidence (files and test names), summary counts, Next 5 steps and a Change log line; then STATUS.md and a SESSION_LOG entry. New gaps go to `OPEN_QUESTIONS.md` and Flexible options.

## Progress summary

| Phase | Name | Done | Superseded | Total | In progress | Blocked | % done |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Foundation in the starter | 17 | 0 | 17 | 0 | 0 | 100% |
| 1 | Auth and roles | 19 | 0 | 19 | 0 | 0 | 100% |
| 2 | Sync completion | 18 | 0 | 18 | 0 | 0 | 100% |
| 3 | Shared books and shared services | 15 | 0 | 15 | 0 | 0 | 100% |
| 4 | Masters (PRD v2 Part 10) | 19 | 0 | 19 | 0 | 0 | 100% |
| 5 | Operations (PRD v2 Part 5) | 44 | 0 | 44 | 0 | 0 | 100% |
| 6 | Inventory (PRD v2 Part 6) | 21 | 1 | 22 | 0 | 0 | 100% |
| 6R | v3 rework of built work | 0 | 0 | 19 | 0 | 0 | 0% |
| PF | Platform rules (PRD Part 4; Admin 10.3 to 10.7) | 0 | 0 | 22 | 0 | 0 | 0% |
| MS | Masters v3 (PRD Part 12) | 0 | 0 | 11 | 0 | 0 | 0% |
| PY | Workers and Payroll (PRD Part 11) | 0 | 0 | 29 | 0 | 0 | 0% |
| OP | Operations v3 additions (PRD Part 6) | 0 | 0 | 15 | 0 | 0 | 0% |
| PC | Processing (PRD Part 7; switch) | 0 | 0 | 17 | 0 | 0 | 0% |
| IV | Inventory v3 (PRD Part 8) | 0 | 0 | 20 | 0 | 0 | 0% |
| 7 | Sales with Dispatch Gatepass (PRD Part 9) | 2 | 0 | 37 | 0 | 0 | 5% |
| 8 | Finance (PRD Part 10) | 5 | 15 | 64 | 0 | 0 | 10% |
| 9 | Gate (v2; superseded by v3) | 0 | 11 | 11 | 0 | 0 | 100% |
| 10 | Dashboard (PRD Part 5) | 0 | 2 | 13 | 0 | 0 | 0% |
| 11 | Reports (PRD Part 13) | 0 | 0 | 22 | 0 | 0 | 0% |
| 12 | Admin: Settings and Audit (PRD Part 14) | 0 | 0 | 7 | 0 | 0 | 0% |
| 13 | Golden scenario (PRD Part 15) | 0 | 0 | 8 | 0 | 0 | 0% |
| 14 | Packaging and release | 0 | 0 | 16 | 0 | 0 | 0% |
| | **Overall** | **160** | **29** | **465** | **0** | **0** | **37%** |

"% done" = Done ÷ (Total − Superseded). The release step (P14-16) requires every step DONE or deferred in writing by the client.

## Next 5 steps

All dependencies of these are DONE.

1. **P6R-01** (TODO): menu tree and permission table to v3 in code. Fixes the one failing test (`tests/test_permissions.py::test_code_table_is_the_prd_table_verbatim`).
2. **P6R-04** (TODO): new stock places, source types and waste types (new migrations).
3. **P6R-05** (TODO): Worker Ledger, the fourth book.
4. **P6R-06** (TODO): Settings defaults and number series v3.
5. **P6R-07** (TODO): formulas v3 (F-01 to F-50) against the oracle.

Also open, not a step: apply server migrations 20270102 to 20270114 to `stockflowdev` once the owner agrees.

## Blocked by client

**Nothing is blocked.** On 17 Dec 2026 the project owner decided: where something is incomplete, build a flexible version that can be changed later. PRD v3 (21 Dec 2026) answered many earlier items; those are listed under "Answered by PRD v3" and are built by the steps named there.

### Flexible options

"Built by default" is what the steps build; the other options must be reachable from the place named without rewriting saved data, unless marked "new work".

**Added beyond the PRD** (check these with the client): For Month on Purchase Bill, expense approval setting, User Name sign-in (PD-21), print templates (PD-23), job work order field (PD-25), bounce charge (PD-27), extra number series (PD-50), an offline sign-in day limit (EQ-06), optional sales tax (OQ-08), server function for users (EQ-11), failed-login limits, legacy switches for retired v2 features (ADR-0004 §3), and a developer-only STOCKFLOW_DEV_ROLE that the built app ignores.

| Item | Question | Built by default | Other options | Where to change | Steps |
| --- | --- | --- | --- | --- | --- |
| OQ-01 | Sizing charged per beam or per lb? | Both; default per beam | Either | Party / Sizing Input Rate Basis | P3-11, P5-09 |
| OQ-02 | Per-pick conversion rates per meter or per yard? | Per pick per meter | Per pick per yard | Settings: pick rate unit | P6R-07, P7-18 |
| OQ-03 | Shifts and hours? | 2 × 12 h | Any shifts | Lists: Shifts | MS-06 |
| OQ-04 | Manager records payments and receipts? | Off | Allow | Roles and Permissions | P1-13, P8-08 |
| OQ-05 | Viewer sees money cards and finance reports? | No | Allow | Roles and Permissions | P1-13, P10-07 |
| OQ-06 | Over-limit buyers warn or block? | Warn | Block | Settings default; per party | P4-01 |
| OQ-07 | Overheads by meters or picks? | Meters | Picks | Settings: overhead sharing | P8-58 |
| OQ-08 | Sales tax? | Off | Single rate on top | Settings: sales tax | P7-21 to P7-23, P11-17 |
| OQ-09 | More than one company or location? | One; keys reserved | Multi-company (new work) | Data model | P3-03 |
| OQ-10 | Gatepass for cloth sent to a processor? | No gatepass; Processing Challan | Legacy outward gatepass switch | Feature Control (legacy) | PC-04, P6R-08 |
| OQ-11 | Contract pay earned at Doffing or from Daily Production? | At Doffing | Daily Production meters | Settings: contract earning event | PY-05, PY-29 |
| OQ-12 | Contract rates by grade or loom type? | By quality and grade | Loom-type rows | Rate Card | PY-03 |
| OQ-13 | Helpers, knotters, packers on contract? | All four bases available | — | Rate Card | PY-03, PY-06, PC-10 |
| OQ-14 | Advance recovery? | Full for Advance, instalments for Loan | Any plan per advance | Advance Recovery Plan | PY-11 |
| OQ-15 | Printer charge basis and loss %? | Per meter received, 6% | Per meter sent, per piece; any % | Process Types | MS-08 |
| OQ-16 | Packing in-house, outside or both; pack sizes? | Both | In-house Packing off | Feature Control; Packing Specs | PC-10, MS-09 |
| OQ-17 | Default waste action? | Per waste type, no global default | Any action | Lists: Waste Types | MS-06, IV-07 |
| OQ-18 | Labels in Urdu, English or both? | English labels, help in both | Urdu or both per user | Users: Language | PF-21 |
| OQ-19 | Charge a weaving-fault return to the weaver? | Off | On | Settings | P7-24 |
| PD-02 | Rounding | Full precision; display money 2, lbs 2, meters 1, pieces 0 | Places; per line or total | Settings: rounding | P14-14 |
| PD-13 | Supplier warning threshold; 0 limit | Warn over supplier limit; threshold off | Set a threshold | Settings | P5-07 |
| PD-19 | Meezan Bank example | Balances from lines | — | n/a | P13-03 |
| PD-21 | User Name vs email sign-in | Either | Email only | Users | P1-15 |
| PD-23 | Print layouts | Simple default templates | Client's layouts | Print templates | P5-33, P7-11, P7-30, PC-04, PY-20, PY-23 |
| PD-26 | Who adds purchase bills, transfers, cash closing | Owner and Accountant | Any roles | Roles and Permissions | P8-03, P8-27, P8-30 |
| PD-27 | Bounce charge | Optional, default 0 | Any amount | Cheque Register | P8-20 |
| PD-29 | Flag holders | Owner all; Accountant costs and salaries; new four flags Owner only | Any role | Roles and Permissions | P6R-02 |
| PD-32 | Sheet numbering | SAL-YYYY-MM plus a letter; CPS- series | Another format (new work) | Number series | PY-14, PY-18 |
| PD-33 | Party opening balance permission | Manual-ledger permission | Whoever adds parties | Roles and Permissions | P4-03, IV-17 |
| PD-34 | RPM defaults | Automatic 144; Air Jet typed | Any | Settings | P4-13 |
| PD-35 | Manager and accounts | No accounts shown | Names without balances | Roles and Permissions | P8-35 |
| PD-42 to PD-45 | Menu tree vs section text (Daily Production switch, Fents and Where-Is tabs, fents in Other Sales, Jobs list) | Follow the specific sections | — | n/a | OP-11, IV-04, P7-34, MS-06 |
| PD-46 | Earning split without Daily Production | Loom's default weavers by shift; user may type a split | Manual % only | Doffing | PY-05 |
| PD-47 | Worker balance with adjustments | F-41 (with adjustments) | — | n/a | P6R-05 |
| PD-48 | Golden Akram balance | Week-of-14-12 check as printed; full ledger asserted apart | — | Tests | P13-08 |
| PD-49 | PR- vs PR-P- | Match the full prefix plus digits | — | Number series | P6R-06 |
| PD-50 | Missing number series | A Settings prefix for each | Any prefix | Settings: prefixes | P6R-06, P12-03 |
| PD-51 | "As v2" permission rows; rows v3 lacks | v2 values; uncovered rows Owner only | Any | Roles and Permissions | P6R-01, P6R-02 |
| PD-52 | Which "rates" are Owner-only | Rate fields Owner-edit | Per field in Field Visibility | Field Visibility | MS-01, MS-03, PF-07 |
| PD-53 | Flags vs Field Visibility | Flag gives the default; a rule may widen it | Flag always wins | Field Visibility | PF-05, PF-07 |
| PD-54 | Packed cost basis | Per meter and per piece, both shown | One basis | Cost Sheet | PC-07, P8-63 |
| PD-55, PD-57 | Approvals and Pending Exits cards | Approvals card for the Owner; Pending Exits as a list, card behind a switch | Card always on | Dashboard | P10-12, P10-13 |
| PD-56 | Return Amount row shifted | Amount = lbs × rate; ledger Debit | — | n/a | OP-02 |
| PD-58 | Two opening entry points | One stored opening per party / worker, editable from either | — | Opening wizard | IV-17 |
| PD-59 | Two "bana expected" figures | Production figure as information; warnings by F-18 | — | n/a | P6R-14 |
| PD-60 to PD-68 | Field Guide vs PRD | PRD values | — | n/a | PY-01, PY-26, MS-06, P6R-01, PF-01, PF-12, P6R-06, MS-05 |
| PD-69 | Discount share on a return | Pro rata by line amount | No share | Sales Return | P7-13 |
| PD-70 | Per-meter job-work basis | Meters × Rate | — | Job Work Order | P6R-18, P7-25 |
| PD-71 | Per-beam and per-day earnings in the Cost Sheet | Separate lines, included by a setting | Excluded | Settings | P8-62 |
| PD-72 | Advance recovery on sheets | Allocation against the advance, no second ledger line | Deduction line | Pay sheets | PY-15, PY-19, PY-22 |
| PD-73 | Advance approval "X days of earnings" | Amount limit only | Days rule (new work) | Settings | PY-11 |
| PD-74 | Cost of reused waste and BE-yarn | Source lot cost per lb | Zero cost | Settings | IV-07, P6R-16 |
| PD-75 | Sizing claim | Optional debit note | None | Sizing Output | P6R-12 |
| PD-76 | Which bill a debit note reduces | Source bill first, rest as advance | — | Debit note | P6R-10, PC-07 |
| PD-77 | Cost Sheet profit example | F-33 (COGS) | — | n/a | P8-55 |
| PD-78 | Invoice cost after month lock | Invoice keeps at-save cost, shown provisional; reports use final | Rewrite invoice cost (new work) | Reports | P8-59 |
| PD-79 | Opening wizard with Month lock off | Owner may close it by hand | Only by locking | Opening wizard | IV-16 |
| PD-80 | Write-off sign | Adds to the worker balance; in the integrity check | — | n/a | PY-11, PY-28 |
| PD-81 | Return charged to weaver: deduction or adjustment | Earning adjustment | Deduction (setting) | Settings | P7-24 |
| EQ-01 | Precision | See PD-02 | — | Settings | P14-14 |
| EQ-02 | Offline numbers | No device code (BE-0045) | Device code per PC | Settings per PC | P3-02, P14-09 |
| EQ-03 | PCs writing offline at once | Several, server re-checks | Single writer | Deployment | P14-09 |
| EQ-04 | Aging basis | Invoice date | Due date | Settings | P11-12 |
| EQ-05 | Offline credit check | Party Warn/Block, server re-checks | Block over-limit offline | Settings | P7-09 |
| EQ-06 | Offline login | **Decided:** works, 3 days | Other limit | Settings | P1-16 |
| EQ-07 | Local encryption | OS user account only | SQLCipher (new work) | Build | P14-10 |
| EQ-08 | Backups | Daily, 30 days, plus Supabase | Schedule, days, folder | Settings | P14-11 |
| EQ-09 | OS versions | Windows 10/11, Ubuntu 22.04+, Debian 12+ | Edit list | Release checklist | P14-12 |
| EQ-10 | Night-shift day boundary | Shift start date | Day-start hour | Settings | P5-28 |
| EQ-11 | User creation | Server function | Supabase dashboard | Deployment | P1-14 |
| EQ-12 | Code signing | Unsigned with checksums | Sign | Build config | P14-13 |
| EQ-13 | Switch-off while another PC holds unsynced records | Late records refused into Sync Conflicts | Switch-off only when all PCs synced | Feature Control | PF-02 |
| ADR-0004 | Built v2 features v3 drops (inward and sizing gatepasses, Waste Sale, production pay, B-grade deduction, bana posting options, old prefixes) | Off (v3 behaviour); saved records readable and cancellable | Legacy switch on | Feature Control (legacy) | P6R-08, P6R-14, P6R-19, PY-29 |

### Answered by PRD v3

These left the Flexible options table. Where the built default differs, the named step changes it.

| Item | PRD v3 answer | Built default differs? | Step |
| --- | --- | --- | --- |
| PD-01 | Bana warning per beam at Beam Finished | Yes (warns per entry) | P6R-16 |
| PD-03, PD-05, PD-07, PD-08, PD-09, PD-11, PD-12, PD-16, PD-18, PD-25, PD-30, PD-38 | As built or planned | No | — |
| PD-04 | Than cost provisional, final at lock | Partly | P6R-15, P8-59 |
| PD-06 | Bana waste at Beam Finished | No; other options to legacy | P6R-14 |
| PD-10 | Earnings by doffing date | Yes (planned production date) | P8-62 |
| PD-14 | Advance or refund, user chooses | Yes | P7-16 |
| PD-15, PD-36 | Direct Beam Receipt (DB-), bought beams too | Yes (SO-, client only) | OP-05 to OP-08 |
| PD-17 | Pending approval | Yes (planned warn only) | P8-39 |
| PD-20 | OT factor per employee | Yes | PY-01 |
| PD-22, PD-41 | Seven-step Opening wizard; worker openings to the Worker Ledger | Yes | IV-16 to IV-18 |
| PD-24, PD-31 | Waste sold as Other Sale; no WS- | Yes | P6R-19, IV-10 |
| PD-28 | Grade-wise rates and regrade adjustments | Yes | PY-03, IV-12, PY-29 |
| PD-37 | Client Yarn Return form | Yes (no screen) | OP-14 |
| PD-39 | Field Visibility per field, role and user | Yes (`cost_fields`) | PF-05 |
| PD-40 | Stock value at every place | Yes (yarn only) | IV-01 |

### Coverage of the PRD v3 menu (Part 3 §3.1)

| Sub-menu | Steps |
| --- | --- |
| 1 Dashboard | P10-01 to P10-13 |
| 2.1 Bora Entry | P6R-08, P6R-09, P6R-10 |
| 2.2 Yarn Purchase Return | OP-01 to OP-04 |
| 2.3 Sizing Input | P6R-08, P6R-11 |
| 2.4 Sizing Output | P6R-08, P6R-12 |
| 2.5 Direct Beam Receipt | OP-05 to OP-08 |
| 2.6 Beam Loading, Transfer and Finish | P6R-13, P6R-16, OP-09, OP-10 |
| 2.7 Daily Production | P6R-14, OP-11, OP-12 |
| 2.8 Doffing | P6R-15, PY-05 |
| 2.9 Loom Status Board | P6R-17, OP-13 |
| 2.10 Job Work Orders | P6R-18, OP-14 |
| 3.1 Send for Processing | PC-02 to PC-05 |
| 3.2 Receive from Processing | PC-06 to PC-09 |
| 3.3 In-house Packing | PC-10, PC-11 |
| 3.4 Unpack / Re-process | PC-12, PC-13 |
| 3.5 Stock at Processors and Reconciliation | PC-14, PC-15 |
| 4.1 Stock Summary | IV-01, IV-02 |
| 4.2 Yarn Stock | IV-03 |
| 4.3 Beam Stock | IV-03 |
| 4.4 Cloth Stock | IV-04, IV-05 |
| 4.5 Waste Stock and Waste Disposal | IV-06 to IV-11 |
| 4.6 Than Tools | IV-12, IV-13 |
| 4.7 Yarn Use Change | IV-14 |
| 4.8 Stock Adjustment | IV-15 |
| 4.9 Opening Stock | IV-16 to IV-18 |
| 4.10 Stock Movement History | IV-19 |
| 5.1 Sales Invoice | P7-01 to P7-11 |
| 5.2 Dispatch Gatepass | P7-26 to P7-30, P7-32 |
| 5.3 Gatepass Register | P7-31 |
| 5.4 Sales Return | P7-12 to P7-16, P7-24 |
| 5.5 Job Work Delivery and Conversion Bill | P7-17 to P7-20, P7-25 |
| 5.6 Other Sales | P7-33 to P7-36 |
| 6.1 Payables | P8-01 to P8-06, P8-61 |
| 6.2 Make Payment | P8-07 to P8-10 |
| 6.3 Receivables | P8-11, P8-12 |
| 6.4 Receive Payment | P8-13 to P8-16 |
| 6.5 Party Ledger | P8-21 to P8-24 |
| 6.6 Cheque Register | P8-17 to P8-20 |
| 6.7 Cash and Bank Book | P8-25 to P8-34 |
| 6.8 Daily Expenses | P8-35 to P8-39 |
| 6.9 Monthly Cost Sheet | P8-54, P8-55, P8-57 to P8-60, P8-62, P8-63 |
| 7.1 Employees | PY-01, PY-02 |
| 7.2 Contract Rate Card | PY-03, PY-04 |
| 7.3 Attendance | PY-09 |
| 7.4 Contract Earnings | PY-05 to PY-08 |
| 7.5 Advances and Loans | PY-10 to PY-13 |
| 7.6 Salary Sheet | PY-14 to PY-17 |
| 7.7 Contract Pay Sheet | PY-18 to PY-20 |
| 7.8 Pay Worker | PY-21 to PY-25 |
| 7.9 Worker Ledger | PY-26 |
| 8.1 Parties | MS-01, MS-02 |
| 8.2 Quality Master | MS-03, MS-04 |
| 8.3 Looms | MS-05 |
| 8.4 Process Types and Designs | MS-08 to MS-10 |
| 8.5 Expense Heads | P4-14 to P4-16, MS-11 |
| 8.6 Cash and Bank Accounts | P4-17 to P4-19, PF-14 |
| 8.7 Lists | MS-06, MS-07 |
| 9.1 Production | P11-03 to P11-05 |
| 9.2 Stock | P11-06, P11-07 |
| 9.3 Wastage | P11-08 to P11-10, P11-18 |
| 9.4 Processing | P11-19 |
| 9.5 Finance | P11-11 to P11-14 |
| 9.6 Payroll | P11-20, P11-21 |
| 9.7 Cost and Profit | P11-15, P11-16 |
| 10.1 Users | P1-10, P1-11, P1-18, PF-21 |
| 10.2 Roles and Permissions | P6R-01 to P6R-03 |
| 10.3 Field Visibility | PF-04 to PF-07 |
| 10.4 Feature Control | PF-01 to PF-03 |
| 10.5 Field Help | PF-08 to PF-12 |
| 10.6 Audit Log | PF-15, P12-05, P12-06 |
| 10.7 Integrity Check | PF-17, PF-18 |
| 10.8 Settings | P6R-06, P12-01 to P12-03 |

### Coverage of V3_DELTA rows (action other than "keep")

| V3_DELTA rows | Steps |
| --- | --- |
| 1 | P6R-01 |
| 2 | P6R-05 |
| 3 | PF-02 |
| 4 | PF-13, PF-14 |
| 5 | PF-04 to PF-07 |
| 6 | PF-01 to PF-03 |
| 7 | PF-08 to PF-12 |
| 8 | PF-16 |
| 9, 141 (keep; confirmed by tests) | PF-22 |
| 10 | PF-19, PF-20 |
| 11 | PF-21 |
| 12 | P10-07 |
| 13, 15 | P10-03 |
| 14 | P10-09 |
| 16 | P10-10 to P10-13 |
| 17 | P10-04 |
| 18 | P10-05, P10-06, P10-12 |
| 19 | P6R-08 |
| 20, 21, 23 | P6R-09 |
| 22 | P6R-10 |
| 24 | OP-01 to OP-04 |
| 25, 26 | P6R-11 |
| 27 | P6R-12, IV-11 |
| 28 | OP-05 to OP-08 |
| 29 | P6R-13, PY-06 |
| 30 | OP-09, OP-10 |
| 31 | P6R-16 |
| 32 | MS-05, P6R-13 |
| 33 | P6R-14, OP-11 |
| 34 | P6R-14, PY-29 |
| 35 | P6R-14, P6R-16 |
| 36 | P6R-14 |
| 37 | OP-11, OP-12 |
| 38, 39, 43, 44 | P6R-15 |
| 40 | PY-05 |
| 41 | PY-07 |
| 42 | P6R-15, P8-59 |
| 45 | P6R-17, OP-13 |
| 46 | P6R-18, OP-14 |
| 47 | P6R-04 |
| 48 | PC-01 |
| 49 | MS-08 |
| 50 | PC-02 to PC-05 |
| 51 | PC-06 to PC-09 |
| 52 | PC-10, PC-11 |
| 53 | PC-12, PC-13 |
| 54 | PC-14, PC-15 |
| 55, 56 | IV-01, IV-02 |
| 57, 58 | IV-03 |
| 59 | IV-04, IV-05 |
| 60 | P6R-04, MS-06 |
| 61 | P6R-19, IV-06 to IV-10 |
| 62 | IV-11 |
| 63 | IV-12, IV-13 |
| 64 | IV-14 |
| 65 | IV-15 |
| 66 | IV-16 to IV-18 |
| 67 | P6R-04, IV-19 |
| 68 | P7-01 to P7-03 |
| 69, 70 | P7-02 |
| 71 | P7-05 |
| 72 (keep; under the switch) | P7-04, P7-08 |
| 73 | P7-26 to P7-30 |
| 74 | P7-31 |
| 75 | P6R-08 (Phase 9 superseded) |
| 76 | P7-12 to P7-16, P7-24 |
| 77 | P7-25, P7-19, P7-20 |
| 78 | P7-33 to P7-36 |
| 79 | P8-61 |
| 83 | P8-21 |
| 84 | P8-17 to P8-20 |
| 85 | P8-25 |
| 86 | P8-39, MS-11 |
| 87 | PY-10 to PY-29 (P8-40 to P8-53 superseded) |
| 88 | P8-54, P8-55, P8-59, P8-62, P8-63 |
| 89 | P8-55 |
| 90 | PY-01, PY-02 |
| 91 | PY-03, PY-04 |
| 92 | PY-09 |
| 93 | PY-07, PY-08 |
| 94 | PY-10 to PY-13 |
| 95 | PY-14 to PY-17 |
| 96 | PY-18 to PY-20 |
| 97 | PY-21 to PY-25 |
| 98 | PY-26 |
| 99 | PY-29 |
| 100 | PY-27 |
| 101 | MS-01, MS-02 |
| 102 | MS-03, MS-04 |
| 103 | MS-05 |
| 104 | MS-06, MS-07 |
| 105 | MS-08 to MS-10 |
| 107 | P11-01 |
| 108 | P11-04, P11-05 |
| 109 | P11-07 |
| 110 | P11-18 |
| 111 | P11-19 |
| 112 | P11-14 |
| 113 | P11-20, P11-21 |
| 114 | P11-15, P11-16 |
| 115 | P11-22 |
| 116 | PF-21 |
| 117 | P6R-01 to P6R-03 |
| 118 | P6R-01, P6R-02 |
| 119 | P7-32 |
| 120 | PF-15, P12-05 |
| 121 | PF-17, PF-18 |
| 122 | P6R-06, P12-02 |
| 123 | P6R-06, P12-03 |
| 124 to 137 | P6R-07 |
| 138 | CC column of every step; P14-15 |
| 139 | PF-17, OP-15, PC-17, IV-20, P7-37, P8-64, PY-28 |
| 140 | P13-01 to P13-08 |

## Phase 0: Foundation in the starter

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0-01 | App shell: 9 PRD modules in the sidebar, status bar sync state | Part 3 §3.1 | PERM-01 | none | DA | UI smoke test sees 9 modules and the sync counts | DONE | `src/stockflow/ui/main_window.py`; `tests/test_ui_smoke.py::test_main_window_shows_prd_modules` |
| P0-02 | Per-user paths, config file/env, secret keys refused | Part 12 §9.4 | PERM-E4 | none | RE, SE | Config tests pass | DONE | `src/stockflow/config.py`; `tests/test_money_and_config.py::test_secret_keys_are_refused`, `::test_config_refuses_service_role_from_env` |
| P0-03 | Exact decimals for money and quantities; float refused | Part 14 | FIN-E3, INV-E5 | none | DE | Money test passes | DONE | `src/stockflow/domain/money.py`; `tests/test_money_and_config.py::test_float_money_is_refused` (rounding is EQ-01) |
| P0-04 | SQLite pragmas (WAL, FULL, FKs) and one-transaction helper | ADR-0001 | SYNC-02 | none | OS | Pragma, rollback and second-writer tests pass | DONE | `src/stockflow/infrastructure/db/connection.py`; `tests/test_database.py::test_connection_pragmas`, `::test_transaction_rolls_back_on_error` |
| P0-05 | Local migration runner (numbered files, user_version, newer DB refused) | ADR-0001 | SYNC-17 | P0-04 | RE | Latest/idempotent and newer-database tests pass | DONE | `src/stockflow/infrastructure/db/migrations.py`; `tests/test_database.py::test_migrations_reach_latest_and_are_idempotent`, `::test_newer_database_is_refused` |
| P0-06 | Test the automatic backup taken before a local migration | ADR-0001 | SYNC-17 | P0-05 | RE, QA | Test upgrades a populated v1 database with a second migration and restores the backup file | DONE | `tests/test_database.py::test_upgrade_backs_up_populated_database_and_backup_restores` |
| P0-07 | Outbox and audit written in the same transaction as business rows | Part 3 §3.4 | SYNC-01, SYNC-03, BR-10 | P0-04 | OS, TI | Atomicity tests pass | DONE | `src/stockflow/sync/outbox.py`; `tests/test_offline_sync.py::test_offline_create_writes_row_outbox_and_audit_together`, `::test_failed_insert_leaves_nothing_behind` |
| P0-08 | Push sync engine: ordering, backoff, duplicate, conflict, rejection | ADR-0001 | SYNC-05, SYNC-06, SYNC-07, SYNC-08, SYNC-10 | P0-07 | OS | Engine tests with fake server pass | DONE | `src/stockflow/sync/engine.py`; `tests/test_offline_sync.py` (network, duplicate, rebase, conflict, rejection, auth tests) |
| P0-09 | Sync worker on its own QThread with its own connection | ADR-0001 | SYNC-16 | P0-08 | OS, DA | A test starts the worker thread, syncs one row with a fake gateway, emits status and shuts down cleanly | DONE | `tests/test_sync_worker.py::test_worker_syncs_on_its_own_thread_and_stops_cleanly` |
| P0-10 | Supabase gateway: sign-in, keyring session, RPC error mapping | ADR-0001 | SYNC-07, SYNC-20, PERM-E4 | P0-02 | SE, OS | Tests of the error mapping pass, and sign-in + one RPC succeed against a staging project | DONE | `tests/test_gateway.py`; 17 Dec 2026 against the development project: sign-in, `sf_pull_parties` succeeded, `sf_upsert_party` answered with its own validation reason |
| P0-11 | Worked example: Parties subset (local table, service, page, applier) | Part 10 §7.1 | BR-80, SYNC-10 | P0-07, P0-01, P0-03 | FB | Service, sync and UI tests pass | DONE | `src/stockflow/services/party_service.py`, `ui/pages/parties.py`; `tests/test_offline_sync.py::test_viewer_and_manager_permissions`, `tests/test_ui_smoke.py::test_parties_page_saves_and_lists` |
| P0-12 | Server foundation: app_user, role_permission, applied_doc, audit, party RPC + pull, RLS; verified on PostgreSQL | Part 12 §9.2 | PERM-02, SYNC-03, SYNC-04 | none | SE, QA | `local_stub_auth.sql` + migrations + `rpc_test.sql` print `RPC checks passed` and `RLS checks passed` | DONE | 17 Dec 2026: `tools/test_server_sql.sh` on PostgreSQL 17.12 printed `RPC checks passed` and `RLS checks passed` |
| P0-13 | Static gates: ruff check, ruff format, mypy | ADR-0001 | SYNC-01 | none | QA | All three commands pass | DONE | Run 17 Dec 2026: clean, 25 source files typed |
| P0-14 | Formula oracle and skills/rules pack validator | Part 14 | F-01, F-35 | none | DE, QA | Both scripts pass | DONE | Run 17 Dec 2026: `formula_oracle.py` ALL FORMULA CHECKS PASSED; `tools/validate_pack.py` passed |
| P0-15 | Put the project under git; first CI run green on Windows, Linux and server-sql | ADR-0001 | SYNC-17 | P0-13 | RE, QA | CI run id recorded here with all three jobs green (needs a remote chosen by the owner) | DONE | private repo `0xalihaider/stockflowv2`; CI run 49927944133: server-sql, Windows and Linux green |
| P0-16 | Linux build script produces a tarball that starts | ADR-0001 | SYNC-17 | P0-13 | RE | `packaging/linux/build.sh` succeeds and the built app starts offscreen | DONE | 17 Dec 2026: `packaging/linux/build.sh` built the tarball; unpacked app ran offscreen, created schema v1, scheduled a retry for an unreachable server |
| P0-17 | Windows installer script produces a setup .exe | ADR-0001 | SYNC-17 | P0-15 | RE | `packaging/windows/build.ps1` succeeds on Windows or CI | DONE | CI run 49931005233 (commit 0aa060d) built `StockFlow-Setup-0.1.0.exe`; installing it is P14-04 |

## Phase 1: Auth and roles

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1-01 | Sub-menu navigation: every PRD sub-menu has its own page slot (Parties moves under Masters) | Part 3 §3.1 | PERM-01 | P0-01 | DA | UI test opens each of the PRD sub-menus; Parties sits under Masters | DONE | `domain/menu.py`, `ui/main_window.py`; `tests/test_ui_smoke.py::test_every_prd_sub_menu_has_its_own_page` |
| P1-02 | Server permission model: full PRD permission table per sub-menu, special flags, setting cells | Part 12 §9.2 | PERM-02, PERM-12, PERM-E1 | P0-12 | SE, QA | New migration seeds every table row; SQL test compares role x row x action with PERMISSIONS_REFERENCE §2 | DONE | `supabase/migrations/20261218000000_permissions.sql`; `supabase/tests/permissions_test.sql` compares every role x row x action; `tests/test_permissions.py` pins it to PERMISSIONS_REFERENCE §2 (PostgreSQL 16.15). Not applied to the development project |
| P1-03 | Local permission cache and one service-level check used by all services | Part 12 §9.2 | PERM-E1, PERM-E5, PERM-E6 | P1-02 | SE, FB | Generated test covers role x row x action; `party_service` uses the shared check, no local role sets | DONE | `services/permission_service.py`, `domain/session.py`, local migration 0002; `tests/test_permission_service.py` (role x row x action); `party_service` uses the shared check |
| P1-04 | Custom roles: replace the four-value role constraint with a role table (copy and tick) | Part 12 §9.2 | PERM-02 | P1-02 | SE | SQL test: a Guard role can add gatepasses only | DONE | `supabase/migrations/20261219000000_custom_roles.sql`; `supabase/tests/roles_test.sql` (Guard role adds gatepasses only; retired role grants nothing) |
| P1-05 | Sign-in service: background sign-in, role and permissions loaded from app_user, sign-out; session shared with the sync worker | Part 12 §9.1 | PERM-04, SYNC-20, PERM-E5 | P1-03, P0-10, P0-09 | SE, OS, DA | Tests with fake auth: owner/inactive/wrong password; `current_role` dev shortcut removed | DONE | `services/auth_service.py`, `sf_my_profile` (migration 20261220), locked gateway sessions; `tests/test_auth_service.py`, `tests/test_gateway.py`, `supabase/tests/profile_test.sql`. `current_role` removed (source runs may set STOCKFLOW_DEV_ROLE) |
| P1-06 | Sign-in screen (email and password, first sign-in needs internet) | Part 12 §9.1 | SYNC-20, PERM-04 | P1-05 | SE, DA, FB | pytest-qt: failed and successful sign-in; UI stays responsive | DONE | `ui/sign_in.py`, `ui/controller.py`, `sync/runner.py`; `tests/test_sign_in_ui.py` (failed, successful, slow server, sign-out) |
| P1-07 | Hide menus, buttons and cost/salary columns by loaded permissions | Part 12 §9.2 | PERM-01, PERM-09 | P1-05, P1-01 | SE, DA | UI test per role: only permitted menus are visible | DONE | `ui/main_window.py`, `ui/columns.py`; `tests/test_permission_ui.py` (four roles and a Guard role). No current grid has a cost or salary column yet; screens tag theirs when built |
| P1-08 | User changes own password at first login | Part 12 §9.1 | PERM-04 | P1-06 | SE | Test: flagged user cannot reach the main window before changing the password | DONE | `ui/change_password.py`, `sf_password_changed` (migration 20261221); `tests/test_sign_in_ui.py` (no main window before the change), `supabase/tests/profile_test.sql` |
| P1-09 | Audit Login and Failed login on the server | Part 12 §9.3 | BR-10, PERM-11 | P1-05 | SE | SQL test: both actions recorded; client cannot insert arbitrary audit rows | DONE | `supabase/migrations/20261222000000_audit.sql`; `supabase/tests/audit_test.sql` (both actions recorded; no client insert; update, delete and truncate refused); `tests/test_auth_service.py`. Offline sign-ins are not recorded on the server |
| P1-10 | Admin > Users: list, role change, activate/deactivate RPCs; last active Owner protected | Part 12 §9.1 | PERM-03, PERM-04, BR-07 | P1-02 | SE, TI | SQL test: Owner only; removing the last active Owner is rejected; changes audited | DONE | `supabase/migrations/20261223000000_users.sql`; `supabase/tests/users_test.sql` (Owner only, last active Owner protected, reason required, audited) |
| P1-11 | Admin > Users page (online only) | Part 12 §9.1 | PERM-03 | P1-10, P1-07 | FB, DA | pytest-qt: list, change role, deactivate; hidden for other roles | DONE | `ui/pages/users.py`, `services/user_admin_service.py`; `tests/test_users_page.py` (list, role change, deactivate, offline, hidden for other roles) |
| P1-12 | Admin > Roles and Permissions: RPCs to copy a role and tick permissions | Part 12 §9.2 | PERM-02, PERM-12, BR-10 | P1-04, P1-10 | SE | SQL test: Owner only; permission change audited | DONE | `supabase/migrations/20261224000000_role_admin.sql`; `supabase/tests/setperm_test.sql` (Owner only, Owner role locked, reason required, old and new values audited) |
| P1-13 | Admin > Roles and Permissions page, including the (setting) cells | Part 12 §9.2 | PERM-12 | P1-12, P1-07 | FB, DA | pytest-qt: copy role and save ticks; (setting) cells start Off and are chosen at first-run setup (OQ-04, OQ-05) | DONE | `ui/pages/roles.py`, `ui/setup_dialog.py`, migration 20261225; `tests/test_roles_page.py`, `supabase/tests/setperm_test.sql`. Setting cells stay Off until the Owner ticks them |
| P1-14 | Server function (Edge Function, holds the secret key server-side) to create users and reset passwords | Part 12 §9.1 | PERM-03, PERM-04 | P1-11 | SE | Test: Owner only; other roles refused; no secret key in app, installer or repo; dashboard creation still works (EQ-11) | DONE | `supabase/functions/admin-users/` (7 Deno tests, CI job `edge-functions`), `sf_admin_password_reset` (migration 20261226), `tests/test_no_secrets.py`; dashboard creation is covered by `sf_admin_link_user`. NOT deployed; live check pending |
| P1-15 | Sign in by User Name or email | Part 12 §9.1 | PERM-04 | P1-06 | SE | Tests: both identifiers sign in; unknown name gives the same error as a wrong password (PD-21) | DONE | `supabase/functions/name-sign-in/` (5 Deno tests), gateway picks email or user name; `tests/test_gateway.py`, `tests/test_auth_service.py` (same error for unknown name and wrong password). NOT deployed; live check pending |
| P1-16 | Offline sign-in: salted slow-hash verifier in the OS keyring for users who signed in online on this PC | ADR-0001 | SYNC-20, PERM-E5 | P1-06 | SE, OS | Tests: right and wrong password offline; expired after the Settings limit (default 3 days); deactivation applies at next sync; never signed in here = refused; server session resumes when back online (EQ-06) | DONE | `services/offline_login.py` (scrypt verifier in the keyring, 3 days, app_setting `offline_login_days`), `check_current_user` at each sync; `tests/test_offline_login.py`, `tests/test_gateway.py`, `tests/test_sync_worker.py` |
| P1-17 | Sign-in screen offline path and 'offline' indicator | ADR-0001 | SYNC-20, SYNC-16 | P1-16, P1-06 | SE, DA, QA | pytest-qt: app restarted with no network signs in and saves a record | DONE | `ui/main_window.py` Offline sign-in indicator; `tests/test_sign_in_ui.py::test_restarted_without_network_the_user_signs_in_and_saves_a_record` |
| P1-18 | Admin > Users: add user and reset password | Part 12 §9.1 | PERM-03, PERM-04 | P1-14, P1-11 | SE, FB | pytest-qt: Owner adds and resets; disabled offline | DONE | `ui/pages/users.py`, `gateway.call_function`, phone via migration 20261227; `tests/test_users_page.py` (add, link dashboard sign-in, reset, disabled offline). Live check needs the deployed function |
| P1-19 | One saved session per user (keyring key per user); required before multi-user use | ADR-0002 | SYNC-22, SYNC-20 | P1-05 | SE, OS | Test: two users sign in on one PC and both sessions resume separately | DONE | `supabase_gateway.py` keyring key per user; `tests/test_gateway.py::test_two_users_on_one_pc_each_keep_their_own_session` |

## Phase 2: Sync completion

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P2-01 | Make the pull cursor safe: change_id is assigned before commit, so a slow commit can be skipped | ADR-0001 | SYNC-11 | P0-12 | OS, SE | Concurrency SQL test with two sessions shows no missed row | DONE | `20261228000000_pull_cursor.sql`; `supabase/tests/pull_cursor_check.sh` (two sessions) |
| P2-02 | Gateway pull method (call_rpc treats a list result as rejected) | ADR-0001 | SYNC-11 | P0-10 | OS | Test: list results are returned; transient and auth errors map as for push | DONE | `supabase_gateway.pull`; `tests/test_gateway.py` pull tests |
| P2-03 | Pull engine: cursors per stream, one transaction per batch, pending local edits kept | ADR-0001 | SYNC-10, SYNC-11, SYNC-18 | P2-01, P2-02 | OS | Tests: resume from cursor, crash mid-batch, server row never overwrites an unsent local edit | DONE | `sync/pull.py`; `tests/test_pull.py` (resume, crash, local edit kept) |
| P2-04 | Pull Parties, app settings of the signed-in user (role, permissions) | Part 12 §9.2 | SYNC-11, PERM-E5 | P2-03, P1-05 | OS, SE | Two local databases converge through the fake server | DONE | `20261229000000_pull_parties_text.sql`; `tests/test_convergence.py`; `supabase/tests/pull_test.sql` |
| P2-05 | Conflict service: list rejected/conflict items, resolve by edit-and-resend or cancel, audited | ADR-0001 | SYNC-08, SYNC-09, BR-10 | P2-03, P1-03 | OS, TI | Tests: resolving unblocks later edits of the record; nothing is deleted | DONE | `services/conflict_service.py`, local migration 0004; `tests/test_conflicts.py` |
| P2-06 | Sync Conflicts / Rejected screen (Owner) and status bar link | ADR-0001 | SYNC-08, SYNC-16 | P2-05, P1-01 | OS, DA | pytest-qt: reason, author, time and the clashing entry shown; retry (new ID) and cancel work | DONE | `ui/pages/conflicts.py`, local migration 0005; `tests/test_conflicts_screen.py` |
| P2-07 | Image pipeline: EXIF rotate, max side 1600, WebP 80, content-addressed file, off the UI thread | ADR-0001 | SYNC-14 | P0-04 | OS, PE | Tests on a rotated large photo check size, format and hash path | DONE | `infrastructure/images.py`; `tests/test_images.py` |
| P2-08 | Server storage bucket and policies; attachment path on the document | ADR-0001 | SYNC-15, PERM-02 | P0-12 | SE, OS | Policy test: permitted role uploads and reads, others refused | DONE | `20270101000000_attachments.sql`; `supabase/tests/attachment_test.sql` |
| P2-09 | Upload queue: idempotent upload, retry, local file removed only after confirm | ADR-0001 | SYNC-14, SYNC-15 | P2-07, P2-08, P2-03 | OS | Tests: retry after drop creates one object; missing file marked failed | DONE | `sync/uploads.py`, `supabase_gateway.upload`, local migration 0008; `tests/test_uploads.py` |
| P2-10 | Shared attach-photo widget (used by all Photo fields) | Part 5 §2.1 | SYNC-14 | P2-09 | DA | pytest-qt: attach, preview, save offline, upload later | DONE | `ui/attach_photo.py`; `tests/test_attach_photo.py` |
| P2-11 | Fault tests: process killed during save and after server commit | ADR-0001 | SYNC-01, SYNC-06 | P0-08 | QA, OS | Automated kill test: all-or-nothing on restart, no duplicate on resend | DONE | `tests/test_fault_kill.py` |
| P2-12 | A resent refused document stays refused (was marked synced) | ADR-0002 | SYNC-21, SYNC-08 | P0-08 | OS, QA | Lost-reply tests for rejected, conflict and unclear answers pass | DONE | `src/stockflow/sync/engine.py`; `tests/test_offline_sync.py::test_lost_reply_of_a_rejection_is_not_marked_synced`, `::test_lost_reply_of_a_conflict_is_not_marked_synced`, `::test_duplicate_without_original_status_is_kept` |
| P2-13 | Outbox records author and depends-on (new local migration) | ADR-0002 | SYNC-22, SYNC-24, SYNC-05 | P0-08, P0-05, P0-06 | OS, TI | Migration upgrades a database with queued rows; services set both fields | DONE | local migration 0003, `sync/outbox.py`, `services/party_service.py`; `tests/test_outbox_author.py` (upgrade of queued rows, author, depends-on) |
| P2-14 | Upload each entry only under its author's session; required before multi-user use | ADR-0002 | SYNC-22, PERM-E5 | P2-13, P1-19 | OS, SE | Test: a Manager's queued entry is never sent with the Owner's session; it waits instead | DONE | `sync/engine.py`, `supabase_gateway.call_rpc(as_user=)`; `tests/test_upload_author.py` |
| P2-15 | Hold documents that depend on a refused or waiting document | ADR-0002 | SYNC-24, SYNC-05 | P2-13 | OS | Test: a return against a refused sale is not sent until the sale is resolved | DONE | `sync/engine.py`; `tests/test_dependencies.py` |
| P2-16 | Owner approves or cancels entries of an inactive or refused author (RPC + screen) | ADR-0002 | SYNC-22, PERM-03, BR-10 | P2-14, P2-06, P1-10 | SE, OS, FB | SQL and UI tests: Owner only; both names audited; cancel keeps the record | DONE | `sf_approve_entry`, `sf_record_resolution` (20261231), local migration 0007; `supabase/tests/approval_test.sql`, `tests/test_approval.py` |
| P2-17 | Online PC removes a deactivated user's offline login and session | ADR-0002 | SYNC-20, PERM-04 | P2-04, P1-16, P1-19 | SE, OS | Test: after the pull, offline sign-in is refused | DONE | `sf_inactive_users` (20261230), `services/auth_service.py`; `tests/test_deactivated_elsewhere.py` |
| P2-18 | Two-PC clash tests through the server (both offline, one online) | ADR-0002 | SYNC-09, SYNC-24 | P2-05, P2-15 | QA, OS | First to arrive is accepted, second is in Sync Conflicts, nothing lost | DONE | `tests/test_two_pcs.py` (fake server); stale version in `supabase/tests/rpc_test.sql` |

## Phase 3: Shared books and shared services

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P3-01 | Settings storage and service (all PRD defaults, synced, versioned); screen is Phase 12 | Part 12 §9.4 | BR-14, SYNC-10 | P2-03, P1-03 | FB, SE | Tests: defaults seeded once on server; code reads them; only Owner changes | DONE | `20270102000000_settings.sql`, local migration 0009, `domain/settings.py`, `services/settings_service.py`; `tests/test_settings.py`, `supabase/tests/settings_test.sql` (PostgreSQL 17). Not applied to the development project |
| P3-02 | Document number series with an optional device code (blank = BE-0045, A = BE-A-0045), behind an interface | Part 12 §9.4 | BR-08, SYNC-13 | P3-01 | OS, TI | Tests: each prefix, no reuse after cancel or restart, two device codes never collide (EQ-02) | DONE | `services/number_series.py`, local migration 0010; `tests/test_number_series.py`. Server uniqueness comes with each document table |
| P3-03 | Stock movement tables (append-only, all places, owner, lot/beam/than), server + local | Part 3 §3.4; Part 6 §3.7 | INV-01, INV-02, INV-03, INV-04, INV-E3 | P0-12, P0-05 | TI, FB | Migrations pass; UPDATE and DELETE refused on movement rows; company key can be added later (OQ-09) | DONE | local migration 0011, `20270103000000_stock_movement.sql`; `tests/test_stock_movements.py`, `supabase/tests/stock_test.sql` (PostgreSQL 17). Pull and posting come with P3-08. Not applied to the development project |
| P3-04 | Ledger line table (append-only party Debit/Credit), server + local | Part 3 §3.4 | BR-03, FIN-E2 | P0-12, P0-05 | TI, FB | Migrations pass; balance = sum of lines; no update or delete | DONE | local migration 0012, `20270104000000_ledger_cash.sql`, `services/books.py`; `tests/test_books.py`, `supabase/tests/books_test.sql`. Not applied to the development project |
| P3-05 | Account and cash line tables (append-only in/out), server + local | Part 3 §3.4 | BR-04, FIN-13, FIN-E2 | P0-12, P0-05 | TI, FB | Migrations pass; balance = opening + in - out | DONE | local migration 0012, `20270104000000_ledger_cash.sql`; `tests/test_books.py`, `supabase/tests/books_test.sql`. Not applied to the development project |
| P3-06 | Bill/invoice and payment-allocation tables (derived Paid, Balance, Status) | Part 8 §5.1 | FIN-04, FIN-05, FIN-E4, FIN-E5 | P3-04 | TI | Tests: status rules; allocation locks bills on the server | DONE | local migration 0013, `20270105000000_bills.sql`; `tests/test_books.py`, `books_test.sql`, `allocation_lock_check.sh` (two sessions). Not applied to the development project |
| P3-07 | Gatepass table and IN/OUT series used by operations documents | Part 9 | BR-70, BR-72, INV-08 | P3-02 | TI, FB | Tests: create, link to source, mark Returned | DONE | local migration 0014, `20270106000000_gatepass.sql`, `services/gatepass.py`; `tests/test_books.py`. Not applied to the development project |
| P3-08 | Shared posting helpers (local and server): movements, ledger, cash, reversal, idempotency claim | Part 3 §3.4 | BR-01, INV-E1, INV-E2, FIN-E1, FIN-E6 | P3-03, P3-04, P3-05, P3-06, P3-07 | TI, OS | Tests: a three-book document saves or rolls back whole; reversal nets to zero; replay is duplicate | DONE | `services/posting.py`, `services/book_sync.py`, `20270107000000_posting.sql`; `tests/test_posting.py`, `tests/test_pull_books.py`, `supabase/tests/posting_test.sql`. Tested with a made-up document. Not applied to the development project |
| P3-09 | Locked-month guard in posting (local and database) | Part 8 §5.12 | BR-11, FIN-E8 | P3-08 | TI, SE | Test: a write into a locked month is refused by the database | DONE | local migration 0015, `services/month_lock.py`, `20270108000000_month_lock.sql`; `tests/test_posting.py`, `posting_test.sql`. Locking itself is P8-59. Not applied to the development project |
| P3-10 | Reconciliation queries (INV-R and FIN-E4) with a test fixture and a runnable command | Part 13 | INV-R1, INV-R9, FIN-E4 | P3-08 | QA, TI | Queries report zero differences on fixtures and flag a deliberately broken row | DONE | `services/reconciliation.py`, `stockflow --check-books`; `tests/test_reconciliation.py`. INV-R2, R4 and R7 comparisons with document totals come with those documents |
| P3-11 | domain formulas F-01 to F-35 tested against the oracle | Part 14 | F-01, F-35 | P0-03 | DE, QA | Parametrized tests match the oracle for every formula, both pick-rate units and sizing bases (OQ-01, OQ-02) | DONE | `domain/formulas.py`; `tests/test_formulas.py` (against the oracle) |
| P3-12 | Shared form widgets for PRD field types and a line-grid for documents | How to read the field tables | SYNC-16 | P1-01 | DA | pytest-qt: Input, Date, Dropdown, Calc, Linked and line totals behave | DONE | `ui/forms.py`, `ui/line_grid.py`; `tests/test_forms.py` |
| P3-13 | Refused documents leave local stock and money totals until resolved | ADR-0002 | SYNC-24, INV-01 | P3-08, P2-15 | TI, OS | Test: balances return to the server's view after a refusal; the record is kept | DONE | local migration 0016 (`*_live` views); `tests/test_posting.py` |
| P3-14 | PC duties setting: off / while offline (default) / always | ADR-0002 | SYNC-23 | P3-01, P3-08 | OS, FB, QA | Tests for all three values: a non-assigned PC is refused with a clear message | DONE | `services/pc_duties.py`, `20270109000000_pc_duties.sql`; `tests/test_pc_duties.py`, `supabase/tests/pc_duties_test.sql`. No screen calls it yet. Not applied to the development project |
| P3-15 | Possible-duplicate warnings (supplier bill, payment, expense, doffed roll); each screen registers its rule | ADR-0002 | SYNC-25 | P3-08, P3-12 | OS, FB | Tests: warning shows matching entry; user can still save | DONE | `services/duplicates.py`, `ui/duplicate_warning.py`; `tests/test_duplicates.py`. Payment and supplier bill rules; expense and roll rules come with their screens |

## Phase 4: Masters (PRD v2 Part 10)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P4-01 | Parties: remaining §7.1 fields, local + server migration, RPC update | Part 10 §7.1 | BR-80, BR-82, FIN-37 | P3-01, P3-08, P3-12, P2-04 | FB, SE, QA | All §7.1 fields exist; Over-limit Action pre-filled from a Settings default (initially Warn); SQL test passes (OQ-06) | DONE | local migration 0017 (also stores amounts as exact text), `20270110000000_masters.sql`, setting `over_limit_action`; `zz_masters_test.sql`, `tests/test_party_master.py`. Server migration not applied to the development project |
| P4-02 | Parties: service and checks; fix Decimal('1,000') crash in create; credit limit Owner only | Part 10 §7.1 | PERM-07, SYNC-10 | P4-01 | FB, SE, QA | Tests: every check and role; comma input accepted | DONE | `services/party_service.py`; `tests/test_party_master.py` (every check and role, comma input) |
| P4-03 | Parties: opening balance posts a ledger opening entry | Part 10 §7.1 | BR-81, FIN-17 | P4-02 | TI | Tests: both directions post once; replay does not double | DONE | ledger view in local migration 0018, `private.party_after`; `tests/test_party_master.py` (both directions, resend, refused, resolve), `zz_masters_test.sql` |
| P4-04 | Parties: page with all fields, edit, deactivate, Current Balance and Available Credit | Part 10 §7.1 | BR-07, F-26 | P4-03 | FB, DA, QA | pytest-qt: add, edit, deactivate; balances from ledger | DONE | `ui/pages/parties.py`, `ui/pages/master_page.py`; `tests/test_master_pages.py` |
| P4-05 | Quality Master: local migration, server migration with RLS + RPC + pull | Part 10 §7.2 | BR-83, F-01, F-02, F-03, F-04, F-05, F-06 | P3-01, P3-08, P3-12 | FB, DE, SE, QA | Quality table with inputs only (derived values calculated). `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | local migration 0018, `20270110000000_masters.sql`; `supabase/tests/zz_masters_test.sql` (allowed, denied, duplicate, conflict), `tests/test_database.py`. Server migration not applied to the development project |
| P4-06 | Quality Master: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.2 | BR-83, F-01, F-02, F-03, F-04, F-05, F-06 | P4-05 | FB, DE, SE, QA | Service and fake-server sync tests pass: derived fields equal the Q-01 oracle values; a failed save leaves no rows | DONE | `services/masters.py`; `tests/test_masters.py` (Q-01 oracle values). Latest Cost per Meter stays blank until P8 |
| P4-07 | Quality Master: page + UI test | Part 10 §7.2 | PERM-01, SYNC-16 | P4-06 | FB, DA, QA | pytest-qt test passes: typing Q-01 inputs shows 4,788 ends and GSM 119; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/master_page.py`; `tests/test_master_pages.py` |
| P4-08 | Employees (pay rates kept in a separate protected table): local migration, server migration with RLS + RPC + pull | Part 10 §7.4 | BR-85, BR-07, PERM-E3 | P3-01, P3-08, P3-12 | FB, SE, QA | Employee and pay tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | local migration 0018, `20270110000000_masters.sql`; `supabase/tests/zz_masters_test.sql` (allowed, denied, duplicate, conflict), `tests/test_database.py`. Server migration not applied to the development project |
| P4-09 | Employees (pay rates kept in a separate protected table): service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.4 | BR-85, BR-07, PERM-E3 | P4-08 | FB, SE, QA | Service and fake-server sync tests pass: Manager never receives pay rates, Accountant A V E; a failed save leaves no rows | DONE | `services/masters.py`; `tests/test_masters.py`; Manager gets no pay rows (`zz_masters_test.sql`). Advance Balance is 0 until P8 |
| P4-10 | Employees (pay rates kept in a separate protected table): page + UI test | Part 10 §7.4 | PERM-01, SYNC-16 | P4-09 | FB, DA, QA | pytest-qt test passes: Manager view has no pay columns; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/master_page.py`; `tests/test_master_pages.py` |
| P4-11 | Looms: local migration, server migration with RLS + RPC + pull | Part 10 §7.3 | BR-84, F-14 | P3-01, P3-08, P3-12, P4-10 | FB, DE, SE, QA | Loom table; status and current beam derived. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | local migration 0018, `20270110000000_masters.sql`; `supabase/tests/zz_masters_test.sql` (allowed, denied, duplicate, conflict), `tests/test_database.py`. Server migration not applied to the development project |
| P4-12 | Looms: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.3 | BR-84, F-14 | P4-11 | FB, DE, SE, QA | Service and fake-server sync tests pass: max meters per hour 3.14 for L-07 with Q-01; a failed save leaves no rows | DONE | `services/masters.py`; `tests/test_masters.py` (3.14 m/h). Status, beam and quality show Idle/blank until P5 |
| P4-13 | Looms: page + UI test | Part 10 §7.3 | PERM-01, SYNC-16 | P4-12 | FB, DA, QA | pytest-qt test passes: RPM default follows loom type; efficiency target from Settings; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/master_page.py`; `tests/test_master_pages.py` |
| P4-14 | Expense Heads: local migration, server migration with RLS + RPC + pull | Part 10 §7.5 | BR-86, BR-07 | P3-01, P3-08, P3-12 | FB, TI, OS, SE, QA | Head table seeded with the §5.8 starting list. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | local migration 0018, `20270110000000_masters.sql`; `supabase/tests/zz_masters_test.sql` (allowed, denied, duplicate, conflict), `tests/test_database.py`. Server migration not applied to the development project |
| P4-15 | Expense Heads: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.5 | BR-86, BR-07 | P4-14 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: Group and Include in Cost per Meter saved; a failed save leaves no rows | DONE | `services/masters.py`; `tests/test_masters.py` |
| P4-16 | Expense Heads: page + UI test | Part 10 §7.5 | PERM-01, SYNC-16 | P4-15 | FB, DA, QA | pytest-qt test passes: add and deactivate; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/master_page.py`; `tests/test_master_pages.py` |
| P4-17 | Cash and Bank Accounts: local migration, server migration with RLS + RPC + pull | Part 10 §7.6 | BR-87, BR-04, BR-07 | P3-01, P3-08, P3-12, P3-05 | FB, TI, OS, SE, QA | Account fields on the account table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | local migration 0018, `20270110000000_masters.sql`; `supabase/tests/zz_masters_test.sql` (allowed, denied, duplicate, conflict), `tests/test_database.py`. Server migration not applied to the development project |
| P4-18 | Cash and Bank Accounts: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.6 | BR-87, BR-04, BR-07 | P4-17 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: balance = opening + in - out; a failed save leaves no rows | DONE | `services/masters.py`; `tests/test_masters.py` |
| P4-19 | Cash and Bank Accounts: page + UI test | Part 10 §7.6 | PERM-01, SYNC-16 | P4-18 | FB, DA, QA | pytest-qt test passes: add account; Current Balance shown; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/master_page.py`; `tests/test_master_pages.py` |

## Phase 5: Operations (PRD v2 Part 5)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P5-01 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): local migration, server migration with RLS + RPC + pull | Part 5 §2.1 | BR-20, BR-21, BR-22, FIN-01, INV-07, F-11, F-12, F-23 | P4-04, P3-08, P3-11 | FB, TI, OS, SE, QA | Entry, line and lot tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-02 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.1 | BR-20, BR-21, BR-22, FIN-01, INV-07, F-11, F-12, F-23 | P5-01 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: example gives +500/+500 lbs, bill 300,000 due 31-12-2026, no bill for job work, every block; a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_purchase.py`; failed save and sync per type in `tests/test_ops_rules.py` |
| P5-03 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): page + UI test | Part 5 §2.1 | PERM-01, SYNC-16 | P5-02, P3-12 | FB, DA, QA | pytest-qt test passes: example entry saved offline; totals calculated; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/document_page.py`, `ui/pages/operations.py`; `tests/test_operation_pages.py` |
| P5-04 | Bora Entry: supplier bill photo | Part 5 §2.1 | SYNC-14, SYNC-15 | P5-03, P2-10 | OS, FB | Test: photo saved offline and attached after sync | DONE | `tests/test_ops_sync.py`::test_the_bill_photo_waits_for_its_entry_then_uploads; Attach photo on the page |
| P5-05 | Bora Entry: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.1; Part 12 §9.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-03 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-06 | Bora Entry: Paid Now / Paid From creates a payment | Part 5 §2.1 | FIN-11 | P5-03, P8-09 | FB, TI, SE | Posts allocated payment and cash out; shown to roles with payment permission, switch to allow anyone who can add (PD-07) | DONE | `services/ops/purchase.py`; `tests/test_ops_purchase.py`; `tests/test_ops_rules.py`::test_paid_now_needs_the_payment_permission_unless_switched_off |
| P5-07 | Bora Entry: supplier limit warning and optional high-balance threshold | Part 5 §2.1; Part 8 §8.0 | FIN-36 | P5-03 | FB, QA | Tests: warns over limit; limit 0 = no check; threshold blank = off (PD-13) | DONE | `tests/test_ops_purchase.py`; `tests/test_ops_rules.py`::test_supplier_limit_zero_means_no_check_and_the_early_warning_is_optional |
| P5-08 | Sizing Input (order, stock to At sizing, returnable gatepass out): local migration, server migration with RLS + RPC + pull | Part 5 §2.2 | BR-23, INV-05 | P5-03, P4-07 | FB, TI, OS, SE, QA | Sizing Input table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-09 | Sizing Input (order, stock to At sizing, returnable gatepass out): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.2 | BR-23, INV-05 | P5-08 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 448.8 needed, 51.2 spare, block over lot balance, warn short yarn, rate basis per beam and per lb (OQ-01); a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py` |
| P5-10 | Sizing Input (order, stock to At sizing, returnable gatepass out): page + UI test | Part 5 §2.2 | PERM-01, SYNC-16 | P5-09 | FB, DA, QA | pytest-qt test passes: only Tana lots with balance listed; disallowed buttons hidden; unsynced state shown | DONE | `tests/test_operation_pages.py` |
| P5-11 | Sizing Input: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-10 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-12 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): local migration, server migration with RLS + RPC + pull | Part 5 §2.3 | BR-24, FIN-02, INV-07, F-07, F-08, F-09, F-10 | P5-10 | FB, TI, OS, SE, QA | Sizing Output and beam tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-13 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.3 | BR-24, FIN-02, INV-07, F-07, F-08, F-09, F-10 | P5-12 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: example gives 224.4 per beam, waste 13.2, bill 40,000, input Closed, returnable marked Returned, every block; a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py` |
| P5-14 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): page + UI test | Part 5 §2.3 | PERM-01, SYNC-16 | P5-13 | FB, DA, QA | pytest-qt test passes: two beam rows with live wastage and pick-up; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/sizing_output.py`; `tests/test_operation_pages.py`::test_sizing_screens |
| P5-15 | Sizing Output: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.3 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-14 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-16 | Sizing Output: partial receipt (running figures provisional, wastage at close) | Part 5 §2.2, §2.3 | BR-24, F-08 | P5-14 | FB, TI, QA | Two partial receipts close the order with correct wastage (PD-11) | DONE | `tests/test_ops_rules.py`::test_two_partial_receipts_close_the_order; `tests/test_ops_production.py` |
| P5-17 | Beam Loading (beam to loom, loom Running): local migration, server migration with RLS + RPC + pull | Part 5 §2.4 | BR-25 | P5-14, P4-13, P4-10 | FB, TI, DE, QA | Load table and beam/loom state. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-18 | Beam Loading (beam to loom, loom Running): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.4 | BR-25 | P5-17 | FB, TI, DE, QA | Service and fake-server sync tests pass: block non-ready beam or busy loom; expected finish about 24-12-2026; a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py` |
| P5-19 | Beam Loading (beam to loom, loom Running): page + UI test | Part 5 §2.4 | PERM-01, SYNC-16 | P5-18 | FB, DA, QA | pytest-qt test passes: only Ready beams and free looms listed; disallowed buttons hidden; unsynced state shown | DONE | `tests/test_operation_pages.py` |
| P5-20 | Beam Loading: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.4 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-19 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-21 | Beam Finished (unwoven tana to Waste, loom to Beam change) | Part 5 §2.4 | BR-26 | P5-19 | FB, TI | Owner and Manager (Add permission, editable per role) finish a beam; loom can be loaded again (PD-16) | DONE | `tests/test_ops_production.py`; `tests/test_ops_rules.py`::test_a_manager_finishes_beams_and_sets_looms_and_a_viewer_cannot |
| P5-22 | Daily Production (grid per shift; bana and tana movements, efficiency): local migration, server migration with RLS + RPC + pull | Part 5 §2.5 | BR-27, INV-05, F-13, F-15, F-16, F-17, F-19 | P5-19, P3-01 | FB, TI, DE, OS, QA | Production table with unique loom/date/shift. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-23 | Daily Production (grid per shift; bana and tana movements, efficiency): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.5 | BR-27, INV-05, F-13, F-15, F-16, F-17, F-19 | P5-22 | FB, TI, DE, OS, QA | Service and fake-server sync tests pass: 79.7% and 86.9% example, -32.4 m beam, three blocks, shifts from Settings (OQ-03); a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py` |
| P5-24 | Daily Production (grid per shift; bana and tana movements, efficiency): page + UI test | Part 5 §2.5 | PERM-01, SYNC-16 | P5-23 | FB, DA, QA | pytest-qt test passes: enter all looms for one shift by keyboard; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/production.py`; `tests/test_operation_pages.py` (two looms; keyboard typing) |
| P5-25 | Daily Production: bana over-use warning per beam | Part 5 §2.5; Part 14 F-18 | BR-27, F-18 | P5-24 | DE, FB | Test: warning computed per beam as §2.5 states (PD-01); per-row figure is information | DONE | `services/ops/weaving.py`; `tests/test_ops_rules.py`::test_bana_over_use_is_judged_over_the_whole_beam |
| P5-26 | Daily Production: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-24 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-27 | Post bana wastage to Waste stock (timing from Settings) | Part 5 §2.5; Part 6 §3.1; Part 13 | INV-R3, INV-R6 | P5-24, P5-21 | TI, QA | Tests for per entry, at doffing and at Beam Finished (default); no double posting when switched (PD-06) | DONE | `tests/test_ops_production.py`::test_bana_wastage_is_posted_once; `zz_parity_test.sql` |
| P5-28 | Night shift crossing midnight: production date rule | Part 5 §2.5 | BR-27 | P5-24 | FB, QA | Default is shift start date; day-start hour in Settings; date stays editable (EQ-10) | DONE | `tests/test_ops_production.py`::test_night_shift_date |
| P5-29 | Doffing (than entry to grey cloth, traceability, GSM check): local migration, server migration with RLS + RPC + pull | Part 5 §2.6 | BR-28, INV-07, INV-R8 | P5-24 | FB, TI, DE, QA | Than table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-30 | Doffing (than entry to grey cloth, traceability, GSM check): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.6 | BR-28, INV-07, INV-R8 | P5-29 | FB, TI, DE, QA | Service and fake-server sync tests pass: +100 m grade A, tana and bana lots traced, GSM warning over 5%, than cost from latest Cost Sheet or empty (PD-04); a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py`; than cost stays empty until the Cost Sheet exists |
| P5-31 | Doffing (than entry to grey cloth, traceability, GSM check): page + UI test | Part 5 §2.6 | PERM-01, SYNC-16 | P5-30 | FB, DA, QA | pytest-qt test passes: enter a than; number shown; disallowed buttons hidden; unsynced state shown | DONE | `tests/test_operation_pages.py` |
| P5-32 | Doffing: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.6 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-31 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-33 | Print the than label | Part 5 §2.6 | BR-28 | P5-31 | DA | Default template prints; label size in Settings (PD-23) | DONE | `ui/label.py`; `tests/test_operation_pages.py`::test_doffing_and_its_label (printed to PDF; no label printer tried) |
| P5-34 | Loom Status Board (read only tiles): query and service | Part 5 §2.7 | BR-29, F-17 | P5-31 | DA, FB, QA | Tests pass: beam meters left, today meters, amber below target | DONE | `services/ops/queries.py`; `tests/test_ops_production.py`::test_doffing_and_status_board |
| P5-35 | Loom Status Board (read only tiles): page + UI test | Part 5 §2.7 | PERM-01 | P5-34 | DA, FB, QA | pytest-qt test passes: tiles for running and idle looms | DONE | `ui/pages/loom_board.py`; `tests/test_operation_pages.py` |
| P5-36 | Set loom Stopped / Repair by hand | Part 5 §2.7 | BR-29 | P5-35 | FB | Permission editable per role; audited (PD-16) | DONE | `tests/test_ops_rules.py`::test_a_manager_finishes_beams_and_sets_looms_and_a_viewer_cannot; `tests/test_operation_pages.py` |
| P5-37 | Job Work Orders (order, status, meters woven/delivered): local migration, server migration with RLS + RPC + pull | Part 5 §2.8 | BR-30, BR-05 | P5-24, P4-04 | FB, TI, OS, SE, QA | Order table; production linked for client-owned beams. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P5-38 | Job Work Orders (order, status, meters woven/delivered): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.8 | BR-30, BR-05 | P5-37 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: progress from production; Own and client stock never mix; a failed save leaves no rows | DONE | `services/ops/`; `tests/test_ops_production.py`; failed save and sync per type in `tests/test_ops_rules.py`; delivery progress moved to P5-43 |
| P5-39 | Job Work Orders (order, status, meters woven/delivered): page + UI test | Part 5 §2.8 | PERM-01, SYNC-16 | P5-38 | FB, DA, QA | pytest-qt test passes: create order and see progress; disallowed buttons hidden; unsynced state shown | DONE | `tests/test_operation_pages.py` |
| P5-40 | Job Work Orders: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.8 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-39 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `services/ops/service.py`; `tests/test_ops_rules.py`::test_edit_and_cancel_rules; `tests/test_operation_pages.py`; `zz_parity_test.sql` |
| P5-41 | Optional job work order field on Bora Entry and beams; yarn reconciliation | Part 5 §2.8 | F-35, INV-R7 | P5-39 | TI, DE | 660 lbs example reconciles and flags over 3%; entries without an order still save (PD-25) | DONE | `tests/test_ops_production.py`; `tests/test_ops_rules.py`::test_job_order_shows_progress_and_entries_without_an_order_still_save |
| P5-42 | Receive ready beams from a job work client | Part 5 §2.8 | BR-30 | P5-39 | FB, TI | Beams enter stock with owner = client, no sizing bill, optional order (PD-15) | DONE | `services/ops/sizing.py`; `tests/test_operation_pages.py`::test_client_beams_tab; `tests/test_ops_rules.py` |
| P5-44 | Cost fields kept off the PCs of roles without view_costs_profit (added after review; Phase 6 values build on it) | Part 12 §9.2 | PERM-02, PERM-E3 | P5-03 | SE, TI, QA | Test: the server pull removes the `cost_fields` keys at every depth for a Manager and not for Owner or Accountant; the table cannot be read directly; the Owner edits the list; a Sizing Output still saves on a PC that has no order rate (PD-39) | DONE | `20270112000000_cost_privacy.sql`; `supabase/tests/zz_cost_privacy_test.sql`; `tests/test_cost_privacy.py`; setting `cost_fields` in `domain/settings.py` |
| P5-43 | Job Work Orders: delivered meters and the Partly delivered status, from Job Work Delivery | Part 5 §2.8 | BR-30 | P7-18 | FB, TI, QA | Test: a delivery raises the order's delivered meters and status; yarn in delivered cloth shows in the reconciliation | DONE | `queries.job_reconciliation` delivered_meters; `JobOrder.status_text`; `tests/test_ops_delivery.py` test_order_shows_delivered_meters_and_status |

## Phase 6: Inventory (PRD v2 Part 6)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P6-01 | Stock Summary: query and service | Part 6 §3.1 | BR-40, INV-09, INV-R6 | P5-31, P3-10 | DA, FB, QA | Tests pass: cards equal movement sums; own stock value hidden without view_costs_profit | DONE | `services/inventory/stock.py` `summary`; `tests/test_inventory.py` |
| P6-02 | Stock Summary: page + UI test | Part 6 §3.1 | PERM-01 | P6-01 | DA, FB, QA | pytest-qt test passes: cards drill to movements | DONE | `ui/pages/stock_page.py` SummaryPage; `tests/test_inventory_pages.py` |
| P6-03 | Yarn Stock: query and service | Part 6 §3.2 | INV-R1 | P5-14, P5-24 | DA, FB, QA | Tests pass: T-031 balance 38; negative row red | DONE | `yarn_stock`; `tests/test_inventory.py` (T-031 38, B-032 295, negative row) |
| P6-04 | Yarn Stock: page + UI test | Part 6 §3.2 | PERM-01 | P6-03 | DA, FB, QA | pytest-qt test passes: filters by owner, lot, count, date | DONE | `tests/test_inventory_pages.py` (filters, red negative rows) |
| P6-05 | Beam Stock: query and service | Part 6 §3.3 | INV-R4 | P5-24 | DA, FB, QA | Tests pass: meters and expected cloth left | DONE | `beam_stock`; `tests/test_inventory.py`; `tests/test_inventory_reconciliation.py` |
| P6-06 | Beam Stock: page + UI test | Part 6 §3.3 | PERM-01 | P6-05 | DA, FB, QA | pytest-qt test passes: Ready / On loom / Finished shown | DONE | `tests/test_inventory_pages.py` (Ready / On loom / Finished) |
| P6-07 | Grey Cloth Stock (by quality and by than): query and service | Part 6 §3.4 | INV-R5 | P5-31 | DA, FB, QA | Tests pass: both views agree | DONE | `grey_cloth_by_quality`, `grey_cloth_by_than`; `tests/test_inventory.py` (both views agree) |
| P6-08 | Grey Cloth Stock (by quality and by than): page + UI test | Part 6 §3.4 | PERM-01 | P6-07 | DA, FB, QA | pytest-qt test passes: two views with status | DONE | `tests/test_inventory_pages.py` (two tabs) |
| P6-09 | Stock Movement History: query and service | Part 6 §3.7 | INV-02, INV-09 | P3-08, P5-03 | DA, FB, QA | Tests pass: every movement with source and user | DONE | `movements`; `tests/test_inventory.py` |
| P6-10 | Stock Movement History: page + UI test | Part 6 §3.7 | PERM-01 | P6-09 | DA, FB, QA | pytest-qt test passes: reference opens the source entry | DONE | `main_window._open_source`; `tests/test_inventory_pages.py` |
| P6-11 | Waste Stock by source: query and service | Part 6 §3.5 | INV-R6 | P5-14 | DA, FB, QA | Tests pass: sizing waste 13.2 listed | DONE | `waste_by_source`; `tests/test_inventory.py` (13.2 lbs sizing waste) |
| P6-12 | Waste Stock by source: page + UI test | Part 6 §3.5 | PERM-01 | P6-11 | DA, FB, QA | pytest-qt test passes: lbs by source | DONE | `tests/test_inventory_pages.py` |
| P6-13 | Waste Sale (stock out, ledger Debit, gatepass out): local migration, server migration with RLS + RPC + pull | Part 6 §3.5 | BR-42, FIN-E1 | P6-12, P4-04 | FB, TI, OS, SE, QA | Document type `waste_sale` (ADR-0003, no table of its own): `private.doc_waste_sale` and its branch in `private.apply_document`; `zz_parity_test.sql` has allowed, denied and duplicate cases and passes | DONE | `20270113000000_inventory.sql`; `supabase/tests/zz_parity_test.sql` |
| P6-14 | Waste Sale (stock out, ledger Debit, gatepass out): service (one-transaction save + outbox + audit), applier, pull | Part 6 §3.5 | BR-42, FIN-E1 | P6-13 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 23 lbs x 40 = 920 debit; block over waste balance; a failed save leaves no rows | DONE | `services/ops/inventory.py` WasteSale; `tests/test_ops_inventory.py`; parity test |
| P6-15 | Waste Sale (stock out, ledger Debit, gatepass out): page + UI test | Part 6 §3.5 | PERM-01, SYNC-16 | P6-14 | FB, DA, QA | pytest-qt test passes: sale saved and listed; disallowed buttons hidden; unsynced state shown | DONE | `tests/test_inventory_pages.py` test_waste_sale_and_adjustment_screens |
| P6-16 | Waste Sale: edit and cancel by reversal (service, RPC, buttons) | Part 6 §3.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P6-15 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `tests/test_ops_inventory.py` test_waste_sale_edit_and_cancel_net_to_zero |
| P6-17 | Waste Sale: optional Paid Now and account | Part 6 §3.5 | BR-42 | P6-15 | FB, TI | Blank = ledger Debit only; amount = cash in (PD-24) | DONE | `tests/test_ops_inventory.py` test_waste_sale_received_now_is_cash_in_and_a_receipt |
| P6-18 | Stock Adjustment (Owner only, reason required): local migration, server migration with RLS + RPC + pull | Part 6 §3.6 | BR-41, INV-06, PERM-08 | P6-08, P6-04 | FB, TI, SE, QA | Document type `stock_adjustment` (ADR-0003, no table of its own): `private.doc_stock_adjustment` and its branch in `private.apply_document`; `zz_parity_test.sql` has allowed, denied and duplicate cases and passes | DONE | `20270113000000_inventory.sql`; parity test |
| P6-19 | Stock Adjustment (Owner only, reason required): service (one-transaction save + outbox + audit), applier, pull | Part 6 §3.6 | BR-41, INV-06, PERM-08 | P6-18 | FB, TI, SE, QA | Service and fake-server sync tests pass: 292 vs 295 writes -3; non-Owner refused by RPC; a failed save leaves no rows | DONE | `services/ops/inventory.py` StockAdjustment; `tests/test_ops_inventory.py` (292 vs 295 gives -3; Owner only) |
| P6-20 | Stock Adjustment (Owner only, reason required): page + UI test | Part 6 §3.6 | PERM-01, SYNC-16 | P6-19 | FB, DA, QA | pytest-qt test passes: system quantity shown; reason required; disallowed buttons hidden; unsynced state shown | DONE | `ui/pages/operations.py` StockAdjustmentPage; `tests/test_inventory_pages.py` |
| P6-21 | Stock Adjustment: edit and cancel by reversal (service, RPC, buttons) | Part 6 §3.6 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P6-20 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | DONE | `tests/test_ops_inventory.py` test_adjustment_rules |
| P6-22 | Opening stock and opening worker advances (Owner only) | Part 6; Part 10 | INV-01, BR-12 | P6-20 | FB, TI | Yarn, beams, cloth, waste and advances enter as source Opening, audited, and reconcile (PD-22) | Superseded by v3 | Replaced by the v3 Opening Balances wizard IV-16 to IV-18 (PRD v3 Part 8 §4.9, PD-22, PD-41) |

## Phase 6R: v3 rework of built work

Reworks the DONE steps that PRD v3 changes (`docs/prd/V3_DELTA.md` §E; ADR-0004). Built v2 behaviour that v3 drops is switched off behind a legacy switch, never deleted; every change to a released table comes in a **new** migration. P6R-01 comes first: it brings `uv run pytest -q` back to green.

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P6R-01 | Menu tree and permission table to v3 in code: 10 modules (Processing and Workers and Payroll added, Gate removed, Employees moved to Payroll, Dispatch Gatepass and Gatepass Register under Sales), every v3 sub-menu with its page slot; `domain/permissions.py` rows from PERMISSIONS_REFERENCE §2 and §3; flags approve_advance, manage_features, manage_fields, edit_field_help; local permission cache | Part 3 §3.1, §3.2; Part 14 §10.2 | PERM-01, PERM-12, PERM-16, PERM-E1, PERM-E6 | P1-01, P1-03, P1-13 | SE, DA, QA | `uv run pytest -q` passes, including `tests/test_permissions.py::test_code_table_is_the_prd_table_verbatim` and `::test_every_menu_page_has_exactly_one_row`; UI smoke test sees 10 modules and opens every v3 sub-menu; unbuilt screens show a placeholder page; nine flags in `FLAGS` | — | TODO |  |
| P6R-02 | Server permission rows and flags v3: new migration seeds the v3 role_permission rows and the four new flags; v2 rows that v3 drops stay readable for audit, grant nothing new; custom roles keep working | Part 14 §10.2 | PERM-02, PERM-12, PERM-16, PERM-E2, PERM-E6 | P6R-01, P1-02, P1-04 | SE, QA | `supabase/tests/permissions_test.sql` compares every role × row × action with PERMISSIONS_REFERENCE §2 and §3 and passes on PostgreSQL; `roles_test.sql` still passes; flags default as PD-29 (new flags Owner only) | — | TODO |  |
| P6R-03 | Roles and Permissions page shows the v3 rows, the "(setting)" cells and the nine flags | Part 14 §10.2 | PERM-12, PERM-16 | P6R-02, P1-13 | FB, DA, QA | pytest-qt: copy a role, tick a v3 row (Processing, Payroll, Dispatch Gatepass) and a new flag; Owner only; change audited | — | TODO |  |
| P6R-04 | Stock places, source types, item kinds, units, waste types and grades widened (new local + server migrations; CHECKs in loc 0011 / srv 20270103 not edited): places on loom (bana), at processor, printed, packed, fents, sold awaiting dispatch, process loss; item kinds printed lot, packed lot, fent lot; unit meters / pieces; waste types of §4.5; grade Fent | Part 3 §3.4; Part 7 §7.0; Part 8 §4.5, §4.10 | INV-02, INV-03, INV-10, INV-11, INV-14, BR-60 | P3-03 | TI, FB, QA | Migrations upgrade a populated database keeping every row; new values accepted, unknown refused; UPDATE and DELETE on movement rows still refused; `tests/test_stock_movements.py` and `supabase/tests/stock_test.sql` pass (ADR-0004 §4) | — | TODO |  |
| P6R-05 | Worker Ledger, the fourth book: append-only local + server tables, pull, posting helper writes worker lines in the same transaction as the other books, reversal, balance view by F-41 (PD-47) | Part 3 §3.4; Part 11 §7.9; Part 16 F-41 | BR-01, FIN-60, SYNC-31, INV-E1 | P3-08, P4-09 | TI, OS, SE, QA | Tests: a made-up document writing all four books saves or rolls back whole; reversal nets each book to zero; replay is duplicate; balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions; no UPDATE/DELETE; worker lines never reach a role without view_salaries | — | TODO |  |
| P6R-06 | Settings and number series v3: new defaults of §10.8 (tolerance 1%, sizing alert 15 days, earning split and event, minimum wage, advance limits, OT factor, processing alerts, over-receipt 3%, bill per issue, awaiting-dispatch alert, rounding per unit, label language); prefixes YR-, DB-, PI-, PR-P-, IP-, GP-, OS-, WD-, CPS-, PW-, ADJ- plus RC-, PL-, PK- and the gap series of PD-50; WG-, GP-IN-, GP-OUT-, WS- retired but valid for saved numbers; prefix match on the full prefix (PD-49) | Part 14 §10.8 | BR-08, BR-14, SYNC-13 | P3-01, P3-02 | FB, SE, QA | Tests: defaults seeded once locally and on the server; PR-2201 and PR-P-0011 never confused; a new document never takes a retired prefix; saved WS- and GP-IN- numbers still parse; Owner-only change | — | TODO |  |
| P6R-07 | Formulas v3 in `domain/formulas.py` against the oracle: F-01 with selvedge, F-11/F-12 Bill lbs, F-18 per beam on doffed meters, F-19 rename, F-22 with Other charges, F-32, F-33 with cost of goods sold, new F-36 to F-50 | Part 16 | F-01, F-11, F-12, F-18, F-19, F-22, F-32, F-33, F-36, F-50 | P3-11 | DE, QA | `tests/test_formulas.py` matches `formula_oracle.py` for F-01 to F-50, both pick-rate units (OQ-02), both sizing bases (OQ-01); examples 254,100 (F-22) and 263.33 (F-32) | — | TODO |  |
| P6R-08 | Retire the operations gatepasses: Bora Entry inward gatepass and Sizing Input/Output gatepasses behind a legacy switch (off); Vehicle No, Driver stay plain fields and print on the challan; saved gatepass rows readable and cancellable; editing an old entry re-posts without a gatepass | Part 6 intro, §2.1, §2.3, §2.4; Part 9 §5.2 | BR-70, BR-71, BR-72, BR-38, INV-08 | PF-02, P3-07, P5-05, P5-11, P5-15 | TI, FB, SE, QA | Tests with the switch off: new BE-/SI-/SO- create no gatepass locally or by RPC; old ones still list, print and cancel; edit of an old BE- voids its gatepass by reversal; switch on restores v2 behaviour; parity test passes | — | TODO |  |
| P6R-09 | Bora Entry v3 fields: Bill lbs and Weighed lbs (default = Bill), stock at Weighed lbs, Short/Excess (F-36) with tolerance warning, lot cost = bill ÷ weighed lbs, Driver Phone, block Owner = Own with Rate 0 (new migration, service, RPC, page) | Part 6 §2.1 | BR-20, BR-21, BR-22, INV-19, FIN-01, F-11, F-12, F-36 | P5-05, P6R-06, P6R-07 | DE, TI, FB, QA | Tests: 500 billed / 492 weighed gives stock 492, bill at 500, short 8 and a warning above 1%; lot rate = bill ÷ 492; Own + rate 0 refused locally and by RPC; old entries unchanged | CC-01 | TODO |  |
| P6R-10 | Debit note: Bora Entry "Claim from supplier" posts Short lbs × rate as a supplier ledger Debit; shown as a negative line in Payables and as a Party Ledger type; reduces the source bill first, the rest as advance (PD-76) | Part 6 §2.1; Part 10 §6.1, §6.5 | FIN-19, FIN-04, FIN-18 | P6R-09, P8-02 | TI, FB, QA | Tests: claim of 8 lbs at the lot rate debits the supplier once; bill balance falls; cancel reverses; Payables shows the negative line | CC-01 | TODO |  |
| P6R-11 | Sizing Input v3: several lots of the same count and owner (beams link to all of them), Sizing Challan print, status Open / Partly received / Closed | Part 6 §2.3 | BR-23, INV-05, INV-R2 | P6R-08, P5-11 | TI, FB, DE, QA | Tests: two lots of the same count accepted, mixed count or owner refused; each lot reduced by its weight; challan prints with vehicle; old one-lot entries unchanged | CC-04 | TODO |  |
| P6R-12 | Sizing Output v3: "Close Sizing Input?" checkbox (ticked when all ordered beams are in), wastage only at close, open-order alert after the Settings days, optional claim of unreturned yarn by debit note (PD-75) | Part 6 §2.4 | BR-24, BR-37, F-08, INV-R2 | P6R-11, P6R-10, P5-16 | TI, DE, FB, QA | Tests: three partial receipts, wastage posted only on the closing one; order open 16 days raises the alert; claim posts one debit note | CC-05, CC-06 | TODO |  |
| P6R-13 | Beam Loading v3: Weaver(s) by shift recorded on the load; Fitter (Knotter) kept for the per-beam earning; a loom takes one beam unless marked double-beam | Part 6 §2.6 | BR-25 | MS-05, P5-20 | FB, TI, QA | Tests: weavers by shift saved and shown on the loom; second beam on a single-beam loom refused locally and by RPC; double-beam loom accepts two | — | TODO |  |
| P6R-14 | Daily Production v3: bana moves Bana store → On loom (bana); no pay from production ("Picks" for conversion only, weaver kept for the shift split); Bana Expected shown as information (PD-59); over-use warning removed from the entry; per-entry and at-doffing bana-wastage options behind a legacy switch | Part 6 §2.7; Part 16 F-18, F-19 | BR-27, INV-11, INV-R3 | P6R-04, P6R-07, PF-02, P5-27 | DE, TI, FB, QA | Tests: a production row posts −bana store and +on loom (bana); no wage value anywhere; only same-count, same-owner lots offered; old entries keep their v2 movements and still reconcile | CC-11, CC-12 | TODO |  |
| P6R-15 | Doffing v3: Fent grade from the Lists master; a than crossing a beam change links to both beams with tana split by meters; bana moves On loom (bana) → cloth; warning above expected cloth left + 3% with Owner confirm; Weight and GSM under the "Than weight / GSM check" switch; Than Cost provisional (PD-04) | Part 6 §2.8 | BR-28, INV-R4, INV-R8, F-50 | P6R-14, MS-07, PF-02 | DE, TI, FB, QA | Tests: than on two beams posts tana from both; 1,000 m doffed moves bana into cloth; 104 m against 100 left warns, Owner confirms; GSM fields hidden when the switch is off | CC-14, CC-16 | TODO |  |
| P6R-16 | Beam Finished v3: beam-end yarn (F-50) to Waste or a reusable BE-yarn lot in the Tana store (user's choice; cost PD-74); bana reconciliation per beam at finish; bana over-use warning here on doffed meters (5%, F-18); blocked while thans woven on it are not doffed (last-than doffing prompted) | Part 6 §2.6; Part 16 F-18, F-50 | BR-26, INV-12, INV-R3, INV-R4, INV-R6 | P6R-15 | DE, TI, FB, QA | Tests: golden BM-0101 posts 9.8 lbs bana waste; beam-end choice both ways; warning above 5%; finish refused with an undoffed than; beam length identity holds | CC-10, CC-11 | TODO |  |
| P6R-17 | Loom Status Board v3: weavers per shift, cloth on loom since last doff, downtime from the Loom Status form, tile opens the loom's Detail View | Part 6 §2.9 | BR-29 | P6R-13, PF-13, OP-13 | DA, FB, QA | pytest-qt: tile shows weavers and meters since last doff; click opens the Detail View; stopped loom shows its reason and start time | CC-21 | TODO |  |
| P6R-18 | Job Work Orders v3: switch "Job work" (off-check: no client stock; Owner hidden and Own when off); basis per meter (PD-70) besides per pick per meter / per yard; "Processing by us allowed?"; order cannot close while Yarn Still Held > 0 | Part 6 §2.10; Part 4 §4.3 | BR-30, BR-05, INV-04, INV-R7, F-35 | PF-02, P5-40 | FB, TI, DE, QA | Tests: per-meter order bills meters × rate; close refused with yarn held; switch-off refused while client stock exists; client and own stock never mix | CC-22 | TODO |  |
| P6R-19 | Retire Waste Sale (WS-) behind a legacy switch: no new WS- locally or by RPC; saved WS- readable, printable and cancellable | Part 8 §4.5; Part 9 §5.6 | BR-42, BR-43 | PF-02, P6-16 | TI, FB, QA | Tests: switch off refuses a new WS- on client and server; an old WS- cancels and nets to zero; switch on restores it | — | TODO |  |

## Phase PF: Platform rules (PRD Part 4; Admin 10.3 to 10.7)

Every later v3 screen needs these: Feature Control, Field Visibility, Field Help, Detail View, list behaviour, Integrity Check and approvals (ADR-0004).

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PF-01 | Feature Control data: the 16 PRD switches and the legacy switches (ADR-0004 §3) with parent/child, versioned, synced, Owner only (manage_features), audited "Feature switch"; local + server migration, RPC, pull | Part 4 §4.3; Part 14 §10.4 | BR-17, PERM-16, SYNC-10, SYNC-28 | P6R-02, P3-01 | SE, FB, OS, QA | SQL and service tests: Owner changes, others refused; change audited with old and new value; parent off switches children off; two PCs converge | CC-67 | TODO |  |
| PF-02 | Feature Control service: one guard used by menu, document service and server RPC (server reads its own copy); off-check query registry; switch-off refused while blockers exist and re-checked on the server; a queued document of a switched-off type is refused into Sync Conflicts (EQ-13) | Part 4 §4.3 | BR-17, SYNC-28, PERM-02 | PF-01, P2-05 | TI, SE, OS, QA | Tests: guarded document refused locally and by RPC when off; saved records still count and open; off-check lists blockers and refuses; offline-queued entry lands in Sync Conflicts, nothing lost | CC-67 | TODO |  |
| PF-03 | Feature Control page (Admin 10.4): switches with "Check" (clickable blockers), parent/child prompts, legacy switches shown apart | Part 14 §10.4 | BR-17, PERM-16 | PF-02, P6R-01 | FB, DA, QA | pytest-qt: Owner switches a feature off and on; blocked switch lists open records; hidden for other roles | CC-67 | TODO |  |
| PF-04 | Field Visibility data: field-key registry (screen.field, required, safe default, "reveals" list), rules per role with per-user exceptions (Editable / View only / Hidden), synced, Owner only (manage_fields), audited "Field visibility change" | Part 4 §4.2; Part 14 §10.3 | BR-16, PERM-13, PERM-14, PERM-15, SYNC-28 | P6R-02, P3-01 | SE, FB, QA | SQL and service tests: rule per role and per user stored and pulled; a required field without a default cannot be hidden; change audited | CC-68 | TODO |  |
| PF-05 | Field Visibility in services: hidden or view-only fields refused on save; hidden required field takes its default; hidden fields still calculated and saved; removed from lists, Detail View, reports, prints, exports and cards; revealing totals hidden; `cost_fields` (P5-44) and the pay-rate table become default rules (PD-39, PD-53) | Part 4 §4.2 | PERM-13, PERM-14, PERM-15, PERM-E3, FIN-56 | PF-04, P5-44 | SE, TI, QA | Tests: Rate hidden for a role hides Amount and Invoice Total for it; value still saved; Manager defaults equal today's P5-44 behaviour; per-user exception widens one field | CC-68 | TODO |  |
| PF-06 | Field Visibility on the server: pull and RPC results strip hidden fields per user; writes to non-editable fields refused; hidden values recalculated on the server; a field hidden after data reached a PC is removed at the next sync | Part 4 §4.2 rule 6 | PERM-02, PERM-E3, PERM-E7, SYNC-29 | PF-05 | SE, OS, QA | `supabase/tests` show a hidden field absent from pull and RPC output for that user and present for the Owner; direct table read refused; local copy cleaned after a rule change | CC-68 | TODO |  |
| PF-07 | Field Visibility page (Admin 10.3): per role and per user, required-field guard, "reveals" warning | Part 14 §10.3 | PERM-13, PERM-14, PERM-16 | PF-06, P6R-01 | FB, SE, DA, QA | pytest-qt: Owner hides a field for Manager and for one user; required field without default refused; hidden for other roles | CC-68 | TODO |  |
| PF-08 | Field Help store: entry per field key (English, Urdu, example, formula, used in, type and access), shipped defaults, Owner edits versioned with reset (edit_field_help), audited "Help text change", synced, works offline | Part 4 §4.4; Part 14 §10.5 | BR-18, PERM-16, SYNC-28 | P6R-02, P3-01 | FB, SE, OS, QA | Tests: default text served offline; Owner edit versioned and resettable; others refused locally and by RPC | CC-73 | TODO |  |
| PF-09 | ⓘ icon and F1 pop-up in the shared widgets (fields, column headers, filters, cards, settings): English and Urdu (RTL, Nastaliq), help order per user, tooltip = first English sentence; never shown for a hidden field | Part 4 §4.4 | BR-18, PERM-13 | PF-08, P3-12, PF-05 | DA, FB, QA | pytest-qt: F1 opens the pop-up with both texts; Urdu right-to-left; tooltip shows one sentence; hidden field has no icon | CC-73 | TODO |  |
| PF-10 | Release check for help text: a test lists every field key without English or Urdu text and fails; Field Help "Missing" filter query | Part 4 §4.4 rule 1 | BR-18 | PF-09 | QA, RE | Test fails when one key lacks Urdu and passes when all have both; wired into CI and RELEASE_CHECKLIST | CC-73 | TODO |  |
| PF-11 | Field Help page (Admin 10.5): search, edit, version history, reset to default, Missing filter | Part 14 §10.5 | BR-18, PERM-16 | PF-10, P6R-01 | FB, DA, QA | pytest-qt: Owner edits and resets a text; Missing filter lists a key without Urdu; hidden for other roles | CC-73 | TODO |  |
| PF-12 | Help texts for every built field key (Quality Master from Part 12, glossary Part 19, the "What it means" column for the rest) in English and Urdu | Part 4 §4.4; Part 12 §8.2; Part 19 | BR-18 | PF-10 | DE, FB | The PF-10 check passes for all built screens | CC-73 | TODO |  |
| PF-13 | Detail View framework: read-only tabs Summary, Lines, Effects (all four books), Linked entries, Attachments, History; Prev/Next in the filtered list; red CANCELLED band; follows Field Visibility; buttons by permission; offline with "last synced" | Part 4 §4.1 | BR-15, PERM-18, INV-09, BR-06 | PF-05, P6-10 | DA, FB, QA | pytest-qt: a Bora Entry row opens its Detail View with all six tabs; cancelled entry shows the band; Prev/Next follow the filter; works with the network off | CC-74 | TODO |  |
| PF-14 | Detail View for every built document and master; stock, ledger and movement rows open the Detail View instead of the source form | Part 4 §4.1 | BR-15, INV-09 | PF-13 | DA, FB, QA | UI test opens a Detail View from each built list; Effects equal the posted rows | — | TODO |  |
| PF-15 | Audit v3: actions Rejected, Field visibility change, Feature switch, Help text change, Viewed sensitive on the server; "viewed by" logged on sensitive screens (setting) | Part 4 §4.1; Part 14 §10.6 | BR-10, PERM-11, PERM-18 | PF-13, P1-09 | SE, QA | SQL test: each action recorded with user and time; client cannot insert arbitrary rows; viewing a salary Detail View logs one row when the setting is on | — | TODO |  |
| PF-16 | Common list behaviour: shared list component with search, date range, filters, column chooser (visible columns only), sort, totals row, Excel and PDF export, print, paged loading, row → Detail View; adopted by every built list | Part 4 §4.5 | BR-19, INV-09 | PF-13, PF-05 | DA, PE, QA | pytest-qt on two built lists: filters, totals, export reopens with the same totals, hidden column absent from chooser and export; 50,000 rows page without freezing | — | TODO |  |
| PF-17 | Integrity Check engine: Part 18 equations as named checks in a registry (each later step adds its own), failures list the records, never fixes data; local run marked "local copy"; grows from `services/reconciliation.py` | Part 14 §10.7; Part 18 | BR-93, INV-R1, INV-R9, INV-R13, FIN-E4, SYNC-32 | P3-10, P6R-05 | QA, TI | Tests: all checks pass on fixtures and each flags a deliberately broken row; `stockflow --check-books` runs the registry | — | TODO |  |
| PF-18 | Integrity Check on the server nightly and on demand, results synced; Integrity Check page (Admin 10.7) with Pass/Fail and records → Detail View | Part 14 §10.7; Part 18 | BR-93, SYNC-32 | PF-17, PF-13 | SE, QA, DA | SQL test runs the checks on the server; pytest-qt shows a failure and opens its record; Owner and Accountant only | — | TODO |  |
| PF-19 | Approval requests: large expense, large advance, processor over-receipt and credit override create a request; the requested document posts nothing until approved; approve or reject with reason (rejected → cancelled), audited; synced | Part 14 §10.2 "Approvals" | PERM-17, SYNC-30, BR-10 | P6R-02, P3-08 | TI, SE, OS, QA | Tests: pending request has no book effect; approval posts it once; rejection cancels with reason; only holders of the flag decide, also on the server | CC-71 | TODO |  |
| PF-20 | Approvals queue page for the Owner | Part 14 §10.2 | PERM-17 | PF-19, PF-13 | FB, DA, QA | pytest-qt: Owner approves one and rejects one with reason; hidden for other roles | CC-71 | TODO |  |
| PF-21 | Users v3: Linked Employee and Language (labels English / Urdu / both, help order) on the server and the Users page | Part 14 §10.1; Part 4 §4.4 rule 3 | PERM-03, PERM-04, BR-18 | P1-18, PF-08, P4-10 | SE, FB, QA | SQL and pytest-qt tests: Owner links an employee and sets Urdu labels; labels switch for that user only | — | TODO |  |
| PF-22 | Edit safety: the second edit of the same entry is refused locally and on the server with "changed by X at time"; no service or RPC deletes an entry | Part 4 §4.6; Part 17 | SYNC-26, BR-06, PERM-E2 | P2-05, P5-05 | TI, OS, QA | Tests: two users edit one entry, the second is refused with the name and time; a scan finds no DELETE path for entries | CC-69, CC-74 | TODO |  |

## Phase MS: Masters v3 (PRD Part 12)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MS-01 | Parties v3 data and service: roles Printer, Packer, Other Processor; Default Rates per type; several Delivery Addresses; Cloth Held (calculated for processors); rate fields Owner-edit (PD-52) | Part 12 §8.1 | BR-80, BR-81, BR-82, PERM-07 | P4-04, P6R-01 | FB, SE, QA | Migration keeps every party; service tests for each role and rate; Manager cannot edit rates locally or by RPC | — | TODO |  |
| MS-02 | Parties v3 page with Detail View and Field Help | Part 12 §8.1 | PERM-01, BR-15 | MS-01, PF-13, PF-09 | FB, DA, QA | pytest-qt: add a printer with two delivery addresses; Detail View shows balance and Cloth Held | — | TODO |  |
| MS-03 | Quality Master v3 data and service: Weave, Reed Count, Ends per Dent, Selvedge Ends (F-01), Standard Than Length, Standard Sale Rate Grey / Printed / Packed, Conversion Rate, Expected Meters per Day per loom type; EPI/PPI 20–200, count 6–120 warn, duplicate recipe blocked, cannot deactivate with stock | Part 12 §8.2 | BR-83, F-01, F-02, F-03, F-04, F-05, F-06 | P4-07, P6R-07 | FB, DE, QA | Tests: Q-01 with selvedge gives the oracle ends; duplicate recipe refused locally and by RPC; deactivate with stock refused | — | TODO |  |
| MS-04 | Quality Master v3 page and the Quality Info panel wherever a quality is chosen; English and Urdu help from Part 12 | Part 12 §8.2 | BR-83, BR-18 | MS-03, PF-09, PF-13 | FB, DA, QA | pytest-qt: Q-01 shows 4,788 + selvedge ends and GSM; info panel appears on Bora Entry and Sales Invoice | — | TODO |  |
| MS-05 | Looms v3: Double beam? and Weavers by shift (replaces Default Weaver, old value kept); migration, service, page | Part 12 §8.3 | BR-84 | P4-13, MS-06 | FB, QA | Tests and pytest-qt: weavers per shift saved; old default weaver shown as the first shift | — | TODO |  |
| MS-06 | Lists master data and service: Shifts (name, hours), Stop Reasons, Grades (sale-rate % of A), Yarn Types, Units, Waste Types (default disposal action), Jobs (PD-45); seeded from today's constants and settings; rename and deactivate, never delete a used item | Part 12 §8.7 | BR-88, BR-07, SYNC-10 | P3-01, P6R-04 | FB, SE, QA | Tests: seeds equal the old constants; used item cannot be deleted; rename keeps saved entries' meaning | — | TODO |  |
| MS-07 | Lists page; weaving code reads grades, stop reasons and shifts from the Lists master instead of constants | Part 12 §8.7 | BR-88, BR-14 | MS-06, PF-13 | FB, DA, QA | pytest-qt: add a stop reason and see it on the Loom Status form; no `GRADES` or `STOP_REASONS` literal left in services | — | TODO |  |
| MS-08 | Process Types master data and service: input and output stage, unit, allowed loss %, normal days, charge basis, bill per issue or receipt; seeds Printing (6%, per meter received) and Packing (1%, per piece) | Part 12 §8.4; Part 7 §7.0 | BR-89 | P6R-04, P3-01 | FB, DE, QA | Tests: seeds present; a new type (dyeing) added without code; RPC refuses non-Owner rate edits | CC-38 | TODO |  |
| MS-09 | Designs and Packing Specs masters, data and service | Part 12 §8.4 | BR-89 | MS-08 | FB, QA | Tests: design with colour ways and process type; packing spec with meters per piece and pieces per pack | — | TODO |  |
| MS-10 | Process Types, Designs and Packing Specs pages | Part 12 §8.4 | BR-89, PERM-01 | MS-09, PF-13 | FB, DA, QA | pytest-qt: add each; Manager adds, cannot edit rates | CC-38 | TODO |  |
| MS-11 | Expense Heads: new migration adds "Packing material" and "Bad debts – workers" to existing databases | Part 10 §6.8; Part 12 §8.5; Part 11 §7.5 | BR-86 | P4-16 | FB, QA | Upgrade test: both heads present once on old and new databases | CC-36 | TODO |  |

## Phase PY: Workers and Payroll (PRD Part 11)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PY-01 | Employees v3 data: Pay Type Salary / Contract (CHECK widened in a new migration; v2 values stay readable), Job from the Lists master, Photo, Working Days, Overtime Rate Factor (PD-20), Contract Basis, Personal Rate Override (Owner), Default Looms and Shift, Pay Cycle, pay-type history with effective date, Opening Balance to the Worker Ledger | Part 11 §7.1 | BR-85, FIN-61, PERM-09 | P4-10, P6R-05, MS-06 | FB, SE, TI, QA | Migration keeps every employee; SQL test: pay fields still in the protected table; opening balance posts one worker line | CC-56 | TODO |  |
| PY-02 | Employees v3 service and page under Payroll: one pay type per date; cannot deactivate with a non-zero balance; Manager sees name, job and loom only; Current Balance from the Worker Ledger | Part 11 §7.1 | BR-85, FIN-61, PERM-09, FIN-42 | PY-01, PF-06, PF-13 | FB, SE, QA | Tests: overlapping pay types refused; deactivate with balance refused; pytest-qt Manager view has no pay columns | CC-56, CC-58 | TODO |  |
| PY-03 | Contract Rate Card (RC-) data and service under switch "Contract pay": Job, Basis (per meter / per piece / per beam / per day), Quality, Grade, Loom type, Rate, Effective From/To; most specific valid row wins; old earnings never rewritten | Part 11 §7.2 | FIN-65, PERM-19 | PY-01, MS-07, MS-03, PF-02 | FB, DE, TI, QA | Tests: rate change on the 15th applies by doffing date; quality+grade beats quality only; Accountant view only, Owner edits, also by RPC | CC-54, CC-63 | TODO |  |
| PY-04 | Rate Card page; "Contract pay" off-check (no contract worker with a non-zero balance) | Part 11 §7.2; Part 4 §4.3 | FIN-65, BR-17 | PY-03, PF-13 | FB, DA, QA | pytest-qt: add rates for A and B; switch-off refused while a balance exists | — | TODO |  |
| PY-05 | Contract earnings at Doffing: one row per contract worker on the loom; share by shift meters since the last doff (default), Equal or Manual %; F-38, F-39; missing rate blocks and is named; shares must total 100%; without Daily Production the loom's default weavers by shift (PD-46); earning date = doffing date | Part 6 §2.8; Part 11 §7.4 | FIN-62, BR-35, FIN-72, F-38, F-39 | PY-03, P6R-13, P6R-15 | DE, TI, QA | Tests: TH-0501…0510 (1,000 m × 20) post 20,000 split by shift meters; missing B rate blocks naming it; 60/30 split refused; replay duplicate; server recalculates | CC-13, CC-15, CC-54, CC-55 | TODO |  |
| PY-06 | Other earning sources: Fitter (Knotter) per beam at Beam Loading; per-day earnings | Part 11 §7.4; Part 6 §2.6 | FIN-63, F-40 | PY-05 | DE, TI, QA | Tests: a beam load earns the fitter's per-beam rate once; cancel reverses it | CC-63 | TODO |  |
| PY-07 | Earning adjustments: automatic on doffing edit or cancel after the earning posted (payment untouched); Earning Adjustment form service (Owner or Accountant, reason); an earning is never edited | Part 11 §7.4; Part 6 §2.8 | FIN-64, PERM-19, BR-06 | PY-05 | TI, SE, QA | Tests: cancel a paid than → negative adjustment, payment kept, next pay reduced; manual adjustment refused for Manager and by RPC | CC-17, CC-20 | TODO |  |
| PY-08 | Contract Earnings list and Earning Adjustment page | Part 11 §7.4 | FIN-64, BR-19 | PY-07, PF-16 | FB, DA, QA | pytest-qt: list by worker, than and source; adjustment with reason | — | TODO |  |
| PY-09 | Attendance (switch): daily grid for salary workers feeding Days Present and Overtime; off → typed on the Salary Sheet | Part 11 §7.3 | FIN-71, BR-17 | PY-02, PF-02 | FB, QA | Tests and pytest-qt: grid saved and synced; days and OT flow to the sheet; switch off hides it | — | TODO |  |
| PY-10 | Advances and Loans (ADV-): local migration, server migration with RLS + RPC + pull | Part 11 §7.5 | FIN-44 | PY-01, P4-19 | FB, TI, OS, SE, QA | Document type with allowed, denied and duplicate cases in the parity test | — | TODO |  |
| PY-11 | Advances service: Type, Recovery Plan (full / instalment / manual, OQ-14), Recovered, Outstanding (F-43); Owner approval above Rs 20,000 (PD-73); warning above the per-worker limit or average earnings; cash out; not an expense; Owner write-off → expense "Bad debts – workers" (PD-80) | Part 11 §7.5 | FIN-44, FIN-66, PERM-17, F-43 | PY-10, PF-19, MS-11 | TI, DE, SE, QA | Tests: ADV-021 2,000 cash out and worker line; 25,000 by a Manager waits for approval; write-off posts the expense; a failed save leaves no rows | CC-52, CC-53, CC-57, CC-71 | TODO |  |
| PY-12 | Advances page | Part 11 §7.5 | PERM-01, SYNC-16 | PY-11, PF-13 | FB, DA, QA | pytest-qt: advance with a recovery plan; outstanding shown; unsynced state shown | — | TODO |  |
| PY-13 | Advances: edit and cancel by reversal (service, RPC, buttons) | Part 11 §7.5 | BR-06, PERM-06, FIN-E2 | PY-12 | TI, SE, FB, QA | Tests: cancel nets cash and worker ledger to zero; reason required; Manager refused; server refuses the same cases | — | TODO |  |
| PY-14 | Salary Sheet (SAL-YYYY-MM): local migration, server migration with RLS + RPC + pull | Part 11 §7.6 | FIN-40, PERM-09 | PY-02 | FB, TI, SE, QA | Sheet and row tables; parity test allowed, denied and duplicate | — | TODO |  |
| PY-15 | Salary Sheet service: rows for active salary workers; pro-rata when pay type changed mid-month; OT = hours × (salary ÷ working days ÷ 8) × factor; Advance Deduction defaults to the recovery plan, max Gross (PD-72); Post Sheet writes Gross as Earned to each Worker Ledger and to the Cost Sheet | Part 11 §7.6 | FIN-40, FIN-41, F-30, F-31 | PY-14, PY-11, PY-09 | DE, TI, SE, QA | Tests: 37,333 example; mid-month change pro-rata; deduction never above Gross; no salary row reaches a role without view_salaries | CC-56 | TODO |  |
| PY-16 | Salary Sheet page: create, enter days and OT, post, pay all or some through Pay Worker | Part 11 §7.6 | PERM-01, SYNC-16 | PY-15, PY-23 | FB, DA, QA | pytest-qt: create, post, pay two workers | — | TODO |  |
| PY-17 | Salary Sheet: edit and cancel (unpost) by reversal | Part 11 §7.6 | BR-06, PERM-06, FIN-E2 | PY-16 | TI, SE, QA | Tests: unpost reverses every Earned line; blocked while a payment uses it (names it) | — | TODO |  |
| PY-18 | Contract Pay Sheet (CPS-): local migration, server migration with RLS + RPC + pull | Part 11 §7.7 | FIN-68 | PY-05 | FB, TI, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| PY-19 | Contract Pay Sheet service: any period; earned, suggested deduction, pay now, carry forward; Minimum wage check (switch, Rs 40,000, warning only) | Part 11 §7.7 | FIN-68, FIN-70, FIN-72 | PY-18, PY-11 | DE, TI, QA | Tests: a week spanning two months keeps earnings in their doffing month; below-minimum warning only when the switch is on | CC-59, CC-60 | TODO |  |
| PY-20 | Contract Pay Sheet page and print (signature column, English / Urdu) | Part 11 §7.7 | PERM-01, SYNC-16 | PY-19, PF-13 | FB, DA, QA | pytest-qt: build a sheet and print it to PDF in both languages | — | TODO |  |
| PY-21 | Pay Worker (PW-): local migration, server migration with RLS + RPC + pull | Part 11 §7.8 | FIN-67 | PY-11, P6R-05, P4-19 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| PY-22 | Pay Worker service: net payable = max(0, balance) (F-42); pay less → rest owed; pay more → new advance; advances recovered oldest first as allocations (PD-72); cash out and worker "paid" line in one save | Part 11 §7.0, §7.8 | FIN-67, F-41, F-42, F-43 | PY-21 | TI, DE, QA | Tests: §7.0 example (advance 2,000, earned 10,000, pay 8,000 → 0); advance larger than earnings pays nothing; overpay becomes an advance; payment without a sheet allowed | CC-51, CC-52, CC-53, CC-61, CC-62 | TODO |  |
| PY-23 | Pay Worker page and pay slip (English / Urdu) | Part 11 §7.8 | PERM-01, SYNC-16 | PY-22, PF-13 | FB, DA, QA | pytest-qt: pay one worker and print the slip | — | TODO |  |
| PY-24 | Pay Worker: cancel with reason (money back in), re-enter; never edited silently | Part 11 §7.8 | BR-06, PERM-06, FIN-E2 | PY-23 | TI, SE, QA | Tests: cancel nets cash and worker ledger to zero; Manager refused; server refuses the same cases | CC-62 | TODO |  |
| PY-25 | Final Settlement when a worker leaves: unpaid earnings, pro-rata salary, advance recovered or written off by the Owner; inactive only at balance 0 | Part 11 §7.8 | FIN-69 | PY-22, PY-15 | TI, QA | Tests: leaving with an advance (write-off with reason) and with wages owed (paid); deactivate refused until 0 | CC-57, CC-58 | TODO |  |
| PY-26 | Worker Ledger (khata): query, page, print in English / Urdu; types Opening, Earned, Adjustment, Advance, Loan, Paid, Deduction, Write-off | Part 11 §7.9 | FIN-60, F-41 | PY-22, PF-16 | FB, DA, QA | pytest-qt: running balance per worker equals F-41; rows open their Detail View | CC-51 | TODO |  |
| PY-27 | Payroll privacy end to end: view_salaries, Manager name/job/loom only, Field Visibility exceptions; server tests | Part 11 intro; Part 14 §10.2 | FIN-42, PERM-09, PERM-E3 | PY-26, PF-06 | SE, QA | SQL and service tests: a Manager's PC never receives rates, earnings, advances or balances unless a rule allows it | — | TODO |  |
| PY-28 | Payroll integrity checks: Worker balance and Earnings vs doffing | Part 18 | FIN-60, BR-93 | PF-17, PY-05, PY-22 | QA, TI | Checks pass on fixtures and flag a broken earning or ledger row | — | TODO |  |
| PY-29 | Setting "Contract earning event" (At Doffing default; Daily Production meters as the other option, OQ-11); v2 per-pick wage and B-grade deduction retired behind a legacy switch (PD-28) | Part 14 §10.8; Part 20 Q11 | FIN-43, FIN-62 | PY-05, P6R-14 | DE, TI, QA | Tests: both event options post once and never twice when switched; legacy wage off by default | — | TODO |  |

## Phase OP: Operations v3 additions (PRD Part 6)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OP-01 | Yarn Purchase Return (YR-): local migration, server migration with RLS + RPC + pull | Part 6 §2.2 | BR-31, FIN-20, INV-05 | P6R-09, P6R-06 | FB, TI, OS, SE, QA | Document type in the parity test with allowed, denied and duplicate cases | CC-02 | TODO |  |
| OP-02 | Yarn Purchase Return service: −lbs from the lot; Return Amount = lbs × lot rate (F-37, PD-56) as ledger Debit reducing the bill; paid bill → supplier advance (or refund through Receive Payment); blocked for client yarn and over lot balance | Part 6 §2.2 | BR-31, FIN-20, FIN-07, INV-05, F-37 | OP-01 | TI, DE, QA | Tests: 100 lbs at 600 gives Debit 60,000 and the bill balance falls; paid bill leaves a supplier advance; client lot refused; a failed save leaves no rows | CC-02 | TODO |  |
| OP-03 | Yarn Purchase Return page | Part 6 §2.2 | PERM-01, SYNC-16 | OP-02, PF-13 | FB, DA, QA | pytest-qt: pick a Bora Entry and lot; only own lots with balance listed; unsynced state shown | — | TODO |  |
| OP-04 | Yarn Purchase Return: edit and cancel by reversal (service, RPC, buttons) | Part 6 §2.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | OP-03 | TI, SE, FB, QA | Tests: cancel nets every book to zero; reason required; Manager refused; server refuses the same cases | — | TODO |  |
| OP-05 | Direct Beam Receipt (DB-, switch): local migration, server migration with RLS + RPC + pull; P5-42 client beams kept readable in the SO- series (PD-36) | Part 6 §2.5 | BR-32, FIN-22 | P5-42, P6R-06, PF-02 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate; old SO- client beams still list and cancel | CC-07 | TODO |  |
| OP-06 | Direct Beam Receipt service: beams from a job-work client (owner = client, no bill) or bought from a supplier or sizing unit (supplier bill, FIN-22); optional Job Work Order; beam numbers unique per factory (suffix) | Part 6 §2.5 | BR-32, FIN-22, INV-07 | OP-05 | TI, FB, QA | Tests: bought beams post +beams and a bill; client beams no bill; duplicate beam number refused with a suffix offered | CC-07, CC-08 | TODO |  |
| OP-07 | Direct Beam Receipt page; switch off → beams only from Sizing Output | Part 6 §2.5; Part 4 §4.3 | PERM-01, SYNC-16, BR-17 | OP-06, PF-13 | FB, DA, QA | pytest-qt: both sources; menu hidden when the switch is off | — | TODO |  |
| OP-08 | Direct Beam Receipt: edit and cancel by reversal (service, RPC, buttons) | Part 6 §2.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | OP-07 | TI, SE, FB, QA | Tests: cancel nets every book to zero; blocked while a beam is loaded (names the load) | — | TODO |  |
| OP-09 | Beam Transfer: data and service; partly woven beam moves to another loom with meters left and reason; no stock leaves On loom | Part 6 §2.6 | BR-33 | P6R-13 | FB, TI, QA | Tests: from/to loom and meters recorded; both looms' status updated; beam length identity still holds | CC-09 | TODO |  |
| OP-10 | Beam Transfer button and form, edit and cancel | Part 6 §2.6 | PERM-01, BR-06 | OP-09, PF-13 | FB, DA, QA | pytest-qt: transfer from the loom tile; cancel restores the first loom | CC-09 | TODO |  |
| OP-11 | Daily Production switch and Bana Issue to Loom (date, loom, lot, lbs): bana Bana store → On loom (bana); efficiency hidden when off; only same-count, same-owner lots | Part 6 §2.7; Part 4 §4.3 | BR-34, INV-11, BR-17 | P6R-14, PF-02 | FB, TI, QA | Tests: with the switch off the menu hides Daily Production and Bana Issue posts the movement; different count refused; switch on/off keeps old rows | CC-12, CC-15 | TODO |  |
| OP-12 | Bana Issue to Loom page, edit and cancel | Part 6 §2.7 | PERM-01, BR-06 | OP-11, PF-13 | FB, DA, QA | pytest-qt: issue, cancel; unsynced state shown | — | TODO |  |
| OP-13 | Loom Status form (date, time, status, reason from Lists, start and end of downtime): data, service, page; set-by-hand (P5-36) records stay readable | Part 6 §2.9 | BR-29 | P5-36, MS-07 | FB, TI, QA | Tests and pytest-qt: Stopped with reason and start; Running closes the downtime; minutes feed the stop report | CC-21 | TODO |  |
| OP-14 | Client Yarn Return on a Job Work Order (lot, lbs, vehicle, reason): data, service, page; reconciliation counts it (PD-37) | Part 6 §2.10 | BR-36, INV-R7, F-35 | P6R-18 | FB, TI, QA | Tests: return reduces client yarn held; order closes only at Yarn Still Held = 0; F-35 identity holds | CC-22 | TODO |  |
| OP-15 | Operations integrity checks: sizing per closed order, bana per finished beam, beam length, looms with doffing but no production rows while Daily Production is on | Part 18 | INV-R2, INV-R3, INV-R4, INV-R14 | PF-17, P6R-16 | QA, TI | Checks pass on fixtures and flag a deliberately broken row | CC-15 | TODO |  |

## Phase PC: Processing (PRD Part 7; switch)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PC-01 | Processing switch (In-house Packing as its child) and processed-lot identity: printed lots PL-, packed lots PK-, fent lots, each linked to its source thans or lots; local + server migration; off-check (nothing at a processor, Printed and Packed zero) | Part 7 §7.0; Part 4 §4.3 | BR-60, BR-61, INV-14, INV-15, BR-17 | P6R-04, PF-02, MS-08 | FB, TI, SE, QA | Migrations pass; switch-off refused while cloth is at a processor; links walk back to thans | — | TODO |  |
| PC-02 | Send for Processing (PI-): local migration, server migration with RLS + RPC + pull | Part 7 §3.1 | BR-62 | PC-01, MS-01, MS-09 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| PC-03 | Send for Processing service: items from Grey or Printed to At processor (party); Design, Colour way, Output spec; Cost Sent (view_costs_profit); Expected back date; client cloth only if its order allows processing; block over stock | Part 7 §3.1 | BR-62, BR-05, INV-04, INV-14, PERM-09 | PC-02, P6R-18 | TI, FB, QA | Tests: PI-0007 moves 500 m grey to Example Printers; printed lot to a packer; grey straight to packing; client cloth refused unless allowed; a failed save leaves no rows | CC-30, CC-31, CC-35 | TODO |  |
| PC-04 | Send for Processing page and Processing Challan print (no gatepass, OQ-10) | Part 7 §3.1 | PERM-01, SYNC-16 | PC-03, PF-13 | FB, DA, QA | pytest-qt: pick thans, print the challan; Cost Sent hidden for Manager | — | TODO |  |
| PC-05 | Send for Processing: edit and cancel by reversal; blocked while receipts exist (names them) | Part 7 §3.1 | BR-06, PERM-05, PERM-06, INV-E3 | PC-04 | TI, SE, FB, QA | Tests: cancel nets stock to zero; blocked with a receipt; server refuses the same cases | — | TODO |  |
| PC-06 | Receive from Processing (PR-P-): local migration, server migration with RLS + RPC + pull | Part 7 §3.2 | BR-63 | PC-02 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| PC-07 | Receive from Processing service: buckets Good, Rejected, Returned unprocessed, Fents; several receipts per issue; at close loss (F-44, F-45); over-receipt up to 3% warns, above needs Owner approval; loss above allowance flagged and claimable by debit note; processor bill per issue (default) or per receipt with mismatch warning; processed-lot cost F-46 per meter and per piece (PD-54) | Part 7 §3.2 | BR-63, FIN-21, FIN-19, INV-14, INV-15, F-44, F-45, F-46 | PC-06, PC-03, PF-19, P6R-10, P6R-07 | TI, DE, FB, QA | Tests: PR-P-0010 300 m + PR-P-0011 174 A + 6 B, close loss 20, bill 14,400; stretch 2% warns, 5% waits for approval; rejected → printed B; unprinted back to grey; a failed save leaves no rows | CC-23, CC-24, CC-25, CC-26, CC-27, CC-28, CC-29, CC-33 | TODO |  |
| PC-08 | Receive from Processing page | Part 7 §3.2 | PERM-01, SYNC-16 | PC-07, PF-13 | FB, DA, QA | pytest-qt: four buckets with live totals; close checkbox; unsynced state shown | — | TODO |  |
| PC-09 | Receive from Processing: edit and cancel by reversal (bill and lots included) | Part 7 §3.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | PC-08 | TI, SE, FB, QA | Tests: cancel nets every book to zero; blocked while a lot is sold or packed (names it) | — | TODO |  |
| PC-10 | In-house Packing (IP-, switch): data and service; consumes printed lots or grey thans; makes a PK- lot, fents and loss; Packing Material Cost; packers earn per piece by the rate card into the Worker Ledger | Part 7 §3.3 | BR-64, FIN-63, INV-15 | PC-07, PY-03, P6R-05, MS-11 | FB, TI, DE, QA | Tests: IP-0004 200 m → 78 pcs + 4 m fents + 1 m loss; Bilal earns 1,170; switch off refuses it locally and by RPC | CC-32, CC-33, CC-36 | TODO |  |
| PC-11 | In-house Packing page, edit and cancel | Part 7 §3.3 | PERM-01, BR-06 | PC-10, PF-13 | FB, DA, QA | pytest-qt: pack and cancel (earning reversed by adjustment if paid) | — | TODO |  |
| PC-12 | Unpack / Re-process / Repack: data and service; meters and cost preserved; reason required | Part 7 §3.4 | BR-65, INV-15 | PC-07 | FB, TI, QA | Tests: unpack 10 pcs returns their meters and cost; repack to a new spec; misprinted lot re-processed | CC-26, CC-34 | TODO |  |
| PC-13 | Unpack / Re-process page, edit and cancel | Part 7 §3.4 | PERM-01, BR-06 | PC-12, PF-13 | FB, DA, QA | pytest-qt: unpack and cancel | — | TODO |  |
| PC-14 | Stock at Processors and Reconciliation: query and service per processor and issue (sent, buckets, loss, still at processor F-48, days out); printable Processor Statement | Part 7 §3.5 | BR-66, INV-R10, F-48 | PC-07 | DA, TI, QA | Tests: PI-0007 balances 500 = 474 + 6 + 0 + 20; open issue older than the alert days flagged; statement PDF totals match | CC-28, CC-37 | TODO |  |
| PC-15 | Stock at Processors page | Part 7 §3.5 | PERM-01, BR-19 | PC-14, PF-16 | DA, FB, QA | pytest-qt: per-processor list with row → Detail View | — | TODO |  |
| PC-16 | "Multi-unit packed goods" switch: pieces, packs, cartons, bales on packed lots and sales; off-check (packed stock zero) | Part 4 §4.3; Part 7 §7.0 | BR-13, BR-17 | PC-11, PF-02, MS-09 | FB, DE, QA | Tests: a carton of 10 packs of 5 pieces counts 50 pieces; switch-off refused with packed stock | — | TODO |  |
| PC-17 | Processing integrity checks: processing per issue and packed lots | Part 18 | INV-R10, INV-R11, BR-93 | PF-17, PC-11, PC-12 | QA, TI | Checks pass on fixtures and flag a deliberately broken receipt | — | TODO |  |

## Phase IV: Inventory v3 (PRD Part 8)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IV-01 | Stock Summary v3 query and service: cards Bana on Looms, Grey at Processors, Printed, Printed at Packers, Packed (pieces), Fents, Sold Awaiting Dispatch, Waste by type; Stock Value (Own) at every place (PD-40); cards of switched-off features dropped | Part 8 §4.1 | BR-40, INV-18, INV-09 | P6-01, P6R-04, PF-02, PC-01 | DA, TI, QA | Tests: cards equal movement sums; value hidden without view_costs_profit; Processing off drops its cards | — | TODO |  |
| IV-02 | Stock Summary v3 page | Part 8 §4.1 | PERM-01, BR-19 | IV-01, PF-16 | DA, FB, QA | pytest-qt: cards drill to movements and Detail Views | — | TODO |  |
| IV-03 | Yarn Stock (Purchase return, Use change columns) and Beam Stock (Source: Sizing Output / Direct Receipt): queries and pages | Part 8 §4.2, §4.3 | INV-R1, INV-R4 | P6-04, P6-06, OP-02, OP-06, PF-16 | DA, FB, QA | Tests: T-031 still 38; a return and a use change show in their columns; bought beam shows Direct Receipt | — | TODO |  |
| IV-04 | Cloth Stock query and service: tabs Grey / Printed / Packed / Fents (by quality or design and by item) and Where-Is (PD-43); item statuses add At processor, Sold awaiting dispatch, Dispatched; owner filter | Part 8 §4.4 | INV-R5, INV-R8, BR-05 | P6-07, PC-07, PC-10 | DA, TI, QA | Tests: each than or lot appears once across places; client cloth never in own totals | CC-22 | TODO |  |
| IV-05 | Cloth Stock page (replaces Grey Cloth Stock in menu 4.4) | Part 8 §4.4 | PERM-01, BR-19 | IV-04, PF-16 | DA, FB, QA | pytest-qt: five tabs; Where-Is opens items | — | TODO |  |
| IV-06 | Waste Disposal (WD-): local migration, server migration with RLS + RPC + pull | Part 8 §4.5 | BR-43, INV-R6 | P6R-19, MS-06 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| IV-07 | Waste Disposal service: actions Reuse (into a lot; cost PD-74), Give away, Write off, Return to client; client waste only returned or written off; block over waste balance | Part 8 §4.5 | BR-43, INV-R6, INV-05 | IV-06 | TI, FB, QA | Tests: each action posts its movement; client waste sale refused; a failed save leaves no rows | — | TODO |  |
| IV-08 | Waste Stock by type and Waste Disposal page | Part 8 §4.5 | PERM-01, SYNC-16 | IV-07, PF-13 | FB, DA, QA | pytest-qt: lbs by type; dispose with action and reason | — | TODO |  |
| IV-09 | Waste Disposal: edit and cancel by reversal | Part 8 §4.5 | BR-06, PERM-06, INV-E3 | IV-08 | TI, SE, FB, QA | Tests: cancel nets stock to zero; reason required; server refuses the same cases | — | TODO |  |
| IV-10 | Waste Disposal → Sell creates an Other Sale (OS-) that leaves on a Dispatch Gatepass | Part 8 §4.5; Part 9 §5.6 | BR-43, BR-56, FIN-24 | IV-07, P7-34 | TI, QA | Tests: Sell posts one Other Sale and one disposal; cancelling the sale reverses both | CC-49 | TODO |  |
| IV-11 | Waste tracking switch off: every wastage (sizing, bana, beam-end, processing loss, cut) is written off at once with reason "Waste tracking off", one disposal per source entry; waste stock left from before stays read-only until disposed | Part 8 §4.5; Part 4 §4.3 | BR-44, INV-13, BR-17 | IV-07, PF-02, P6R-12, P6R-16, PC-07 | TI, QA | Tests: with the switch off SO-012 waste 13.2 posts and is written off in the same save; waste balance stays 0; switch on keeps old rows | — | TODO |  |
| IV-12 | Than Tools data and service: Regrade (reason; earning adjustment when grade rates differ), Split (TH-0501-1, -2; pieces plus cut loss = original), Mark as Fent / Rag | Part 8 §4.6 | BR-45, INV-16, FIN-64 | P6R-15, MS-07, PY-07 | TI, DE, QA | Tests: A → B regrade writes an adjustment of the rate difference; split pieces keep the parent's history; split that does not add up refused | CC-17, CC-18, CC-19 | TODO |  |
| IV-13 | Than Tools page, edit and cancel | Part 8 §4.6 | PERM-01, PERM-19, BR-06 | IV-12, PF-13 | FB, DA, QA | pytest-qt: regrade, split and fent from the than's Detail View | — | TODO |  |
| IV-14 | Yarn Use Change (Tana ↔ Bana): data, service, page; reason; lot keeps cost and history | Part 8 §4.7 | BR-46, INV-R1 | P6-04, P6R-06, PF-13 | FB, TI, QA | Tests: 50 lbs bana → tana keeps the lot rate; yarn identity holds | CC-03 | TODO |  |
| IV-15 | Stock Adjustment v3 places: Printed, Packed, Fents, At processor (after agreeing a statement) | Part 8 §4.8 | BR-41, INV-06, PERM-08 | P6-21, PC-07 | TI, FB, QA | Tests: each new place adjusts with reason; Owner only, also by RPC | — | TODO |  |
| IV-16 | Opening Balances wizard steps 1–4: yarn lots, beams (ready and on loom with meters left), cloth by stage including cloth at processors as open issues, waste by type; source Opening, Owner only, re-openable until the first month is locked or closed by hand (PD-79) | Part 8 §4.9 | BR-47, INV-17, PERM-08, BR-12 | P6R-04, PC-07, PF-02 | FB, TI, QA | Tests: opening lot, beam, than and an open processor issue reconcile in the Integrity Check; non-Owner refused locally and by RPC | CC-65 | TODO |  |
| IV-17 | Opening wizard steps 5–7: party openings and open bills/invoices with dates (one stored opening per party, PD-58), cash and bank openings, worker opening balances to the Worker Ledger (PD-41) | Part 8 §4.9; Part 11 §7.1; Part 12 §8.1 | BR-47, BR-81, FIN-17, FIN-60 | IV-16, P6R-05, P4-03, P4-18, PY-01 | TI, FB, QA | Tests: an opening party balance entered in either place posts once; worker opening −2,000 shows in the khata | CC-64, CC-65 | TODO |  |
| IV-18 | Opening wizard page (Owner only) | Part 8 §4.9 | PERM-08, PERM-01 | IV-17, PF-13 | FB, DA, QA | pytest-qt: walk the seven steps; hidden for other roles | CC-65 | TODO |  |
| IV-19 | Stock Movement History v3: all v3 source types, item kinds and places; row → Detail View | Part 8 §4.10 | INV-02, INV-03, INV-09 | P6-10, PF-14, P6R-04 | DA, FB, QA | Tests and pytest-qt: a movement of each source type lists and opens its entry | — | TODO |  |
| IV-20 | Inventory integrity checks: yarn per lot (opening, returns, use changes, sold), cloth per quality across stages, waste per type, stock never negative | Part 18 | INV-R1, INV-R5, INV-R6, INV-R13, BR-93 | PF-17, IV-14, IV-08, OP-02 | QA, TI | Checks pass on fixtures and flag a deliberately broken row | — | TODO |  |

## Phase 7: Sales with Dispatch Gatepass (PRD Part 9)

v2 IDs kept and re-scoped to v3; new steps P7-24 onward. Old Phase 9 (Gate) is merged here.

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P7-01 | Sales Invoice v3: local migration, server migration with RLS + RPC + pull; lines with Sale Type (Grey / Printed / Packed / Fent), items thans, printed lots, packed lots, fent lots (part lots), unit per type; Dispatch Status and Method; Delivery Address; Other Charges | Part 9 §5.1 | BR-50, BR-51, F-22 | P5-31, P4-04, P3-06, P6R-04, MS-01, MS-03, PC-01 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate; migration tests pass | CC-39 | TODO |  |
| P7-02 | Sales Invoice service: stock → Sold, awaiting dispatch (no gatepass); Total = Σ Amount − Discount + Freight + Other (F-22); rate defaults by type; an item cannot sell twice; Dispatch Gatepass switch off → dispatched at save; "Buyer collects now" opens a gatepass | Part 9 §5.1 | BR-50, BR-51, BR-76, INV-10, F-22 | P7-01, P6R-07, PF-02 | FB, TI, DE, QA | Tests: SA-0033 900 m grey + 78 pcs = 254,100; mixed types on one invoice; resale refused; both switch states; a failed save leaves no rows | CC-39, CC-40, CC-44 | TODO |  |
| P7-03 | Sales Invoice page | Part 9 §5.1 | PERM-01, SYNC-16 | P7-02, PF-13, PF-09 | FB, DA, QA | pytest-qt: pick items by type with live totals; unsynced state shown | — | TODO |  |
| P7-04 | Credit check Warn / Block under the "Credit limits" switch; zero limit; Owner override with reason | Part 9 §5.1 | FIN-30, FIN-31, FIN-32, FIN-33, FIN-35, PERM-07 | P7-03, PF-02 | TI, SE, QA | Tests per FIN-30 to FIN-35 on client and server; override audited; switch off skips the check | CC-50 | TODO |  |
| P7-05 | Cost of Goods = Σ item cost and Gross Profit, under view_costs_profit and Field Visibility | Part 9 §5.1 | BR-52, FIN-56, PERM-E3 | P7-03, PF-06 | SE, DE, QA | Manager payload and Detail View carry no cost fields | — | TODO |  |
| P7-06 | Sales Invoice: signed bill photo | Part 9 §5.1 | SYNC-14 | P7-03, P2-10 | OS | Photo attaches after an offline save | — | TODO |  |
| P7-07 | Sales Invoice: edit and cancel by reversal; cancel blocked once goods left on a gatepass | Part 9 §5.1; Part 4 §4.6 | BR-06, BR-57, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-03, P7-27 | TI, SE, FB, QA | Tests: cancel nets every book to zero; blocked after Left Gate naming the gatepass; server refuses the same | CC-48 | TODO |  |
| P7-08 | Sales Invoice: overdue-invoice warn/block; party days over Settings | Part 9 §5.1 | FIN-34 | P7-04 | TI, QA | Tests: party days win (PD-12) | CC-50 | TODO |  |
| P7-09 | Offline behaviour of a risky sale (stale balance) | Part 9 §5.1 | SYNC-19 | P7-04 | OS, TI | Setting: follow party Warn/Block with server re-check (default) or block all over-limit offline (EQ-05) | — | TODO |  |
| P7-10 | Sales Invoice: Received Now / Into Account creates a receipt | Part 9 §5.1 | FIN-11, FIN-35 | P7-03, P8-15 | TI, SE | Receipt allocated and cash in; visibility follows payment permission | — | TODO |  |
| P7-11 | Print the Sales Invoice | Part 9 §5.1 | BR-51 | P7-03 | DA | Default A4 template prints; replaceable (PD-23) | — | TODO |  |
| P7-12 | Sales Return v3: local migration, server migration with RLS + RPC + pull | Part 9 §5.4 | BR-53, FIN-E1 | P7-03, P7-27 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| P7-13 | Sales Return service: only dispatched items; back to the stage sold from with Return Grade; part lots; reason list; no gatepass; amount less a share of discount (PD-69) | Part 9 §5.4 | BR-53, FIN-E1, INV-05 | P7-12 | TI, FB, QA | Tests: packed pieces return to Packed, grey to Grey; undispatched item refused; credit equals quantity × rate less share | CC-45 | TODO |  |
| P7-14 | Sales Return page | Part 9 §5.4 | PERM-01, SYNC-16 | P7-13 | FB, DA, QA | pytest-qt: only dispatched items of the invoice listed | — | TODO |  |
| P7-15 | Sales Return: edit and cancel by reversal | Part 9 §5.4 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-14 | TI, SE, FB, QA | Tests: cancel nets every book to zero; server refuses the same cases | — | TODO |  |
| P7-16 | Sales Return on a paid invoice: user chooses buyer advance or refund each time | Part 9 §5.4 | FIN-23, FIN-07 | P7-14 | TI, QA | Tests both choices (PD-14 answered) | CC-46 | TODO |  |
| P7-17 | Job Work Delivery and Conversion Bill: local migration, server migration with RLS + RPC + pull | Part 9 §5.5 | BR-54, F-21 | P5-39, P3-06 | FB, TI, OS, SE, QA | Document type `job_delivery` (ADR-0003, no table of its own): `private.doc_job_delivery` and its branch in `private.apply_document`; `zz_parity_test.sql` has allowed, denied and duplicate cases and passes. **Brought forward** to close P5-43; its page (P7-19) stays in Phase 7 | — | DONE | `20270114000000_job_delivery.sql`; `zz_parity_test.sql` (delivery, cancel, repeat) passes on PostgreSQL 16 |
| P7-18 | Job Work Delivery and Conversion Bill: service (one-transaction save + outbox + audit), applier, pull | Part 9 §5.5 | BR-54, F-21 | P7-17 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 1,000 m gives 20,400; only that client's thans; per meter and per yard (OQ-02); a failed save leaves no rows | — | DONE | `services/ops/inventory.py` JobWorkDelivery; `tests/test_ops_delivery.py` (1,000 m gives 20,400; per yard; one client's thans only; cancel) |
| P7-19 | Job Work Delivery page | Part 9 §5.5 | PERM-01, SYNC-16 | P7-25 | FB, DA, QA | pytest-qt: the client's thans listed; hidden when Job work is off | — | TODO |  |
| P7-20 | Job Work Delivery: edit and cancel by reversal | Part 9 §5.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-19 | TI, SE, FB, QA | Tests: cancel nets every book to zero; blocked after Left Gate | — | TODO |  |
| P7-21 | Optional sales tax: rate setting (off) and tax fields on invoice, conversion bill and Other Sale; migrations + RPC | Part 20 Q9 | BR-14 | P7-01, P7-17, P7-33, P3-01 | FB, TI, SE, QA | With tax off every total matches the PRD examples (OQ-08) | — | TODO |  |
| P7-22 | Optional sales tax: single rate added on top, frozen on the saved document | Part 20 Q9 | FIN-E3 | P7-21, P7-02, P7-18, P7-34 | TI, DE, QA | Tests on and off | — | TODO |  |
| P7-23 | Optional sales tax: fields shown only when enabled | Part 20 Q9 | PERM-01 | P7-22, P7-03, P7-19, P7-35 | DA, QA | pytest-qt: hidden when off | — | TODO |  |
| P7-24 | Sales Return charged to the weaver (setting, default off): weaving faults on grey only, posted as an earning adjustment (PD-81) | Part 9 §5.4; Part 11 §7.4 | FIN-73, FIN-64 | P7-14, PY-07 | TI, QA | Tests: on posts one adjustment to the than's weavers; off posts none | CC-47 | TODO |  |
| P7-25 | Job Work Delivery v3 service: thans → Sold, awaiting dispatch (client), no gatepass at save; optional processing charges (processor bills + margin) when we processed the client's cloth; per-meter basis; Job work switch | Part 9 §5.5 | BR-54, INV-10, F-21 | P7-18, P7-02, P6R-18, PF-02 | TI, FB, QA | Tests: delivery waits for a gatepass; charges added once; old deliveries keep their v2 gatepass | CC-22, CC-35 | TODO |  |
| P7-26 | Dispatch Gatepass (GP-): data on the existing gatepass tables plus a new migration (dispatch lines, vehicle, driver CNIC, transporter, bilty, packages, loaded/checked by, Left Gate time, photo) | Part 9 §5.2 | BR-74, BR-73 | P7-02, P3-07, P6R-06 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate; old IN/OUT rows untouched | — | TODO |  |
| P7-27 | Dispatch Gatepass service: one vehicle carries several invoices, Job Work Deliveries and Other Sales; one invoice in several vehicles (Partly → Dispatched); Vehicle No required; items move Sold awaiting dispatch → dispatched | Part 9 §5.2 | BR-74, INV-10, INV-R12 | P7-26, P7-25, P7-34 | TI, FB, QA | Tests: GP-0205 dispatches SA-0033; two gatepasses for one invoice; one gatepass for two buyers; item never on two gatepasses | CC-41, CC-42, CC-44 | TODO |  |
| P7-28 | Dispatch Gatepass page with photo | Part 9 §5.2 | PERM-01, SYNC-16 | P7-27, PF-13, P2-10 | FB, DA, QA | pytest-qt: pick items from awaiting invoices; Left Gate only after save | — | TODO |  |
| P7-29 | Dispatch Gatepass: Left Gate action; cancel returns items to awaiting dispatch; after Left Gate only the Owner with reason | Part 9 §5.2 | BR-73, BR-75, PERM-06 | P7-28 | TI, SE, QA | Tests: cancel before Left Gate restores items; after Left Gate refused for non-Owner, also by RPC | CC-43, CC-48 | TODO |  |
| P7-30 | Print the Dispatch Gatepass | Part 9 §5.2 | BR-74 | P7-28 | DA | Default template prints (PD-23) | — | TODO |  |
| P7-31 | Gatepass Register: dispatch gatepasses only, "not yet left gate" filter, printable daily gate report | Part 9 §5.3 | BR-77, BR-73 | P7-29, PF-16 | DA, FB, QA | pytest-qt: filters; old v2 gatepasses listed read-only under a legacy filter | — | TODO |  |
| P7-32 | Guard custom role: add Dispatch Gatepasses and tick Left Gate only | Part 14 §10.2 | PERM-E6, PERM-01 | P7-29, P1-04, P6R-03 | SE, QA | Permission test on client and server for the Guard role | — | TODO |  |
| P7-33 | Other Sales (OS-): local migration, server migration with RLS + RPC + pull | Part 9 §5.6 | BR-56 | P7-01, P6R-06 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| P7-34 | Other Sales service: Sale Type Waste (lbs by type), Yarn (lot, lbs) or Fent (meters, PD-44); Received Now; goods leave on a Dispatch Gatepass | Part 9 §5.6 | BR-56, FIN-24, INV-10 | P7-33, P7-02 | TI, FB, QA | Tests: each type posts stock and ledger; over balance refused; a failed save leaves no rows | CC-49 | TODO |  |
| P7-35 | Other Sales page | Part 9 §5.6 | PERM-01, SYNC-16 | P7-34, PF-13 | FB, DA, QA | pytest-qt: three sale types | — | TODO |  |
| P7-36 | Other Sales: edit and cancel by reversal | Part 9 §5.6 | BR-06, PERM-06, INV-E3, FIN-E2 | P7-35 | TI, SE, FB, QA | Tests: cancel nets every book to zero; blocked after Left Gate | — | TODO |  |
| P7-37 | Sold vs dispatched integrity check | Part 18 | INV-R12, BR-93 | PF-17, P7-29 | QA, TI | Check passes on fixtures and flags an item on two gatepasses | — | TODO |  |

## Phase 8: Finance (PRD Part 10)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P8-01 | Payables list with totals and filters: query and service | Part 10 §6.1 | FIN-04, FIN-05, F-24 | P3-06, P5-03, P5-14 | FB, TI, DA, QA | Tests pass: Paid, Balance, Days Overdue and Status derived | — | DONE | `services/ops/queries.py`; `tests/test_ops_purchase.py`::test_payables_list |
| P8-02 | Payables list with totals and filters: page + UI test | Part 10 §6.1 | PERM-01 | P8-01 | FB, TI, DA, QA | pytest-qt test passes: filters and Pay button | — | DONE | `ui/pages/payables.py`; `tests/test_operation_pages.py` |
| P8-03 | Purchase Bill (PB-): local migration, server migration with RLS + RPC + pull; For Month | Part 10 §6.1 | FIN-03 | P8-02, P4-16 | FB, TI, OS, SE, QA | Owner and Accountant by default, editable per role (PD-26); parity test passes | — | TODO |  |
| P8-04 | Purchase Bill service | Part 10 §6.1 | FIN-03 | P8-03 | FB, TI, OS, SE, QA | 5,000 posts Credit and appears in Payables; For Month defaults to the bill month | — | TODO |  |
| P8-05 | Purchase Bill page | Part 10 §6.1 | PERM-01, SYNC-16 | P8-04 | FB, DA, QA | pytest-qt: form with bill photo | — | TODO |  |
| P8-06 | Purchase Bill: edit and cancel by reversal | Part 10 §6.1 | BR-06, PERM-05, PERM-06, FIN-E2 | P8-05 | TI, SE, FB, QA | Cancel nets every book to zero; server refuses the same cases | — | TODO |  |
| P8-07 | Make Payment with oldest-first allocation and advance: local migration, server migration with RLS + RPC + pull | Part 10 §6.2 | FIN-06, FIN-07, FIN-08, FIN-09, FIN-E5, FIN-E6, F-28 | P8-02, P4-19 | FB, TI, OS, SE, QA | Payment and allocation tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | — | DONE | `0019_documents.sql`; `20270111000000_documents.sql`; `tests/test_database.py`; `zz_parity_test.sql` (every type: allowed, denied, duplicate) |
| P8-08 | Make Payment with oldest-first allocation and advance: service (one-transaction save + outbox + audit), applier, pull | Part 10 §6.2 | FIN-06, FIN-07, FIN-08, FIN-09, FIN-E5, FIN-E6, F-28 | P8-07 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: partial, over-payment, advance reuse, two payments cannot over-pay; Manager right is a setting (OQ-04); a failed save leaves no rows | — | DONE | `services/ops/`; `tests/test_ops_purchase.py`; failed save and sync per type in `tests/test_ops_rules.py`; `tests/test_ops_rules.py`::test_a_manager_given_the_payment_right_can_pay |
| P8-09 | Make Payment with oldest-first allocation and advance: page + UI test | Part 10 §6.2 | PERM-01, SYNC-16 | P8-08 | FB, DA, QA | pytest-qt test passes: allocation grid editable; disallowed buttons hidden; unsynced state shown | — | DONE | `ui/pages/operations.py` (PaymentPage); `tests/test_operation_pages.py`::test_payables_pay_button_and_allocation_grid |
| P8-10 | Make Payment: edit and cancel by reversal | Part 10 §6.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-09 | TI, SE, FB, QA | Cancel nets every book to zero; reason required; Manager refused; server refuses the same cases | — | TODO |  |
| P8-11 | Receivables: invoices, conversion bills, Other Sales; credit-limit % | Part 10 §6.3 | FIN-04, FIN-05 | P7-03, P7-19, P7-34 | FB, TI, DA, QA | Tests: every receivable source listed with derived balance | — | TODO |  |
| P8-12 | Receivables page | Part 10 §6.3 | PERM-01, BR-19 | P8-11 | FB, DA, QA | pytest-qt: over-limit shown red | — | TODO |  |
| P8-13 | Receive Payment: local migration, server migration with RLS + RPC + pull | Part 10 §6.4 | FIN-06, FIN-07, FIN-10, BR-55 | P8-12, P4-19 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| P8-14 | Receive Payment service: allocation and advance; cheque moves no money until Cleared | Part 10 §6.4 | FIN-06, FIN-07, FIN-10 | P8-13 | FB, TI, OS, SE, QA | Tests: RCV-0051 100,000 leaves 154,100; cheque posts no cash | — | TODO |  |
| P8-15 | Receive Payment page | Part 10 §6.4 | PERM-01, SYNC-16 | P8-14 | FB, DA, QA | pytest-qt: allocation grid; cheque fields under the Cheques switch | — | TODO |  |
| P8-16 | Receive Payment: edit and cancel by reversal | Part 10 §6.4 | BR-06, PERM-05, PERM-06, FIN-E2 | P8-15 | TI, SE, FB, QA | Cancel nets every book to zero; server refuses the same cases | — | TODO |  |
| P8-17 | Cheque Register (switch "Cheques"; off only with no Pending cheque): local migration, server migration with RLS + RPC + pull | Part 10 §6.6 | FIN-12, FIN-E7, BR-17 | P8-15, P8-09, PF-02 | FB, TI, OS, SE, QA | Parity test; switch-off refused with a Pending cheque | — | TODO |  |
| P8-18 | Cheque status service: Cleared moves bank to Deposited To; Bounced restores ledger and bill both ways | Part 10 §6.6 | FIN-12, FIN-E7 | P8-17 | TI, QA | Tests: bounce after Paid restores Debit, balance and status | CC-72 | TODO |  |
| P8-19 | Cheque Register page | Part 10 §6.6 | PERM-01, SYNC-16 | P8-18 | FB, DA, QA | pytest-qt: status change with date; days to cheque date | — | TODO |  |
| P8-20 | Cheque bounce charge | Part 10 §6.6 | FIN-12 | P8-19 | TI | Optional, default 0, posts to the party ledger, audited (PD-27) | CC-72 | TODO |  |
| P8-21 | Party Ledger v3: types incl. Processing bill, Debit note, Purchase return, Conversion bill, Other sale, Cheque bounced; header "advance held" | Part 10 §6.5 | FIN-18, F-25, F-26 | P8-09, P8-15, P6R-10 | FB, TI, DA, QA | Tests: running balance and opening for a date range; each type shown | — | TODO |  |
| P8-22 | Party Ledger page | Part 10 §6.5 | PERM-01, BR-15 | P8-21, PF-13 | FB, DA, QA | pytest-qt: rows open their Detail View | — | TODO |  |
| P8-23 | Party Ledger: manual entry (corrections) | Part 10 §6.5 | FIN-17 | P8-22 | TI, SE | Owner/Accountant; reason; audited | — | TODO |  |
| P8-24 | Party Ledger: print and PDF | Part 10 §6.5 | FIN-18 | P8-22 | DA | PDF has the columns and closing balance | — | TODO |  |
| P8-25 | Cash and Bank Book: sources incl. Contract pay and worker Advance | Part 10 §6.7 | FIN-13, F-29 | P8-09, P8-15, P6R-05 | FB, TI, DA, QA | Tests: running balance per account from cash lines | — | TODO |  |
| P8-26 | Cash and Bank Book page | Part 10 §6.7 | PERM-01 | P8-25 | FB, DA, QA | pytest-qt: account and date filter | — | TODO |  |
| P8-27 | Account Transfer: local migration, server migration with RLS + RPC + pull | Part 10 §6.7 | FIN-14 | P8-26 | FB, TI, OS, SE, QA | Owner and Accountant add (PD-26); parity test | — | TODO |  |
| P8-28 | Account Transfer service | Part 10 §6.7 | FIN-14 | P8-27 | FB, TI, QA | One out and one in, same amount | — | TODO |  |
| P8-29 | Account Transfer page | Part 10 §6.7 | PERM-01, SYNC-16 | P8-28 | FB, DA, QA | pytest-qt: transfer form | — | TODO |  |
| P8-30 | Daily Cash Closing: local migration, server migration with RLS + RPC + pull | Part 10 §6.7 | FIN-15 | P8-26 | FB, TI, OS, SE, QA | Owner and Accountant add (PD-26); parity test | — | TODO |  |
| P8-31 | Daily Cash Closing service | Part 10 §6.7 | FIN-15 | P8-30 | FB, TI, QA | Expected vs counted difference logged | — | TODO |  |
| P8-32 | Daily Cash Closing page | Part 10 §6.7 | PERM-01, SYNC-16 | P8-31 | FB, DA, QA | pytest-qt: enter counted cash | — | TODO |  |
| P8-33 | Account Transfer: edit and cancel by reversal | Part 10 §6.7 | BR-06, PERM-06, FIN-E2 | P8-29 | TI, SE, FB, QA | Cancel nets to zero; server refuses the same cases | — | TODO |  |
| P8-34 | Daily Cash Closing: edit and cancel by reversal | Part 10 §6.7 | BR-06, PERM-06, FIN-E2 | P8-32 | TI, SE, FB, QA | Cancel nets to zero; server refuses the same cases | — | TODO |  |
| P8-35 | Daily Expenses (EX-): local migration, server migration with RLS + RPC + pull | Part 10 §6.8 | FIN-16 | P4-16, P4-19, P8-02, P4-13, MS-11 | FB, TI, OS, SE, QA | Parity test allowed, denied and duplicate | — | TODO |  |
| P8-36 | Daily Expenses service: cash out or on credit; For Month; Packing material head | Part 10 §6.8 | FIN-16 | P8-35 | FB, TI, QA | Tests: cash out or payable bill; a failed save leaves no rows | — | TODO |  |
| P8-37 | Daily Expenses page | Part 10 §6.8 | PERM-01, SYNC-16 | P8-36 | FB, DA, QA | pytest-qt: day grid with total and bill photo | — | TODO |  |
| P8-38 | Daily Expenses: edit and cancel by reversal | Part 10 §6.8 | BR-06, PERM-06, FIN-E2 | P8-37 | TI, SE, FB, QA | Cancel nets to zero; server refuses the same cases | — | TODO |  |
| P8-39 | Large expense by a Manager: Pending approval until the Owner approves (v3 default; warn-only kept as a setting) | Part 10 §6.8 | FIN-16, PERM-17 | P8-37, PF-19, PF-20 | FB, SE, QA | Tests: pending expense posts nothing; approval posts once; rejection cancels (PD-17) | CC-71 | TODO |  |
| P8-40 | Advances to workers: local migration, server migration with RLS + RPC + pull | v2 Part 8 §5.11 | FIN-44 | P4-10, P4-19 | FB, TI, OS, SE, QA | Advance table | — | Superseded by v3 | → PY-10 |
| P8-41 | Advances to workers: service | v2 Part 8 §5.11 | FIN-44 | P8-40 | FB, TI, OS, SE, QA | Cash out, balance | — | Superseded by v3 | → PY-11 |
| P8-42 | Advances to workers: page | v2 Part 8 §5.11 | PERM-01 | P8-41 | FB, DA, QA | Advance with instalment | — | Superseded by v3 | → PY-12 |
| P8-43 | Advances: edit and cancel | v2 Part 8 §5.11 | BR-06 | P8-42 | TI, SE, FB, QA | Cancel nets to zero | — | Superseded by v3 | → PY-13 |
| P8-44 | Staff Salaries: migrations | v2 Part 8 §5.9 | FIN-40 | P8-42 | FB, TI, SE, DE, QA | Sheet tables | — | Superseded by v3 | → PY-14 |
| P8-45 | Staff Salaries: service | v2 Part 8 §5.9 | FIN-40, FIN-41 | P8-44 | FB, TI, SE, DE, QA | 37,333 earned | — | Superseded by v3 | → PY-15 |
| P8-46 | Staff Salaries: page | v2 Part 8 §5.9 | PERM-01 | P8-45 | FB, DA, QA | Create, pay all | — | Superseded by v3 | → PY-16 |
| P8-47 | Staff Salaries: edit and cancel | v2 Part 8 §5.9 | BR-06 | P8-46 | TI, SE, FB, QA | Cancel nets to zero | — | Superseded by v3 | → PY-17 |
| P8-48 | Salary overtime | v2 Part 8 §5.9 | F-31 | P8-46 | FB, DE | OT factor | — | Superseded by v3 | → PY-01 (OT factor per employee), PY-15 |
| P8-49 | Weaver Wages from production: migrations | v2 Part 8 §5.10 | FIN-43 | P5-24, P8-42 | FB, TI, SE, DE, QA | Wage tables | — | Superseded by v3 | → PY-03 to PY-05 (contract pay at Doffing) |
| P8-50 | Weaver Wages: service | v2 Part 8 §5.10 | FIN-43, F-20 | P8-49 | FB, TI, SE, DE, QA | Pick wages | — | Superseded by v3 | → PY-05, PY-29 |
| P8-51 | Weaver Wages: page | v2 Part 8 §5.10 | PERM-01 | P8-50 | FB, DA, QA | Review, pay | — | Superseded by v3 | → PY-18 to PY-20 (Contract Pay Sheet) |
| P8-52 | Weaver Wages: edit and cancel | v2 Part 8 §5.10 | BR-06 | P8-51 | TI, SE, FB, QA | Cancel nets to zero | — | Superseded by v3 | → PY-24 |
| P8-53 | Weaver Wages: B-grade deduction | v2 Part 8 §5.10 | FIN-43 | P8-51 | FB, DE | PD-28 | — | Superseded by v3 | → PY-03 grade-wise rates, IV-12 regrade adjustments, PY-29 legacy switch |
| P8-54 | Cost Sheet: meters = doffed meters (own; job work apart), yarn and sizing from actual movements | Part 10 §6.9 | FIN-50, FIN-51, FIN-52, F-32 | P6R-15, P6R-14, P5-14 | DE, TI | Tests: actual movements (PD-03); job-work meters separate | — | TODO |  |
| P8-55 | Cost Sheet: expense heads, earned salaries, other income (conversion, waste and other sales), cost of goods sold of dispatched sales, profit F-33 | Part 10 §6.9 | FIN-52, FIN-53, FIN-56, FIN-58, F-32, F-33 | P8-54, P8-37, PY-15, P7-34, P7-03, P7-25, P7-29 | DE, TI, QA | Tests: grey 263.33/m example; profit by COGS (PD-77); hidden without view_costs_profit | — | TODO |  |
| P8-56 | Cost Sheet: weaver wages line | v2 Part 8 §5.10, §5.12 | FIN-43 | P8-55, P8-51 | DE, TI | PD-10 | — | Superseded by v3 | → P8-62 |
| P8-57 | Cost Sheet: purchase bills by For Month | Part 10 §6.1, §6.9 | FIN-03 | P8-55, P8-05 | DE, TI | For Month defaults to the bill month (PD-09) | — | TODO |  |
| P8-58 | Cost per meter by quality with overhead sharing setting | Part 10 §6.9 | FIN-54 | P8-55 | DE | Tests for meters and picks (OQ-07) | — | TODO |  |
| P8-59 | Lock Month (switch "Month lock"): freeze, final than cost, recalculate processed-lot costs, Owner unlock | Part 10 §6.9 | FIN-55, BR-11 | P8-55, P3-09, PF-02, PC-07 | TI, SE, QA | Tests: backdated entry refused until unlock, audited; than and lot costs final; saved invoice keeps its at-save cost marked provisional (PD-78) | CC-66 | TODO |  |
| P8-60 | Monthly Cost Sheet page | Part 10 §6.9 | FIN-50, PERM-01 | P8-58, P8-59, P8-62, P8-63 | DA, FB | pytest-qt: month pick, breakdown, notes, Lock for Owner only | — | TODO |  |
| P8-61 | Payables v3: bills from Direct Beam Receipt and Process Receipt, debit notes as negative lines; printers and packers in We Owe | Part 10 §6.1 | FIN-01, FIN-19, FIN-21, FIN-22 | P8-02, OP-06, PC-07, P6R-10 | FB, TI, QA | Tests: each source listed; debit note reduces the party total | — | TODO |  |
| P8-62 | Cost Sheet: contract earnings by doffing date; per-beam and per-day lines apart, included by a setting (PD-71) | Part 10 §6.9 | FIN-72, FIN-63 | P8-55, PY-05, PY-06 | DE, TI | Tests: a weekly sheet across two months splits by doffing date | CC-59 | TODO |  |
| P8-63 | Cost Sheet processing section: printed cost per meter, packed cost per piece (F-46, both bases PD-54), sales by type | Part 10 §6.9 | FIN-57, F-46 | P8-55, PC-11, PC-07 | DE, TI | Tests: printed 304.30/m example | — | TODO |  |
| P8-64 | Party and cash integrity checks | Part 18 | FIN-E4, BR-93 | PF-17, P8-16, P8-32 | QA, TI | Checks pass on fixtures and flag a broken allocation | — | TODO |  |

## Phase 9: Gate (v2; superseded by v3)

v3 removes the Gate module; the Dispatch Gatepass and Gatepass Register live in Sales (Phase 7).

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P9-01 | Gatepass Inward: migrations | v2 Part 9 | BR-71 | P3-07, P4-04 | FB | Manual gatepass fields | — | Superseded by v3 | Removed in v3 (BR-71); built IN rows retired by P6R-08 |
| P9-02 | Gatepass Inward: service | v2 Part 9 | BR-71 | P9-01 | FB | No stock movement | — | Superseded by v3 | Removed in v3 |
| P9-03 | Gatepass Inward: page | v2 Part 9 | PERM-01 | P9-02 | FB | Guard confirms | — | Superseded by v3 | Removed in v3 |
| P9-04 | Gatepass Outward: migrations | v2 Part 9 | BR-72 | P9-03 | FB | Outward fields | — | Superseded by v3 | → P7-26 |
| P9-05 | Gatepass Outward: service | v2 Part 9 | BR-72 | P9-04 | FB | Returnable | — | Superseded by v3 | → P7-27 |
| P9-06 | Gatepass Outward: page | v2 Part 9 | PERM-01 | P9-05 | FB | Left Gate | — | Superseded by v3 | → P7-28, P7-29 |
| P9-07 | Gatepass Register: query | v2 Part 9 | BR-73 | P9-06 | DA | Filters | — | Superseded by v3 | → P7-31 |
| P9-08 | Gatepass Register: page | v2 Part 9 | PERM-01 | P9-07 | DA | Links | — | Superseded by v3 | → P7-31 |
| P9-09 | Guard role | v2 Part 12 §9.2 | PERM-E6 | P9-08 | SE | Guard test | — | Superseded by v3 | → P7-32 |
| P9-10 | Gatepasses: edit and cancel | v2 Part 9 | BR-06 | P9-06 | TI | Cancel | — | Superseded by v3 | → P7-29 |
| P9-11 | Print a gatepass | v2 Part 9 | BR-70 | P9-08 | DA | Template | — | Superseded by v3 | → P7-30 |

## Phase 10: Dashboard (PRD Part 5)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P10-01 | They Owe Us, We Owe (incl. printers and packers), Due This Week, Overdue From Buyers | Part 5 | FIN-05, PERM-12 | P8-02, P8-12, P1-01, P8-61 | DA, PE | Card values equal the queries on fixtures; Viewer by setting (OQ-05) | — | TODO |  |
| P10-02 | Cash in Hand, Bank Balance, Pending Cheques (Cheques switch), Buyers Over Credit Limit (Credit limits switch) | Part 5 | BR-04, FIN-12 | P8-26, P8-19, P7-04 | DA | Card values equal the books; cards drop when their switch is off | — | TODO |  |
| P10-03 | Sales This Month by type (Grey / Printed / Packed), Meters This Month = Σ doffed meters | Part 5 | BR-13, FIN-51 | P7-03, P7-14, P6R-15 | DA | Returns subtracted per type; month boundary tested | — | TODO |  |
| P10-04 | Pending Boras, Pending Sizings, Looms Running/Stopped/Idle, Unsold Stock > 30 days per stage | Part 5 | BR-29 | P6-02, P5-35, IV-05 | DA | Counts match fixtures per stage | — | TODO |  |
| P10-05 | Today's Gatepasses, Pending Exits | v2 Part 4 | BR-73 | P9-08 | DA | Counts | — | Superseded by v3 | → P10-12 |
| P10-06 | Who-owes-us / we-owe lists with Pay / Receive buttons | v2 Part 4 | BR-03 | P8-09, P8-15, P10-01 | DA | Buttons | — | Superseded by v3 | → P10-07 (every card opens its list) |
| P10-07 | Card visibility by Field Visibility and Feature Control (money cards Manager "V (setting)"); every card opens its list, every row its Detail View; first load time | Part 5; Part 14 §10.2 | PERM-01, PERM-12, BR-15 | P10-01, P10-02, P10-03, P10-04, P1-07, PF-06, PF-02, PF-13 | SE, PE, QA | Test per role and switch; load within budget | — | TODO |  |
| P10-08 | Cost per Meter (month to date) | Part 5 | FIN-56 | P8-55, P10-07 | DA, SE | Needs view_costs_profit (PD-08) | — | TODO |  |
| P10-09 | Expenses This Month = expenses + salaries + contract earnings | Part 5 | FIN-42 | P8-37, PY-15, PY-05, P10-07 | DA, SE | Needs view_salaries | — | TODO |  |
| P10-10 | Cloth Where-Is and At Processor Too Long | Part 5 | INV-R8, BR-66 | IV-04, PC-14, P10-07 | DA, QA | Values equal the stock queries; hidden when Processing is off | — | TODO |  |
| P10-11 | Owed to Workers and Advances Outstanding | Part 5 | FIN-60 | PY-26, P10-07 | DA, SE | Equal Σ worker balances; needs view_salaries | — | TODO |  |
| P10-12 | Awaiting Dispatch card; Pending Exits as a list (card behind a switch, PD-57) | Part 5; Part 9 §5.2 | BR-73, INV-10 | P7-31, P10-07 | DA, QA | Counts match fixtures; hidden when Dispatch Gatepass is off | — | TODO |  |
| P10-13 | Integrity Alerts and Approvals cards (Owner, PD-55) | Part 5; Part 14 §10.2, §10.7 | BR-93, PERM-17 | PF-18, PF-20, P10-07 | DA, SE | Owner sees failed-check and pending-approval counts; other roles do not | — | TODO |  |

## Phase 11: Reports (PRD Part 13)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P11-01 | Report framework: date range, filters, totals, print, Field Visibility, Feature Control, row → Detail View | Part 13 | BR-90, BR-91 | P3-12, P1-03, PF-16, PF-06, PF-02 | DA, FB | Report renders, totals and hides hidden columns; switched-off report hidden | — | TODO |  |
| P11-02 | Report export to PDF and Excel off the UI thread | Part 13 | BR-90 | P11-01 | DA | Exported files reopen with the same totals | — | TODO |  |
| P11-03 | Daily Production and Loom Efficiency (hidden when Daily Production is off) | Part 13 §9.1 | BR-90, F-15 | P11-02, P6R-14 | DE, DA, QA | Figures match fixtures | — | TODO |  |
| P11-04 | Weaver Performance (B-grade %, earnings) and Stop Analysis (downtime) | Part 13 §9.1 | BR-91 | P11-02, P6R-15, PY-05, OP-13 | DE, DA, QA | Earnings hidden without view_salaries; stop minutes by reason | CC-21 | TODO |  |
| P11-05 | Beam Report: loom(s), meters, thans, tana used vs expected, beam-end yarn | Part 13 §9.1 | F-10, F-50 | P11-02, P6R-16, OP-09 | DE, DA, QA | Transferred beam shows both looms | — | TODO |  |
| P11-06 | Yarn Stock and Ageing; Beam Stock; Movements | Part 13 §9.2 | INV-R1 | P11-02, IV-03, IV-19 | DE, DA, QA | Age = today − receipt date | — | TODO |  |
| P11-07 | Cloth Stock by stage, Where-Is, Stock Value | Part 13 §9.2 | INV-18, BR-91 | P11-02, IV-05, P8-55 | DE, DA, QA | Value hidden without view_costs_profit | — | TODO |  |
| P11-08 | Sizing Wastage | Part 13 §9.3 | F-08, F-09 | P11-02, P6R-12 | DE, DA, QA | Per sizing party, closed orders only | — | TODO |  |
| P11-09 | Bana Wastage per beam | Part 13 §9.3 | F-18 | P11-02, P6R-16 | DE, DA, QA | Issued vs expected on doffed meters | — | TODO |  |
| P11-10 | Job Work Reconciliation incl. client yarn returns | Part 13 §9.3 | F-35, INV-R7 | P11-02, OP-14, P5-41 | DE, QA | Per-order identity holds | — | TODO |  |
| P11-11 | Party Balances | Part 13 §9.5 | BR-03 | P11-02, P8-22 | DE, DA, QA | Balance and % of limit | — | TODO |  |
| P11-12 | Receivable and Payable Aging | Part 13 §9.5 | F-34, BR-92 | P11-02, P8-12, P8-02 | DE, DA, QA | Buckets for both bases (EQ-04) | — | TODO |  |
| P11-13 | Cheques; Cash and Bank | Part 13 §9.5 | FIN-12, F-29 | P11-02, P8-19, P8-26 | DE, DA, QA | Totals match the books | — | TODO |  |
| P11-14 | Expenses by Head; Debit Notes | Part 13 §9.5 | FIN-16, FIN-19 | P11-02, P8-37, P8-61 | DE, DA, QA | By head and For Month; debit notes by party | — | TODO |  |
| P11-15 | Monthly Cost Sheet, Cost per Meter by Quality, Printed / Packed Cost | Part 13 §9.7 | BR-91, F-32, F-46 | P11-02, P8-60 | DE, DA, QA | Equal the Cost Sheet page | — | TODO |  |
| P11-16 | Sales by Type, Buyer, Quality; Profit by Month and by Sale Type | Part 13 §9.7 | F-33, FIN-58 | P11-02, P7-05, P7-14, P8-55 | DE, DA, QA | Hidden without view_costs_profit | — | TODO |  |
| P11-17 | Sales Tax (only when tax is on) | Part 20 Q9 | BR-90 | P7-22, P11-02 | DE, DA, QA | Totals equal tax on documents | — | TODO |  |
| P11-18 | Beam-end Yarn and Waste Disposal by action | Part 13 §9.3 | INV-R6, INV-12 | P11-02, P6R-16, IV-08 | DE, DA, QA | Totals equal waste movements | — | TODO |  |
| P11-19 | Processing: Cloth at Processors (aged), Issue vs Receipt, Loss % by processor and design, Processor Statement, Processing Cost per Meter | Part 13 §9.4 | INV-R10, F-45, F-46 | P11-02, PC-15, P8-63 | DE, DA, QA | PI-0007 loss 4%; hidden when Processing is off | — | TODO |  |
| P11-20 | Payroll A: Worker Balances, Contract Earnings by worker / quality / grade, Salary Register | Part 13 §9.6 | FIN-42, FIN-60 | P11-02, PY-26, PY-16, PY-08 | DE, DA, SE, QA | Hidden without view_salaries | — | TODO |  |
| P11-21 | Payroll B: Advances Outstanding and Ageing, Pay Register (signature column, English / Urdu), Minimum Wage Check | Part 13 §9.6 | FIN-44, FIN-70 | P11-02, PY-12, PY-23, PY-19 | DE, DA, SE, QA | Totals equal the Worker Ledger | — | TODO |  |
| P11-22 | Gate: Daily Dispatch Register, Pending Exits, Awaiting Dispatch | Part 13 (Gate row) | BR-73, BR-77 | P11-02, P7-31 | DA, QA | Counts match gatepasses | — | TODO |  |

## Phase 12: Admin: Settings and Audit (PRD Part 14)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P12-01 | Settings page: factory name, address, NTN, logo | Part 14 §10.8 | BR-14 | P3-01, P1-01, P2-10, PF-09 | FB, DA | pytest-qt: saved and used by report headers | — | TODO |  |
| P12-02 | Settings page: v3 operating defaults, alerts, rounding, label language, earning split and event | Part 14 §10.8 | BR-14, PERM-05 | P3-01, P1-01, P6R-06, PF-09 | FB, DA, QA | Each value changes the behaviour that reads it | — | TODO |  |
| P12-03 | Settings page: number series prefixes (v3 list; retired ones read-only) | Part 14 §10.8 | BR-08 | P6R-06, P12-02 | FB | New prefix applies to new documents only | — | TODO |  |
| P12-04 | Manager can edit own entries same day (default Off) | Part 14 §10.2, §10.8 | PERM-05 | P12-02, P5-05, P7-07 | SE, TI, QA | Off refuses; on allows own entry same day only, on server too | — | TODO |  |
| P12-05 | Audit Log: append-only on server, read RPC, old and new values, reason, v3 actions | Part 14 §10.6 | PERM-10, PERM-11, BR-10 | P3-08, PF-15 | SE | SQL test: no role updates or deletes; Owner and Accountant read | — | TODO |  |
| P12-06 | Audit Log page with filters | Part 14 §10.6 | PERM-10 | P12-05, P1-01, PF-16 | FB, DA | pytest-qt: read-only list; hidden for Manager and Viewer | — | TODO |  |
| P12-07 | Generated permission matrix test over every screen, RPC, Field Visibility rule and feature switch | Part 14 §10.2 to §10.4 | PERM-E1, PERM-E6 | P7-32, P8-60, P12-06, P6-20, PF-07, PF-03, PY-27, PC-15 | QA, SE | Green at service and RLS level | — | TODO |  |

## Phase 13: Golden scenario (PRD Part 15)

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P13-01 | Golden fixtures v3: Q-01, parties incl. Example Printers, looms, employees Akram, Nadeem, Bilal (contract), rate card, accounts, process types, design D-214 | Part 15 | BR-12 | P4-07, P4-13, P4-19, MS-02, MS-04, MS-10, PY-02, PY-04 | QA, DE | Fixture loads on a fresh database | — | TODO |  |
| P13-02 | Golden steps 1–7 offline: BE-0045 (no gatepass) to Beam Finished BM-0101; contract earnings 20,000 | Part 15 | BR-09, INV-R1, INV-R3, INV-R4, FIN-62 | P13-01, P6R-16, PY-05, P6R-09 | QA | Every stock, money and worker value of steps 1–7 asserted | — | TODO |  |
| P13-03 | Golden steps 11–14: SA-0033 254,100, GP-0205, RCV-0051 cheque cleared (154,100), PAY-0090 | Part 15 | F-22, F-25, FIN-10, FIN-12 | P13-07, P7-29, P8-19, P8-09, P7-04 | QA | Balances as printed; bank from lines (PD-19) | — | TODO |  |
| P13-04 | Backward trace from PK-0001 and forward trace from BE-0045 | Part 15 | BR-09 | P13-03, PF-14 | QA | Trace reaches every entry named in Part 15 | — | TODO |  |
| P13-05 | Golden data synced to a staging project and reconciled on the server and a second PC | Part 15; Part 18 | SYNC-04, SYNC-11, INV-R9, FIN-E4 | P13-03, P13-08, P10-07, P3-10, P2-14, P2-16, P3-13, P2-18 | QA, OS | Server and pulled database match; Integrity Check passes on both | — | TODO |  |
| P13-06 | Golden balances check and full Integrity Check: T-031, B-032 (9.8 bana waste), PI-0007, IP-0004, Example Textiles | Part 15; Part 18 | INV-R6, BR-93 | P13-03, P13-08, PF-18, OP-15, PC-17, IV-20, P7-37, P8-64, PY-28 | QA | Every Part 15 balance line and every Part 18 check passes | — | TODO |  |
| P13-07 | Golden steps 8–10: PI-0007, PR-P-0010/0011 (474 A + 6 B, loss 20, bill 14,400), IP-0004 (78 pcs, Bilal 1,170) | Part 15 | INV-R10, INV-R11, FIN-21 | P13-02, PC-09, PC-11 | QA | Every processing value asserted | — | TODO |  |
| P13-08 | Golden step 15: ADV-021 and PW-0102 for Akram; week-of-14-12 check as printed, full ledger asserted separately (PD-48) | Part 15; Part 11 §7.0 | FIN-60, FIN-67 | P13-02, PY-13, PY-26 | QA | Akram week balance 0 | — | TODO |  |

## Phase 14: Packaging and release

| ID | Step | v3 § | Rule IDs | Depends on | Skills | Done when (testable) | CC | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P14-01 | Performance benchmarks on reference factory hardware | ADR-0001 | SYNC-16 | P13-03 | PE | Cold start, 40-loom save, stock and ledger load within budgets | — | TODO |  |
| P14-02 | Release configuration (URL + publishable key), staging and production projects | ADR-0001 | PERM-E4 | P13-05 | RE, SE | Secret scan clean; migrations applied to staging | — | TODO |  |
| P14-03 | Versioning, changelog, icon and version resource | ADR-0001 | SYNC-17 | P0-15 | RE | Version in app and installer matches the tag | — | TODO |  |
| P14-04 | Windows installer on a clean VM: install, first run, Bora with photo, sync, uninstall | ADR-0001 | SYNC-14 | P0-17, P14-02, P14-03, P13-05 | RE, QA | RELEASE_CHECKLIST §3 recorded; data kept | — | TODO |  |
| P14-05 | Linux build verified on a clean machine | ADR-0001 | SYNC-14 | P0-16, P14-02, P14-03 | RE, QA | Built on the oldest supported system; clean VM; per-user data | — | TODO |  |
| P14-06 | Path, Urdu user name, Urdu help pop-up (Nastaliq, RTL) and 100/125/150% scaling | Part 4 §4.4; Part 14 §10.8 | SYNC-17, BR-18 | P14-04, PF-09 | QA, DA | PRODUCTION_QA_CHECKLIST §6 lines recorded | — | TODO |  |
| P14-07 | Backup and restore from the app and by script; server dump restore drill | ADR-0001 | SYNC-17 | P13-05, P0-06 | RE | Restore then Integrity Check passes, images included | — | TODO |  |
| P14-08 | Upgrade with unsynced outbox rows; rollback plan | ADR-0001 | SYNC-17 | P14-04, P14-07 | RE, QA | Rows survive and sync; previous installer reinstall tested | — | TODO |  |
| P14-09 | Several PCs offline: device code in numbers, server re-check, negative stock refused into Sync Conflicts with an alert | Part 17 CC-70; ADR-0001 | SYNC-09, SYNC-13, SYNC-27 | P3-02, P13-05, P3-14, P2-18 | OS, TI | Two PCs sync with no duplicate numbers (EQ-02, EQ-03) | CC-70 | TODO |  |
| P14-10 | Restrict local data to the OS user; keep an encryption switch point | ADR-0001 | SYNC-20, PERM-E7 | P14-04 | SE, RE | Permissions test passes; encryption not built (EQ-07) | — | TODO |  |
| P14-11 | Scheduled daily local backup with retention | ADR-0001 | SYNC-17 | P14-07 | RE | Daily backup, 30 days, folder and days in Settings (EQ-08) | — | TODO |  |
| P14-12 | Verify the OS list | ADR-0001 | SYNC-17 | P14-05, P14-04 | RE, QA | Windows 10/11, Ubuntu 22.04+, Debian 12+ pass (EQ-09) | — | TODO |  |
| P14-13 | Optional code signing in the build | ADR-0001 | SYNC-17 | P14-04 | RE | Signs when a certificate exists; else SHA-256 checksums (EQ-12) | — | TODO |  |
| P14-14 | Precision and rounding from Settings: money 2, lbs 2, meters 1, pieces 0, round at display and final totals | Part 14 §10.8; Part 16 | FIN-E3, INV-E5 | P13-03 | DE, QA | Full precision stored; posted documents never rewritten (EQ-01, PD-02) | — | TODO |  |
| P14-15 | PRODUCTION_QA_CHECKLIST.md completed: every CC-01 to CC-74 tagged test passes, Integrity Check green, help-text check green | Part 15; Part 17; Part 18 | PERM-E6, INV-R9, BR-93 | P13-04, P13-06, P12-07, P14-01, P14-06, P2-11, P14-09, P3-15, P2-17, PF-10 | QA | Every line has a test id or report; sign-off filled | — | TODO |  |
| P14-16 | RELEASE_CHECKLIST.md completed; client delivery and post-install smoke | ADR-0001 | PERM-03, SYNC-17 | P14-15, P14-08, P14-04 | RE | Sign-off filled; checksums published; every step DONE or deferred in writing; Flexible options reviewed with the client | — | TODO |  |

## Change log

| Date | What changed |
| --- | --- |
| 17 Dec 2026 | Roadmap created from a read of the PRD, rules and code. 11 of 301 steps DONE (checked by running tests, ruff, mypy, validator and oracle). Server SQL, CI and installers not verified. Added PD-21 to PD-28, EQ-11 and EQ-12 to `OPEN_QUESTIONS.md`. |
| 17 Dec 2026 | Owner decision: flexible defaults for every open item, offline login in scope. All blocked steps moved to TODO; added steps for optional sales tax and the offline and user screens. |
| 17 Dec 2026 | ADR-0002 (clashes and offline users): added P1, P2 and P3 steps; offline login limit 3 days. Fixed a resent refused document being marked synced (P2 step DONE, 28 tests pass). |
| 17 Dec 2026 | Added STATUS.md, SESSION_LOG.md and the /start, /wrap-up, /status commands; git initialised (P0-15 IN PROGRESS); Next 5 limited to steps whose dependencies are DONE. |
| 17 Dec 2026 | Phase 0: P0-06, P0-09, P0-16 DONE (43 tests: 42 pass, 1 staging test skipped). Gateway error mapping fixed. Flexibility rule added to CLAUDE.md. Kept local: no GitHub, no Supabase project. |
| 17 Dec 2026 | P0-10 and P0-12 DONE (development project connection; server SQL on PostgreSQL 17). Phase 0 is 15/17, not complete: P0-15 and P0-17 open. |
| 17 Dec 2026 | **Phase 0 complete (17/17).** P0-15: private GitHub repo and green CI. P0-17: Windows installer built on CI; developer tools excluded from builds. |
| 17 Dec 2026 | **Phase 1 complete (19/19).** Sign-in (online and offline), the full permission table, custom roles, Users and Roles pages, two Edge Functions. Added PD-29 and PD-30. Server migrations 20261218 to 20261227 and both functions are NOT applied to the development project yet. |
| 17 Dec 2026 | P2-13 DONE: the outbox records author and depends-on (local migration 0003). Phase 2 is 2/18. |
| 17 Dec 2026 | P2-14 DONE: each entry uploads only under its author's session. Phase 2 is 3/18. |
| 17 Dec 2026 | P2-15 DONE. Phase 2 is 4/18. |
| 17 Dec 2026 | P2-01 DONE. Phase 2 is 5/18. |
| 17 Dec 2026 | P2-02 DONE. Phase 2 is 6/18. |
| 17 Dec 2026 | P2-03 DONE. Phase 2 is 7/18. |
| 17 Dec 2026 | P2-04 DONE. Phase 2 is 8/18. |
| 17 Dec 2026 | P2-05 DONE. Phase 2 is 9/18. |
| 17 Dec 2026 | P2-06 DONE. Phase 2 is 10/18. |
| 17 Dec 2026 | P2-17 DONE. Phase 2 is 11/18. |
| 17 Dec 2026 | P2-16 DONE. Phase 2 is 12/18. |
| 17 Dec 2026 | P2-18 DONE. Phase 2 is 13/18. |
| 17 Dec 2026 | P2-11 DONE. Phase 2 is 14/18. |
| 17 Dec 2026 | P2-07 DONE. Phase 2 is 15/18. |
| 17 Dec 2026 | P2-08 DONE. Phase 2 is 16/18. |
| 17 Dec 2026 | P2-09 DONE. Phase 2 is 17/18. |
| 17 Dec 2026 | P2-10 DONE. Phase 2 is 18/18. |
| 18 Dec 2026 | P3-01 DONE: 20 settings seeded on the server, Owner-only changes, synced and versioned; the offline sign-in limit now comes from Settings. Added PD-31. Server migration 20270102 is NOT applied to the development project. |
| 18 Dec 2026 | P3-02 DONE: number series with a per-PC code, behind `NumberSeries`; no screen sets the code yet. Added PD-32. |
| 18 Dec 2026 | P3-03 DONE: append-only stock movement tables. Found that SQLite `DECIMAL` columns store floats (`party.credit_limit`); new tables use `DECTEXT`. Server migration 20270103 is NOT applied to the development project. |
| 18 Dec 2026 | **Phase 3 complete (15/15)** in code and tests: books, posting, locked months, reconciliation, formulas, form widgets, PC duties, duplicate warnings. Server migrations 20270102 to 20270109 are NOT applied to the development project. |
| 18 Dec 2026 | **Phase 4 complete (19/19)** in code and tests: all six masters with local and server migrations, one shared save and screen, opening balances, pay rates in a protected table, exact party amounts. Server migrations 20270102 to 20270110 are NOT applied to the development project. |
| 18 Dec 2026 | **Phase 5: 42 of 43 DONE** in code and tests (ADR-0003: one document table, one server RPC, app and server compared line for line). P8-01, P8-02, P8-07 to P8-09 done first because P5-06 needs Make Payment. New row P5-43 (delivered meters) waits for P7-18; P5-38 narrowed to production progress. PD-36 to PD-38 added. Server migrations 20270102 to 20270111 are NOT applied to `stockflowdev`. |
| 18 Dec 2026 | **Phase 5 complete (44/44).** P6-01 to P6-21 DONE (Inventory screens, Waste Sale, Stock Adjustment; migration 20270113, parity covers both). P7-17, P7-18 brought forward and DONE (Job Work Delivery, migration 20270114); P5-43 DONE. PD-40 and PD-41 added. P6-22 (opening stock) is not built. Server SQL tested on PostgreSQL 16 only; nothing applied to `stockflowdev`. |
| 21 Dec 2026 | **Re-planned for PRD v3** (ADR-0004, V3_DELTA). Phases 0 to 6 keep their IDs, status and evidence. New phases 6R (rework of built work), PF (platform rules), MS (masters v3), PY (Workers and Payroll), OP (operations additions), PC (Processing), IV (inventory v3); Sales, Finance, Dashboard, Reports, Admin, Golden and Packaging re-scoped. P6-22, P8-40 to P8-53, P8-56, P9-01 to P9-11, P10-05 and P10-06 marked Superseded by v3. Added CC column, menu and V3_DELTA coverage tables, "How to run a step with Sonnet", and Flexible options for OQ-10 to OQ-19, PD-42 to PD-81, EQ-13. Known: one test fails until P6R-01. |
