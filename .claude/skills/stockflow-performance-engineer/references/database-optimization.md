# Database Optimization

## Index candidates (validate with query plans on real data)

| Table | Index | Serves |
| --- | --- | --- |
| stock_movements | (place, lot_id) ; (place, beam_id) ; (than_id) ; (owner_id, place) | lot/beam/than balances, Stock Summary by owner |
| stock_movements | (source_type, source_id) | drill-down, cancel/reversal |
| stock_movements | (movement_date, id) | Stock Movement History keyset paging |
| ledger_lines | (party_id, entry_date, id) | Party Ledger, party balance |
| cash_lines | (account_id, entry_date, id) | Cash and Bank Book |
| allocations | (bill_id) ; (payment_id) | bill Paid, payment detail |
| bills / invoices | (party_id, status, due_date) | Payables/Receivables, Due This Week, aging |
| production | UNIQUE (loom_id, prod_date, shift) | BR-27 block + monthly sums |
| production | (prod_date) ; (weaver_id, prod_date) ; (beam_id) | Meters This Month, wages, beam meters left |
| thans | (status, quality_id, grade, owner_id) | Sales Invoice than picker, Grey Cloth Stock |
| documents | UNIQUE (client_doc_id) | idempotency |
| audit_log | (doc_type, doc_id) ; (created_at) | history |

## Projections (cached balances)

When summing movements becomes too slow at scale:

```sql
create table lot_balances (lot_id bigint, place text, owner_id bigint, qty numeric not null, primary key (lot_id, place));
-- updated inside each posting function, same transaction:
insert into lot_balances(lot_id, place, owner_id, qty) values ($1, $2, $3, $4)
on conflict (lot_id, place) do update set qty = lot_balances.qty + excluded.qty;
```

Rules: same transaction as the movement; never written by clients; nightly reconciliation compares projection vs `sum(movements)`; a rebuild script exists. The same applies to party_balances and account_balances.

## SQLite settings

`journal_mode=WAL` (readers don't block the writer), `synchronous=FULL` for outbox safety (SYNC-02), `temp_store=MEMORY`, `cache_size=-20000` (~20 MB), `mmap_size` moderate, `PRAGMA optimize` on close, `ANALYZE` after large imports. Use prepared statements (parameters, not string formatting) and `executemany` for batches.

## PostgreSQL / Supabase

- Posting functions avoid row-by-row loops where a set-based insert works (`insert … select from jsonb_to_recordset`).
- Dashboard: one RPC returning all cards, computed from projections.
- Reports: date-range filters on indexed columns; heavy reports as RPCs returning aggregated rows; export generated client-side from paged results.
- RLS helper functions are `stable` and cheap; avoid per-row subqueries that scan role tables (cache role id per statement via `current_role_id()`).
- PostgREST: select explicit columns; use `range` headers / keyset for pages.

## Pull sync

Batch size 500–2,000 rows per page, applied in one SQLite transaction per page; indexes created after bulk initial load for first-time sync.
