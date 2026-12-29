# Development

How to set up a PC for changing StockFlow, and the daily commands.

## What you need

| Tool | Needed for | Required? |
| --- | --- | --- |
| [Git](https://git-scm.com/) | Getting and saving the source code | Yes |
| [uv](https://docs.astral.sh/uv/) | Installs Python 3.14 and all libraries in the right versions | Yes |
| PostgreSQL server programs and bash | Server SQL tests (written for Linux) | Only for server work |
| [Deno](https://deno.com/) | Edge Function tests | Only for those functions |
| Supabase CLI | Applying server migrations | Only for deployment |
| Inno Setup 6 | Windows installer | Only for releases |

You do not install Python yourself. The first `uv sync` needs internet.

## First setup

Run these in the project folder:

```bash
uv sync
uv run pytest -q
```

`uv sync` creates the folder `.venv` with exactly the versions written in `uv.lock`.

### Open the program without a server

Without a server the sign-in button is disabled. For development, use a built-in role and a **separate data folder**:

Windows PowerShell:

```powershell
$env:STOCKFLOW_HOME = "$env:TEMP\stockflow-dev"
$env:STOCKFLOW_DEV_ROLE = "owner"
uv run stockflow
```

Linux:

```bash
STOCKFLOW_HOME=/tmp/stockflow-dev STOCKFLOW_DEV_ROLE=owner uv run stockflow
```

The roles are `owner`, `manager`, `accountant` and `viewer`.

!!! warning "Always set STOCKFLOW_HOME while developing"

    Without it, the program opens the real data of your Windows user, and may upgrade that database to an unfinished
    version. Check with `uv run stockflow --paths` first: it prints the folders and changes nothing.
    There is no `--help`; an unknown option simply opens the program.

To use a development server, copy `env.example` to `.env`, fill in the address and publishable key of a **development**
project, and start with `uv run --env-file .env stockflow`. Git ignores `.env`. Never commit it.

## Commands

| Command | Does | Checked |
| --- | --- | --- |
| `uv sync` | Install or update the environment | Not run |
| `uv run stockflow --paths` | Show the data folders | Run |
| `uv run pytest -q` | All tests | Run for selected files; 2146 tests were found |
| `uv run ruff check src tests` | Find mistakes and bad style (*lint*) | Run, passed |
| `uv run ruff format --check src tests` | Check the layout of the code. Without `--check` it rewrites the files | Run, passed |
| `uv run mypy` | Check the types of values | Run, passed |
| `uv run python -I tools/validate_pack.py` | Check rule numbers and project skills | Run, 676 of 676 |
| `uv run python -I tools/check_help_text.py` | Every field has English and Urdu help | Run, 1143 of 1143 |
| `uv run python tools/gen_permission_sql.py --check` | The server permission test matches the code | Run, passed |
| `uv run python -I .claude/skills/stockflow-domain-expert/scripts/formula_oracle.py` | Recalculate the formulas independently | Run, passed |
| `tools/test_server_sql.sh` | All server migrations and SQL tests on a temporary PostgreSQL | Not run |
| `deno test supabase/functions/` | Edge Function tests | Not run: Deno was not installed |
| `uv add <package>` | Add a library | Not run |

*Checked* means on Windows, on 29 December 2026, for this page.

On a machine without a display, set `QT_QPA_PLATFORM=offscreen` for the tests.

## Project folders

| Folder | Content |
| --- | --- |
| `src/stockflow/` | The program |
| `supabase/` | Server migrations, Edge Functions, SQL tests |
| `tests/` | Python tests |
| `packaging/` | Installer scripts |
| `tools/` | Helper scripts |
| `docs/` | Requirements, decisions, plan, quality reports, this manual |
| `docs-site/` | The program that turns the manual into this website |

## Pages in this section

- [Tests and checks](testing.md)
- [Adding a feature or a migration](adding-a-feature.md)
- [Working on this website](documentation-site.md)

See also [Where to change a feature](../architecture/where-to-change.md).

## Source and verification

- `pyproject.toml`, `uv.lock`, `env.example`
- `src/stockflow/app.py`: `dev_session()`; `src/stockflow/__main__.py`: `main()`
- `tools/validate_pack.py`, `tools/check_help_text.py`, `tools/gen_permission_sql.py`, `tools/test_server_sql.sh`
- **Verified by running**: the rows marked *Run* above.
