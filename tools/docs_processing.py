"""Run the Processing flows on a throw-away database, print what the books recorded, and take screenshots.

    uv run python tools/docs_processing.py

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
from PySide6.QtWidgets import QApplication, QComboBox  # noqa: E402

import os  # noqa: E402

if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)

app = QApplication.instance() or QApplication([])

from golden_support import PRINTING, Golden  # noqa: E402
from ops_support import OWNER  # noqa: E402

from stockflow import branding  # noqa: E402
from stockflow.domain.session import Session  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services.ops import processor_stock  # noqa: E402
from stockflow.services.ops.service import DocumentService  # noqa: E402
from stockflow.services.settings_service import SettingsService  # noqa: E402
from stockflow.ui import responsive, theme  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402

SHOTS = ROOT / "docs" / "manual" / "screenshots"
DAY = date(2026, 12, 22)

conn = connect(Path(tempfile.mkdtemp()) / "processing.db")
migrate(conn)
w = Golden(conn).weaving().processing()


def books(doc_id: str) -> None:
    row = conn.execute("SELECT doc_no, doc_type, data FROM document WHERE id=?", (doc_id,)).fetchone()
    print(f"-- {row['doc_type']} {row['doc_no']}")
    data = json.loads(row["data"])
    skip = ("lines", "lots", "packers", "returns")
    print("   data:", {k: v for k, v in data.items() if v not in (None, "", [], False) and "id" not in k and k not in skip})
    for lot in data.get("lots") or []:
        print("   lot:", lot["lot_no"], lot["kind"], lot["grade"], lot["quantity"], lot["unit"], lot["cost_per_unit"])
    for m in conn.execute("SELECT place, quantity, unit FROM stock_movement WHERE source_id=?", (doc_id,)):
        print("   stock:", m["place"], m["quantity"], m["unit"])
    for m in conn.execute("SELECT debit, credit FROM ledger_line WHERE source_id=?", (doc_id,)):
        print("   ledger: debit", m["debit"], "credit", m["credit"])


def attempt(title: str, kind: str, data: dict, **kw) -> str:
    kw.setdefault("accept_warnings", True)
    try:
        result = w.svc.save(kind, data, **kw)
    except Exception as exc:  # noqa: BLE001 - the point is to record what is refused
        print(f"CASE {title}: {type(exc).__name__}: {exc}")
        return ""
    print(f"CASE {title}: saved")
    return result


for key in ("issue", "r1", "r2", "packing"):
    books(w.ids[key])

thans = w.thans()
send = {"date": DAY, "process_type_id": PRINTING, "party_id": w.printer, "design_id": w.design, "rate": "30"}
attempt("issue no lines", "process_issue", send | {"lines": []})
attempt("issue than already sent", "process_issue", send | {"lines": [{"item_id": thans[0]}]})
attempt("issue part of a grey than", "process_issue", send | {"lines": [{"item_id": thans[5], "meters": "10"}]})
attempt("issue same than twice", "process_issue", send | {"lines": [{"item_id": thans[5]}, {"item_id": thans[5]}]})
second = attempt("issue second", "process_issue", send | {"lines": [{"item_id": thans[5]}, {"item_id": thans[6]}]})
books(second)
got = {"date": DAY, "issue_id": second}
attempt("receipt nothing", "process_receipt", got)
attempt("receipt returns too much", "process_receipt", got | {"returned": "999"})
attempt("receipt claim without excess loss", "process_receipt", got | {"good": "10", "claim_loss": True})
attempt("receipt over, not confirmed", "process_receipt", got | {"good": "250"}, accept_warnings=False)
attempt("receipt high loss, not confirmed", "process_receipt", got | {"good": "150", "close": True},
        accept_warnings=False)  # fmt: skip
attempt("receipt close with claim, no amount", "process_receipt", got | {
    "good": "150", "returned": "10", "close": True, "claim_loss": True})  # fmt: skip
claimed = attempt("receipt close with claim, amount typed", "process_receipt", got | {
    "good": "150", "returned": "10", "close": True, "claim_loss": True, "claim_amount": "500"})  # fmt: skip
if claimed:
    books(claimed)
attempt("receipt on closed issue", "process_receipt", got | {"good": "1"})

plot, packed = w.plot(300), w.klot()
pack = {"date": DAY, "piece_length_m": "2.5", "pieces_per_pack": "1"}
attempt("packing needs more than taken", "inhouse_packing", pack | {"lines": [{"item_id": plot, "meters": "10"}], "pieces": "8"})
attempt("packing nothing", "inhouse_packing", pack | {"lines": [{"item_id": plot, "meters": "10"}], "pieces": "0"})
attempt("packing packers exceed", "inhouse_packing", pack | {
    "lines": [{"item_id": plot, "meters": "10"}], "pieces": "4", "packers": [{"employee_id": w.bilal, "pieces": "9"}]})  # fmt: skip

opening = {"date": DAY, "lot_id": packed}
attempt("unpack without reason", "unpack", opening | {"units": "8"})
attempt("unpack too many", "unpack", opening | {"units": "999", "unpack_reason": "Buyer wants loose"})
loose = attempt("unpack 8 pieces", "unpack", opening | {"units": "8", "unpack_reason": "Buyer wants loose"})
if loose:
    books(loose)
again = attempt("unpack and repack", "unpack", opening | {
    "units": "8", "unpack_reason": "Wrong length", "repack": True, "piece_length_m": "2", "pieces": "9", "fents": "1"})  # fmt: skip
if again:
    books(again)
attempt("cancel issue that has receipts", "process_issue", {}, doc_id=w.ids["issue"], reason="x")
try:
    w.svc.cancel(w.ids["issue"], "wrong")
except Exception as exc:  # noqa: BLE001
    print(f"CASE cancel used issue: {type(exc).__name__}: {exc}")
# one issue left open, so the screens have cloth still out
third = attempt("issue left open", "process_issue", send | {"lines": [{"item_id": thans[7]}]})
for row in processor_stock.rows(conn, OWNER, open_only=False, today=date(2027, 1, 15)):
    print("   at processor:", {k: str(v) for k, v in row.items() if "id" not in k})

# -- the remaining cases ----------------------------------------------------
SettingsService(conn, OWNER).set("processing_bill_per", "receipt")
per = attempt("issue for per-receipt billing", "process_issue", send | {"lines": [{"item_id": thans[8]}]})
part = attempt("per receipt: part receipt", "process_receipt", {"date": DAY, "issue_id": per, "good": "40"})
if part:
    books(part)
SettingsService(conn, OWNER).set("processing_bill_per", "issue")
manager = DocumentService(conn, Session.builtin("manager", "m1"))
try:
    held = manager.save("process_receipt", {"date": DAY, "issue_id": third, "good": "150"}, accept_warnings=True)
    row = conn.execute("SELECT status, approval_kind FROM document WHERE id=?", (held,)).fetchone()
    print("CASE manager over-receipt:", dict(row))
    print("   stock rows posted:", conn.execute("SELECT count(*) FROM stock_movement WHERE source_id=?", (held,)).fetchone()[0])
except Exception as exc:  # noqa: BLE001
    print(f"CASE manager over-receipt: {type(exc).__name__}: {exc}")
grey = attempt("pack straight from grey", "inhouse_packing", pack | {"lines": [{"item_id": thans[9]}], "pieces": "40"})
if grey:
    books(grey)
    made = json.loads(conn.execute("SELECT data FROM document WHERE id=?", (grey,)).fetchone()[0])["lots"][0]["id"]
    back = attempt("unpack grey-packed lot", "unpack", {"date": DAY, "lot_id": made, "units": "8", "unpack_reason": "Loose"})
    if back:
        books(back)

# -- screenshots ------------------------------------------------------------
branding.load()
theme.apply(app, branding.current.colors)
app.installEventFilter(responsive.FitToScreen(app))
window = MainWindow(conn, OWNER)
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
window.show()
window.resize(1366, 850)


def settle() -> None:
    for _ in range(8):
        app.processEvents()


def shot(widget, name: str) -> None:
    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    widget.show()
    settle()
    widget.grab().save(str(SHOTS / name))


for key, doc in (("process_issue", w.ids["issue"]), ("process_receipt", claimed), ("inhouse_packing", w.ids["packing"]),
                 ("unpack", again)):  # fmt: skip
    window.open_page(f"processing.{key}")
    settle()
    page = window.pages.currentWidget()
    page.load(doc)
    shot(window, f"{key}_data.png")
    page.table.clicked.emit(page.model.index(0, 0))
    settle()
    if page.detail is not None:
        shot(page.detail, f"{key}_detail.png")
        page.detail.close()
    page.new()
    combos = [c for c in page.form.findChildren(QComboBox) if c.isVisibleTo(window) and c.count() > 0]
    if combos:
        combos[0].showPopup()
        settle()
        shot(combos[0].view().window(), f"{key}_dropdown.png")
        combos[0].hidePopup()
window.open_page("processing.processor_stock")
shot(window, "processor_stock_data.png")
pdfs = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
window.open_page("processing.processor_stock")
stock = window.pages.currentWidget()
stock.party.set_value(w.printer)
stock.print_statement(to_pdf=pdfs / "statement.pdf")
window.open_page("processing.process_issue")
settle()
issue_page = window.pages.currentWidget()
issue_page.load(w.ids["issue"])
issue_page.print_challan(to_pdf=pdfs / "challan.pdf")
for name in ("statement.pdf", "challan.pdf"):
    print("pdf", name, (pdfs / name).stat().st_size if (pdfs / name).is_file() else "NOT MADE")
issue_page.new()


def grab_modal() -> None:
    dialog = app.activeModalWidget()
    dialog.grab().save(str(SHOTS / "process_issue_pick_cloth.png"))
    dialog.reject()


QTimer.singleShot(200, grab_modal)
issue_page.pick_cloth()
print("screenshots done")
