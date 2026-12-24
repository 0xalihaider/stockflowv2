"""Time the main operations on the reference factory PC (P14-01). Uses a throwaway folder, never real data.

Usage: QT_QPA_PLATFORM=offscreen uv run python tools/benchmark.py [entries]
"""

import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from PySide6.QtWidgets import QApplication

from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import books
from stockflow.services.ops import DocumentService
from stockflow.services.party_service import PartyService
from stockflow.services.reconciliation import run_checks
from stockflow.ui import theme
from stockflow.ui.main_window import MainWindow

BUDGET = {"cold start": 4.0, "40 saves": 8.0, "stock and ledger": 1.0}  # seconds


def timed(name: str, work):
    start = time.perf_counter()
    result = work()
    seconds = time.perf_counter() - start
    limit = BUDGET.get(name)
    verdict = "" if limit is None else ("ok" if seconds <= limit else f"OVER {limit}s")
    print(f"{name:20} {seconds:8.2f}s {verdict}")
    return result


def main(entries: int) -> None:
    app = QApplication.instance() or QApplication([])
    theme.apply(app)  # as the app does: a stylesheet makes building widgets several times slower
    owner = Session.builtin("owner", "benchmark")
    with tempfile.TemporaryDirectory() as home:
        path = Path(home) / "bench.sqlite3"

        def start():
            conn = connect(path)
            migrate(conn)
            window = MainWindow(conn, owner)
            window.show()
            app.processEvents()
            return conn, window

        conn, window = timed("cold start", start)
        party = PartyService(conn, owner).create(
            {"party_name": "Bench Mills", "party_type": "Company", "roles": ["Supplier"]}
        )
        service = DocumentService(conn, owner)

        def save(number: int) -> None:
            line = {"yarn_type": "Cotton", "count": "30", "use": "Tana", "lot_no": f"T-{number}", "bags": "5",
                    "lbs_per_bag": "100", "rate_per_10": "3000"}  # fmt: skip
            service.save(
                "bora_entry",
                {"date": date.today(), "party_id": party, "owner": "own", "credit_days": 30, "lines": [line]},
                accept_warnings=True,
            )

        timed("40 saves", lambda: [save(n) for n in range(40)])
        timed(f"{entries} more saves", lambda: [save(n) for n in range(40, 40 + entries)])
        timed("stock and ledger", lambda: (books.stock_balance(conn, "yarn_store"), books.party_balance(conn, party)))
        timed("integrity check", lambda: run_checks(conn, owner))
        window.close()
        conn.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
