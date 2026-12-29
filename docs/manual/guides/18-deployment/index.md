# Deployment

This part is for the person who puts StockFlow into use at a factory. You do not need to have done it before. Follow
the pages in order.

**Deployment** means three things: preparing the server, building the installer that connects to that server, and
installing the program on the factory's PCs.

!!! danger "Current state: not yet proven for a client"
    On 29 December 2026 the project's own final report still said **not safe to deploy to a client**. See
    [What is not yet proven](#what-is-not-yet-proven). Use these pages to prepare and rehearse. Go live only when the
    [acceptance checklist](acceptance-checklist.md) is complete.

!!! danger "The installer from the build script replaces the real program"
    The file in `packaging/windows/Output/` carries the identity (the *AppId*) of the real StockFlow. If you run it on a
    PC that has StockFlow installed, it **replaces that installation**, whichever server the new file points to. This
    happened by accident on 29 December 2026. Never run it "just to test" on a PC that is in use. See
    [Telling installers apart](build-installer.md#telling-installers-apart).

## The parts

```mermaid
flowchart LR
    subgraph PC["Each factory PC"]
        A[StockFlow program] --> B[(Local database)]
        A --> F[Photo folder]
        A --> K[Windows Credential Manager]
    end
    subgraph S["One Supabase project per client"]
        D[(PostgreSQL database)]
        U[Auth: sign-ins]
        E[Edge Functions]
        T[Storage: attachments]
    end
    A <-->|"internet, when there is any"| S
    E --> U
    E --> D
```

| Word | Meaning |
| --- | --- |
| Supabase | The internet service that holds the shared data. It gives you a database, sign-ins, file storage and small server programs |
| Project | One separate Supabase server. Each client needs their own |
| Migration | A numbered file that changes the database structure. There are server migrations and local (PC) migrations |
| RLS (Row Level Security) | Rules inside the database that decide which rows each signed-in user may read |
| Edge Function | A small program that runs on Supabase. StockFlow has two |
| Publishable key | The key the program uses. It gives no rights by itself; the user's sign-in does |
| Secret or `service_role` key | A master key that ignores all rules. It never leaves Supabase |

## The pages

| Step | Page | You finish with |
| --- | --- | --- |
| 1 | [Prerequisites and accounts](prerequisites.md) | Tools and accounts ready |
| 2 | [Supabase project setup](supabase-setup.md) | A server with sign-in, storage, functions and a first Owner |
| 3 | [Database deployment](database-deployment.md) | Migrations applied, checked and recoverable |
| 4 | [Settings and environment variables](configuration.md) | The right address and key in the right place |
| 5 | [Build the installer](build-installer.md) | An installer and its checksum |
| 6 | [Install and first start](install-first-start.md) | A working PC and a signed-in Owner |
| 7 | [Upgrade, roll back, uninstall](upgrade-rollback-uninstall.md) | Safe changes later |
| 8 | [Acceptance checklist](acceptance-checklist.md) | A signed decision to go live |

Backups are in [Backup and Restore](../backup-restore/index.md). Set them up **before** real work starts.

## Development, test and production

| | Development | Test (staging) | Production |
| --- | --- | --- | --- |
| Purpose | Writing and trying the program | Rehearsing a release | The factory's real work |
| Supabase project | The development project | A separate project | A new project used by nobody else |
| Data | Invented | Invented, or a protected copy | Real |
| Program | From source, `uv run --env-file .env stockflow` | A test installer with its own identity | The release installer |
| Local data | A `STOCKFLOW_HOME` folder | A `STOCKFLOW_HOME` folder | `%LOCALAPPDATA%\StockFlow` |
| Settings file for the build | `.env` | `.env.staging` or similar, kept out of git | `.env.production` |
| Who may change the server | The developer | The developer | Only with the owner's agreement, after a verified backup |

Rules:

1. A client installer never points at the development project.
2. The three never share a Supabase project.
3. Every server change goes to development first, then test, then production.

The program itself does not know which of the three it is. It has a setting named `environment`, but no code acts on it
(**Verified**). What decides is the server address.

## What is not yet proven

Taken from the project's status and verification reports of 29 December 2026.

| Point | State |
| --- | --- |
| Production Supabase project | Does not exist yet |
| Release installer for a client | Does not exist; only test artifacts were built |
| Installed program of the final build, signed in to a server | Not verified |
| Clean Windows 10 or 11 PC (never used for development) | Not verified |
| Two real PCs working together | Not verified; two copies on one PC were tested |
| Linux package | Script exists; the current version was not built or run on Linux |
| Interactive uninstall questions | Read in the code, not clicked through |
| Whole training scenario on a hosted project | Not run |
| Performance on the factory's own PCs | Not measured |
| Code signing | No certificate: Windows shows a SmartScreen warning |
| Local database encryption | Not built. The file on the PC is readable by anyone who can open that Windows account |
| Restore of a real hosted project into production use | Dumps were restored into a local PostgreSQL only |

## Source and verification

- `docs/plan/STATUS.md` (last sections), `docs/qa/Production_Readiness_2026-12-29.md`,
  `docs/qa/Final_Verification_2026-12-29.md`: the state on 29 December 2026 (reported there, not repeated here)
- `packaging/windows/StockFlow.iss`: `AppGuid`, `AppId`
- `src/stockflow/config.py`: `AppConfig.environment` (no other use found in `src/stockflow`)
