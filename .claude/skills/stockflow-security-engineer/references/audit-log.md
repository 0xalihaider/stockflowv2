# Audit Log

Source: PRD Part 12 §9.3 and every "Audit Log" line in After Submit lists.

## Columns (PRD)

Date and Time · User · Action (Created / Edited / Cancelled / Approved override / Login / Failed login / Permission change) · Module, Entry · Old Value → New Value (edits) · Reason (required for edits, cancels, overrides, adjustments).

## Engineering additions (do not change PRD meaning)

| Column | Why |
| --- | --- |
| `id bigserial` | order |
| `server_received_at timestamptz default now()` | authoritative time (SYNC-18) |
| `client_created_at` | when the user did it offline |
| `device_id` | which PC |
| `doc_type, doc_id, version` | link to the entry and its version |
| `prev_hash, row_hash` (optional) | tamper evidence: hash chain of rows |

## Rules

1. Written only by posting/edit/cancel/admin functions and auth hooks, inside the same transaction as the change.
2. `revoke update, delete, truncate on audit_log from authenticated, anon;` and a trigger that raises on UPDATE/DELETE for every role. Migrations never modify or delete audit rows (release skill rule 7).
3. Select policy: Owner and Accountant (per table: Admin: Audit Log V for Owner and Accountant).
4. Never store passwords, tokens or full salary payloads; store changed field names and values that the PRD requires (old → new).
5. Edits store both versions (PRD §9.2); with versioned documents, store the version numbers and the field diff.
6. Offline actions are audited locally and uploaded with the document; the server copy is the record.
