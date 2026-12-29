# Running parts

## Threads and background jobs

A *thread* is a line of work that runs beside the others. Slow work must never run on the screen's thread, or the window
freezes.

| Job | When | Where |
| --- | --- | --- |
| Screen | Always | Main thread |
| Sync | Every 30 seconds and about a second after a save, once someone has signed in | Own thread with its own database connection |
| Network and slow tasks started by a screen: sign-in, users, file download, picture shrinking | When needed | A shared thread pool |
| Daily backup | At start, then checked every hour; one per day | Own thread and connection |
| Integrity Check on the server | At night, if the server has `pg_cron` | Server |

Most lists read SQLite directly on the main thread. That is fast for normal sizes. Very large lists can make the window wait;
this is a known limit.

## What happens at start

```mermaid
flowchart TD
    A[Find the data folders] --> B[Read release.toml, config.toml, environment]
    B --> C{Settings safe?}
    C -->|no| X[Message, stop]
    C -->|yes| D[Choose the database of this server]
    D --> E[Start the log]
    E --> F{Already open on this PC?}
    F -->|yes| X
    F -->|no| G[Back up and upgrade the local database if needed]
    G -->|fails| Y[Message with the newest backup, stop]
    G -->|ok| H[Check that the database belongs to this server]
    H -->|no| X
    H -->|yes| I[Sign-in window]
    I --> J[Main window, then sync starts]
```

## Configuration

Values are read in this order; a later one wins:

1. `release.toml` inside the installed program, written when the installer is built.
2. `config.toml` in the user's settings folder.
3. Environment variables named `STOCKFLOW_...`.

| Setting | Default | Meaning |
| --- | --- | --- |
| `supabase_url` | empty | Server address, for example `https://YOUR-PROJECT.supabase.co` |
| `supabase_publishable_key` | empty | The public key. A secret key is refused |
| `sync_interval_seconds` | 30 | Seconds between sync runs, at least 1 |
| `environment` | `dev` | A label only |

Two variables are for developers: `STOCKFLOW_HOME` moves all data to another folder, and `STOCKFLOW_DEV_ROLE` opens the screens
without sign-in. The second is ignored by the built program.

!!! warning "A program without a server cannot be used"

    If no address and key are set, the sign-in window opens but the **Sign in** button is disabled. `README.md`
    says the program "works with no server configured", and `build.ps1` calls such an installer "offline only". In the current
    code that is true only from source with `STOCKFLOW_DEV_ROLE`. An installer built without a server needs a `config.toml`
    before anyone can sign in.

Factory settings, such as weights and prefixes, are not in these files. They are in the table `setting` and are shared by sync.
PC settings (PC code, backup folder) are in `app_setting` and stay on the PC. The company name, logo and colours come from
`public/branding.json`.

## Commands of the program

| Command | Does |
| --- | --- |
| `--paths` | Prints the folders in use |
| `--debug` | More detail in the log |
| `--check-books` | Runs the Integrity Check on this PC's books. It upgrades the database first if needed |
| `--backup` | Writes a backup now |
| `--restore FILE [--force]` | Puts a backup back. StockFlow must be closed |

An unknown option is **ignored** and the program opens normally. There is no `--help`.
Two more options, `--unsent-count` and `--purge-data`, are for the Windows uninstaller only.

## Errors

| Kind | Example | What the user sees |
| --- | --- | --- |
| `ValidationError` | A field is missing, stock is short | The message, usually beside the field |
| `PermissionDenied` | The role may not do it | The message |
| `NeedsConfirmation` | Allowed but unusual | A question; saved after a yes |
| `TransientError`, `AuthRequired` | No network, no sign-in | Status bar. The queue is kept |
| Anything else | A fault in the program | "Something went wrong and the last action may not be saved", with details in the log |

Any error during a save undoes the whole save. The log is `stockflow.log`, at most 2 MB with five older files. It holds no
passwords or tokens.

## Database upgrades (migrations)

A *migration* is a numbered file that changes the database structure.

| | Local | Server |
| --- | --- | --- |
| Folder | `src/stockflow/infrastructure/db/migrations/` | `supabase/migrations/` |
| Name | `0060_name.sql`: next number, no gaps | `<timestamp>_name.sql` |
| Now | 59 files | 123 files |
| Runs | By itself at program start, after a backup copy | By a person, before the new program is given out |
| Version kept in | `PRAGMA user_version` | Supabase's migration history |

Never change a file that has been released. A program that is older than the database refuses to open it.
The server steps are in [Deployment](../deployment/index.md).

## Build and installer

```mermaid
flowchart LR
    A[Source code] --> B[Tests]
    B --> C[release_config.py writes release.toml]
    C --> D[PyInstaller: dist/StockFlow folder]
    D --> E[Inno Setup: Windows installer]
    D --> F[build.sh: Linux tar.gz]
    E --> G[SHA-256 checksum]
    F --> G
```

- **PyInstaller** puts Python, the libraries and the program into one folder, so the PC needs no Python.
- **Inno Setup** makes the Windows installer. It installs for one user without administrator rights by default. It waits until
  StockFlow is closed.
- Data is never in the program folder. An upgrade replaces only the program.
- The version number is in `pyproject.toml` and `src/stockflow/__init__.py`. Both must match.

## Source and verification

- `src/stockflow/app.py`: `run()`, `open_database()`, `daily_backup()`, `dev_session()`, `show_unexpected_error()`
- `src/stockflow/__main__.py`, `src/stockflow/config.py`: `AppConfig.load`, `assert_client_safe_key()`
- `src/stockflow/ui/sign_in.py`: `SignInDialog`; `src/stockflow/ui/workers.py`: `run_in_background()`
- `src/stockflow/logging_setup.py`: `setup_logging()`
- `src/stockflow/domain/errors.py`; `src/stockflow/services/ops/base.py`: `NeedsConfirmation`
- `src/stockflow/infrastructure/db/migrations.py`: `migrate()`
- `packaging/windows/build.ps1`, `packaging/windows/StockFlow.iss`, `packaging/linux/build.sh`,
  `packaging/pyinstaller/stockflow.spec`, `tools/release_config.py`, `src/stockflow/branding.py`
- **Verified by running**: `--paths` with a temporary data folder. **Not verified**: no installer was built or run for this page.
