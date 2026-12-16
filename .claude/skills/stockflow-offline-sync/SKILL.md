---
name: stockflow-offline-sync
description: Local-first SQLite storage, durable outbox, retries, idempotent Supabase uploads, conflict handling and offline image sync for StockFlow. Use when designing or changing local storage, the sync worker, pull/push, conflict inbox, receipt-photo upload, or anything that must work without internet.
---

# StockFlow Offline Sync

A weaving factory in Pakistan loses power and internet regularly. StockFlow must keep recording yarn, production, gatepasses and payments locally and upload them later **without losing or duplicating anything**. Supabase PostgreSQL stays the authority; local SQLite is a replica plus a durable outbox.

## Important context

- The PRD does not specify offline behaviour. The owner chose local-first (ADR-0001: PySide6 + SQLite outbox + Supabase); the older project brief was online-only (Tkinter calling Supabase directly). The starter code implements the pattern in `src/stockflow/sync/` with tests in `tests/test_offline_sync.py`. Read `OFFLINE_SYNC_RULES.md` "Status" before proposing anything.
- **Inspect the existing code first.** Extend `src/stockflow/sync/engine.py`, `sync/outbox.py` and the server RPCs in `supabase/migrations/` rather than adding a second mechanism. When porting from the older app, find where it calls Supabase and move those calls behind services + outbox.
- Offline operation must not change business rules. Anything that would (numbering, multi-device stock checks, offline credit checks, offline login) is an EQ item and stays open.

## When to use

- Adding or changing local SQLite schema, the outbox, image queue, sync worker, pull cursor, conflict inbox or sync status UI.
- Converting a direct Supabase call into a local-first repository call.
- Investigating lost, stuck or duplicated records after a network or power failure.
- Designing server RPCs that receive uploaded documents.

## Required reading

1. `OFFLINE_SYNC_RULES.md` (SYNC-01..20 and the failure table).
2. `references/sqlite-local-store.md`: schema for outbox, image queue, sync state, conflicts; PRAGMAs; transaction pattern.
3. `references/sync-protocol.md`: push, pull, retry, backoff, dependency ordering, image upload.
4. `references/conflict-catalogue.md`: every StockFlow conflict, how the server detects it, how the Owner resolves it.
5. `stockflow-transaction-integrity` (posting is still atomic and idempotent) and `stockflow-security-engineer` (tokens, RLS at upload).

## Mandatory rules

1. **Local save is atomic with its outbox row** (SYNC-01). No document without an outbox row; no outbox row without its document.
2. **Durability is proven, not assumed** (SYNC-02): WAL + `synchronous=FULL` for the store holding the outbox unless a power-loss test proves `NORMAL` safe.
3. **Idempotency key end to end** (SYNC-03): `client_doc_id` generated once per document, unique on the server; re-upload returns the first result.
4. **One RPC per document** (SYNC-04); the server validates and posts in one transaction.
5. **Mark done only after confirmed commit** (SYNC-06). Timeouts are "unknown" and retried with the same key.
6. **Classify errors** (SYNC-07): network/5xx/429 → retry with backoff; `BLOCK:` business rejections and permission errors → conflict inbox, no retry; auth expiry → pause and ask for login.
7. **Never discard local data automatically** (SYNC-08). Rejected documents stay local and visible to the Owner.
8. **No field-level merge of transactions** (SYNC-09). Transactions are append-only events; conflicts are resolved by an audited edit/cancel.
9. **Masters use versions; no last-write-wins** for credit limits, rates, permissions, settings (SYNC-10).
10. **Server clock/sequence orders pulls** (SYNC-11, SYNC-18); business dates are never overwritten.
11. **Images are processed offline and queued separately** (SYNC-14, SYNC-15). A document never waits for its photo; a local photo is deleted only after storage upload and DB path update are both confirmed.
12. **Paper numbers never change after printing** (SYNC-13). Offline numbering is EQ-02: until it is decided, either restrict offline writing to one device or use online numbering.
13. **Do not sync or migrate over an unbacked-up outbox** (SYNC-17).

## Procedure: making a screen work offline

1. Map the screen's current Supabase calls (read and write).
2. Introduce or reuse a repository with the same method names; the service layer calls the repository, never Supabase.
3. Writes: build the payload with `client_doc_id`; call the local posting function (transaction-integrity pattern) which also writes the outbox row.
4. Reads: serve from SQLite; mark rows "Not yet synced" where applicable.
5. Server: make sure an idempotent RPC exists for this document type with the same validations as local posting plus cross-device checks (SYNC-12).
6. Add dependency metadata (e.g. Sizing Output depends on its Sizing Input's `client_doc_id`).
7. Add the document's conflict types to the conflict catalogue and the conflict inbox UI.
8. Images: route through the image queue.
9. Tests (QA skill): restart survival, network-drop at each step, duplicate upload, rejection to inbox, dependency blocking, pull of a server-side change.

## Procedure: diagnosing lost/duplicate data

1. Find the `client_doc_id`. Check local document table, outbox state, attempts and last error.
2. Check the server for the same key. Present → was it marked done locally? Absent → why not sent (dependency blocked, auth paused, rejected)?
3. Duplicate on server with different keys → the form regenerated the key (bug) or a user entered it twice (business duplicate check should have caught it).
4. Fix the cause; repair data only via audited edit/cancel.

## Validation checklist

- [ ] Force-kill during save: document + outbox both present or both absent.
- [ ] Force-kill after server commit, before local done: resend creates no duplicate.
- [ ] 24 h offline with 500+ documents: all upload in order; no loss.
- [ ] Rejected document appears in Sync Conflicts with server reason; dependants wait.
- [ ] Master edit with stale version is rejected, not overwritten.
- [ ] Offline photo uploads later and links to the right server document.
- [ ] Sync status shows pending, failed, conflicts and last sync time.

## Failure prevention

| Risk | Prevention |
| --- | --- |
| Outbox in a separate DB file from the data | keep them in the same SQLite file so one transaction covers both |
| UUID regenerated on retry | generate at form open, persist with the draft |
| Background thread sharing a SQLite connection with the UI thread | one connection per thread; writer serialized |
| Client clock wrong | ordering by server change id; client time only for display |
| Deleting a rejected document to "unstick" the queue | never; resolve in conflict inbox |
| Uploading lines as separate requests | one RPC per document |
| Huge photo blocking the queue | separate image queue, shrink first |

## Definition of Done

- The screen works with the network unplugged, survives restart, uploads exactly once when the network returns, sends rejections to the conflict inbox, never loses data, and every EQ decision it depends on is still listed as open or has a recorded answer.

## PRD and brief references

PRD Part 3 §3.4 (three books), Part 5–8 (documents that must sync), Part 12 §9.2–9.3 (permissions and audit, re-checked at sync), Part 13 (chain links that define dependencies). Project brief: `image_utils.py` (shrink to 1600 px, JPEG 80, EXIF transpose), private `receipts` bucket, "Level-up task" (move saves into PostgreSQL functions).
