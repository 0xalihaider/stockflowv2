# 07. Performance engineering

## Method [REC]
1. Reproduce with realistic data (production-size database copy, real images).
2. Measure: wall time with timestamps in logs; CPU profile; query timings.
3. Fix one thing; measure again; keep a benchmark in the repo so regressions show.
4. Verify on the slowest supported Windows machine with the **packaged build**.

## Targets (set per project; examples) [REC]
| Interaction | Target |
| --- | --- |
| Cold start to usable main window (packaged, SSD) | < 3 s |
| Screen switch (cached) | < 300 ms |
| First page of a large list | < 500 ms |
| Save of a document (local) | < 200 ms |
| GUI thread blocked | never > 100 ms (log any longer) |
| Sync of 100 queued ops on normal broadband | < 30 s |

## Symptom → cause → tools

| Symptom | Likely causes | Diagnose with | Fix |
| --- | --- | --- | --- |
| Slow startup | Onefile extraction each run (PyInstaller) [DOC D18]; heavy imports; DB migrations or full data load at start; network call before window shows | `python -X importtime`; timestamps; compare onedir vs onefile | onedir build; lazy imports; show window first, load in workers; no network on startup path |
| Slow navigation | Screens rebuilt each time; queries in constructors | timestamps, cProfile | Cache screens; load data async |
| Slow queries | Missing index, OFFSET pagination, N+1, summing ledgers | `EXPLAIN QUERY PLAN`; log queries > 100 ms | Composite indexes, keyset pagination, caches |
| UI freezes | I/O on GUI thread; big model resets; `resizeColumnsToContents` | Watchdog timer logging event-loop lag; py-spy dump of main thread | Workers; incremental model updates; fixed column widths |
| Memory growth | Unparented widgets, signal references, image caches unbounded | tracemalloc snapshots; object counts | Parent/cleanup; LRU caches |
| Excessive API calls / egress | Polling, full refreshes, select * | Request counter per minute; Supabase usage | Incremental pulls by cursor; column selection; cache [DOC D16] |
| Large images | Decoding full-size photos for lists | Timing | Thumbnails, scaled decode |
| Background bottleneck | One worker doing everything; writer contention | Queue length metrics | Separate sync/image queues; single writer with batching |

## Windows-specific
Antivirus scanning of many small files (onedir) or of onefile extraction to temp can slow start; sign executables and test with Defender enabled [REC]. Avoid installing into folders synced by OneDrive. Paths with non-ASCII user names must work (test). High-DPI scaling: test 100/125/150 %.

## Linux vs Windows
File locking semantics differ (POSIX close() drops SQLite locks of all connections in the process [DOC D7]); fonts and Qt platform plugins (xcb/wayland) must be bundled/available; case-sensitive paths.

## Tools
`cProfile` + snakeviz, `py-spy` (sampling, attach to running app), `tracemalloc`, `python -X importtime`, SQLite `EXPLAIN QUERY PLAN`, pytest-benchmark for regressions.
