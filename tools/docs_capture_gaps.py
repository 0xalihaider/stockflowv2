"""Try every screenshot state that Screenshot_Coverage.md lists as missing, on throwaway databases.

    uv run python tools/docs_capture_gaps.py <result.json>

Every modal box is grabbed and then closed with Cancel, No or Escape, so nothing is confirmed. The result file says,
per screen and state, which picture was taken or why none could be.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import runpy
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "tools")]

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtGui import QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QTabWidget, QWidget  # noqa: E402

if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)
app = QApplication.instance() or QApplication([])

from stockflow.domain.session import Session  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402

SHOTS = ROOT / "docs" / "manual" / "screenshots"
result: dict[str, dict[str, str]] = {}

# the scenario databases, without rewriting the pictures those scripts take
save_picture, QPixmap.save = QPixmap.save, lambda *a, **k: True
made = {}
for module, script in (("operations", "docs_scenarios.py"), ("processing", "docs_processing.py"),
                       ("inventory", "docs_inventory.py")):  # fmt: skip
    with contextlib.redirect_stdout(io.StringIO()):
        made[module] = runpy.run_path(str(ROOT / "tools" / script), run_name="__main__")
QPixmap.save = save_picture

from golden_support import Golden  # noqa: E402
from ops_support import OWNER  # noqa: E402

from stockflow.services.ops.base import NeedsConfirmation  # noqa: E402
from stockflow.services.ops.service import DocumentService  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402
from stockflow.ui.pages.document_page import DocumentPage  # noqa: E402

pending: list[str] = []  # the file name the next modal box is saved under
grabbed: list[str] = []


def watch() -> None:
    box = app.activeModalWidget()
    if isinstance(box, QDialog):
        if pending:
            name = pending.pop()
            box.grab().save(str(SHOTS / name))
            grabbed.append(name)
        box.reject()


watcher = QTimer()
watcher.timeout.connect(watch)
watcher.start(150)


def settle() -> None:
    for _ in range(8):
        app.processEvents()


def shot(widget: QWidget, name: str) -> str:
    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    widget.show()
    settle()
    widget.grab().save(str(SHOTS / name))
    return name


def open_window(conn, session) -> MainWindow:
    window = MainWindow(conn, session)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    window.resize(1366, 850)
    settle()
    return window


def tabs_of(window: MainWindow, key: str):
    """The page, then once per innermost tab of it, so that each one is shown when it is looked at."""
    window.open_page(key)
    settle()

    def walk(widget):
        if isinstance(widget, QTabWidget):
            for index in range(widget.count()):
                widget.setCurrentIndex(index)
                settle()
                yield from walk(widget.widget(index))
        else:
            yield widget

    yield from walk(window.pages.currentWidget())


def documents(page: QWidget) -> list[DocumentPage]:
    return [p for p in [page, *page.findChildren(DocumentPage)] if isinstance(p, DocumentPage)]


def dropdown(window, key: str, name: str) -> str:
    for page in tabs_of(window, key):
        combos = [c for c in page.findChildren(QComboBox) if c.isVisibleTo(window) and c.count() > 0]
        if combos:
            combos[0].showPopup()
            settle()
            taken = shot(combos[0].view().window(), name)
            combos[0].hidePopup()
            return taken
    return "no: the screen shows no dropdown with a value"


def open_detail(page: QWidget, row: int = 0):
    table = getattr(page, "table", None)
    if table is None or table.model() is None or table.model().rowCount() <= row:
        return None
    index = table.model().index(row, 0)
    for signal in (table.clicked, table.doubleClicked):
        signal.emit(index)
        settle()
        if getattr(page, "detail", None) is not None:
            return page.detail
    return None


def detail_and_prompt(window, key: str, detail_name: str, prompt_name: str) -> tuple[str, str]:
    found, prompt = "no: no row opened a Detail View", "no: no Detail View to cancel from"
    for page in tabs_of(window, key):
        for part in documents(page) or [page]:
            view = open_detail(part)
            for row in range(1, 20):  # a cancelled entry offers no Cancel: look for one that does
                if view is None or (view.cancel_btn.isVisibleTo(view) and view.cancel_btn.isEnabled()):
                    break
                view.close()
                part.detail = None
                view = open_detail(part, row) or open_detail(part)
            if view is None:
                continue
            found = shot(view, detail_name)
            button = view.cancel_btn
            if button.isVisibleTo(view) and button.isEnabled():
                pending[:] = [prompt_name]
                view.cancel_entry()
                prompt = prompt_name if prompt_name in grabbed else "no: Cancel opened no box"
            else:
                prompt = "no: the Detail View of this screen offers no Cancel"
                view.close()
                continue  # another tab may have an entry that can be cancelled
            view.close()
            return found, prompt
    return found, prompt


def validation(window, key: str, name: str) -> str:
    for page in tabs_of(window, key):
        for part in documents(page):
            part.new()
            settle()
            if not part.save_btn.isVisibleTo(window):
                continue
            if not part.save_btn.isEnabled():
                return shot(window, name) if part.message.text() else "no: Save is disabled and no message shows"
            pending.clear()
            part.save_btn.click()
            settle()
            if part.message.text().startswith("Saved"):
                return "no: an empty form saved"
            return shot(window, name) if part.message.text() else "no: Save showed no message"
    return "no: the screen has no entry form"


def warning_popup(window, conn, key: str, name: str) -> str:
    """Open saved entries and press Save: a warning box is answered No, so nothing changes."""
    tried = 0
    for page in tabs_of(window, key):
        for part in documents(page):
            rows = conn.execute(
                "SELECT id FROM document_live WHERE doc_type=? ORDER BY doc_no DESC", (part.spec.doc_type,)
            ).fetchall()
            for row in rows:
                part.load(row["id"])
                settle()
                if not part.save_btn.isEnabled():
                    continue
                tried += 1
                reason = part.form.field("reason")
                if reason is not None:
                    reason.set_value("screenshot")
                pending[:] = [name]
                part.save_btn.click()
                settle()
                pending.clear()
                if name in grabbed:
                    return name
                part.new()
    return f"no: {tried} saved entries re-saved, none raised a box"


def key_of(screen: str, keys: list[str]) -> str | None:
    return screen if screen in keys else None


coverage = (ROOT / "docs" / "manual" / "Screenshot_Coverage.md").read_text(encoding="utf-8")
table = [line for line in coverage.split("## By submodule")[1].split("## Notes")[0].split("\n") if line.startswith("|")]
header = [c.strip() for c in table[0].split("|")[1:-1]]
missing = {}
for line in table[2:]:
    cells = [c.strip() for c in line.split("|")[1:-1]]
    missing[cells[0]] = [h for h, c in zip(header, cells, strict=True) if "**Missing**" in c]

# one more use change: the only one the scenario makes is cancelled, so it offers no Cancel
stock_db = made["inventory"]["conn"]
row = stock_db.execute("SELECT data FROM document WHERE doc_type='use_change'").fetchone()
DocumentService(stock_db, OWNER).save("use_change", json.loads(row["data"]), accept_warnings=True)

windows = {module: open_window(made[module]["conn"], OWNER) for module in made}
for screen, states in missing.items():
    module, menu = screen.split(".")
    window, conn = windows[module], made[module]["conn"]
    prefix = f"inv_{menu}" if module == "inventory" else menu
    got = result.setdefault(screen, {})
    try:
        if "Dropdown open" in states:
            got["Dropdown open"] = dropdown(window, screen, f"{prefix}_dropdown.png")
        if "Detail View" in states or "Confirmation dialog" in states:
            found, prompt = detail_and_prompt(window, screen, f"{prefix}_detail.png", f"{prefix}_cancel_prompt.png")
            if "Detail View" in states:
                got["Detail View"] = found
            if "Confirmation dialog" in states:
                got["Confirmation dialog"] = prompt
        if "Validation error" in states:
            got["Validation error"] = validation(window, screen, f"{prefix}_validation.png")
        if "Popup or modal" in states:
            got["Popup or modal"] = warning_popup(window, conn, screen, f"{prefix}_warning_popup.png")
    except Exception as exc:  # noqa: BLE001 - record it and go on with the next screen
        got["error"] = f"{type(exc).__name__}: {exc}"
    print(screen, got, flush=True)

# Detail Views that show the two defects
for name, module, screen, doc_type, tab in (
    ("inhouse_packing_detail_lines.png", "processing", "processing.inhouse_packing", "inhouse_packing", "Lines"),
    ("bora_entry_cancelled_effects.png", "operations", "operations.bora_entry", "bora_entry", "Effects"),
):
    window, conn = windows[module], made[module]["conn"]
    page = documents(next(iter(tabs_of(window, screen))))[0]
    status = "cancelled" if tab == "Effects" else None
    if status:
        row = conn.execute("SELECT id FROM document_live WHERE doc_type=? ORDER BY doc_no DESC", (doc_type,)).fetchall()
        for r in row:  # cancel the first one that nothing else uses
            try:
                page.service.cancel(r["id"], "screenshot of defect P2")
                break
            except Exception:  # noqa: BLE001, S112
                continue
        doc_id = r["id"]
    else:
        doc_id = conn.execute("SELECT id FROM document_live WHERE doc_type=?", (doc_type,)).fetchone()["id"]
    page.refresh() if hasattr(page, "refresh") else None
    from stockflow.services import detail_service  # noqa: E402
    from stockflow.ui.pages.detail_view import DetailView  # noqa: E402

    ref = detail_service.Ref(detail_service.DOCUMENT, doc_id)
    view = DetailView(conn, OWNER, lambda n, ref=ref: ref if n == 0 else None)
    view.resize(900, 640)
    for widget in view.findChildren(QTabWidget):
        for index in range(widget.count()):
            if widget.tabText(index).startswith(tab):
                widget.setCurrentIndex(index)
    result.setdefault(screen, {})[f"Defect view ({tab})"] = shot(view, name)

# Warning boxes that need a particular input, and the shift grid, which needs a beam still on a loom. Each warning
# comes from the real service on a new entry; the page's own box shows it and is answered No.
def fresh() -> Golden:
    conn = connect(Path(tempfile.mkdtemp()) / "warn.db")
    migrate(conn)
    return Golden(conn)


def warn(world: Golden, screen: str, build, change: tuple[str, dict] | None = None) -> None:
    """Run `build`; `change` replaces fields of one entry type on its way to the service."""
    name = f"{screen.split('.')[1]}_warning_popup.png"
    save, said = world.svc.save, "no: saved without a warning"
    if change:
        world.svc.save = lambda kind, data, **kw: save(kind, data | change[1] if kind == change[0] else data, **kw)
    try:
        build()
    except NeedsConfirmation as asked:
        window = open_window(world.conn, OWNER)
        part = documents(next(iter(tabs_of(window, screen))))[0]
        pending[:] = [name]
        part.confirm(asked.warnings)
        pending.clear()
        said = name if name in grabbed else "no: the box was not grabbed"
        window.close()
    except Exception as exc:  # noqa: BLE001 - record why no box came
        said = f"no: {type(exc).__name__}: {exc}"[:160]
    finally:
        world.svc.save = save
    result.setdefault(screen, {})["Popup or modal"] = said
    print(screen, said, flush=True)


def on_loom() -> Golden:
    w = fresh()
    w.bora()
    w.sizing_output(w.sizing_input())
    w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")})
    return w


DAY = date(2026, 12, 14)
live = on_loom()
window = open_window(live.conn, OWNER)
page = next(iter(tabs_of(window, "operations.daily_production")))
page.date.set_value(DAY)
page.load_looms()
settle()
result["operations.daily_production"]["With data"] = (
    shot(window, "daily_production_grid_data.png") if page.grid.model.rowCount() else "no: the grid has no rows"
)
window.close()
for shift in ("Morning", "Night"):  # 1,000 of the beam's 1,080 m, then 500 more the next day
    live.production(date=DAY, shift=shift, meters="500", bana_lbs="102.5")
warn(live, "operations.daily_production", lambda: live.production(
    accept_warnings=False, date=date(2026, 12, 15), meters="500", bana_lbs="102.5"))  # fmt: skip
warn(live, "operations.doffing", lambda: live.save(
    "doffing", {"date": DAY, "loom_id": live.loom, "meters": "1050", "grade": "A"}, accept_warnings=False))  # fmt: skip

w = fresh()
w.bora()
warn(w, "operations.sizing_input", lambda: w.svc.save(
    "sizing_input", {"date": date(2026, 12, 3), "party_id": w.sizer, "lot_id": w.lot("T-031"), "bags": "1",
                     "weight": "100", "quality_id": w.quality, "beam_length": "1080", "beams": "2",
                     "rate": "20000", "rate_basis": "beam"}))  # fmt: skip

w = fresh()
w.bora()
order = w.sizing_input()
w.save = lambda kind, data, **kw: w.svc.save(kind, data, **kw)  # no automatic "Yes" to warnings
warn(w, "operations.sizing_output", lambda: w.sizing_output(order), ("sizing_output", {"bill": "1"}))

w = fresh()
w.bora(paid_now="300000", paid_from=w.account)
entry = w.conn.execute("SELECT id FROM document_live WHERE doc_type='bora_entry'").fetchone()["id"]
warn(w, "operations.purchase_return", lambda: w.svc.save("yarn_return", {
    "date": date(2026, 12, 10), "entry_id": entry, "lot_id": w.lot("B-032"), "lbs": "50",
    "return_reason": "screenshot"}))  # fmt: skip

w = fresh()
real = w.svc.save


def short_packers(kind, data, **kw):
    if kind == "inhouse_packing" and data.get("packers"):
        data = data | {"packers": [data["packers"][0] | {"pieces": "1"}]}
        kw["accept_warnings"] = False
    return real(kind, data, **kw)


w.svc.save = short_packers
warn(w, "processing.inhouse_packing", lambda: w.weaving().processing())

# direct beam receipt: the form data of a saved one, as a new entry without a rate or amount
window, conn = windows["operations"], made["operations"]["conn"]
page = documents(next(iter(tabs_of(window, "operations.direct_beam_receipt"))))[0]
page.load(conn.execute("SELECT id FROM document_live WHERE doc_type='direct_beam'").fetchone()["id"])
data = page.data()
data |= {"rate": "", "amount": "", "beams_in": [x | {"beam_no": "SHOT-1", "id": None} for x in data["beams_in"][:1]]}
try:
    page.service.save("direct_beam", data)
    state = "no: saved without a warning"
except NeedsConfirmation as asked:
    pending[:] = ["direct_beam_receipt_warning_popup.png"]
    page.confirm(asked.warnings)
    pending.clear()
    state = "direct_beam_receipt_warning_popup.png"
result["operations.direct_beam_receipt"]["Popup or modal"] = state
print("operations.direct_beam_receipt", state)

# what each other role sees
for role in ("manager", "accountant", "viewer"):
    for module in made:
        window = open_window(made[module]["conn"], Session.builtin(role, "m1"))
        for screen in missing:
            if screen.split(".")[0] != module:
                continue
            got = result.setdefault(screen, {})
            if screen not in window._items:  # the menu this role is given
                got[f"role {role}"] = "not in this role's menu"
                continue
            try:
                window.open_page(screen)
                settle()
                got[f"role {role}"] = shot(window, f"role_{role}_{screen.replace('.', '_')}.png")
            except Exception as exc:  # noqa: BLE001
                got[f"role {role}"] = f"no: {type(exc).__name__}: {exc}"
        window.close()

Path(sys.argv[1]).write_text(json.dumps(result, indent=1), encoding="utf-8")
print("done", date.today())
