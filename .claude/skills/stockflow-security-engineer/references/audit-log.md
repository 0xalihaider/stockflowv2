# Audit Log

Source: PRD v3 Part 14 §10.6 and every "Audit Log" line in After Submit lists.

## Columns (PRD)

Date and Time · User · Action (Created, Edited, Cancelled, Approved, Rejected, Login, Failed login, Permission change, Field visibility change, Feature switch, Help text change, Viewed sensitive) · Module, Entry · Old → New · Reason. Read-only for everyone; never edited or deleted. "Viewed sensitive" is written only for screens marked sensitive (salary sheets, cost sheet) when the setting is on (Part 4 §4.1).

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
5. Edits store both versions (PRD Part 4 §4.6); with versioned documents, store the version numbers and the field diff.
6. Offline actions are audited locally and uploaded with the document; the server copy is the record.
