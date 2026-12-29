# Prerequisites and accounts

## Accounts

| Account | Why | Who should own it |
| --- | --- | --- |
| Supabase organisation and project | The server | **The client**, with their own billing. You are invited to it |
| GitHub access to the repository | The source code, and the optional cloud build | The software owner |
| Email address for the first Owner | The first sign-in | The client |
| Code-signing certificate (optional, costs money) | Removes the SmartScreen warning | The publisher |

Turn on two-step sign-in for the Supabase and GitHub accounts. Whoever controls the Supabase account controls all data.

!!! note "Supabase plan"
    Supabase's documentation says Pro, Team and Enterprise projects get automatic daily database backups (Pro keeps 7
    days), and advises free projects to export their own data. Attached files are not in those backups on any plan.
    Check the current terms before you choose.

## Build PC (Windows)

You need a Windows 10 or 11 (64-bit) PC to build the Windows installer. PyInstaller, the tool that packs the program,
cannot build for another system.

| Tool | Used for | Check |
| --- | --- | --- |
| Git | Getting the source | `git --version` |
| uv | Installs Python 3.14 and every library at the locked version | `uv --version` |
| Inno Setup 6 | Makes the installer. `build.ps1` looks for `iscc` on the PATH, then in the two usual folders | `Test-Path "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"` or the same under `${env:ProgramFiles(x86)}` |
| Supabase CLI | Applies migrations and deploys functions | `supabase --version` |
| PostgreSQL client tools (`pg_dump`, `pg_restore`, `psql`) | Server backup. Use a version at least as new as the server's | `pg_dump --version` |
| Git Bash, or Linux | `tools/server_backup.sh` is a Bash script | `bash --version` |
| Deno (optional) | Tests of the Edge Functions | `deno --version` |

You do not install Python yourself. `uv sync` does it.

## Factory PC

| Need | Reason |
| --- | --- |
| Windows 10 or later, 64-bit | `MinVersion=10.0` and `x64compatible` in the installer script |
| A separate Windows account with a password for each person or role | Data and saved sign-ins belong to the Windows account |
| BitLocker or other disk encryption | The local database is **not** encrypted |
| Internet for each person's first sign-in on that PC | Later sign-ins also work offline for some days |
| Correct date and time | Offline sign-in checks the date |
| A local disk for the data | The database refuses a location where its journal mode does not work, such as many network drives |
| A second disk, USB drive or synced folder | For backups |

No administrator rights are needed for a normal installation.

## Prepare the source

```powershell
git clone <repository address> stockflow
cd stockflow
uv sync
uv run stockflow --paths
```

`--paths` prints the folders the program would use. It changes nothing in them.

Run the checks before every release:

```powershell
uv run pytest -q
uv run ruff check src tests
uv run mypy
uv run python -I tools/validate_pack.py
```

```bash
tools/test_server_sql.sh          # Linux or a PC with the PostgreSQL server programs
deno test supabase/functions/
```

`test_server_sql.sh` applies every migration to a temporary PostgreSQL and tests it. It uses no real server.

!!! warning "Start from a committed version"
    Build a release from a clean, committed and tagged version of the source. Otherwise nobody can rebuild exactly what
    the client has. `git status` must show no changes.

Next: [Supabase project setup](supabase-setup.md).

## Source and verification

- `packaging/windows/build.ps1`, `packaging/windows/StockFlow.iss`, `packaging/pyinstaller/stockflow.spec`
- `pyproject.toml`, `.python-version` (Python 3.14), `tools/test_server_sql.sh`, `tools/server_backup.sh`
- `src/stockflow/infrastructure/db/connection.py`: refusal of a disk without WAL
- Supabase backup terms: `supabase.com/docs/guides/platform/backups`, read 29 December 2026
