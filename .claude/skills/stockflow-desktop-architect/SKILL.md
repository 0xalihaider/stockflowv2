---
name: stockflow-desktop-architect
description: Architecture for the StockFlow Python desktop app - UI/service/repository layering, background workers, database access, responsive screens, Windows and Linux support, and porting logic from the older Tkinter app (stack fixed by ADR-0001: PySide6 + SQLite + Supabase). Use when structuring modules, building or reviewing screens, adding workers, or proposing a stack change.
---

# StockFlow Desktop Architect

StockFlow is a Python desktop application built with **PySide6 (Qt Widgets) + local SQLite + Supabase**, Windows first, Linux supported. The stack is fixed by `docs/adr/ADR-0001-stack-and-architecture.md` (owner decision, 17 Dec 2026). This skill keeps the business logic independent of the toolkit, keeps the UI responsive on the factory's PCs, and keeps the code in the layout of this repository (`src/stockflow/...`).

## First rule: follow ADR-0001, inspect legacy code before porting it

1. New screens are PySide6 Qt Widgets in `src/stockflow/ui/`, talking only to `services/`. See `src/stockflow/ui/pages/parties.py` for the worked example.
2. If code from the client's older Tkinter app is reused, read it first: entry point, service files, how Supabase is called, threading, image handling. Port calculations and rules into `domain/`/`services/` with tests against the formula oracle; never port UI-thread network calls.
3. Measure before optimising: cold start, heavy-screen open time, freezes, memory on the client's reference PC (performance skill).
4. Any change to the stack itself (toolkit, packager, database) needs a new ADR in `docs/adr/` approved by the owner. `references/architecture-assessment.md` is the template.

## When to use

- Creating or restructuring folders/modules for the 9 PRD modules.
- Building or reviewing any screen (form, grid, board, report).
- Introducing background work: network calls, sync, image processing, report generation, PDF/Excel export.
- Deciding database access patterns from the UI.
- Windows/Linux compatibility issues (paths, fonts, DPI, file dialogs).
- Proposing or executing a toolkit change.

## Required reading

1. `references/architecture-assessment.md`: inspection checklist and ADR template.
2. `references/layering-and-workers.md`: layers, contracts, worker patterns for Qt and Tk.
3. `references/screen-patterns.md`: PRD field types → widgets, Daily Production grid, linked/calc fields, warnings vs blocks, permission-driven UI, platform notes.
4. `BUSINESS_RULES.md` §2 (module tree) and the PRD screen you are building.
5. `stockflow-transaction-integrity`, `stockflow-offline-sync`, `stockflow-security-engineer` for what the services must do underneath.
6. `FORMULAS_REFERENCE.md` (Calc fields) and `OFFLINE_SYNC_RULES.md` (one call per Save, SYNC-04; sync status in the UI, SYNC-16).

## Mandatory rules

