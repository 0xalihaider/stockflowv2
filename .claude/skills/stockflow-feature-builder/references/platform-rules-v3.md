# Platform rules every screen must follow (PRD v3 Part 4)

PRD v3 adds four rules that apply to **every** screen, list, report and dashboard card: Detail View (§4.1), Field Visibility (§4.2, admin screen §10.3), Feature switches (§4.3, admin screen §10.4) and Field Help ⓘ (§4.4, admin screen §10.5), plus common list behaviour (§4.5). The admin screens are roadmap Phase 12 (P12) and the shared parts are not built yet (`docs/prd/V3_DELTA.md` rows 4 to 8). Until they are, a feature still **declares** what each rule needs, so wiring it later is mechanical. Where a rule needs a design choice (for example a feature registry, row 3 of the delta), build the flexible option, list it in ROADMAP "Flexible options", and do not change the core layering of ADR-0001 without an ADR.

## 1. Detail View (§4.1)

Every row of every list (entries, stock lists, ledgers, reports, dashboard lists) opens a read-only Detail View on click or Enter.

| Tab | What the feature must supply |
| --- | --- |
| Summary | Every header and footer field, in the form's order and groups, each with ⓘ; blank optional fields show "—" |
| Lines | Every line column (not only the list columns) |
| Effects | The rows the Save wrote in each book: stock movements, party ledger lines, cash and bank lines, **worker ledger lines**, gatepass, status changes; each opens its own Detail View |
| Linked entries | The chain before and after (than → loom, beam, sizing output, lot, bora entry; after: process issue, sale, gatepass). Each link opens |
| Attachments | Photos and PDFs |
| History | Created, edited, cancelled, approved: who, when, reason, old → new (from the audit log) |

Rules to build in:

- Obeys Field Visibility: a hidden field is not shown, printed or exported here either.
- Buttons (Edit, Cancel, Pay, Receive, Print) only with the permission and when the month is not locked.
- Cancelled entries open with a red **CANCELLED** band, reason and who cancelled.
- Prev / Next walks the list the user came from, with its filters.
- Read-only; no audit row, except screens marked sensitive (salary sheets, cost sheet) where "viewed by" is logged when the setting is on (audit action "Viewed sensitive", §10.6).
- Works offline from the local copy and shows "last synced".

Today `MainWindow._open_source` (`src/stockflow/ui/main_window.py`) opens the source entry from a movement row. The Detail View replaces that path; reuse the queries that already list movements and ledger lines per source (`services/inventory/stock.py` `movements`, `services/books.py`).

**Feature checklist:** a `detail(source_id)` query in the service returning summary fields, lines, effects in all four books, links back and forward, attachments and history; a test that a cancelled entry still opens with its reason; a test that a hidden field is absent.

## 2. Field Visibility (§4.2, §10.3)

Three levels; a lower level can only narrow a higher one: Feature (company) → Screen and action (role, §10.2) → **Field** (role, with per-user exceptions). Each field is **Editable**, **View only** or **Hidden**. Hidden means absent from the form, Detail View, lists, reports, prints, exports and dashboard cards.

Safety rules the feature must respect:

