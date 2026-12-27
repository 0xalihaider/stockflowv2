"""List every place where a Detail View shows an internal ID. Read only, on throwaway databases.

    uv run python tools/docs_sweep_raw_ids.py

It reruns the documentation scenario scripts (with screenshot saving switched off), then builds the Detail View of
every entry, lot, beam and than they made, and reports each text that holds an ID. At the end it repeats the sweep
with `processed_lot` added to the name lookup in memory, to test that explanation; no file is changed.
"""

from __future__ import annotations

import contextlib
import io
import re
import runpy
import sys
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "tools")]

from PySide6.QtGui import QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])
QPixmap.save = lambda *a, **k: True  # keep the existing screenshots

from ops_support import OWNER  # noqa: E402

from stockflow.services import detail_service as ds  # noqa: E402
from stockflow.ui.pages.detail_view import item_layout, layout_of  # noqa: E402

ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SCRIPTS = ("docs_scenarios.py", "docs_processing.py", "docs_inventory.py")


def sweep(conn, found: dict, seen: dict) -> None:
    refs = [(r["doc_type"], ds.Ref(ds.DOCUMENT, r["id"]), layout_of(r["doc_type"]))
            for r in conn.execute("SELECT id, doc_type FROM document")]  # fmt: skip
    for kind, view in (("yarn_lot", "yarn_lot"), ("beam", "beam"), ("than", "than")):
        refs += [(kind, ds.Ref(kind, r["id"]), item_layout(kind)) for r in conn.execute(f"SELECT id FROM {view}")]  # noqa: S608
    for kind, ref, layout in refs:
        d = ds.detail(conn, OWNER, ref, layout)
        seen[kind] += 1
        for label, value in d.summary:
            if ID.search(value):
                found[(kind, "Summary", label)].add(ID.sub("<id>", value)[:90])
        for tab, tables in (("Lines", d.lines), ("Effects", d.effects)):
            for table in tables:
                for row in table.rows:
                    for column, value in zip(table.headers, row, strict=False):
                        if ID.search(value):
                            found[(kind, tab, str(column))].add(ID.sub("<id>", value)[:90])
        for row in d.history:
            for value in row:
                if ID.search(value):
                    found[(kind, "History", "")].add(ID.sub("<id>", value)[:90])


def report(title: str, connections: list) -> None:
    found, seen = defaultdict(set), defaultdict(int)
    for conn in connections:
        sweep(conn, found, seen)
    print(f"== {title}: {sum(seen.values())} views of {len(seen)} kinds")
    print("   kinds:", ", ".join(sorted(seen)))
    for key in sorted(found):
        print("  ", key, sorted(found[key])[0])


connections = []
for name in SCRIPTS:
    with contextlib.redirect_stdout(io.StringIO()):
        made = runpy.run_path(str(ROOT / "tools" / name), run_name="__main__")
    conns = [v for v in made.values() if type(v).__name__ == "Connection"]
    print(name, "databases:", len(conns))
    connections += conns
# cases the scenario scripts do not make: an adjustment of a processed lot
from golden_support import Golden  # noqa: E402

from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services.ops.service import TYPES  # noqa: E402

extra = connect(Path(tempfile.mkdtemp()) / "extra.db")
migrate(extra)
world = Golden(extra).weaving().processing()
world.sales_and_money()
world.save("stock_adjustment", {"date": date(2026, 12, 22), "place": "printed", "processed_lot_id": world.plot(300),
                                "counted": "1", "adjust_reason": "sweep"})  # fmt: skip
connections.append(extra)
made_kinds = {r[0] for conn in connections for r in conn.execute("SELECT DISTINCT doc_type FROM document")}
print("entry types never made, so not swept:", ", ".join(sorted(set(TYPES) - made_kinds)) or "none")
report("as the app is", connections)
ds._NAMED = (*ds._NAMED, ("processed_lot", "id", "lot_no"))
report("with processed_lot added in memory", connections)
ds._NAMED = ds._NAMED[:-1]


# P2: cancel an entry that made lots or beams, then look at its Effects tab
def beams(world):
    world.bora()
    return world.sizing_output(world.sizing_input())


def direct(world):
    world.bora()
    q = world.quality
    line = {"beam_no": "DB-9", "ends": "4788", "length": "500", "weight": "100", "count": "30"}
    return world.save("direct_beam", {"date": date(2026, 12, 22), "party_id": world.sizer, "owner": "own",
                                      "quality_id": q, "rate": "100", "beams_in": [line]})  # fmt: skip


def opening_beams(world):
    line = {"beam_no": "OB-9", "ends": "4788", "length": "500", "weight": "100", "count": "30"}
    return world.save("opening_beams", {"date": date(2026, 12, 22), "owner": "own", "quality_id": world.quality,
                                        "beams_in": [line]})  # fmt: skip


def opening_yarn(world):
    line = {"lot_no": "OY-9", "yarn_type": "Cotton", "count": "30", "use": "Tana", "total_lbs": "10", "cost_per_lb": "1"}  # noqa: E501
    return world.save("opening_yarn", {"date": date(2026, 12, 22), "owner": "own", "lines": [line]})


print("== P2: Effects tab after cancel")
for name, build in (("bora_entry", lambda w: w.bora()), ("sizing_input", lambda w: (w.bora(), w.sizing_input())[1]),
                    ("sizing_output", beams), ("direct_beam", direct), ("opening_beams", opening_beams),
                    ("opening_yarn", opening_yarn)):  # fmt: skip
    conn = connect(Path(tempfile.mkdtemp()) / "cancel.db")
    migrate(conn)
    world = Golden(conn)
    doc = build(world)
    world.svc.cancel(doc, "sweep")
    d = ds.detail(conn, OWNER, ds.Ref(ds.DOCUMENT, doc), layout_of(name))
    hit = any(ID.search(v) for table in d.effects for row in table.rows for v in row)
    print("  ", name, "IDs shown" if hit else "none")