1. **Three layers, one direction:** UI → services → repositories. UI never imports `supabase`, `sqlite3` or SQL; services never import Qt/Tk (brief rule 3 generalised).
2. **Services hold every business rule and formula** (via the domain module) so they can be unit-tested without a display and survive any toolkit change.
3. **Never block the UI thread** with network, disk-heavy, image or report work. Use a worker (QThreadPool/QRunnable or QThread + signals in Qt; `threading` + `queue` polled with `after()` in Tk). Results return to the UI thread only via signals / `after()`.
4. **Widgets are touched only on the UI thread.** No Qt/Tk calls from workers.
5. **One posting call per Save** that returns success, blocks or warnings; the UI shows blocks as errors and warnings as a confirm dialog, then resubmits with the confirmation flag (transaction-integrity).
6. **Calc and Linked fields are read-only** in the UI and recomputed by the service; the UI never sends them as truth (PRD field types).
7. **Permission-driven UI**: menus hidden, buttons absent, sensitive columns not requested (PERM-01, PERM-E3), using the user's permission set loaded at login/sync.
8. **Every screen has `refresh()`** (brief rule 2) and reacts to sync updates without full reloads.
9. **Module structure follows the PRD v3 menu** (ten modules: dashboard, operations, processing, inventory, sales, finance, payroll, masters, reports, admin; PRD Part 3 §3.1). The PRD's suggested folders (Part 3 §3.3: `app/`, `core/`, one package per module, features registering with the core) are "suggested": the built layout is `domain/ services/ ui/` (ADR-0001, ADR-0003). Do not move code into a feature-registry layout without an ADR (`docs/prd/V3_DELTA.md` row 3); mirror the module names inside `services/` and `ui/pages/` instead.
9a. **Shared platform widgets, not per-screen copies** (PRD Part 4): one Detail View window (tabs Summary, Lines, Effects, Linked entries, Attachments, History; Prev/Next over the source list; CANCELLED band; "last synced"), one ⓘ help button + F1 pop-up (English and Urdu, RTL, Nastaliq, tooltip = first English sentence), one list toolbar (search, date range, filters, column chooser, totals, Excel/PDF export, print, paged loading), all driven by field keys and the user's field rules and feature switches.
10. **Cross-platform by default**: `pathlib`, `platformdirs` for data/config, no hard-coded drive letters or `\\`, UTF-8 everywhere, fonts that render Urdu (labels and help can be Urdu or both per user, PRD Part 14 §10.1), right-to-left layout for Urdu text (`Qt.RightToLeft` on those widgets), DPI-aware layouts.
11. **Large lists use models/virtualisation** (QAbstractTableModel / Treeview with paging), never thousands of widgets.
12. **No business rule changes** while refactoring UI. Behaviour parity is tested before and after.

## Procedure: building a screen

1. From the PRD screen, list fields with Type (Input, Date, Dropdown, Auto-no., Linked, Default, Calc, Photo, System), checks (block/warn) and After Submit effects.
2. Define the service API: `load_form_data()`, `recalculate(draft)`, `submit(draft, confirmed_warnings)`, with typed DTOs using `Decimal`.
3. Build the view with the widget mapping in `screen-patterns.md`; wire Calc fields to `recalculate` on change (debounced, on the UI thread if pure and fast; worker if it hits the DB).
4. Submit on a worker; disable Save while in flight; show result: number assigned, warnings, sync state.
5. Apply permissions to menus/buttons/columns.
6. Add keyboard flow (Tab order, Enter to next row in grids) for data-entry speed.
7. Test: service unit tests; UI smoke test with offscreen platform (`QT_QPA_PLATFORM=offscreen`) or Tk under Xvfb; DPI 100/125/150%.

## Validation checklist

- [ ] No `supabase`/`sqlite3` import under UI folders; no Qt/Tk import under services/repositories (static check).
- [ ] No network or file I/O on the UI thread (manual review + slow-network test shows no freeze).
- [ ] Calc fields read-only and equal to service results.
- [ ] Hidden permissions produce no hidden-but-present widgets with sensitive data.
- [ ] Screen works on Windows and Linux, 100/125/150% scaling.
- [ ] Toolkit decision backed by an approved ADR.

## Failure prevention

| Anti-pattern | Fix |
| --- | --- |
| `supabase.table(...).execute()` inside a button handler | service call on a worker |
| Updating a label from a worker thread | signal / `after()` |
| Re-querying stock per grid row (N+1) | one batched query for all rows |
| Rewriting all screens before measuring | ADR first, migrate the worst screen first |
| Business formulas inside widgets | domain module + service |
| `C:\StockFlow\data` paths | `platformdirs` |

## Definition of Done

- Screen or change follows the layers, keeps the UI responsive under slow/no network, applies permissions, works on Windows and Linux, has service tests and a UI smoke test, and any toolkit change has an approved ADR with measurements.

## PRD and brief references

PRD v3: Part 3 (§3.1 menu tree, §3.3 suggested code folders, §3.4 four books), "How to read the field tables" (field types), Part 4 (§4.1 Detail View, §4.2 Field Visibility, §4.3 switches, §4.4 Field Help, §4.5 lists), Part 5 (dashboard), Part 6 §2.7 (Daily Production grid), §2.9 (Loom Status Board), Part 14 §10.1–10.5 (users' language, permissions, admin screens). Project brief §2.2 (folders), §4 (rules 1–8, screen template), §5.5 (Pillow).
