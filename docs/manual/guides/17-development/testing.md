# Tests and checks

A *test* is a small program that checks another program. Run the tests before you hand over any change.

## Quick order

1. While you work: only the tests near your change, for example `uv run pytest -q tests/test_masters.py`.
2. Before you finish: everything.

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy
uv run python -I tools/validate_pack.py
uv run pytest -q
```

If the change touches the server, also run `tools/test_server_sql.sh`, and `deno test supabase/functions/` for Edge Functions.

!!! note "Nothing tests your change automatically"

    GitHub only builds the Windows installer, for version tags or when started by hand. All tests are run on a developer's
    PC. `build.ps1` and `build.sh` run the Python tests before building, unless `build.ps1` is given `-SkipTests`.

## Kinds of tests

| Kind | Examples | Needs |
| --- | --- | --- |
| Rules and formulas | `tests/test_formulas.py`, `tests/test_ops_rules.py` | Nothing |
| Saving and books | `tests/test_posting.py`, `tests/test_books.py`, `tests/test_golden.py` | Nothing |
| Offline and sync | `tests/test_offline_sync.py`, `tests/test_fault_kill.py`, `tests/test_two_pcs.py` | Nothing: the server is imitated |
| Screens | `tests/test_every_screen.py`, `tests/test_every_page_every_role.py` | Nothing: windows are not shown |
| Business corner cases | `tests/test_accept_*.py` | Nothing |
| Server | `supabase/tests/*_test.sql` | PostgreSQL |
| PC and server give the same figures | `supabase/tests/zz_parity_test.sql` | PostgreSQL |
| Edge Functions | `supabase/functions/admin-users/handler_test.ts` | Deno |

The *golden scenario* is one complete business story, from yarn to payment, with known results.

## Tests cannot touch real data

Each test gets its own empty data folder and database. The server settings are removed and the system's password store is
replaced by an imitation. You need no server and no password.

## Skipped tests

Some tests are skipped on purpose. Most are rows of the permission table where the role is allowed to add, so there is no refusal
to test. Two need a staging server.

## The parity test

The PC and the server each calculate the books. `tools/gen_parity_test.py` saves entries on a temporary PC database and writes
what the server must produce into `supabase/tests/zz_parity_test.sql`. After you change a calculation on either side:

1. Run `uv run python tools/gen_parity_test.py`.
2. Run `tools/test_server_sql.sh`.

`tests/test_parity_sql.py` fails if you forget step 1.

## Writing a test

- Use the fixtures `conn` (a new database) and `db_path` from `tests/conftest.py`.
- Test the good case, each refusal, and that nothing was saved after a refusal.
- For a business corner case, put its number (`CC-01` to `CC-74`) in the test.
- For a bug: first write a test that fails, then repair the code.

## Source and verification

- `tests/conftest.py`: `isolated_home()`, `vault()`, `conn()`
- `.github/workflows/ci.yml`
- `tools/gen_parity_test.py`, `tests/test_parity_sql.py`, `tools/test_server_sql.sh`
- `packaging/windows/build.ps1`, `packaging/linux/build.sh`
- **Verified by running**: 17 offline and sync test files, 129 tests, all passed on Windows on 29 December 2026.
  **Not verified** for this page: the full Python run, the server SQL tests and the Deno tests. The project status file
  records their last results.
