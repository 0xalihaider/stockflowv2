# Adding a feature or a migration

## Before you write code

1. Read the requirement in `docs/prd/StockFlow-PRD-v3.md`. It wins over every other document.
2. Check `OPEN_QUESTIONS.md`. Do not decide an open business question yourself.
3. Look at an existing example. The Parties master is the simplest complete one.

## The steps

```mermaid
flowchart TD
    A[1. Requirement and open questions] --> B[2. Local migration]
    B --> C[3. Server migration: table, row security, functions]
    C --> D[4. Domain rule and service]
    D --> E[5. Register for sync]
    E --> F[6. Screen, menu, permission, switch, field help]
    F --> G[7. Tests on both sides]
    G --> H[8. Documentation]
```

| Step | Where | Must have |
| --- | --- | --- |
| Local migration | `src/stockflow/infrastructure/db/migrations/` | Only if a table or view changes |
| Server migration | `supabase/migrations/` | Row security on every new table; read policies only; writing through functions |
| Service | `src/stockflow/services/` | One transaction with business rows, queue row and audit row |
| Sync | `src/stockflow/sync/worker.py` | An entry in `APPLIERS` (what to do with the answer) and in `STREAMS` (what to download) |
| Conflicts | `src/stockflow/services/conflict_service.py` | An entry in `HANDLERS` for a new kind of record |
| Screen | `src/stockflow/ui/pages/`, `src/stockflow/domain/menu.py` | No network and no slow work on the screen's thread |
| Permission | `src/stockflow/domain/permissions.py` and the server | The same rule on both sides |
| Field keys and help | `src/stockflow/domain/fields.py`, `src/stockflow/domain/field_help.py` | English and Urdu text for each field |

### A new document type

A new document type usually needs **no** new table. Write a class based on `DocType` with a `build` method, add it to `TYPES` in
`services/ops/service.py`, add a form description to `SPECS`, and write the matching `private.doc_<type>` function on the
server. Saving, editing, cancelling, sync and photos then work through the common code.

## Migrations

!!! warning "Never edit a migration that someone has already used"

    Databases that already ran it will not run it again. They would then differ from new ones. Always add a new file.

**Local**

1. Take the next number: the file after `0059_audit_no_delete.sql` is `0060_<name>.sql`. A gap stops the program.
2. Write plain SQL without `BEGIN` and `COMMIT`; the program adds them and the version number.
3. To change a view, drop it and create it again.
4. Use `DECTEXT` for money and quantities.
5. Run `uv run pytest -q tests/test_database.py`.

**Server**

1. Name it with a time stamp later than the last file, for example `20270209000000_<name>.sql`.
2. To change a function, copy its **latest** version, change it, and use `create or replace function`.
3. Start every function with `security definer set search_path = ''`, check the permission first, and claim
   `client_doc_id` first of all.
4. Give and remove rights: `revoke all ... from public, anon` and `grant execute ... to authenticated`.
5. Add a test in `supabase/tests/`, with allowed and refused cases, and run `tools/test_server_sql.sh`.

Applying it to a real project is a deployment step and needs the owner's agreement. Apply the server part **before** you
give out the new program. An old server makes the new program's entries wait.

## Rules of the code

| Rule | Reason |
| --- | --- |
| Money and quantities are `Decimal`, never `float` | Exact figures |
| Stock and balances are sums of lines, never a stored number | They cannot drift |
| Nothing is deleted; an edit reverses and posts again | History stays complete |
| Business values come from settings or masters | The Owner can change them |
| A check on the PC is repeated on the server | A changed program cannot break the books |
| No secret key in code, settings or installer | It would bypass all protection |
| A feature that is dropped is switched off, not removed | Old entries stay readable |
| Lines are at most 120 characters | `ruff` checks it |

## Before you say it is finished

- [ ] All checks on [Tests and checks](testing.md) pass.
- [ ] The feature works offline, and its entries sync.
- [ ] A role without permission is refused on the PC and on the server.
- [ ] The documents listed in [Documentation upkeep](../maintenance/index.md) are updated.

## Source and verification

- `.claude/skills/stockflow-feature-builder/SKILL.md` and `.claude/skills/stockflow-feature-builder/references/file-map.md`
- `src/stockflow/infrastructure/db/migrations.py`: `available()`, `migrate()`
- `src/stockflow/services/ops/base.py`: `DocType`; `src/stockflow/services/ops/service.py`: `TYPES`
- `src/stockflow/services/conflict_service.py`: `HANDLERS`
- `src/stockflow/ui/pages/operations.py`: `SPECS`; `src/stockflow/ui/pages/finance.py`: `SPECS`
- **Verified** by reading. No feature or migration was added to test these steps.
