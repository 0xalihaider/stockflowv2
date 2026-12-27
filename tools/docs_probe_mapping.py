"""Runtime evidence for Technical_Mapping.md section 2a: set grid cells through the real widgets' model (setData, not keystrokes), fill the
header fields, click the real Save button on a throwaway database, print what was stored.

    QT_QPA_PLATFORM=offscreen uv run python tools/docs_probe_mapping.py
"""

# ruff: noqa
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
import json, tempfile
from datetime import date
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
app = QApplication([])
from golden_support import Golden
from ops_support import OWNER
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS, DirectBeamPage, DoffingPage, UnpackPage

conn = connect(Path(tempfile.mkdtemp()) / "probe.db"); migrate(conn)
w = Golden(conn); w.weaving(); w.processing()
D = date(2026, 12, 22)

def typed(cls, key, header, values):
    """Header first, then the grid, as a person does: Doffing refills the grid until Manual % is chosen."""
    page = DocumentPage(conn, OWNER, SPECS[key]) if cls is DocumentPage else cls(conn, OWNER)
    fill(page, header)
    page.grid.model.clear()
    page.grid.add_line()
    keys = [c.name for c in page.grid.model.columns]
    for name, value in values.items():
        col = keys.index(name)
        ok = page.grid.model.setData(page.grid.model.index(0, col), value, Qt.ItemDataRole.EditRole)
        print("  typed", type(page).__name__, repr(page.grid.model.columns[col].label), "->", name, value[:8], ok)
    lines = page.data()[page.spec.lines_key]
    print("  page.data()[%r] =" % page.spec.lines_key, lines)
    return page


def fill(page, header):
    for name, value in header.items():
        page.form.field(name).set_value(value)
        print("  header", name, "->", repr(page.form.field(name).value())[:40])


def press_save(page):
    """Click the real Save button."""
    page.confirm = lambda warnings: print("  Save anyway? popup:", warnings) or True
    page.last_saved = None
    page.save_btn.click()
    print("  Save button message:", page.message.text())
    assert page.last_saved, "Save button did not save"
    return page.last_saved

def show(doc, key):
    data = json.loads(conn.execute("SELECT data FROM document WHERE id=?", (doc,)).fetchone()[0])
    print("  stored document.data[%r] =" % key, data.get(key))
    for t in ("stock_movement", "worker_line"):
        for r in conn.execute("SELECT * FROM %s WHERE source_id=?" % t, (doc,)):
            r = dict(r)
            print("  ", t, {k: v for k, v in r.items() if k in ("place", "quantity", "unit", "beam_id", "employee_id", "kind", "amount", "rate", "source_type") and v not in (None, "")})
    return data

for cls, key, head, beam_no in (
    (DocumentPage, "opening_beams", {"quality_id": w.quality, "owner": "own"}, "PRB-1"),
    (DirectBeamPage, "direct_beam", {"party_id": w.sizer, "quality_id": w.quality, "rate": "100"}, "PRB-2")):
    print("==", key)
    page = typed(cls, key, {"date": D} | head, {"beam_no": beam_no, "ends": "4001", "length": "701", "weight": "181", "count": "31"})
    doc = press_save(page)
    data = show(doc, "beams_in")
    row = conn.execute("SELECT * FROM beam WHERE beam_no=?", (beam_no,)).fetchone()
    print("  view beam:", {k: row[k] for k in ("beam_no", "ends", "length", "weight", "yarn_lbs", "count", "status")})

print("== doffing")
w.save("beam_loading", {"date": date(2026, 12, 21), "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
w.production(date=D, meters="100", bana_lbs="0", weaver_id=w.akram)
page = typed(DoffingPage, "doffing", {"date": D, "loom_id": w.loom, "meters": "37", "grade": "A", "split_method": "manual"}, {"employee_id": w.nadeem, "pct": "100"})
doc = press_save(page)
print("  akram", w.akram[:8], "nadeem", w.nadeem[:8]); show(doc, "shares")

print("== unpack (repack)")
page = typed(UnpackPage, "unpack", {"date": D, "lot_id": w.klot(), "units": "8", "unpack_reason": "probe", "repack": True,
                        "piece_length_m": "2", "pieces": "7", "fents": "0"}, {"employee_id": w.bilal, "pieces": "7"})
doc = press_save(page)
print("  bilal", w.bilal[:8]); show(doc, "packers")
