# 11. Sources and validation

## Evidence tags
- **[DOC]** stated in the official documentation listed below.
- **[REC]** this skill's recommendation (engineering judgement, not a vendor claim).
- Versions were read from PyPI / python.org on 17 Dec 2026. Re-check at project start; they move.

## Sources

| ID | Source | URL | Used for |
| --- | --- | --- | --- |
| D1 | Python devguide, status of Python versions | https://devguide.python.org/versions/ | 3.14 bugfix status, EOL dates, 3.13 security-only |
| D2 | PySide6 on PyPI | https://pypi.org/project/PySide6/ | Version 6.12.x, Python >=3.10,<3.16, abi3 wheels, licences |
| D3 | Qt 6, Threads and QObjects | https://doc.qt.io/qt-6/threads-qobject.html | Thread affinity, widgets main-thread only, queued connections, deleteLater |
| D4 | Qt 6, Fetch More example | https://doc.qt.io/qt-6/qtwidgets-itemviews-fetchmore-example.html | canFetchMore/fetchMore incremental loading |
| D5 | SQLite, Write-Ahead Logging | https://www.sqlite.org/wal.html | One writer, readers concurrent, no network filesystems, -wal/-shm files |
| D6 | SQLite, Foreign Key Support | https://www.sqlite.org/foreignkeys.html | FKs off by default, per connection |
| D7 | SQLite, How To Corrupt | https://www.sqlite.org/howtocorrupt.html | Corruption causes (copying live files, network FS, broken locks) |
| D8 | Python docs, sqlite3 | https://docs.python.org/3/library/sqlite3.html | autocommit attribute, context manager does not close, check_same_thread |
| D9 | Alembic, batch migrations for SQLite | https://alembic.sqlalchemy.org/en/latest/batch.html | "move and copy" ALTER for SQLite |
| D10 | Supabase, API keys | https://supabase.com/docs/guides/api/api-keys | Publishable vs secret/service_role; secret keys bypass RLS, never in clients |
| D11 | Supabase, Row Level Security | https://supabase.com/docs/guides/database/row-level-security | USING / WITH CHECK, `(select auth.uid())`, security_invoker views |
| D12 | Supabase, User sessions | https://supabase.com/docs/guides/auth/sessions | Access token lifetime (1 h default), single-use refresh tokens, reuse window |
| D13 | Supabase Python reference, refresh session | https://supabase.com/docs/reference/python/auth-refreshsession | Session refresh in the Python client |
| D14 | Supabase Storage, standard uploads | https://supabase.com/docs/guides/storage/uploads/standard-uploads | ≤6 MB standard upload guidance, upsert needs SELECT+UPDATE policies, CDN caching |
| D15 | Supabase Storage, resumable uploads | https://supabase.com/docs/guides/storage/uploads/resumable-uploads | TUS for large files |
| D16 | Supabase, egress | https://supabase.com/docs/guides/platform/manage-your-usage/egress | Egress cost reduction tips |
| D17 | PostgREST, pagination and count | https://docs.postgrest.org/en/v12/references/api/pagination_count.html | exact/planned/estimated counts |
| D18 | PyInstaller, operating mode | https://www.pyinstaller.org/en/v5.2/operating-mode.html | onedir vs onefile, temp extraction, not a cross-compiler |
| D19 | Qt for Python, deployment with Nuitka | https://code.qt.io/cgit/pyside/pyside-setup.git/plain/sources/pyside6/doc/deployment/deployment-nuitka.rst | `--plugin-enable=pyside6`, standalone/onefile |
| D20 | uv, working on projects | https://docs.astral.sh/uv/guides/projects/ | pyproject, .python-version, uv.lock committed, uv sync/run/add |
| D21 | Inno Setup, non-administrative install mode | https://jrsoftware.org/ishelp/topic_admininstallmode.htm | Per-user install to user profile, HKCU |
| D22 | PyPI project pages (supabase, SQLAlchemy, alembic, pillow, pytest, pytest-qt, httpx, keyring, platformdirs, pyinstaller, nuitka) | https://pypi.org/ | Current versions and Python requirements, read 17 Dec 2026 |
| D23 | Pillow, image file formats (WebP) | https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html | quality (default 80), method 0–6 (default 4), lossless, exact, exif, icc_profile |
| D24 | microservices.io, Transactional outbox | https://microservices.io/patterns/data/transactional-outbox | Write business row + outbox row in one transaction |
| D25 | AWS Builders' Library, Timeouts, retries and backoff with jitter | https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter | Backoff + jitter, retry at one layer, idempotent APIs |

Pages that could not be read during research (no claim relies on them): the Qt `QThread` class page and the `pyside6-deploy` page (both returned navigation only). Thread guidance relies on D3 instead.

