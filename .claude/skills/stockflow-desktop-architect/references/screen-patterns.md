# Screen Patterns

## PRD field type → widget

| PRD type | Qt (PySide6) | Tk (ttk) | Behaviour |
| --- | --- | --- | --- |
| Input (number) | QLineEdit + QDoubleValidator or custom Decimal validator | Entry + validate | parse to Decimal; show error inline |
| Input (text) | QLineEdit | Entry | trim |
| Date | QDateEdit (calendar popup, default today) | Entry YYYY-MM-DD or tkcalendar | business date; display DD-MM-YYYY as in PRD |
| Dropdown | QComboBox with model, type-to-search | Combobox readonly | only active master rows |
| Multi-select (thans) | checkable list / table with checkboxes | Treeview with selection | shows meters per item |
| Auto-no. | read-only label | Label | assigned by service on save |
| Linked | read-only, grey | Label | refreshed when the source pick changes |
| Default | editable, pre-filled | Entry | from Settings/master |
| Calc | read-only, bold for totals | Label | recomputed by service |
| Photo | button + thumbnail + remove | Button + Label | processed on worker |
| System | footer text | Label | user, time, status |

## Blocks and warnings

- Blocks: red message near the field and in a summary; Save stays enabled only to show errors again; never saves.
- Warnings: yellow confirm dialog listing each warning ("Example Textiles will owe Rs 330,000 …"); "Save anyway" sends confirmations; credit **Block** shows the Owner override path only for users with the flag.

## Daily Production grid (PRD Part 5 §2.5)

- One row per loom with a beam; header Date, Shift, Hours.
- Columns: Loom, Weaver (default), Beam/Quality (linked), Pick Counter, Meters, Bana Lot, Bana lbs, Stop min, Reason, Eff % (calc).
- Model/view table; Enter moves down, Tab moves right; paste from clipboard allowed.
- Recalculate efficiency per row locally with domain formulas; one Save for the grid that posts each row as its own document with its own idempotency key (the PRD numbers each row PR-xxxx and blocks per loom/date/shift), returning a result per row so one blocked row does not lose the others. Rows already existing for that loom/date/shift are shown read-only.

## Loom Status Board (PRD Part 5 §2.7)

Tiles in a flow layout; colour by status (amber below target, red stopped); refresh on sync events, not by polling the server every second.

## Dashboard (PRD Part 4)

Cards load from one dashboard query/RPC; money cards requested only if the role may view them; each card clickable to its list.

## Cross-platform notes

- Fonts: choose a font that renders Urdu (e.g. Noto Nastaliq Urdu / Noto Naskh Arabic) for names; set explicitly on Linux.
- High DPI: Qt6 scales automatically; in Tk call `tk scaling` from DPI and test 125/150%.
- File dialogs: native dialogs on both; remember last folder in config.
- Printing/PDF: generate PDF files (e.g. ReportLab or Qt PDF) and open with the OS viewer; do not rely on a specific printer driver.
