"""Main window: PRD menu tree on the left, one page per sub-menu, sync status in the status bar."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from stockflow import APP_NAME, __version__
from stockflow.domain.menu import MENU, SubMenu
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.conflict_service import ConflictService
from stockflow.services.inventory import StockFilter
from stockflow.services.ops import TYPES
from stockflow.services.user_admin_service import AdminGateway, RoleAdminService, UserAdminService
from stockflow.ui.pages import stock_page
from stockflow.ui.pages.conflicts import ConflictsDialog
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.loom_board import LoomBoardPage
from stockflow.ui.pages.master_page import MasterPage
from stockflow.ui.pages.operations import PAGES, SPECS, PaymentPage
from stockflow.ui.pages.parties import PartiesPage
from stockflow.ui.pages.payables import PayablesPage
from stockflow.ui.pages.placeholder import PlaceholderPage
from stockflow.ui.pages.production import ProductionPage
from stockflow.ui.pages.roles import RolesPage
from stockflow.ui.pages.sizing_output import SizingOutputTabs
from stockflow.ui.pages.stock_page import StockPage, StockTabs, SummaryPage
from stockflow.ui.pages.users import UsersPage

_KEY = Qt.ItemDataRole.UserRole


class MainWindow(QMainWindow):
    sign_out_requested = Signal()

    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        gateway: AdminGateway | None = None,
        attachments: Path | None = None,
    ) -> None:
        super().__init__()
        self.attachments = attachments  # where photos wait for upload
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.resize(1200, 760)
        self.nav = QTreeWidget()
        self.nav.setHeaderHidden(True)
        self.nav.setMaximumWidth(300)
        self.pages = QStackedWidget()
        self._pages: dict[str, QWidget] = {}
        self._items: dict[str, QTreeWidgetItem] = {}
        can = session.permissions.can
        for module in MENU:  # menus a role cannot view are not built at all (PERM-01)
            subs = [sub for sub in module.subs if can(sub.key)]
            if not subs and (module.subs or not can(module.key)):
                continue
            top = QTreeWidgetItem([module.label])
            self.nav.addTopLevelItem(top)
            if not module.subs:  # Dashboard: the module itself is the page
                self._add_page(module.key, top, PlaceholderPage(module.label))
            for sub in subs:
                item = QTreeWidgetItem(top, [sub.label])
                self._add_page(sub.key, item, self._make_page(sub, conn, session, gateway))
        self.nav.expandAll()
        self.nav.currentItemChanged.connect(self._show_item)
        split = QSplitter()
        split.addWidget(self.nav)
        split.addWidget(self.pages)
        split.setStretchFactor(1, 1)
        self.setCentralWidget(split)

        self.sync_label = QLabel("Starting...")
        self.role_label = QLabel(f"{session.full_name} | Role: {session.role}")
        self.statusBar().addWidget(self.sync_label, 1)
        self.statusBar().addPermanentWidget(self.role_label)
        self.offline_label = QLabel("Offline sign-in")
        self.offline_label.setToolTip("Signed in without the server. Entries are kept here and uploaded later.")
        if session.offline:
            self.statusBar().addPermanentWidget(self.offline_label)
        else:
            self.offline_label.hide()
        self.conn, self.session = conn, session
        self.conflicts_dialog: ConflictsDialog | None = None
        self.conflicts_btn = QPushButton("Sync conflicts")
        self.conflicts_btn.clicked.connect(self.open_conflicts)
        self.statusBar().addPermanentWidget(self.conflicts_btn)
        self._update_conflicts()
        self.sign_out_btn = QPushButton("Sign out")
        self.sign_out_btn.clicked.connect(self.sign_out_requested)
        if session.user_id is not None:  # not for the developer shortcut
            self.statusBar().addPermanentWidget(self.sign_out_btn)
        else:
            self.sign_out_btn.hide()
        if self._items:
            self.open_page(next(iter(self._items)))

    def _make_page(
        self, sub: SubMenu, conn: sqlite3.Connection, session: Session, gateway: AdminGateway | None
    ) -> QWidget:
        if sub.key == "masters.parties":
            return PartiesPage(conn, session)
        for master in masters.MASTERS.values():
            if sub.key == master.perm:
                return MasterPage(conn, session, master)
        if sub.key in PAGES:
            return PAGES[sub.key](conn, session, store=self.attachments)
        if sub.key == "operations.sizing_output":
            return SizingOutputTabs(conn, session, store=self.attachments)
        if sub.key == "operations.daily_production":
            return ProductionPage(conn, session)
        if sub.key == "operations.loom_status":
            return LoomBoardPage(conn, session)
        if sub.key == "finance.payables":
            payables = PayablesPage(conn, session)
            payables.pay_requested.connect(self._pay_bill)
            return payables
        inventory = self._inventory_page(sub.key, conn, session)
        if inventory is not None:
            return inventory
        if sub.key == "admin.users":
            return UsersPage(UserAdminService(gateway))
        if sub.key == "admin.roles":
            return RolesPage(RoleAdminService(gateway))
        return PlaceholderPage(sub.label)

    def _inventory_page(self, key: str, conn: sqlite3.Connection, session: Session) -> QWidget | None:
        """The Inventory screens (Part 6) and the two links they share: drill to movements, open the source entry."""
        page: QWidget
        if key == "inventory.stock_summary":
            page = SummaryPage(conn, session)
        elif key == "inventory.grey_cloth_stock":
            page = StockTabs(
                ("By Quality", StockPage(conn, session, stock_page.CLOTH_BY_QUALITY)),
                ("By Than", StockPage(conn, session, stock_page.CLOTH_BY_THAN)),
            )
        elif key == "inventory.waste":
            page = StockTabs(
                ("Waste Stock", StockPage(conn, session, stock_page.WASTE)),
                ("Waste Sale", DocumentPage(conn, session, SPECS["waste_sale"], store=self.attachments)),
            )
        else:
            view = {
                "inventory.yarn_stock": stock_page.YARN,
                "inventory.beam_stock": stock_page.BEAMS,
                "inventory.movement_history": stock_page.MOVEMENTS,
            }.get(key)
            if view is None:
                return None
            page = StockPage(conn, session, view)
        page.drill_requested.connect(self._show_movements)  # type: ignore[attr-defined]
        if hasattr(page, "source_requested"):
            page.source_requested.connect(self._open_source)
        return page

    @Slot(object)
    def _show_movements(self, wanted: object) -> None:
        page = self._pages.get("inventory.movement_history")
        if isinstance(page, StockPage) and isinstance(wanted, StockFilter):
            self.open_page("inventory.movement_history")
            page.apply(wanted)

    @Slot(str)
    def _open_source(self, source_id: str) -> None:
        """Stock Movement History: the Reference opens the entry that made the movement (§3.7)."""
        row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (source_id,)).fetchone()
        kind = TYPES.get(row[0]) if row else None
        if kind is None or kind.menu not in self._pages:
            return  # a movement of a role's own screen it may not open, or one without a document
        self.open_page(kind.menu)
        opener = getattr(self._pages[kind.menu], "load", None)
        if callable(opener):
            opener(source_id)

    def _add_page(self, key: str, item: QTreeWidgetItem, page: QWidget) -> None:
        item.setData(0, _KEY, key)
        self._items[key], self._pages[key] = item, page
        self.pages.addWidget(page)

    def _show_item(self, item: QTreeWidgetItem | None, _previous: QTreeWidgetItem | None = None) -> None:
        if item is None:
            return
        key = item.data(0, _KEY)
        if key is None:  # a module heading: show its first sub-menu
            child = item.child(0)
            if child is not None:
                self.nav.setCurrentItem(child)
            return
        self.pages.setCurrentWidget(self._pages[key])

    def open_page(self, key: str) -> None:
        self.nav.setCurrentItem(self._items[key])

    def page(self, key: str) -> QWidget:
        return self._pages[key]

    def current_key(self) -> str:
        item = self.nav.currentItem()
        return str(item.data(0, _KEY)) if item is not None else ""

    @Slot(str, str)
    def _pay_bill(self, party_id: str, bill_id: str) -> None:
        page = self._pages.get("finance.make_payment")
        if not isinstance(page, PaymentPage):
            return
        self.open_page("finance.make_payment")
        page.reload()
        page.open_for(party_id, bill_id)

    def _update_conflicts(self) -> None:
        """The link is for the signed-in Owner, and only while there is something to resolve."""
        owner = self.session.role == "owner" and self.session.user_id is not None
        count = len(ConflictService(self.conn, self.session).list_open()) if owner else 0
        self.conflicts_btn.setText(f"Sync conflicts ({count})")
        self.conflicts_btn.setVisible(count > 0)

    def open_conflicts(self) -> None:
        self.conflicts_dialog = ConflictsDialog(self.conn, self.session, self)
        self.conflicts_dialog.resolved.connect(self._conflict_resolved)
        self.conflicts_dialog.open()

    def _conflict_resolved(self) -> None:
        self._update_conflicts()
        self._reload_masters()

    def _reload_masters(self) -> None:
        kinds = (
            MasterPage, DocumentPage, SizingOutputTabs, ProductionPage, LoomBoardPage, PayablesPage,
            StockPage, StockTabs, SummaryPage,
        )  # fmt: skip
        for page in self._pages.values():
            if isinstance(page, kinds):
                page.reload()

    def on_sync_status(self, s: dict) -> None:
        self._update_conflicts()
        if s.get("pulled"):
            self._reload_masters()  # show what other PCs saved
        state = {True: "Online", False: "Offline", None: "Local only"}[s.get("online")]
        text = f"{state} | Not yet synced: {s.get('pending', 0)}"
        if s.get("rejected") or s.get("conflict"):
            text += f" | Needs attention: {s.get('rejected', 0)} rejected, {s.get('conflict', 0)} conflicts"
        self.sync_label.setText(f"{text} | {s.get('message', '')}")
