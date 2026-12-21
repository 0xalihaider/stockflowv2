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

## Daily Production grid (PRD v3 Part 6 §2.7, switch)

- One row per loom with a beam; header Date, Shift, Hours.
- Columns: Loom, Weaver (by shift, from the loom), Beam/Quality (linked), Pick Counter (switch), Meters, Bana Lot, Bana lbs, Stop min, Reason, Eff % (calc). No pay column: v3 pays at doffing; the weaver is kept only to split the than.
- With the Daily Production switch off, the screen is hidden and a simple Bana Issue to Loom form (date, loom, lot, lbs) replaces it.
- Model/view table; Enter moves down, Tab moves right; paste from clipboard allowed.
- Recalculate efficiency per row locally with domain formulas; one Save for the grid that posts each row as its own document with its own idempotency key (the PRD numbers each row PR-xxxx and blocks per loom/date/shift), returning a result per row so one blocked row does not lose the others. Rows already existing for that loom/date/shift are shown read-only.

## Loom Status Board (PRD v3 Part 6 §2.9)

Tiles in a flow layout; colour by status (amber below target, red stopped); weavers per shift and cloth on loom since last doff; a tile opens the loom's Detail View; Stopped/Repair through the small Loom Status form; refresh on sync events, not by polling the server every second.

## Dashboard (PRD v3 Part 5)

Cards load from one dashboard query/RPC; money, cost, salary and worker cards requested only if the role and Field Visibility allow them; cards of switched-off features are absent; each card clickable to its list, each list row to the Detail View.

## Detail View (PRD v3 Part 4 §4.1)

One reusable window fed by a service `detail(source_id)` result; tabs Summary, Lines, Effects, Linked entries, Attachments, History; Enter or double-click on any list row opens it; Prev / Next walks the calling list with its filters; red CANCELLED band; buttons only with permission and an open month; loads off the UI thread; works offline with "last synced".

## Field Help pop-up (PRD v3 Part 4 §4.4)

ⓘ next to every label, column header, filter, card and setting; F1 in a field opens the same pop-up. Title in English and Urdu; English and Urdu text (RTL, Nastaliq font) in the user's chosen order; example, formula (F-xx), used in, type and access. Tooltip shows the first English sentence only. Text comes from the help store by field key (works offline); never shown for a hidden field.

## Field Visibility on screens (PRD v3 Part 4 §4.2)

Editable → normal input; View only → read-only widget; Hidden → widget not created and the column not requested. The server already leaves hidden fields out; the UI must cope with a missing key rather than show a blank that looks like zero.

## Cross-platform notes

- Fonts: choose a font that renders Urdu (e.g. Noto Nastaliq Urdu / Noto Naskh Arabic) for names; set explicitly on Linux.
- High DPI: Qt6 scales automatically; in Tk call `tk scaling` from DPI and test 125/150%.
- File dialogs: native dialogs on both; remember last folder in config.
- Printing/PDF: generate PDF files (e.g. ReportLab or Qt PDF) and open with the OS viewer; do not rely on a specific printer driver.
