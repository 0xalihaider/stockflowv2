# Layering and Workers

## Target structure (PRD v3 Part 3 §3.3 is "suggested"; built layout per ADR-0001 / ADR-0003)

```
stockflow/
├── main.py                  # app start, login, shell window
├── core/                    # config (platformdirs), logging, auth session, permissions cache,
│                            # numbering, decimal helpers, audit client, worker utilities
├── domain/                  # pure formulas and rules (F-01..F-50), no I/O, no UI
├── repositories/            # local SQLite + remote Supabase access; outbox; image queue
├── sync/                    # background sync worker (offline-sync skill)
├── <module>/                # dashboard, operations, processing, inventory, sales, finance, payroll, masters, reports, admin
│   ├── <screen>_service.py  # use-cases: load, recalculate, submit, edit, cancel
│   └── <screen>_view.py     # Tk Frame or Qt QWidget
└── sql/                     # numbered migrations (server) ; local migrations in repositories/migrations
```

## Contracts

```python
@dataclass(frozen=True)
class SubmitResult:
    ok: bool
    doc_no: str | None
    blocks: list[str]          # stop the save
    warnings: list[str]        # need explicit confirmation
    sync_state: str            # 'local', 'synced'

class BoraEntryService:
    def load_form_data(self) -> BoraFormData: ...
    def recalculate(self, draft: BoraDraft) -> BoraTotals: ...          # pure, Decimal
    def submit(self, draft: BoraDraft, confirmed: set[str]) -> SubmitResult: ...
```

Services receive repositories by constructor (dependency injection) so tests use an in-memory SQLite.

## Qt worker pattern (PySide6)

```python
class Task(QRunnable):
    def __init__(self, fn, *args):
        super().__init__(); self.fn, self.args = fn, args
        self.signals = TaskSignals()          # QObject with finished(object), failed(str)
    def run(self):
        try:
            self.signals.finished.emit(self.fn(*self.args))
        except Exception as e:
            self.signals.failed.emit(str(e))

task = Task(service.submit, draft, confirmed)
task.signals.finished.connect(self.on_saved)     # delivered on the UI thread (queued connection)
QThreadPool.globalInstance().start(task)
```

Keep a reference to long-running QObjects; never touch widgets in `run()`.

## Tk worker pattern (if Tkinter is kept)

```python
results = queue.Queue()
def worker():
    try: results.put(("ok", service.submit(draft, confirmed)))
    except Exception as e: results.put(("err", str(e)))
threading.Thread(target=worker, daemon=True).start()

def poll():
    try: kind, value = results.get_nowait()
    except queue.Empty: return self.after(50, poll)
    self.on_result(kind, value)
self.after(50, poll)
```

## Database access rules

- SQLite connection per thread; writes serialized through one writer.
- No queries in loops over rows; fetch per screen in one query (performance skill).
- Supabase calls only from repositories, only on workers.
