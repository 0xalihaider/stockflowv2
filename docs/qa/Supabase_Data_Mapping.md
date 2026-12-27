# Local to Supabase mapping

Date: 28-12-2026.

## What was checked where

| Check | Where | Status |
|---|---|---|
| Sign-in, profile, every download stream | Development project `xqvibjgktenrahmcjfma`, installed app | **Supabase Verified** |
| Downloaded data: 22 documents, 31 stock lines, all synced; Integrity Check "The books agree" | Copy of that download | Local Database Verified |
| Tables, policies, functions, triggers | Local PostgreSQL built from `supabase/migrations` | Source Code Verified |
| Uploads to the development project | Not done | Not Tested |
| Dashboard, CLI inspection of the live schema, policies, buckets, deployed functions | CLI not logged in | **Not Tested** |

Dashboard: https://supabase.com/dashboard/project/xqvibjgktenrahmcjfma. The CLI runs with `npx supabase@latest`
(3.8.0); to finish this part run `npx supabase login` and approve in the browser. `docs/plan/STATUS.md` says
migrations up to 20270192 are applied there; 20270193 to 20270195 are not (not re-checked).

## Server structure (from migrations)

41 tables (39 in `public`, all with RLS; 2 in `private`), 58 policies, all of them `SELECT` only (writes go through
functions), 68 public and 247 private functions, append-only and month-lock triggers on the book tables, private
Storage bucket for attachments, Edge Functions `admin-users` and `name-sign-in`.

## Mapping

| Local | Server | Upload | Download |
|---|---|---|---|
| `document` (every entry type) | `document` | `sf_save_document` (`sf_approve_entry`, `sf_decide_approval`) | `sf_pull_documents` |
| `stock_movement`, `ledger_line`, `cash_line`, `worker_line` | same names | made by the server from the document | `sf_pull_stock_movements`, `_ledger_lines`, `_cash_lines`, `_worker_lines` |
| `bill`, `bill_allocation`, `bill_void`, `gatepass`, `gatepass_event`, `month_lock` | same | made by the server | `sf_pull_*` |
| `party`, `account`, `design`, `employee`, `expense_head`, `list_item`, `loom`, `packing_spec`, `process_type`, `quality`, `rate_card` | same | `sf_upsert_*` | `sf_pull_*` |
| `employee_pay` | `employee_pay` | with the employee | `sf_pull_employee_pays` |
| `setting`, `feature_switch`, `field_rule`, `field_help` | same | `sf_upsert_setting`, `sf_set_*` | `sf_pull_*` |
| attachments folder and queue | Storage bucket, `sf_attach` | upload queue | on demand |
| `outbox`, `sync_cursor`, `server_copy`, `confirmed_line`, `app_setting` | none | local only | none |
| `audit_log` | `audit_log` | the server writes its own | not downloaded (`sf_audit_log` reads it online) |

## Identifiers

- Masters and documents: the PC makes a random UUID; the server keeps it. No temporary IDs to remap.
- Book lines: derived from the save's id, the book and the line number, so PC and server get the **same id**. Lines
  the server computes differently either keep the id with other figures or are missing on one side (SYNC-02/03).
- Every upload: `client_doc_id`; the server records it and answers `duplicate` to a resend.
- Ordering: server `change_id`, taken in commit order; client clocks are not used.
- Entry numbers: per PC, with the PC code from Settings. Without a code two offline PCs can make the same number; the
  server refuses the second.
- Versions: `base_version` against the server's `version`; a stale edit is `conflict`.

## What is not on the other side now

- Your earlier local database: empty, nothing waiting.
- Test folder of the installed app: 22 documents, all from the server; outbox empty.
- Rig data: throwaway.
