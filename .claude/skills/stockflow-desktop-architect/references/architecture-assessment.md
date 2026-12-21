# Architecture Assessment and Decision Record

## Inspection checklist (do this on the real code before proposing changes)

| Area | Question | Evidence to collect |
| --- | --- | --- |
| Entry point | How is the main window built? Notebook tabs or sidebar? | file:line |
| Screens | Do they extend `ttk.Frame` with `refresh()` (brief rule 1–2)? | list of classes |
| Data access | Any Supabase calls outside `*_service.py`? | grep `get_db()`, `.table(`, `.rpc(` |
| Atomicity | Are saves multi-request (brief `create_purchase`) or RPC? | per document |
| Threading | Any `threading`, `after()`, or all calls on the UI thread? | grep |
| Freezes | Which actions freeze the window on a slow network? | stopwatch on reference PC |
| Images | Pillow on UI thread? PhotoImage references kept? | code |
| Startup | Import time and first-screen time | `python -X importtime`, timer |
| Lists | Largest Treeview row counts in real data | counts |
| Tests | Any tests? Which layers? | `pytest --collect-only` |
| Packaging | How is it shipped today? | scripts |
| Data | Supabase schema vs PRD v3 tables (`docs/prd/V3_DELTA.md` for v2-built differences) | schema dump |

## Decision options

| Option | When it fits | Cost / risk |
| --- | --- | --- |
| A. Keep Tkinter; refactor layers, add workers, fix N+1 | Problems are threading/data-access, not widgets; small team; need fast delivery | Lowest risk; Tk grids are weaker for the 40-loom production grid and dashboards |
| B. Incremental PySide6: new or worst screens in Qt, shared services | Measured need for better grids, models, DPI, theming | Two toolkits during transition; one event loop must own the app (do not run Tk and Qt main loops together; switch the shell first, or ship separately) |
| C. Full PySide6 rewrite of the UI layer | Services already clean; UI is the bottleneck everywhere | Highest effort; freeze on features meanwhile |

Toolkit facts to include: PySide6 licence LGPLv3 (dynamic linking, ship licence notices); larger installer (~100+ MB vs Tk tens of MB); Qt has model/view, high-DPI and better tables; Tk ships with Python.

## ADR template

```
# ADR-00X: UI toolkit for StockFlow
Date / Author / Status (Proposed | Approved | Rejected)
Context: measured problems (numbers), constraints (team, deadline, PCs, OS)
Options considered: A / B / C with cost, risk, licence, package size
Decision:
Consequences: migration order, parity tests, what stays unchanged (services, business rules)
Approved by (client/owner) and date
```
