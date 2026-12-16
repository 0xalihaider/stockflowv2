# Sync Protocol

## Push loop (background worker, never the UI thread)

```
loop:
  if no session or token expired → state paused('auth'); emit status; wait for login
  row = next outbox row where state in (pending) and next_attempt_at <= now
        and (depends_on is null or depends_on is done)
        order by id
  if none → pull(); sleep(poll interval or until woken by a new local save)
  mark row sending (local commit)
  try:
     result = rpc(f"post_{row.doc_type}", payload)       # idempotent on client_doc_id
     in one local transaction: row.state = done, server_id, server_doc_no;
                               update local document with server id/number
  except NetworkError | Timeout | HTTP 5xx | 429:
     row.state = pending; attempts += 1; next_attempt_at = now + backoff(attempts)
  except BusinessReject (message starts 'BLOCK:') | PermissionDenied:
     row.state = rejected; insert sync_conflicts(reason); dependants stay pending (blocked)
  except AuthExpired:
     row.state = pending; pause('auth')
```

Backoff: `min(cap, base × 2^attempts) × random(0.5, 1.5)`, base 5 s, cap 10 min. Reset on success.

A row stuck in `sending` at startup (crash mid-request) goes back to `pending`; the idempotency key makes the resend safe.

## Server RPC contract

| Aspect | Rule |
| --- | --- |
| Input | full document payload incl. `client_doc_id`, business date, lines, user's confirmation of warnings |
| Idempotent | `ON CONFLICT (client_doc_id)` returns the existing result |
| Validation | same blocks as local + cross-device checks (stock, uniqueness, credit, month lock, permission) |
| Output | server id, doc no, warnings, derived balances |
| Errors | `BLOCK: <reason>` for business rejections; standard errors otherwise |

## Pull

- `GET changes since cursor` via an RPC/view returning rows with a server-assigned `change_id` (bigserial) and table name.
- Apply in one local transaction per batch; update `pull_cursor` in the same transaction.
- Local unsynced documents are never overwritten by pulled data; pulled masters with a higher version replace local copies unless the local copy has an unsynced edit (then → conflict for the Owner).
- Permissions and settings are pulled first; they decide what the next pushes may do.

## Image upload

1. Pick file → Pillow: `ImageOps.exif_transpose`, convert RGB, `thumbnail((1600, 1600))`, WebP quality 80 (ADR-0001) on a worker thread.
2. Save to `data/images/<sha256>.jpg`; insert `image_queue` row in the same transaction as the document (or as a later edit).
3. After the owning document is `done`: upload to the private `receipts` bucket at a deterministic path (`<doc_type>/<server_id>.jpg`) with upsert → state `uploaded`.
4. Call an RPC to set the document's `receipt_path` → state `linked`.
5. Delete the local file only when `linked` (or keep a cache with a size limit).

## Status for the UI

Emit counts: pending, sending, rejected (conflicts), images pending, last success time, paused reason. Show in the status bar; red badge when conflicts > 0.
