# File map: where each part of a feature lives (Parties example)

| Concern | File (Parties example) | Notes |
| --- | --- | --- |
| Local schema | `src/stockflow/infrastructure/db/migrations/0001_foundation.sql` (`party` table) | New features: `0002_<name>.sql`, `0003_...`. DECIMAL for money/qty (non-STRICT table), CHECKs, indexes, `sync_state`, `version` for masters |
| Connection + transaction | `src/stockflow/infrastructure/db/connection.py` | `connect()` sets pragmas; `with transaction(conn):` = BEGIN IMMEDIATE / COMMIT / ROLLBACK |
| Money | `src/stockflow/domain/money.py` | `to_decimal()` refuses float |
| Errors | `src/stockflow/domain/errors.py` | `ValidationError(field, msg)`, `PermissionDenied` |
| Service | `src/stockflow/services/party_service.py` | `PartyService.create/update/list_page`; `apply_server_result` |
| Outbox + audit | `src/stockflow/sync/outbox.py` | `enqueue(...)`, `audit(...)`, `rebase_pending(...)` |
| Sync engine | `src/stockflow/sync/engine.py` | Order per record, backoff, duplicate/conflict/rejected handling; pure Python |
| Sync worker | `src/stockflow/sync/worker.py` | QThread worker; register appliers in `APPLIERS` |
| Server adapter | `src/stockflow/infrastructure/supabase_gateway.py` | Publishable key only; maps errors to TransientError / AuthRequired / rejected |
| Server schema + RPC | `supabase/migrations/20261217000000_foundation.sql` (`party`, `sf_upsert_party`, `sf_pull_parties`) | RLS, `role_permission`, `private.has_perm`, `applied_doc` |
| Server tests | `supabase/tests/rpc_test.sql` | Allowed + denied + duplicate + conflict + RLS |
| Screen | `src/stockflow/ui/pages/parties.py` | `RowsModel` (fetch more) + form; Save disabled while saving |
| Navigation | `src/stockflow/ui/main_window.py` , `src/stockflow/domain/menu.py` (`MENU`) | PRD v3 Part 3 §3.1 menu tree (10 modules), one page per sub-menu key; switch-owned entries hidden when the switch is off |
| Column visibility | `src/stockflow/ui/columns.py` (`TAG_FLAGS`), setting `cost_fields` in `src/stockflow/domain/settings.py` | Today's role-flag hiding; becomes one input to Field Visibility (PRD Part 4 §4.2) |
| Posting helpers | `src/stockflow/services/posting.py`, `src/stockflow/services/books.py` | Core writes all books; screens never post directly (PRD Part 4 §4.3) |
| Tests | `tests/test_offline_sync.py`, `tests/test_ui_smoke.py`, `tests/test_database.py` | Fake server mirrors the RPC contract |

## RPC contract (all write RPCs)

Input: `{"payload": {...document..., "client_doc_id": "<uuid>", "base_version": <int for masters>}}`

Output (JSON):

| status | Meaning | Client action |
| --- | --- | --- |
| `applied` | Saved now; returns server ids/numbers/version | Mark outbox done; update local row |
| `duplicate` | Same `client_doc_id` seen before; returns the stored result | Same as applied |
| `conflict` | Master changed elsewhere (stale `base_version`) | Park; show in Sync Conflicts; later edits of that record wait |
| `rejected` | Permission or business rule refused it (reason text) | Park with reason; never retried automatically (SYNC-07, SYNC-08) |
| network error / timeout / 5xx | Unknown outcome | Retry later with the same `client_doc_id` |
