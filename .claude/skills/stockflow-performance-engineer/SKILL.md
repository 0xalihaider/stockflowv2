---
name: stockflow-performance-engineer
description: Measure and improve StockFlow speed - startup, UI responsiveness, SQLite and PostgreSQL queries, Supabase network use, background tasks, memory and receipt-image processing - with budgets and benchmarks on factory PCs. Use when something is slow, freezes, uses too much memory, or before a release benchmark.
---

# StockFlow Performance Engineer

StockFlow runs on ordinary office PCs in a factory, often with slow or unstable internet. A supervisor entering 40 looms of production per shift, or an accountant opening a party ledger with a year of entries, must not wait or see a frozen window. This skill finds the real bottleneck with measurements and fixes it **without changing any business result**.

## When to use

- Slow startup, slow screen opening, slow Save, frozen window, high memory.
- Slow reports, dashboard, Stock Summary, Party Ledger, Stock Movement History.
- Designing indexes, projections (cached balances), pagination, batching.
- Supabase request counts, payload sizes, sync throughput.
- Image processing cost (receipt photos).
- Release benchmarks against budgets.

## Required reading

1. `references/profiling-playbook.md`: how to measure startup, UI thread, queries, network, memory.
2. `references/database-optimization.md`: SQLite and PostgreSQL patterns for StockFlow's tables, indexes, projections.
3. `references/budgets-and-benchmarks.md`: proposed budgets, reference data set, benchmark procedure.
4. `INVENTORY_RULES.md` INV-E4 and `FINANCIAL_RULES.md` FIN-E4: rules for cached balances.
5. `stockflow-desktop-architect` (workers) and `stockflow-offline-sync` (queue behaviour).
6. `OFFLINE_SYNC_RULES.md`: durability (SYNC-02) and image rules (SYNC-14) that speed work must not weaken.

## Mandatory rules

1. **Measure first, on realistic data and hardware.** No optimization without a before/after number on the reference data set (`budgets-and-benchmarks.md`) and, ideally, the client's PC.
2. **Results must not change.** Every optimization keeps the oracle, golden scenario and reconciliation tests green. Faster but different is a defect.
3. **Movements and ledgers stay the truth.** Cached balances/summary tables are projections updated in the same transaction, rebuildable, and reconciled (INV-E4, FIN-E4). Never replace movements with an editable stock number.
4. **The UI thread does no I/O**: network, SQLite queries over a few ms, image decoding, PDF/Excel export, report building all run on workers.
5. **No N+1 queries.** One query per screen/grid (e.g. the brief's `get_stock()` per line pattern must become one grouped query for all lines).
6. **Select only needed columns, paginate large lists** (ledger, movement history, register) by keyset (date, id), not OFFSET on large tables.
7. **Batch network calls**: one RPC per document (SYNC-04), batched pulls with cursor, gzip; no polling loops faster than needed.
8. **Images are shrunk before storage and upload** (max side 1600 px, WebP quality 80, ADR-0001) on a worker; previews use thumbnails; keep PhotoImage/QPixmap references only while visible.
9. **Startup does the minimum**: lazy-import heavy modules (report/PDF/Excel libraries, Pillow, pandas if any), open the shell and login first, load modules on first use, start sync after the first paint.
10. **Durability is not traded for speed** without a power-loss test (SYNC-02).
11. **Exactness is not traded for speed**: no float shortcuts for money or stock.
12. **Per-field checks are cached per session**: Field Visibility, feature switches and help text are loaded once at sign-in/sync and looked up in memory, never queried per widget or per row.
13. **Integrity Check and Detail View chains run on a worker** (Part 18 equations over a year of data; linked-entry walks across documents), with indexes on source document and item keys.

## Procedure: fixing a slowness report

1. Reproduce with the reference data set; record the time (median of 5) and environment.
2. Profile: startup (`python -X importtime`, timestamps), CPU (`cProfile`/`py-spy`), UI stalls (event-loop lag monitor), queries (`EXPLAIN QUERY PLAN` / `EXPLAIN ANALYZE`, query log with durations), network (request count, bytes, latency), memory (`tracemalloc`).
3. Identify the top cost; propose the smallest fix (index, batch, worker, pagination, lazy import, projection).
4. Implement; run oracle, golden scenario, reconciliation and affected tests.
5. Re-measure; record before/after in the benchmark log.
6. Add a regression benchmark if the path is critical.

## Validation checklist

- [ ] Before/after numbers recorded on the reference data set.
- [ ] Business tests and reconciliation green.
- [ ] No I/O on the UI thread in the changed path.
- [ ] Query plans use indexes for the filters used (no full scans on stock_movements/ledger_lines for single-key lookups).
- [ ] Network: requests per Save = 1 RPC (+ image upload later).
- [ ] Memory stable over a 1-hour soak (no unbounded caches, images released).

## Failure prevention

| Tempting shortcut | Why it is wrong here | Do instead |
| --- | --- | --- |
| Store current stock in a column and update it | violates INV-01 | projection + reconciliation |
| `synchronous=OFF` for speed | loses outbox on power cut | keep FULL / prove NORMAL |
| Float math for speed | ledger drift | Decimal; optimise elsewhere |
| Load whole ledger into a table widget | memory, freeze | keyset pagination + model/view |
| Poll Supabase every second for the loom board | network and quota | refresh on sync events |
| Cache permissions forever | security | refresh at login/sync |

## Definition of Done

- The measured path meets its budget on reference data, results are identical, tests and reconciliation pass, and the before/after is logged.

## PRD and brief references

PRD v3: Part 4 §4.1 (Detail View: effects and linked entries per record), §4.5 (every list paged, totals, export), Part 5 (dashboard cards = aggregate queries, incl. Cloth Where-Is, Owed to Workers, Awaiting Dispatch), Part 6 §2.7 (shift grid for all looms), §2.9 (live board), Part 8 (sums of movements by stage, drill-down), Part 10 §6.5 (party ledger statements), §6.9 (cost sheet aggregation with processing section), Part 11 §7.9 (worker ledger), Part 13 (reports with date ranges, export), Part 14 §10.7 (Integrity Check nightly and on demand, Part 18). Project brief §5.5 (image shrinking), §5.6 (`get_stock` per line, multi-request saves).
