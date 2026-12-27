"""Capture the Cancel "Reason" prompt of the Unpack Detail View, on a throwaway database. The prompt is closed
with Cancel, so nothing is changed.

    uv run python tools/docs_capture_prompt.py
"""

from __future__ import annotations

import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

app = QApplication([])

from golden_support import Golden  # noqa: E402
from ops_support import OWNER  # noqa: E402

from stockflow import branding  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services import detail_service  # noqa: E402
from stockflow.ui import theme  # noqa: E402
from stockflow.ui.pages.detail_view import DetailView  # noqa: E402

branding.load()
theme.apply(app, branding.current.colors)
conn = connect(Path(tempfile.mkdtemp()) / "prompt.db")
migrate(conn)
w = Golden(conn)
w.weaving()
w.processing()
doc = w.save("unpack", {"date": date(2026, 12, 22), "lot_id": w.klot(), "units": "8", "unpack_reason": "Loose"})

ref = detail_service.Ref(detail_service.DOCUMENT, doc)
view = DetailView(conn, OWNER, lambda n: ref if n == 0 else None)  # Next asks until it gets None
view.resize(900, 640)
view.show()


def grab() -> None:
    box = app.activeModalWidget()
    assert isinstance(box, QDialog), box
    box.grab().save(str(ROOT / "docs" / "manual" / "screenshots" / "unpack_cancel_prompt.png"))
    print("captured", box.windowTitle())
    box.reject()


QTimer.singleShot(700, grab)
view.cancel_entry()
print("status after:", conn.execute("SELECT status FROM document WHERE id=?", (doc,)).fetchone()[0])
