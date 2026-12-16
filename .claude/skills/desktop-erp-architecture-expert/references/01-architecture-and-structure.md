# 01. Architecture and project structure

## 1. Patterns and how they apply to a desktop ERP

| Pattern | What it means here | Use it? |
| --- | --- | --- |
| Layered architecture | UI → application → domain → infrastructure; each layer calls only the one below | Yes, always [REC] |
| Clean/hexagonal architecture | Domain and use cases have no imports of Qt, sqlite3 or HTTP; infrastructure implements interfaces (ports) | Yes for domain + services; do not over-abstract UI [REC] |
| Domain-driven design (lite) | Ubiquitous language (beam, than, GRN), aggregates (a document with its lines), invariants enforced inside the aggregate, domain events | Use the language and aggregates; skip heavy tactical DDD [OPT] |
| Repository | One class per aggregate for load/save; hides SQL | Yes [REC] |
| Unit of Work | One object that owns the SQLite transaction across repositories for a use case | Yes, essential for atomic posting [REC] |
| Service layer (use cases) | `PostGoodsReceipt`, `CancelInvoice`; validate, call domain, persist, write outbox | Yes; UI, sync and CLI call these [REC] |
| Dependency injection | Construct services with their dependencies (repos, clock, id generator, settings) in one composition root; no global singletons | Yes, by hand (a small `container.py`); a DI framework is optional [OPT] |
| Modular monolith | One process, one database, modules (inventory, production, sales, finance, sync) with explicit public APIs between them | Yes; avoids microservice cost while keeping boundaries [REC] |
| MVVM/MVP for screens | Screen = view (widgets) + presenter/view-model (state, commands) calling services | Yes for complex screens; keeps widgets dumb and testable [REC] |

```
┌──────────────── UI (PySide6) ────────────────┐
│ views (widgets/.ui) ↔ presenters/view-models  │   main (GUI) thread only
└───────────────┬───────────────────────────────┘
                │ commands / queries (via workers for slow ones)
┌───────────────▼───────────────────────────────┐
│ Application services (use cases)               │   no Qt widgets, no SQL strings
│ Domain model + rules (pure Python, Decimal)    │
└───────────────┬───────────────────────────────┘
                │ repositories + unit of work (interfaces)
┌───────────────▼───────────────────────────────┐
│ Infrastructure: SQLite repos, outbox, sync     │   writer thread / worker threads
│ client (Supabase), file store, logging, config │
└────────────────────────────────────────────────┘
```

## 2. Recommended project tree (uv, src layout)

```
stockflow/
├── pyproject.toml            # project metadata, deps, tool config (uv, ruff, pytest)
├── uv.lock                   # committed lockfile (uv) [DOC D20]
├── .python-version           # pinned interpreter (e.g. 3.14) [DOC D20]
├── CLAUDE.md                 # instructions for Claude Code
├── .claude/skills/           # project skills
├── docs/                     # PRD, ADRs, rule docs, runbooks
├── src/stockflow/
│   ├── __main__.py           # entry point: python -m stockflow
│   ├── app.py                # QApplication setup, composition root, main window
│   ├── config/               # settings model, loading (defaults < file < env), paths
│   ├── domain/               # entities, value objects, rules, errors (pure)
│   ├── services/             # use cases (post, cancel, allocate), queries
│   ├── modules/<name>/       # optional per-module domain+services+ui grouping
│   ├── infrastructure/
│   │   ├── db/               # connection factory, unit of work, repositories, migrations/*.sql
│   │   ├── sync/             # outbox reader, API client, conflict store, scheduler
│   │   ├── files/            # local file store, image processing, upload queue
│   │   └── logging.py
│   ├── ui/
│   │   ├── main_window.py
│   │   ├── screens/          # one package per screen: view + presenter
│   │   ├── models/           # QAbstractTableModel subclasses, proxies
│   │   ├── widgets/          # reusable widgets, delegates, validators
│   │   ├── workers.py        # QRunnable/QThread helpers
│   │   └── resources/        # icons, .qss styles, .ui files
│   └── utils/
├── tests/
│   ├── unit/ integration/ ui/ sync/ migration/ packaging/
├── packaging/
│   ├── pyinstaller/stockflow.spec
│   ├── nuitka/build.ps1
│   └── installer/stockflow.iss   # Inno Setup script
└── scripts/                  # dev scripts (seed data, benchmarks)
```

Folder responsibilities: `domain` imports nothing from Qt/sqlite3/httpx; `services` import domain + repository interfaces; `infrastructure` implements them; `ui` imports services only (never `infrastructure.db`). Enforce with an import-linter rule or a unit test that scans imports [REC].

## 3. Error handling [REC]

- Domain errors (`InsufficientStock`, `PeriodLocked`) are typed exceptions with user-safe messages; services raise them; presenters show them.
- Infrastructure errors (`sqlite3.OperationalError: database is locked`, HTTP timeouts) are caught at the infrastructure boundary, retried where safe, and wrapped.
- A global `sys.excepthook` + Qt message handler logs unexpected errors with a correlation id and shows a friendly dialog with "copy details".
- Never swallow exceptions in workers: emit an `error` signal.

## 4. Logging [REC]

- Python `logging` (or structlog) to a rotating file in the per-user log directory (platformdirs), JSON or key=value lines; INFO by default, DEBUG switchable.
- Log: app start/version/build id, migrations, sync runs (counts, durations), slow queries (> 100 ms), errors. Never log passwords, tokens or full personal data.

## 5. Configuration [REC]

- Layers: built-in defaults < config file in per-user config dir < environment variables < command-line flags.
- Separate **build-time** constants (app id, public Supabase URL and publishable key per environment) from **user/site** settings (printer, branch, language) and **business settings** (stored in the database and synced).
- Paths from `platformdirs` (user data, config, logs, cache); never write next to the executable (Program Files is read-only for users).
