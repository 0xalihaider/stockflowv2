# Architecture

This section is for developers and technical support. It explains how the program is built and where each part lives.

## The whole system

```mermaid
flowchart LR
    subgraph PC1[Factory PC]
        UI[Screens] --> SV[Services: rules and saving]
        SV --> DB[(SQLite database)]
        SY[Sync worker] <--> DB
        UI -.->|a few admin actions| GW
        SY --> GW[Supabase gateway]
    end
    PC2[Other PCs]
    GW <-->|HTTPS| API
    PC2 <-->|HTTPS| API
    subgraph Cloud[Supabase project]
        API[Auth, API, Storage, Edge Functions] --> PG[(PostgreSQL)]
    end
```

- **PySide6** (Qt for Python) draws the windows. The program is an ordinary desktop program, not a website.
- **SQLite** is a database in one file. Each Windows user on each PC has one per server.
- **Supabase** is a hosted service around **PostgreSQL**, a server database. It also provides sign-in, file storage and small
  server programs called Edge Functions.
- The PC is a working copy. The server is the authority: it repeats every check and can refuse an entry.

## Layers in the code

All program code is in `src/stockflow/`.

| Layer | Folder | Job | May use |
| --- | --- | --- | --- |
| Start-up | `app.py`, `__main__.py`, `config.py` | Paths, settings, logging, database, window, sync thread | Everything |
| Screens | `ui/`, `ui/pages/` | Show data, collect input, show errors | Services, domain |
| Services | `services/`, `services/ops/`, `services/inventory/`, `services/reports/` | Check permission and rules, save, read lists and reports | Domain, infrastructure, sync queue |
| Domain | `domain/` | Pure rules: money, formulas, permissions, menus, field lists | Nothing else in the program |
| Infrastructure | `infrastructure/` | SQLite connection, migrations, Supabase calls, pictures | Domain errors, settings |
| Sync | `sync/` | Queue, sending, downloading, photo upload | Services, infrastructure |

Checked in the code: `domain/` imports no service, screen or database module, and `services/` imports no Qt.

!!! note "Where the code differs from the written plan"

    `CLAUDE.md` describes "UI → services → repositories only". There is **no repository layer**: services contain their own
    SQL. Several screens also read SQLite directly for small lookups. Writing always goes through a service.

## The path of one save

```mermaid
sequenceDiagram
    participant P as DocumentPage (screen)
    participant D as DocumentService
    participant T as One document type
    participant B as Books (Posting)
    participant L as SQLite
    P->>D: save(type, data, post_id, based_on)
    D->>L: BEGIN
    D->>D: permission, feature switch, PC duty, version
    D->>L: on an edit: reverse the old version
    D->>T: build(data): check and calculate
    T-->>D: values and book lines
    D->>B: post stock, ledger, cash, worker lines
    D->>D: no negative stock, month open
    D->>L: queue row, photo row, audit row
    D->>L: COMMIT, or ROLLBACK if anything failed
    D-->>P: saved, or an error or warning to confirm
```

The server function `sf_save_document` repeats the same steps in PostgreSQL when the entry arrives.

## Pages in this section

- [Local database](local-database.md): SQLite settings and the main tables.
- [Server](server.md): Supabase, functions, row security, files, sign-in and permissions.
- [Running parts](runtime.md): threads, background jobs, errors, configuration, migrations, build and installer.
- [Where to change a feature](where-to-change.md): a table from "I want to change..." to the files.

Sync is explained in [How sync works in detail](../offline-sync/details.md). Security is in [Security](../security/index.md).

## Decisions

The reasons are recorded in `docs/adr/`: ADR-0001 (technology and offline-first), ADR-0002 (conflicts and offline users),
ADR-0003 (how documents are saved), ADR-0004 (Feature Control and Field Visibility).

## Source and verification

- `src/stockflow/app.py`: `run()`
- `src/stockflow/services/ops/service.py`: `DocumentService.save`, `DocumentService._post`
- `src/stockflow/services/ops/base.py`: `DocType`, `Context`, `Built`
- `src/stockflow/services/posting.py`: `Posting`
- `docs/adr/ADR-0001-stack-and-architecture.md`, `docs/adr/ADR-0003-document-pipeline.md`
- **Verified** by searching the imports of each layer on 29 December 2026.