1. A hidden field is **still calculated and saved** (Gross Profit is worked out for the Owner even if a Manager cannot see it).
2. A **required** field can be hidden only with a safe default (e.g. Rate per Meter → the quality's standard sale rate); otherwise hiding is refused with the reason (CC-68).
3. Some fields can never be hidden from the Owner; system fields (Entry No, Date, Status, Created By) are never hidden from anyone who can open the screen.
4. **Totals that reveal a hidden value are hidden too** (Rate hidden → Amount and Invoice Total hidden) unless the Owner allows them.
5. Per-user exceptions override the role for one person; every change is audited ("Field visibility change").
6. **The database enforces the same rule** (RLS and column-safe views / RPC output), so a hidden field cannot be read around the screen (PERM-02, PERM-E3).

What exists today: column tags `cost` / `salary` / `pay_rate` mapped to flags in `src/stockflow/ui/columns.py` (`TAG_FLAGS`), the setting `cost_fields` (`src/stockflow/domain/settings.py`, PD-39) and the server's removal of cost fields before sending (P5-44), and the separate pay-rate table (P4-09). v3 makes these **one input** to Field Visibility (D-12 in the delta: flags vs Field Visibility precedence is not stated; keep both and record which wins in ROADMAP "Flexible options").

**Feature checklist:** give every field a stable **field key** (`<screen>.<field>`, the same key Field Help uses); mark each as required or not, its safe default if any, and which totals depend on it; tag cost, salary and pay fields; make the RPC and pull function leave hidden fields out for that user; test Hidden, View only and Editable for at least one role and one user exception, and test that a dependent total disappears with its field. Security details: `stockflow-security-engineer`.

## 3. Feature switches (§4.3, §10.4)

Sixteen Owner-only, audited switches: Waste tracking, Dispatch Gatepass, Processing, In-house Packing, Job work, Direct Beam Receipt, Contract pay, Attendance register, Daily Production entry, Pick counter, Than weight / GSM check, Cheques, Credit limits, Month lock, Minimum wage check, Multi-unit packed goods.

| A switch-controlled feature must | How |
| --- | --- |
| Declare its switch and its parent (In-house Packing depends on Processing) | Switching a parent off turns its children off; turning a child on asks to turn the parent on |
| Implement the PRD **"When OFF"** behaviour | e.g. Waste tracking off → wastage still calculated, then written off at once with reason "Waste tracking off"; Dispatch Gatepass off → dispatched at invoice save; Daily Production off → Bana Issue to Loom, efficiency hidden |
| Implement the **"can it be turned off while records are open?"** check | A query listing the blocking open records (each clickable), e.g. Cheques: any cheque Pending; Processing: any cloth at a processor or printed/packed stock ≠ 0 (CC-67) |
| Hide, never delete | Off hides screens, menus, fields, cards and report columns; data stays and returns untouched when switched back on |
| Keep postings in the core | Stock, ledger, cash and worker-ledger postings go through the core posting helpers (`services/posting.py`), never from screens, so a switched-off feature leaves the balances whole |

The PRD's "each feature is a separate package that registers with the core" (§4.3, §3.3) needs an ADR before code moves (delta row 3). Until then: keep the switch key in Settings-style storage read through one service, guard menu entries in `src/stockflow/domain/menu.py`, guard the service entry points, and guard the RPC on the server.

**Retiring v2 behaviour.** Where v3 drops something already built (gatepass at Bora / Sizing / sale save, Waste Sale WS-, production-based pay, B-grade deduction, v2 gatepass prefixes), the owner's flexibility rule applies: **retire it behind a switch** with the v3 behaviour as default; saved documents stay readable and cancellable. Delta rows 19, 34, 36, 61, 75, 99, 123.

**Feature checklist:** switch key, parent, off behaviour, off-check query, menu and service guards, server guard, tests for on, off, and "off refused while open records exist".

## 4. Field Help ⓘ (§4.4, §10.5)

Every field on every form, Detail View, list column header, report filter, dashboard card and Setting has an ⓘ icon; click or **F1** opens a pop-up.

| Pop-up part | Source |
| --- | --- |
| Title | Field name in English and Urdu |
| English text | 1 to 3 plain sentences; default from the PRD field table "What it means" column; Part 12 §8.2 and Part 19 give the weaving terms |
| Urdu text | Same meaning; right-to-left, Nastaliq font |
| Example | A sample value from the PRD field table |
| Formula | For Calc fields, the formula in words from Part 16 (F-xx) |
| Used in / goes to | The PRD "After Submit, goes to" column |
| Type and access | Input / Calc / Linked etc.; whether this user can edit it |

Rules: both languages are required before release; the release check fails on any field without English **and** Urdu (CC-73; `RELEASE_CHECKLIST.md`). The Owner edits help in Admin → Field Help; edits are versioned with "Reset to default" and audited ("Help text change"); export/import as a spreadsheet for a translator. Help is shipped with the app and stored in the database, so it works offline. Help for a hidden field is never shown. Tooltip = first English sentence only. Per-user language for labels (English / Urdu / both) and help order (§10.1, §10.8).

**Feature checklist:** add a help entry per field key (English, Urdu, example, formula ID, used in, type) in the shipped help data; never hard-code help strings in the page; a test that every field key of the new screen has both texts. Urdu typed from the PRD PDF images is not machine-checked; mark doubtful text for the translator rather than inventing it.

## 5. Common list behaviour (§4.5)

Every list: search, date range, filters, column chooser (only columns the role may see), sort, totals row (hidden if it reveals a hidden field), Excel and PDF export, print, row → Detail View, paged loading (`ui/rows_model.py` `RowsModel` fetch-more pattern). Existing lists (`ui/pages/stock_page.py`, `payables.py`, `master_page.py`, `parties.py`) are extended, not rewritten.

## 6. Corner-case tags

Part 17 says "IDs are used in tests". Name or mark each test that covers a corner case with its ID (e.g. `test_doffing_blocks_missing_rate_cc55`). `tools/validate_pack.py` accepts CC-01 to CC-74 as defined IDs because the PRD defines them.
