# 04. Offline-first architecture and synchronisation

Goal: the app works fully without internet (100 % offline) and, when online, every device converges with the server (100 % online), without losing or duplicating work.

## 1. Principles [REC]

1. The local SQLite database is the user's working copy; the server (Supabase Postgres) is the shared source of truth and final validator.
2. **Commands, not row diffs.** For an ERP, sync business operations ("post GRN X with lines", "cancel invoice Y", "edit draft Z") rather than raw table rows. Posted documents are immutable, so most operations are inserts and conflicts are rare.
3. **Transactional outbox**: the business change and its outbox message are written in the same local transaction; a separate relay sends them [DOC D24].
4. **Idempotent server apply** keyed by `op_id`; at-least-once delivery + idempotency = effectively once [DOC D24, D25].
5. Pull (server → device) is incremental by a server-assigned monotonic cursor (e.g. `updated_seq` or `updated_at, id`), never "download everything".

## 2. Local tables

```
outbox(seq PK autoinc, op_id UUID UNIQUE, entity, entity_id, kind, payload JSON, base_version,
       status pending|in_flight|done|conflict|rejected|blocked, attempts, next_attempt_at, last_error, created_at)
sync_cursor(table_name PK, last_seq)            -- pull position per table
conflict(id, entity, entity_id, local_payload, server_payload, detected_at, resolved_by, resolution)
file_queue(...)                                  -- see 06
```
Every synced row: `sync_state` local|pending|synced|conflict|rejected, `version`, `server_version`.

## 3. Sync loop (background QThread worker)

```
on timer (with jitter) or connectivity change or user "Sync now":
  if not authenticated or token refresh fails: stop, show "offline / sign in"
  PUSH: for op in outbox where status=pending order by seq:
          if a previous op of the same entity is conflict/rejected: mark blocked; continue
          send op (timeout) -> server.apply(op) [idempotent by op_id]
          network error/5xx: attempts+1, next_attempt_at = now + backoff(attempts); stop push
          applied:  in ONE local tx: op.done; row.server_version = v; row.sync_state = synced if no pending ops
          conflict: in ONE local tx: op.conflict; row.sync_state = conflict; insert conflict record; block later ops of entity
          rejected (4xx validation/permission): op.rejected with reason; row flagged; notify user
  PULL: for each table: fetch rows with seq > cursor (page size N) -> upsert locally unless the local row has pending ops
          (then record conflict) -> advance cursor in the same local tx as the upserts
  emit progress signals (ops sent / remaining, last success time)
```
Backoff: exponential with cap and jitter; retry only transient errors; retries at one layer only [DOC D25]. Example: delay = min(300 s, 2^attempts s) × random(0.5–1.0).

## 4. Transaction boundaries

| Step | Boundary |
| --- | --- |
| User saves | Local tx: business rows + ledgers + outbox row (commit or nothing) |
| Server apply | Server tx: validate + write + record op_id result (commit or nothing) |
| Mark done | Separate local tx after the response |
| Pull page | Local tx: upserts + cursor advance |
Between steps anything may crash; every step is safe to repeat.

## 5. The eight required situations (all modelled and asserted in `scripts/outbox_sync_demo.py`)

| # | Situation | What happens |
| --- | --- | --- |
| 1 | Create offline | Row saved with `sync_state=pending` and an outbox op in one tx; UI shows "not yet synced" badge |
| 2 | Edit offline | New op with `base_version` = last server version the edit was made on; ops stay ordered by `seq`; for drafts you may coalesce ops, never for posted documents |
| 3 | Internet returns | Connectivity signal or timer starts the loop; push in order, then pull |
| 4 | Sync fails midway | Ops not acknowledged stay pending; attempts/backoff recorded; nothing lost; next run continues from the first pending op |
| 5 | App closes during sync | If the server committed but the client did not mark done, the replay hits the server's op_id record and returns the same result; client marks done |
| 6 | Same record submitted twice | Unique op_id on server (and UNIQUE natural keys such as document number) → one row |
| 7 | Two users modify the same record | Optimistic concurrency: server applies only if `version = base_version`; the later writer receives `conflict` with server state; resolution per entity type (below) |
| 8 | Server rejects a change | Op parked as `rejected` with the reason (permission, validation, period locked); record flagged; user can fix and resubmit as a new op, or discard (which reverts the local change from server state) |

## 6. Conflict resolution policies [REC]

| Data | Policy |
| --- | --- |
| Posted documents (GRN, invoice, payment, production) | No edits; only create and cancel ops. Cancel of an already-cancelled doc = no-op. Conflicts are business errors (e.g. stock went negative server-side) → rejected with reason |
| Drafts | Last-writer-wins is acceptable if only the author edits; otherwise manual merge screen |
| Masters (items, parties) | Field-level merge when different fields changed; same field → manual |
| Stock availability | Server re-checks stock with all devices' movements; if it would go negative, reject or accept with negative flag per policy; local UI warns using local (possibly stale) stock |
| Document numbers | Per-device series, or server assigns final number on apply and returns it |

## 7. Server-side validation

The server must re-run permission (RLS) and business validations (period lock, credit limit, stock) because devices are untrusted and stale. Implement business posting as a Postgres function (RPC) running in one transaction, inserting the op_id record in the same transaction. [REC]

## 8. Local data retention

Keep all masters and open documents; keep posted history for N months locally (configurable) and fetch older data on demand; never purge rows that have pending ops; purge `done` outbox rows after N days (keep for audit if required).

## 9. Sequence (offline create, later sync)

```
User   UI     Service      SQLite(local)          SyncWorker         Server(RPC)
 |-save->|--post()-->|--BEGIN IMMEDIATE------->|                    |
 |       |           |  insert doc,ledgers     |                    |
 |       |           |  insert outbox(op_id)   |                    |
 |       |<--ok------|--COMMIT---------------->|                    |
 |   (badge: pending)                          |<--timer/online-----|
 |       |           |                         |--op(op_id)-------->| BEGIN; check op_id; validate;
 |       |           |                         |                    | write; store op_id result; COMMIT
 |       |           |                         |<--applied v=1------|
 |       |           |  BEGIN; op done; row synced; COMMIT          |
```
