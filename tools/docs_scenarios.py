"""Run every Operations flow on a throw-away database, print what the books recorded, and take screenshots.

    uv run python tools/docs_scenarios.py

The printed log is the runtime evidence quoted in docs/manual/chapters. Uses the test fixtures in tests/.
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QTabWidget  # noqa: E402

import os  # noqa: E402

if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)

app = QApplication.instance() or QApplication([])

from ops_support import OWNER, World, master  # noqa: E402

from stockflow import branding  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.ui import responsive, theme  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402
from stockflow.ui.pages.operations import BeamEndDialog  # noqa: E402

SHOTS = ROOT / "docs" / "manual" / "screenshots"
D = date(2026, 12, 10)

conn = connect(Path(tempfile.mkdtemp()) / "scenario.db")
migrate(conn)
w = World(conn)


def books(doc_id: str) -> None:
    row = conn.execute("SELECT doc_no, doc_type, data FROM document WHERE id=?", (doc_id,)).fetchone()
    print(f"-- {row['doc_type']} {row['doc_no']}")
    data = {k: v for k, v in json.loads(row["data"]).items() if v not in (None, "", [], False) and "id" not in k}
    print("   data:", {k: v for k, v in data.items() if k not in ("lines", "beams_in", "beams")})
    for m in conn.execute("SELECT place, quantity, unit FROM stock_movement WHERE source_id=?", (doc_id,)):
        print("   stock:", m["place"], m["quantity"], m["unit"])
    for m in conn.execute("SELECT debit, credit FROM ledger_line WHERE source_id=?", (doc_id,)):
        print("   ledger: debit", m["debit"], "credit", m["credit"])


def attempt(title: str, action) -> str:
    try:
        result = action()
    except Exception as exc:  # noqa: BLE001 - the point is to record what is refused
        print(f"CASE {title}: {type(exc).__name__}: {exc}")
        return ""
    print(f"CASE {title}: saved")
    return result


def save(kind: str, data: dict, **kw) -> str:
    kw.setdefault("accept_warnings", True)
    return w.svc.save(kind, data, **kw)


# -- purchase ---------------------------------------------------------------
bora = w.bora()
books(bora)
base = {"date": D, "party_id": w.supplier, "owner": "own"}
attempt("bora no lines", lambda: save("bora_entry", base | {"lines": []}))
attempt("bora duplicate lot no", lambda: save("bora_entry", base | {"lines": [w.line("T-031", "Tana")]}))
attempt("bora own yarn without rate", lambda: save("bora_entry", base | {"lines": [w.line("T-090", "Tana", rate="0")]}))
attempt("bora paid more than bill", lambda: save(
    "bora_entry", base | {"lines": [w.line("T-091", "Tana")], "paid_now": "999999", "paid_from": w.account}))  # fmt: skip
short = w.line("T-092", "Tana") | {"weighed_lbs": "480"}
attempt("bora short weight, not confirmed", lambda: save(
    "bora_entry", base | {"lines": [short]}, accept_warnings=False))  # fmt: skip
claimed = attempt("bora short weight with claim", lambda: save(
    "bora_entry", base | {"lines": [short], "claim_supplier": True}))  # fmt: skip
if claimed:
    books(claimed)
line = json.loads(conn.execute("SELECT data FROM document WHERE id=?", (bora,)).fetchone()[0])["lines"][1]
ret = attempt("purchase return 50 lbs", lambda: save(
    "yarn_return", base | {"entry_id": bora, "lot_id": line["id"], "lbs": "50", "return_reason": "Weak yarn"}))  # fmt: skip
if ret:
    books(ret)
attempt("purchase return more than stock", lambda: save(
    "yarn_return", base | {"entry_id": bora, "lot_id": line["id"], "lbs": "9999", "return_reason": "x"}))  # fmt: skip

# -- sizing -----------------------------------------------------------------
si = w.sizing_input()
books(si)
attempt("sizing input more than lot balance", lambda: w.sizing_input(weight="99999"))
so = w.sizing_output(si)
books(so)
attempt("sizing output on closed input", lambda: w.sizing_output(si))

# -- direct beam ------------------------------------------------------------
db = attempt("direct beam bought", lambda: save("direct_beam", {
    "date": D, "party_id": w.sizer, "quality_id": w.quality, "rate": "25000",
    "beams_in": [{"beam_no": "DB-1", "ends": "4788", "length": "900", "weight": "207", "count": "30"}]}))  # fmt: skip
if db:
    books(db)
attempt("direct beam duplicate number", lambda: save("direct_beam", {
    "date": D, "party_id": w.sizer, "quality_id": w.quality, "rate": "1",
    "beams_in": [{"beam_no": "DB-1", "ends": "4788", "length": "900", "count": "30"}]}))  # fmt: skip

# -- weaving ----------------------------------------------------------------
load = save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")})
books(load)
attempt("load a second beam on a single-beam loom", lambda: save(
    "beam_loading", {"date": D, "loom_id": w.loom, "beam_id": w.beam("BM-0102")}))  # fmt: skip
prod = w.production()
books(prod)
attempt("production same loom, date, shift", lambda: w.production())
attempt("production above loom capacity", lambda: w.production(shift="Night", meters="100000"))
attempt("production bana above lot balance", lambda: w.production(shift="Night", bana_lbs="99999"))
than = save("doffing", {"date": D, "loom_id": w.loom, "meters": "25", "grade": "A"})
books(than)
attempt("doffing more than Daily Production, not confirmed", lambda: save(
    "doffing", {"date": D, "loom_id": w.loom, "meters": "50", "grade": "A"}, accept_warnings=False))  # fmt: skip
loom2 = master(conn, "loom", {"loom_no": "L-08", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"})
moved = attempt("beam transfer to L-08", lambda: save(
    "beam_transfer", {"date": D, "loom_id": w.loom, "to_loom_id": loom2, "move_reason": "Loom fault"}))  # fmt: skip
if moved:
    books(moved)
bana = attempt("bana issue", lambda: save(
    "bana_issue", {"date": D, "loom_id": loom2, "bana_lot_id": w.lot("B-032"), "bana_lbs": "10"}))  # fmt: skip
if bana:
    books(bana)
stop = save("loom_state", {"date": D, "time": "09:30", "loom_id": w.loom, "state": "Repair", "stop_reason": "Power cut"})
books(stop)
attempt("loom status bad time", lambda: save(
    "loom_state", {"date": D, "time": "9am", "loom_id": w.loom, "state": "Stopped"}))  # fmt: skip
attempt("cancel Bora Entry already used", lambda: w.svc.cancel(bora, "test"))
attempt("cancel without reason", lambda: w.svc.cancel(than, ""))
order = attempt("job work order", lambda: save("job_order", {
    "date": D, "party_id": w.client, "quality_id": w.quality, "meters": "1000", "rate": "0.45",
    "processing_allowed": True}))  # fmt: skip
if order:
    books(order)
    client = attempt("client yarn in (Bora, owner client)", lambda: save("bora_entry", {
        "date": D, "party_id": w.client, "owner": "client", "order_id": order,
        "lines": [w.line("T-200", "Tana", rate="0")]}))  # fmt: skip
    if client:
        books(client)
        attempt("close order while yarn is held", lambda: save("job_order", {
            "date": D, "party_id": w.client, "quality_id": w.quality, "meters": "1000", "rate": "0.45",
            "closed": True}, doc_id=order, reason="close"))  # fmt: skip
        lot = json.loads(conn.execute("SELECT data FROM document WHERE id=?", (client,)).fetchone()[0])["lines"][0]
        back = attempt("return client yarn", lambda: save(
            "client_yarn_return", {"date": D, "order_id": order, "lot_id": lot["id"], "lbs": "100", "return_reason": "Surplus"}))  # fmt: skip
        if back:
            books(back)
finish = attempt("beam finished", lambda: save("beam_finish", {
    "date": date(2026, 12, 11), "load_id": load, "beam_end": "waste", "last_than_crosses": False}))  # fmt: skip
if finish:
    books(finish)
crossed = attempt("beam finished, last than crosses", lambda: save("beam_finish", {
    "date": date(2026, 12, 11), "load_id": load, "beam_end": "waste", "last_than_crosses": True}))  # fmt: skip
if crossed:
    books(crossed)

# -- screenshots with data --------------------------------------------------
theme.apply(app, branding.load().colors)
fitter = responsive.FitToScreen(app)
app.installEventFilter(fitter)
window = MainWindow(conn, OWNER)
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
window.show()
window.setWindowState(Qt.WindowState.WindowNoState)
window.resize(1366, 850)


def settle() -> None:
    for _ in range(8):
        app.processEvents()


def shot(widget, name: str) -> None:
    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    widget.show()
    settle()
    widget.grab().save(str(SHOTS / name))


def page_of(key: str):
    window.open_page(key)
    settle()
    page = window.pages.currentWidget()
    return page


for key, doc in (("operations.bora_entry", bora), ("operations.purchase_return", ret),
                 ("operations.sizing_input", si), ("operations.direct_beam_receipt", db),
                 ("operations.doffing", than), ("operations.job_work_orders", order)):  # fmt: skip
    if not doc:
        continue
    name = key.split(".")[1]
    page = page_of(key)
    page.load(doc)
    shot(window, f"{name}_data.png")
    page.table.clicked.emit(page.model.index(0, 0))
    settle()
    if page.detail is not None:
        shot(page.detail, f"{name}_detail.png")
        page.detail.close()
    page.new()
    combos = [c for c in page.form.findChildren(QComboBox) if c.isVisibleTo(window) and c.count() > 1]
    if combos:
        combos[0].showPopup()
        settle()
        shot(combos[0].view().window(), f"{name}_dropdown.png")
        combos[0].hidePopup()
for key in ("operations.sizing_output", "operations.beam_loading", "operations.daily_production",
            "operations.loom_status"):  # fmt: skip
    page_of(key)
    shot(window, f"{key.split('.')[1]}_data.png")
dialog = BeamEndDialog(window)
shot(dialog, "beam_finished_dialog.png")
dialog.close()
from stockflow.ui.pages.operations import ClientReturnPage, loom_entry  # noqa: E402

for doc_type in ("beam_transfer", "bana_issue"):
    dialog = loom_entry(window, window.conn, window.session, doc_type)
    shot(dialog, f"{doc_type}_form.png")
    dialog.close()
client_return = ClientReturnPage(window.conn, window.session)
client_return.resize(1100, 650)
shot(client_return, "client_return_form.png")
client_return.close()
production = page_of("operations.daily_production")
tabs = production.findChild(QTabWidget) or production
tabs.setCurrentIndex(1)
shot(window, "daily_production_entries.png")
box = QMessageBox(QMessageBox.Icon.Question, "Save anyway?",
                  "lot T-092: weighed 480 lbs against 500 billed, short 20 lbs",
                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, window)  # fmt: skip
shot(box, "save_anyway_popup.png")
box.close()
QTimer.singleShot(0, app.quit)
app.exec()
print("screenshots done")
