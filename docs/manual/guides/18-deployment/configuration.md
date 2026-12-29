# Settings and environment variables

This page is about the technical settings that connect the program to a server. The factory's business settings are on the
[Settings](../../admin/12-8-settings.md) screen.

An **environment variable** is a named value given to a program when it starts. A file such as `.env` holds a list of
them; `uv run --env-file .env <command>` passes them on.

## Where the program looks

The program reads three places. A later one wins, setting by setting:

1. `release.toml`, packed inside the program by the build
2. `config.toml` in the user's configuration folder
3. Environment variables that start with `STOCKFLOW_`

On Windows `config.toml` is `%LOCALAPPDATA%\StockFlow\config.toml`. On Linux it is `~/.config/StockFlow/config.toml`.
A normal client PC has no `config.toml` and no variables: the installer's values are used.

!!! warning "A forgotten config.toml wins over a new installer"
    If a PC keeps connecting to an old server after a new installation, look for this file first. The log line
    `server=... settings_from=...` shows the address in use, and whether it came from a variable (`environment`) or a
    file (`file`).

## Settings of the program

| Variable | Key in `config.toml` | Purpose | Required | Placeholder | When | Security |
| --- | --- | --- | --- | --- | --- | --- |
| `STOCKFLOW_SUPABASE_URL` | `supabase_url` | Address of the server | Yes, for sign-in | `https://YOUR-PROJECT.supabase.co` | Build and run | Not secret, but the wrong one sends data to the wrong server |
| `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` | `supabase_publishable_key` | Key the program sends | Yes, with the URL | `sb_publishable_REPLACE_ME` | Build and run | Meant to be public. A secret or `service_role` key is refused |
| `STOCKFLOW_SYNC_INTERVAL_SECONDS` | `sync_interval_seconds` | Seconds between sync runs. Default 30, smallest 1 | No | `30` | Run | None |
| `STOCKFLOW_ENVIRONMENT` | `environment` | A label. **Nothing in the program uses it** | No | `dev` | Run | Do not rely on it to tell test from production |
| `STOCKFLOW_HOME` | none | Puts data, configuration and logs in this folder instead of the normal ones | No | `D:\StockFlowTest` | Run | Essential for testing: keeps test data away from real data |
| `STOCKFLOW_DEV_ROLE` | none | From source only: opens the screens without sign-in as `owner`, `manager`, `accountant` or `viewer` | No | `owner` | Run | The installed program ignores it |

Example `config.toml`:

```toml
supabase_url = "https://YOUR-PROJECT.supabase.co"
supabase_publishable_key = "sb_publishable_REPLACE_ME"
sync_interval_seconds = 30
```

## Settings of the build

| Variable | Purpose | Required | Where set | Security |
| --- | --- | --- | --- | --- |
| `STOCKFLOW_SUPABASE_URL` | Address packed into the installer | Yes, for a client installer | `.env.production`, passed with `-EnvFile` | As above |
| `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` | Key packed into the installer | Yes, together with the URL | Same file | As above |
| `STOCKFLOW_SIGN_PFX` | Path of the code-signing certificate file | No | The PowerShell window only | Keep the file off shared disks |
| `STOCKFLOW_SIGN_PASSWORD` | Password of that certificate | With the certificate | The PowerShell window only | **Secret.** Never in a file in the repository |

`.env.production`:

```text
STOCKFLOW_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
STOCKFLOW_SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_ME
```

`tools/release_config.py` writes only these two values, plus `environment = "production"`, to a temporary
`src/stockflow/release.toml`. The build packs that file and then deletes it from the source folder. Anything else in the
`.env` file is not packed.

It refuses to go on when only one of the two is set: "set both the URL and the publishable key, or neither".

## Settings of tools and tests

| Variable | Purpose | Used by | Security |
| --- | --- | --- | --- |
| `SOURCE_DB_URL` | Connection address of the database to back up | `tools/server_backup.sh` | **Secret**: it contains the database password |
| `STOCKFLOW_STAGING_URL`, `STOCKFLOW_STAGING_KEY` | Address and publishable key of a development project | `tools/dev_sync.py` and the staging tests | Never a production project |
| `STOCKFLOW_STAGING_EMAIL`, `STOCKFLOW_STAGING_PASSWORD` | A test user of that project | Same | **Secret.** Never a real person's sign-in |
| `PG_BIN` | Folder of the PostgreSQL server programs | `tools/test_server_sql.sh` | None |

The server functions' own variables are in [Supabase project setup](supabase-setup.md#function-secrets).

## One local database per server

Each PC keeps separate local data for each server address. The first server uses the main data folder. Any other
address gets its own folder under `projects`. So a changed address can make the lists look **empty**. Nothing is lost:
the old data is still in its own folder.

If entries for the other server are still waiting, the program says at the start: "… entries saved on this PC for another
server are not uploaded yet."

## Messages about settings

| Message | Cause | Fix |
| --- | --- | --- |
| "A Supabase secret/service_role key was configured. It bypasses Row Level Security and must never ship in the desktop app. Use the publishable (anon) key." | The wrong key was used | Use the publishable key. If the secret key was sent to anyone or built into a file, replace it in Supabase at once |
| "The settings file cannot be read: …" | A typing mistake in `config.toml` | Correct the file, or rename it to go back to the installer's values |
| "sync_interval_seconds must be a whole number, not …" | Text instead of a number | Correct it |
| "No server is configured on this PC. Add supabase_url and the publishable key." | An installer without a server address | Install the right installer, or create `config.toml` |

## Files that must never be shared

`.env`, `.env.production` and `release.toml` are ignored by git. Keep it so. Do not send them by email, and do not put them
in a support request.

## Source and verification

- `src/stockflow/config.py`: `AppPaths.default`, `AppConfig.load`, `assert_client_safe_key`
- `src/stockflow/app.py`: `dev_session`, `run` (log line); `src/stockflow/services/server_scope.py`
- `tools/release_config.py`, `packaging/windows/build.ps1`, `env.example`, `config.example.toml`
- Windows folder names printed with the program's own `platformdirs` library. Linux folder names are its documented
  defaults (**Not verified** on Linux)
