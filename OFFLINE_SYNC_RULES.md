# StockFlow Offline and Sync Rules

## Status of these rules

The PRD v2 does **not** specify offline operation. The original project brief describes a Tkinter app that talks to Supabase directly (online only). The owner chose local-first operation with SQLite and a sync queue (`docs/adr/ADR-0001-stack-and-architecture.md`, 17 Dec 2026). These rules are therefore **engineering rules**: they must protect every business rule in the PRD and must not change business behaviour. Where offline operation forces a business-visible choice, the choice is listed as an EQ item in `OPEN_QUESTIONS.md` and stays open.

## 1. Architecture

```
UI (PySide6 Qt Widgets, ADR-0001)
  └─ services (posting, validation, permissions)  ── pure Python, no UI imports
       └─ repositories
            ├─ local SQLite (replica + outbox + image queue)   ← every Save lands here first
            └─ sync worker (background) ──HTTPS──► Supabase (PostgreSQL RPC + Storage)  ← authority
```

- **Supabase PostgreSQL is the system of record.** The local SQLite file is a replica plus a durable outbox.
- A Save commits locally in one SQLite transaction, then the sync worker uploads it. The user never waits for the network.

## 2. Rules

| ID | Rule |
| --- | --- |
| SYNC-01 | Every document (header, lines, movements, ledger lines, cash lines, allocations, gatepass, audit entry) is written to SQLite **and** an outbox row is written **in the same SQLite transaction**. If either fails, both roll back. |
| SYNC-02 | SQLite runs with `journal_mode=WAL`, `synchronous=FULL` for the outbox database (or `NORMAL` only if a power-loss test proves no committed outbox row is lost), `foreign_keys=ON`, `busy_timeout` ≥ 5000 ms. Durability is verified by a kill-the-process test (QA). |
| SYNC-03 | Each document has a client-generated UUID (`client_doc_id`) created when the form opens. It is the idempotency key end to end: the server has a UNIQUE constraint on it and the upload RPC returns the existing result when the key is already present. |
| SYNC-04 | Uploads call one server RPC per document (e.g. `post_bora_entry(payload)`), which validates, checks permissions and writes everything in one PostgreSQL transaction. Never upload a document as several independent table inserts. |
| SYNC-05 | Outbox rows are processed in creation order per dependency chain (a Sizing Input must reach the server before the Sizing Output that references it). A failed upload blocks only its dependants, not unrelated documents. |
| SYNC-06 | An outbox row is deleted or marked done **only after** the server confirms commit (RPC returned the server id/number). A timeout is treated as "unknown": retry with the same key (SYNC-03 makes it safe). |
| SYNC-07 | Retries use exponential backoff with jitter and a cap (e.g. 5 s → 10 min). Network errors and HTTP 5xx/429 retry; validation errors (4xx business rejection) do **not** retry; they go to the conflict inbox. |
| SYNC-08 | Nothing local is ever discarded automatically. Rejected documents move to a **Sync Conflicts** list visible to the Owner with the server's reason; the Owner resolves by editing (reversal + new) or cancelling, both audited. |
| SYNC-09 | Business transactions are append-only events, so they are never merged field by field. Conflicts are detected by server validation: same than sold twice, same beam loaded twice, second production row for loom/date/shift, stock going negative, lot number reused, credit limit now exceeded, locked month, permission revoked. |
| SYNC-10 | Masters (parties, qualities, looms, employees, accounts, settings) use row versioning (`version` integer or `updated_at` from the server). An update with a stale version is rejected and shown for manual merge; **no last-write-wins for credit limits, rates or permissions**. |
| SYNC-11 | Pull sync downloads server changes since the last cursor (server-assigned monotonically increasing change id, not client clocks) and applies them in one SQLite transaction per batch. |
| SYNC-12 | The server re-checks permissions, negative stock, uniqueness, credit limits and month locks for every uploaded document. Local checks are advisory for these cross-device rules. |
| SYNC-13 | Document numbers that appear on paper (invoice, gatepass, than label) must never change after printing. Each PC may have a device code in its series (EQ-02, flexible option). |
| SYNC-14 | Images (bill photos, receipts) are processed offline: EXIF rotate, shrink to max side 1600 px, WebP quality 80 (ADR-0001; the older brief used JPEG), saved to a local content-addressed file, and queued in a separate image queue that references the document's `client_doc_id`. The document never waits for the image. |
| SYNC-15 | Image upload path uses the server document id and is idempotent (`upsert` on a deterministic path, or check-then-upload by content hash). The local file is deleted only after the storage upload **and** the DB path update are confirmed. |
| SYNC-16 | The UI shows sync state: pending count, last successful sync time, failed count, conflicts count. A document shows "Not yet synced" until confirmed. |
| SYNC-17 | Upgrades, restores and migrations must not run while the outbox has unsent rows unless a verified backup of the SQLite file was taken first (release skill). |
| SYNC-18 | Clocks: the server time is authoritative for ordering and audit `received_at`; the client keeps its own `created_at_local` for display. Business dates (entry Date) are user-chosen and are never replaced by server time. |
| SYNC-19 | Offline credit-limit checks use the last synced balance plus local unsynced documents; a Settings switch decides how a risky sale is handled offline, and the server re-checks (EQ-05, flexible option). |
| SYNC-20 | Offline login works for a user who has signed in online on that PC, for a Settings number of days (default 3), using a salted slow-hash verifier in the OS keyring (EQ-06, ADR-0002). A PC that is online removes a deactivated user's verifier. No first-time login offline; never store a password in plain text. Local data protection is EQ-07. |
| SYNC-21 | A `duplicate` answer carries `original_status`. The entry counts as saved only if that is `applied`; a refused entry stays in Sync Conflicts (ADR-0002). |
| SYNC-22 | Each outbox row records its author and uploads only under that author's session. If the author is inactive or not permitted, it waits for the Owner to approve (both names audited) or cancel (ADR-0002). |
| SYNC-23 | PC duties: each kind of document may be assigned to one PC. Setting: off, while offline only (default), or always (ADR-0002, EQ-03). |
| SYNC-24 | A refused document leaves local stock and money totals until resolved, and documents that depend on it wait (ADR-0002). |
| SYNC-25 | A likely repeat that the server cannot refuse (same supplier bill, payment, expense or roll) shows a possible-duplicate warning (ADR-0002). |

## 3. Failure cases that must be handled

| Case | Required behaviour |
| --- | --- |
| App killed or power cut during Save | Either the whole document and its outbox row exist after restart, or nothing does. |
| Power cut after server commit, before local "done" mark | On restart the row is resent; server returns the existing result (SYNC-03). No duplicate. |
| Server rejects a document | Row moves to Sync Conflicts with reason; local data stays; dependants wait. |
| Supabase down for a day | Work continues locally; queue grows; UI shows pending count; no data loss. |
| Disk full | Save fails with a clear message before any partial write; outbox unchanged. |
| Token expired during sync | Sync pauses and asks for login; queue preserved. |
| Image file missing at upload | Image row marked failed with reason; document stays synced; Owner sees it. |
