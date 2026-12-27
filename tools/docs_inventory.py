"""Run the Inventory flows on a throw-away database, print what the books recorded, and take screenshots.

    uv run python tools/docs_inventory.py

The printed log is the runtime evidence quoted in docs/manual/chapters. Uses the test fixtures in tests/.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QTabWidget  # noqa: E402

if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)
app = QApplication.instance() or QApplication([])

from golden_support import Golden  # noqa: E402
from ops_support import OWNER  # noqa: E402

from stockflow import branding  # noqa: E402
from stockflow.domain.session import Session  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services import books as ledger  # noqa: E402
from stockflow.services.inventory import StockFilter, stock  # noqa: E402
from stockflow.services.ops.service import DocumentService  # noqa: E402
from stockflow.ui import responsive, theme  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402

SHOTS = ROOT / "docs" / "manual" / "screenshots"
DAY = date(2026, 12, 22)

conn = connect(Path(tempfile.mkdtemp()) / "inventory.db")
migrate(conn)
w = Golden(conn).weaving().processing()


def books(doc_id: str) -> None:
    row = conn.execute("SELECT doc_no, doc_type, data FROM document WHERE id=?", (doc_id,)).fetchone()
    data = json.loads(row["data"])
    skip = ("lines", "lots", "pieces", "taken", "beams_in", "sources")
    print(f"-- {row['doc_type']} {row['doc_no']}")
    print("   data:", {k: v for k, v in data.items() if v not in (None, "", [], False) and "id" not in k and k not in skip})
    for m in conn.execute("SELECT place, quantity, unit FROM stock_movement WHERE source_id=?", (doc_id,)):
        print("   stock:", m["place"], m["quantity"], m["unit"])


def attempt(title: str, kind: str, data: dict, session: Session | None = None) -> str:
    service = w.svc if session is None else DocumentService(conn, session)
    try:
        result = service.save(kind, {"date": DAY} | data, accept_warnings=True)
    except Exception as exc:  # noqa: BLE001 - the point is to record what is refused
        print(f"CASE {title}: {type(exc).__name__}: {exc}")
        return ""
    print(f"CASE {title}: saved")
    books(result)
    return result


def one(sql: str, *args: object) -> str:
    return conn.execute(sql, args).fetchone()[0]


def cards(title: str) -> None:
    print(f"== summary {title}:", {c["title"]: str(c["value"]) for c in stock.summary(conn, OWNER)})


manager = Session.builtin("manager", "m1")
cards("start")
for row in stock.yarn_stock(conn, OWNER, today=DAY):
    print("   yarn:", {k: str(v) for k, v in row.items() if k != "lot_id"})
for row in stock.beam_stock(conn, OWNER):
    print("   beam:", {k: str(v) for k, v in row.items() if k != "beam_id"})
for row in stock.waste_by_source(conn, OWNER):
    print("   waste:", {k: str(v) for k, v in row.items()})
tana = one("SELECT id FROM yarn_lot WHERE use='Tana' ORDER BY lot_no LIMIT 1")
bana = one("SELECT id FROM yarn_lot WHERE use='Bana' ORDER BY lot_no LIMIT 1")

# -- yarn use change ----------------------------------------------------------
attempt("use change without reason", "use_change", {"lot_id": bana, "to_use": "Tana", "lbs": "10"})
attempt("use change too much", "use_change", {"lot_id": bana, "to_use": "Tana", "lbs": "99999", "change_reason": "x"})
use = attempt("use change 20 lbs", "use_change", {"lot_id": bana, "to_use": "Tana", "lbs": "20", "change_reason": "Short of warp"})

# -- stock adjustment ----------------------------------------------------------
count = {"place": "bana_store", "lot_id": bana}
attempt("adjust without reason", "stock_adjustment", count | {"counted": "1"})
attempt("adjust wrong store", "stock_adjustment", {"place": "bana_store", "lot_id": tana, "counted": "1", "adjust_reason": "x"})
have = ledger.stock_balance(conn, "bana_store", lot_id=bana, owner="own")
attempt("adjust same as system", "stock_adjustment", count | {"counted": str(have), "adjust_reason": "Count"})
attempt("adjust by manager", "stock_adjustment", count | {"counted": "1", "adjust_reason": "Count"}, manager)
adjust = attempt("adjust 2 lbs short", "stock_adjustment", count | {"counted": str(have - 2), "adjust_reason": "Year-end count"})

# -- waste ------------------------------------------------------------------
waste = {"waste_source": "sizing", "owner": "own"}
attempt("waste too much", "waste_disposal", waste | {"lbs": "99999", "action": "write_off", "disposal_reason": "x"})
attempt("waste write off without reason", "waste_disposal", waste | {"lbs": "1", "action": "write_off"})
off = attempt("waste write off", "waste_disposal", waste | {"lbs": "5", "action": "write_off", "disposal_reason": "Spoiled"})
reuse = attempt("waste reuse", "waste_disposal", waste | {"lbs": "5", "action": "reuse", "reuse_lot_id": bana})
sell = attempt("waste sell", "waste_disposal", waste | {"lbs": "1", "action": "sell", "party_id": w.buyer, "rate": "40"})
attempt("waste give away", "waste_disposal", waste | {"lbs": "1", "action": "give_away", "party_id": w.buyer, "disposal_reason": "Charity"})
attempt("waste sale entry while switched off", "waste_sale", {"party_id": w.buyer, "weight": "1", "rate": "10"})

# -- than tools ----------------------------------------------------------------
thans = w.thans()
first, second, third = thans[5], thans[6], thans[7]
attempt("tool without reason", "than_tool", {"tool": "regrade", "than_id": first, "new_grade": "B"})
attempt("tool on than already sent", "than_tool", {"tool": "regrade", "than_id": thans[0], "new_grade": "B", "tool_reason": "x"})
attempt("regrade same grade", "than_tool", {"tool": "regrade", "than_id": first, "new_grade": "A", "tool_reason": "x"})
regrade = attempt("regrade A to B", "than_tool", {"tool": "regrade", "than_id": first, "new_grade": "B", "tool_reason": "Reed mark"})
attempt("split not adding up", "than_tool", {"tool": "split", "than_id": second, "tool_reason": "x", "pieces": [{"meters": "10"}, {"meters": "10"}]})
attempt("split one piece", "than_tool", {"tool": "split", "than_id": second, "tool_reason": "x", "pieces": [{"meters": "100"}]})
split = attempt("split with cut loss", "than_tool", {"tool": "split", "than_id": second, "cut_loss": "2", "tool_reason": "Hole", "pieces": [{"meters": "60"}, {"meters": "38"}]})
fent = attempt("fent", "than_tool", {"tool": "fent", "than_id": third, "tool_reason": "Damaged"})
attempt("adjust grey than", "stock_adjustment", {"place": "grey_cloth", "than_id": thans[8], "counted": "98", "adjust_reason": "Re-measured"})

# -- opening stock -----------------------------------------------------------
quality = one("SELECT id FROM quality LIMIT 1")
line = {"lot_no": "OP-T1", "yarn_type": "Cotton", "count": "30", "use": "Tana", "total_lbs": "200", "cost_per_lb": "300"}
attempt("opening by manager", "opening_yarn", {"lines": [line]}, manager)
attempt("opening no lines", "opening_yarn", {"lines": []})
opening = attempt("opening yarn", "opening_yarn", {"lines": [line]})
attempt("opening yarn same lot", "opening_yarn", {"lines": [line]})
attempt("opening beams", "opening_beams", {"quality_id": quality, "beams_in": [{"beam_no": "OP-BM1", "ends": "4788", "length": "900", "weight": "220", "count": "30"}]})
attempt("opening grey", "opening_than", {"quality_id": quality, "pieces": [{"than_no": "OP-TH1", "meters": "80", "grade": "A", "cost_per_m": "100"}]})
attempt("opening packed", "opening_lot", {"quality_id": quality, "kind": "packed", "piece_length_m": "2.5", "lots": [{"lot_no": "OP-PK1", "quantity": "20", "grade": "A", "cost_per_unit": "300"}]})
attempt("opening waste", "opening_waste", {"waste_source": "bana", "lbs": "15"})

cards("end")
for row in stock.yarn_stock(conn, OWNER, today=DAY):
    print("   yarn end:", row["lot_no"], {k: str(row[k]) for k in ("received", "sent", "returned", "issued", "purchase_return", "use_change", "adjusted", "balance")})
for row in stock.beam_stock(conn, OWNER):
    print("   beam end:", row["beam_no"], row["source"], row["sizing_output"], row["status"], str(row["meters_left"]))
rows, total = stock.movements(conn, OWNER, StockFilter(), 0, 5)
print("== movements", total, [(r["place"], str(r["quantity"]), r["source"], r["reference"]) for r in rows])
for row in stock.grey_cloth_by_than(conn, OWNER, today=DAY):
    print("   than:", row["than_no"], row["grade"], str(row["meters"]), str(row["in_stock"]), row["status"])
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
    print("shot", name)


def slug(text: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in text.lower()).strip("_")


for key in ("stock_summary", "yarn_stock", "beam_stock", "grey_cloth_stock", "waste", "than_tools",
            "yarn_use_change", "stock_adjustment", "opening_stock", "movement_history"):  # fmt: skip
    window.open_page(f"inventory.{key}")
    settle()
    page = window.pages.currentWidget()
    shot(window, f"inv_{key}.png")
    if isinstance(page, QTabWidget):
        for index in range(1, page.count()):
            page.setCurrentIndex(index)
            settle()
            shot(window, f"inv_{key}_{slug(page.tabText(index))}.png")
        page.setCurrentIndex(0)

for key, doc in (("than_tools", split), ("yarn_use_change", use), ("stock_adjustment", adjust)):
    window.open_page(f"inventory.{key}")
    settle()
    page = window.pages.currentWidget()
    page.load(doc)
    shot(window, f"inv_{key}_entry.png")
    page.table.clicked.emit(page.model.index(0, 0))
    settle()
    if page.detail is not None:
        shot(page.detail, f"inv_{key}_detail.png")
        page.detail.close()
    page.new()
    combos = [c for c in page.form.findChildren(QComboBox) if c.isVisibleTo(window) and c.count() > 1]
    if combos:
        combos[0].showPopup()
        settle()
        shot(combos[0].view().window(), f"inv_{key}_dropdown.png")
        combos[0].hidePopup()
client = one("SELECT id FROM party WHERE id=?", w.client)
attempt("opening waste for a client", "opening_waste", {"owner": "client", "party_id": client, "waste_source": "sizing", "lbs": "7"})
print("== TH-0001 movements:", [tuple(r) for r in conn.execute("SELECT source_type, place, quantity FROM stock_movement WHERE than_id=?", (thans[0],))])
for m in conn.execute("SELECT owner, quantity FROM stock_movement_live WHERE place='waste' AND CAST(quantity AS REAL)=7"):
    print("== client opening waste stored with owner:", m["owner"])
# -- waste columns after a sale, and an edit of an old adjustment ------------
for row in stock.waste_by_source(conn, OWNER):
    if row["balance"] or row["in_lbs"]:
        print("== waste row:", {k: str(v) for k, v in row.items()})
data = {"date": DAY, "place": "bana_store", "lot_id": bana, "counted": "273", "adjust_reason": "Year-end count (typo fixed)"}
w.svc.save("stock_adjustment", data, doc_id=adjust, reason="Fix the wording", accept_warnings=True)
print("== adjustment after editing only the reason:")
books(adjust)
print("   bana now:", ledger.stock_balance(conn, "bana_store", lot_id=bana, owner="own"))
for label, doc in (("use change", use), ("adjustment", adjust)):
    try:
        w.svc.cancel(doc, "test cancel")
        print(f"CASE cancel {label}: cancelled")
    except Exception as exc:  # noqa: BLE001
        print(f"CASE cancel {label}: {type(exc).__name__}: {exc}")


# -- what a sale of waste made, and what cancelling allows ---------------------
for row in conn.execute("SELECT doc_no, id FROM document WHERE doc_type='other_sale'"):
    print("== other sale", row["doc_no"])
    for m in conn.execute("SELECT place, quantity, unit FROM stock_movement WHERE source_id=?", (row["id"],)):
        print("   stock:", m["place"], m["quantity"], m["unit"])
    for b in conn.execute("SELECT total FROM bill_live WHERE source_id=?", (row["id"],)):
        print("   bill total:", b["total"])
piece = one("SELECT id FROM than WHERE than_no='TH-0007-1'")
attempt("regrade a split piece", "than_tool", {"tool": "regrade", "than_id": piece, "new_grade": "B", "tool_reason": "Check"})
for title, doc in (("split whose piece was used", split), ("regrade", regrade), ("fent", fent), ("waste reuse", reuse), ("waste sale by disposal", sell), ("opening yarn", opening)):
    try:
        w.svc.cancel(doc, "test cancel")
        print(f"CASE cancel {title}: cancelled")
    except Exception as exc:  # noqa: BLE001
        print(f"CASE cancel {title}: {type(exc).__name__}: {exc}")
print("screenshots done")
