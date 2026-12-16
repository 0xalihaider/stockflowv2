# 02. PySide6 professional development

## PySide6 vs Tkinter

| Aspect | PySide6 (Qt 6) | Tkinter |
| --- | --- | --- |
| Licence | LGPL-3.0 / GPL / commercial (PyPI metadata) [DOC D2]; LGPL needs dynamic linking and licence notices [REC: legal review] | Python stdlib (PSF licence) |
| Tables | Model/view (QTableView + QAbstractTableModel), sorting/filter proxies, delegates, lazy fetch [DOC D4] | ttk.Treeview; no model/view; large data handling is manual |
| Threads | QThread, QThreadPool, signals across threads (queued) [DOC D3] | Tk not thread-safe; use `after()` polling of queues |
| Look, DPI | Native styles, high-DPI support, QSS styling | Dated look; DPI handling varies |
| Size | Larger installs (Qt libraries) | Small |
| Learning | Larger API | Simple |
Recommendation: PySide6 for a multi-screen ERP with large grids [REC].

## Core concepts

- **Widgets**: QMainWindow, QDialog, QStackedWidget for navigation, QFormLayout for forms, QTableView for grids.
- **Qt Designer**: `.ui` files loaded with `QUiLoader` or compiled with `pyside6-uic`; keep logic out of `.ui`.
- **Signals and slots**: typed `Signal(...)`; connect in presenters; across threads the connection is queued and the slot runs in the receiver's thread [DOC D3].
- **Thread affinity**: a QObject lives in the thread that created it; widgets only in the main thread; `moveToThread()` changes affinity (not for objects with a parent); `deleteLater()` needs a running event loop in the owning thread [DOC D3].

## Model/view for ERP grids

```python
from decimal import Decimal
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

class RowsModel(QAbstractTableModel):
    def __init__(self, columns, fetch_page, page_size=200):
        super().__init__()
        self._cols, self._fetch_page, self._page = columns, fetch_page, page_size
        self._rows, self._exhausted = [], False

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._cols)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        value = self._rows[index.row()][index.column()]
        if role == Qt.DisplayRole:
            return f"{value:,.2f}" if isinstance(value, Decimal) else str(value)
        if role == Qt.TextAlignmentRole and isinstance(value, Decimal):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self._cols[section]
        return None

    # incremental loading (Qt "Fetch More" pattern) [DOC D4]
    def canFetchMore(self, parent=QModelIndex()):
        return not parent.isValid() and not self._exhausted

    def fetchMore(self, parent=QModelIndex()):
        batch = self._fetch_page(offset=len(self._rows), limit=self._page)  # fast keyset query
        if len(batch) < self._page:
            self._exhausted = True
        if batch:
            self.beginInsertRows(QModelIndex(), len(self._rows), len(self._rows) + len(batch) - 1)
            self._rows.extend(batch)
            self.endInsertRows()
```

Rules [REC]: `data()` must be cheap (no queries, no formatting of huge strings); pre-compute display values if needed. Replace whole data with `beginResetModel()/endResetModel()`; incremental updates with `dataChanged`. For fetchMore over a slow source, load the page in a worker and insert rows when it returns.

- **Proxy models**: `QSortFilterProxyModel` for client-side sort/filter of loaded rows; for millions of rows, filter in SQL instead.
- **Delegates**: `QStyledItemDelegate` for editors (Decimal spin box, combo of items), validation and custom painting.
- **Forms and validation**: QValidator / input masks for format; service-layer validation for business rules; show field-level errors next to inputs; disable Save while a save is running (prevents double submit).
- **Dialogs and navigation**: modal QDialog for short tasks; main window with sidebar + QStackedWidget; lazy-create screens on first open.

## Background work

| Tool | Use |
| --- | --- |
| `QThreadPool` + `QRunnable` (with a QObject carrying signals) | Short independent jobs: load a page, run a report, compress an image |
| `QThread` with a worker object (`moveToThread`) | Long-lived workers with their own event loop: sync scheduler, DB writer queue |
| `QtConcurrent` | Exists in PySide6 (QtConcurrent module) [DOC]; less common in Python |
| Python `threading`/`concurrent.futures` | Fine for non-Qt work; marshal results back via a Qt signal |

```python
from PySide6.QtCore import QObject, QRunnable, Signal, Slot

class WorkerSignals(QObject):
    result = Signal(object)
    error = Signal(str)

class Task(QRunnable):
    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args, self.signals = fn, args, WorkerSignals()

    @Slot()
    def run(self):
        try:
            self.signals.result.emit(self.fn(*self.args))   # runs in pool thread
        except Exception as exc:                            # never swallow
            self.signals.error.emit(str(exc))
# usage (GUI thread): t = Task(service.load_page, 0, 200); t.signals.result.connect(view.show_rows)
# QThreadPool.globalInstance().start(t)
```

Each worker thread opens its own SQLite connection (sqlite3 connections are bound to their creating thread by default, `check_same_thread=True`) [DOC D8].

## Memory, images, resources

- Parent widgets so Qt deletes children; break Python references to closed screens; disconnect long-lived signals to short-lived objects.
- Use `QImageReader.setScaledSize()` or Pillow thumbnails to decode large photos at display size; cache thumbnails on disk.
- Bundle icons/styles with Qt resource files (`pyside6-rcc`) or as package data; resolve paths relative to the package, not the CWD.

## Common mistakes

DB/network calls in slots; updating widgets from worker threads; one global sqlite connection shared across threads; `QTableWidget` with 50,000 items; `resizeColumnsToContents()` on huge models; loading every row on screen open; formatting in `data()` with locale lookups per call; forgetting `beginInsertRows`; workers without error signals; timers polling the network every second.
