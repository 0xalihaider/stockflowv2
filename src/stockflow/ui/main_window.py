"""Main window: sidebar with the 9 PRD modules, stacked pages, sync status in the status bar."""

from __future__ import annotations

import sqlite3

from PySide6.QtWidgets import QLabel, QListWidget, QMainWindow, QSplitter, QStackedWidget, QWidget

from stockflow import APP_NAME, __version__
from stockflow.ui.pages.parties import PartiesPage
from stockflow.ui.pages.placeholder import PlaceholderPage

# PRD v2 Part 3 §3.1 menu tree (module -> sub-menus)
MODULES: dict[str, list[str]] = {
    "Dashboard": [],
    "Operations": [
        "Bora Entry",
        "Sizing Input",
        "Sizing Output",
        "Beam Loading",
        "Daily Production",
        "Doffing",
        "Loom Status Board",
        "Job Work Orders",
    ],
    "Inventory": [
        "Stock Summary",
        "Yarn Stock",
        "Beam Stock",
        "Grey Cloth Stock",
        "Waste Stock and Waste Sale",
        "Stock Adjustment",
        "Stock Movement History",
    ],
    "Sales": ["Sales Invoice", "Sales Return", "Job Work Delivery and Conversion Bill"],
    "Finance": [
        "Payables",
        "Make Payment",
        "Receivables",
        "Receive Payment",
        "Party Ledger",
        "Cheque Register",
        "Cash and Bank Book",
        "Daily Expenses",
        "Staff Salaries",
        "Weaver Wages",
        "Advances",
        "Monthly Cost Sheet",
    ],
    "Gate": ["Gatepass Inward", "Gatepass Outward", "Gatepass Register"],
    "Masters": ["Parties", "Quality Master", "Looms", "Employees", "Expense Heads", "Cash and Bank Accounts"],
    "Reports": ["Production", "Stock", "Wastage", "Finance", "Cost and Profit"],
    "Admin": ["Users", "Roles and Permissions", "Audit Log", "Settings"],
}


class MainWindow(QMainWindow):
    def __init__(self, conn: sqlite3.Connection, role: str, user_id: str | None) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.resize(1200, 760)
        self.nav = QListWidget()
        self.nav.setMaximumWidth(200)
        self.pages = QStackedWidget()
        for module, subs in MODULES.items():
            self.nav.addItem(module)
            page: QWidget = PartiesPage(conn, role, user_id) if module == "Masters" else PlaceholderPage(module, subs)
            self.pages.addWidget(page)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        split = QSplitter()
        split.addWidget(self.nav)
        split.addWidget(self.pages)
        split.setStretchFactor(1, 1)
        self.setCentralWidget(split)

        self.sync_label = QLabel("Starting...")
        self.role_label = QLabel(f"Role: {role}")
        self.statusBar().addWidget(self.sync_label, 1)
        self.statusBar().addPermanentWidget(self.role_label)
        self.nav.setCurrentRow(0)

    def on_sync_status(self, s: dict) -> None:
        state = {True: "Online", False: "Offline", None: "Local only"}[s.get("online")]
        text = f"{state} | Not yet synced: {s.get('pending', 0)}"
        if s.get("rejected") or s.get("conflict"):
            text += f" | Needs attention: {s.get('rejected', 0)} rejected, {s.get('conflict', 0)} conflicts"
        self.sync_label.setText(f"{text} | {s.get('message', '')}")
