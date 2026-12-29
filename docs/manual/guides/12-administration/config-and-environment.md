# Configuration file and start options

These options are for the person who installs StockFlow. A normal user never needs them.

## Where a value comes from

StockFlow reads its connection settings when it starts, in this order. A later source wins.

1. `release.toml`, packed into the program by the person who built it.
2. `config.toml`, in the settings folder of this Windows or Linux user.
3. Environment variables that start with `STOCKFLOW_`.

A change needs a **restart** of StockFlow. It counts for this PC and this Windows user only.

## The values

| Name in the file | Environment variable | Default | Meaning |
| --- | --- | --- | --- |
| `supabase_url` | `STOCKFLOW_SUPABASE_URL` | empty | Address of the server |
| `supabase_publishable_key` | `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` | empty | The public key of the project |
| `sync_interval_seconds` | `STOCKFLOW_SYNC_INTERVAL_SECONDS` | 30 | Seconds between two syncs. A whole number, at least 1. |
| `environment` | `STOCKFLOW_ENVIRONMENT` | `dev` | A name for this installation |

Example `config.toml`:

```toml
supabase_url = "https://YOUR-PROJECT.supabase.co"
supabase_publishable_key = "YOUR-PUBLISHABLE-KEY"
sync_interval_seconds = 30
```

!!! danger "Never use the secret key"

    A Supabase project also has a **secret** or **service_role** key. It ignores all permissions. StockFlow refuses to start with it. If somebody ever typed it into a PC or a chat, replace it in the Supabase dashboard.

If the file has a mistake, StockFlow shows "The settings file cannot be read" with the file name, and closes. Correct the file and start again.

## Changing the server address

Each server has its own local database on the PC. When you point StockFlow to another server, it opens a different, empty database in `projects/<server name>/` and downloads that server's data. The first database is not deleted. If it still holds entries that were not uploaded, StockFlow warns you.

!!! warning

    Upload everything before you change the address. Waiting entries upload only when StockFlow is connected to their own server.

## Other environment variables

| Variable | Meaning | For whom |
| --- | --- | --- |
| `STOCKFLOW_HOME` | Puts the data, settings and log folders inside this folder | Tests and portable use |
| `STOCKFLOW_DEV_ROLE` | Opens the screens without sign-in, as this role | Developers. It works only from source. The built program ignores it. |

If `STOCKFLOW_HOME` is set by mistake, StockFlow seems empty, because it looks in another folder. Remove the variable and start again.

## Start options

Add these after the program name, for example `StockFlow.exe --backup`.

| Option | What it does | StockFlow must be closed |
| --- | --- | --- |
| `--paths` | Prints the folders in use | No |
| `--backup` | Writes a backup now | No |
| `--restore FILE` | Puts a backup back. The present database is kept as a safety copy. | Yes |
| `--restore FILE --force` | The same, even if entries were not uploaded | Yes |
| `--check-books` | Runs the Integrity Check without the screens, and shows no figures | No |
| `--debug` | Writes more detail to the log | — |

!!! danger "`--force` can lose work"

    Entries that were not uploaded and are not in the backup are then missing from StockFlow. Use it only when the database is damaged, and keep the safety copy.

The options `--unsent-count` and `--purge-data` belong to the uninstaller. Do not use them by hand.

## Folders

Run `StockFlow.exe --paths` to see the real places on your PC.

| Name | Holds |
| --- | --- |
| data | The database, `attachments` and `backups` |
| config | `config.toml` |
| logs | `stockflow.log`, and up to five older files of about 2 MB each |

## Source and verification

- **Verified** by reading: `config.py`, `app.py`, `__main__.py`, `logging_setup.py`, `services/server_scope.py`, `services/uninstall.py`.
- **Verified** by running: the project's configuration tests passed on 29 December 2026.
- **Not verified**: the options were not run with an installed program.