## Executable check
`python scripts/outbox_sync_demo.py` must print `ALL SYNC SCENARIOS PASSED (17 checks)`. It models a client (SQLite, outbox, BEGIN IMMEDIATE) and a server (idempotent apply by op id, optimistic version check, validation rejection, crash after apply) with only the standard library.

The two code samples in `02-pyside6.md` (RowsModel with fetchMore, Task/QRunnable) were run with PySide6 6.12.1 on the offscreen platform (1,000 rows loaded through fetchMore, worker result delivered by signal): passed.

## Validation questions (17), answered from this skill

| # | Scenario | Where the answer lives | What the skill tells you to do | Result |
| --- | --- | --- | --- | --- |
| 1 | Slow Windows application | 07 (method, symptom table, Windows-specific), 09 (onefile extraction) | Measure first (timing logs, cProfile/py-spy); check onefile temp extraction, antivirus scanning, N+1 queries, missing indexes, loading whole tables, synchronous network on the UI thread | Pass |
| 2 | Frozen PySide6 interface | 02 (background work, mistakes), 07 | Move DB/network work to QThreadPool/QThread workers; signals back to main thread; never touch widgets from workers (D3) | Pass |
| 3 | SQLite "database is locked" | 03 (connection settings, transactions) | WAL, busy_timeout, short write transactions with BEGIN IMMEDIATE, one writer connection, never on a network share (D5) | Pass |
| 4 | Offline record creation | 04 §4, §5, §9; demo | Business row + outbox row in one local transaction; client-generated UUID + client_doc_id; local number marked provisional if numbering is server-owned | Pass (demo) |
| 5 | Failed synchronization | 04 §3, §5; D25 | Keep outbox row, attempt counter, backoff with jitter, surface badge; later ops for the same record wait | Pass (demo) |
| 6 | Duplicate synchronization (retry after server applied) | 04 §5; demo `fail_after_apply_once` | Server stores applied op ids; replay returns the earlier result; no double posting | Pass (demo) |
| 7 | Conflict resolution | 04 §6; demo version check | Optimistic version per record; never silent last-write-wins on money/stock; park conflict for a user decision; append-only documents avoid most conflicts | Pass (demo) |
| 8 | WebP image upload | 06; D14, D23 | Convert with Pillow (quality ~80, strip/keep EXIF by policy), store locally first, queued upload, new path per version, record references path only after upload succeeds | Pass |
| 9 | Supabase security | 05 (keys, RLS), 08 | Ship only the publishable key; RLS on every table; writes through RPC that re-validates; tokens in OS keyring; service_role never in the app (D10) | Pass |
| 10 | Large table performance | 02 (model/view, fetch more), 03 (indexes), 07; D4, D17 | QAbstractTableModel with paging/fetchMore, keyset pagination, indexed filters, estimated counts on server | Pass |
| 11 | Database migration (local and server) | 03 (migrations), 05 (migrations); D9 | Numbered migrations, `user_version`, backup before migrate, test upgrade from every released version; server migrations in version control, backward-compatible with old clients | Pass |
| 12 | Clean Windows installation | 09 (installer, first run, production testing), 10 | Test on a clean VM without Python; per-user install; data in platformdirs user data dir; VC runtime/Qt plugins present | Pass |
| 13 | Linux deployment | 09 (Linux), 07 (Linux vs Windows) | Build on Linux (PyInstaller is not a cross-compiler, D18); oldest supported glibc; Qt xcb deps | Pass |
| 14 | Backup and restore | 03 (backup), 05 (backup); D7 | Online backup API or VACUUM INTO, never copy a live DB file; verify with integrity_check; restore drill; server backups are Supabase's plan feature plus your own exports | Pass |
| 15 | Production executable verification | 09 (production testing), 10 (release-readiness) | Test the built executable, not `uv run`: start, login, offline save, sync, upgrade over previous version, uninstall keeps data, logs written, no secrets in bundle | Pass |
| 16 | Expired session while offline for days | 05 (auth), 04 | Keep working offline; on reconnect refresh, and if refresh fails ask for sign-in without losing outbox | Pass |
| 17 | Two PCs edit the same customer offline | 04 §6 | Version check rejects the second; user sees both values and chooses; audit trail kept | Pass (demo covers version conflict) |

## Known gaps and limits
- Behavioural evals (running Claude with and without the skill on these prompts) were not run; validation above is a desk check plus the executable demo.
- The demo models the sync contract; it is not a Supabase client. Real RPC/RLS behaviour must be tested against a staging project.
- Code-signing, auto-update channels and MSIX packaging are described only briefly.
- Versions change monthly; the table in SKILL.md is a snapshot.
