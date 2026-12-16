# Profiling Playbook

## Startup

```bash
python -X importtime -m stockflow 2> importtime.log      # sort by cumulative; find heavy imports
python -m cProfile -o startup.prof -m stockflow --exit-after-first-paint
snakeviz startup.prof                                    # or: python -m pstats
```

Add timestamps: process start → config loaded → login window shown → shell shown → first screen interactive. Target heavy imports for lazy loading (report/PDF/Excel libs, Pillow, large Qt modules not needed at login).

## UI responsiveness

- **Event-loop lag monitor:** a timer every 50 ms records the actual interval; intervals > 100 ms are stalls. Log with the current action name.
  - Qt: `QTimer` + `time.perf_counter()`.
  - Tk: `after(50, tick)`.
- Run the slow-network test: add 500 ms latency (`tc qdisc add dev eth0 root netem delay 500ms` on Linux, clumsy on Windows); any stall means I/O on the UI thread.
- `py-spy dump --pid` during a freeze shows what the UI thread is doing.

## Queries

- SQLite: `EXPLAIN QUERY PLAN <query>`; log queries > 20 ms with `conn.set_trace_callback` + timing wrapper in the repository layer.
- PostgreSQL: `EXPLAIN (ANALYZE, BUFFERS)`; enable `pg_stat_statements` on staging; check top total time.

## Network (Supabase)

Count per user action: number of HTTP requests, bytes in/out, latency. Wrap the client in the repository layer with a counter. Targets: 1 RPC per Save; dashboard in 1–2 requests; list screens paginated.

## Memory

```python
import tracemalloc; tracemalloc.start(25)
# ... open/close the heavy screen 20 times ...
snapshot = tracemalloc.take_snapshot(); top = snapshot.statistics("lineno")[:20]
```

Watch images (PhotoImage/QPixmap kept in lists), unbounded caches, Treeview rows never deleted, signal connections never disconnected.

## Images

Time `exif_transpose` + `thumbnail` + WebP encode for a 12 MP phone photo on the reference PC; must run on a worker. Use `Image.draft()` for JPEG to decode at reduced size when only a thumbnail is needed.
