"""Main window: PRD menu tree on the left, one page per sub-menu, sync status in the status bar."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow import APP_NAME, __version__, branding
from stockflow.domain import money
from stockflow.domain.menu import MENU, SubMenu
from stockflow.domain.session import Session
from stockflow.services import masters, min_stock
from stockflow.services.conflict_service import ConflictService
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import is_on, menu_on
from stockflow.services.inventory import StockFilter
from stockflow.services.ops import TYPES, DocumentService
from stockflow.services.settings_service import read
from stockflow.services.user_admin_service import AdminGateway, RoleAdminService, UserAdminService
from stockflow.ui import brand, freshness
from stockflow.ui.nav import nav_tree
from stockflow.ui.pages import stock_page
from stockflow.ui.pages.advances import AdvancesPage
from stockflow.ui.pages.approvals import ApprovalsDialog
from stockflow.ui.pages.attendance import AttendancePage
from stockflow.ui.pages.audit_log import AuditLogPage
from stockflow.ui.pages.conflicts import ConflictsDialog
from stockflow.ui.pages.contract_sheet import ContractSheetPage
from stockflow.ui.pages.dashboard import DashboardPage
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.earnings import EarningsPage
from stockflow.ui.pages.feature_control import FeatureControlPage
from stockflow.ui.pages.field_help import FieldHelpPage
from stockflow.ui.pages.field_visibility import FieldVisibilityPage
from stockflow.ui.pages.finance import (
    CostSheetPage,
    FinanceTabs,
    PayablesTabs,
    ReceiptPage,
    ReceivablesTabs,
    ReportList,
    finance_page,
)
from stockflow.ui.pages.gate_register import GateRegisterPage
from stockflow.ui.pages.integrity_check import IntegrityCheckPage
from stockflow.ui.pages.loom_status import LoomStatusTabs
from stockflow.ui.pages.master_page import MasterPage
from stockflow.ui.pages.min_stock import MinStockDialog
from stockflow.ui.pages.operations import PAGES, DispatchPage, PaymentPage, WasteDisposalPage, WasteSalePage
from stockflow.ui.pages.parties import PartiesPage
from stockflow.ui.pages.pay_worker import PayWorkerPage
from stockflow.ui.pages.payables import PayablesPage
from stockflow.ui.pages.payment_auth import PaymentInvoicesPage
from stockflow.ui.pages.placeholder import PlaceholderPage
from stockflow.ui.pages.processor_stock import ProcessorStockPage
from stockflow.ui.pages.production import ProductionPage
from stockflow.ui.pages.reports import ReportsPage
from stockflow.ui.pages.roles import RolesPage
from stockflow.ui.pages.salary_sheet import SalarySheetPage
from stockflow.ui.pages.settings import SettingsPage
from stockflow.ui.pages.sizing_output import SizingOutputTabs
from stockflow.ui.pages.stock_page import StockPage, StockTabs, SummaryPage
from stockflow.ui.pages.users import UsersPage
from stockflow.ui.pages.worker_ledger import WorkerLedgerPage

_KEY = Qt.ItemDataRole.UserRole
_OWNER_ONLY = ("admin.feature_control", "admin.field_visibility", "admin.field_help")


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
        freshness.watch(conn)  # before any list or picker is built (SYNC-09)
        self.attachments = attachments  # where photos wait for upload, and downloaded ones are kept
        self.gateway = gateway
        self._pending = 0
        money.set_places(read(conn, "rounding"))
        product = f"{APP_NAME} " if branding.current.company_name else ""
        divider = " | " if product else " "
        self.setWindowTitle(brand.title(f"{divider}{product}{__version__}"))
        self.resize(1200, 760)
        screen = self.screen().availableGeometry()
        if screen.width() < 1280 or screen.height() < 800:  # a laptop: use all of it
            self.setWindowState(Qt.WindowState.WindowMaximized)
        self.nav = nav_tree()
        self.pages = QStackedWidget()
        self._pages: dict[str, QWidget] = {}  # built on first use: see page()
        self._builders: dict[str, Callable[..., QWidget]] = {}  # no bound method: that would keep the window alive
        self._items: dict[str, QTreeWidgetItem] = {}
        can = session.permissions.can
        for module in MENU:  # neither a menu the role cannot view (PERM-01) nor a switched-off one
            subs = [sub for sub in module.subs if can(sub.key) and menu_on(conn, sub.key)]
            if session.role != "owner":  # Owner only, whatever a custom role was granted (PERM-16)
                subs = [sub for sub in subs if sub.key not in _OWNER_ONLY]
            if not subs and (module.subs or not can(module.key)):
                continue
            top = QTreeWidgetItem([module.label])
            self.nav.addTopLevelItem(top)
            if not module.subs:  # Dashboard: the module itself is the page
                self._add_page(module.key, top, partial(DashboardPage, conn, session))
            for sub in subs:
                item = QTreeWidgetItem(top, [sub.label])
                item.setToolTip(0, sub.label)  # long labels are cut
                self._add_page(
                    sub.key, item, partial(MainWindow._make_page, sub=sub, conn=conn, session=session, gateway=gateway)
                )
        self.nav.expandAll()
        self.nav.currentItemChanged.connect(self._show_item)
        split = QSplitter()
        side = QWidget()
        column = QVBoxLayout(side)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        head = brand.header(56)
        if head:
            column.addWidget(head)
        column.addWidget(self.nav, 1)
        split.addWidget(side)
        split.addWidget(self.pages)
        split.setStretchFactor(1, 1)
        split.setSizes([220, 980])
        split.setHandleWidth(1)
        split.setChildrenCollapsible(False)
        self.pages.setContentsMargins(12, 10, 12, 8)
        self.setCentralWidget(split)

        self.sync_label = QLabel("Starting...")
        self.role_label = QLabel(f"{session.full_name} | Role: {session.role}")
        self.sync_label.setMinimumWidth(1)  # a long message is cut, never widens the window
        self.statusBar().addWidget(self.sync_label)
        self.statusBar().addPermanentWidget(self.role_label)
        self.offline_label = QLabel("Offline sign-in")
        self.offline_label.setToolTip("Signed in without the server. Entries are kept here and uploaded later.")
        if session.offline:
            self.statusBar().addPermanentWidget(self.offline_label)
        else:
            self.offline_label.hide()
        self.conn, self.session = conn, session
        self.approvals_dialog: ApprovalsDialog | None = None
        self.approvals_btn = QPushButton("Approvals")
        self.approvals_btn.clicked.connect(self.open_approvals)
        self.statusBar().addPermanentWidget(self.approvals_btn)
        self._update_approvals()
        self.min_stock_dialog: MinStockDialog | None = None
        self.low_stock_btn = QPushButton()
        self.low_stock_btn.setProperty("state", "warn")
        self.low_stock_btn.clicked.connect(self.open_min_stock)
        self.statusBar().addPermanentWidget(self.low_stock_btn)
        self._seen: tuple[int, int] | None = None
        self.stock_watch = QTimer(self)  # entries saved on this PC or by the sync thread
        self.stock_watch.timeout.connect(self._update_low_stock)
        self.stock_watch.start(2000)
        self._update_low_stock()
        self.conflicts_dialog: ConflictsDialog | None = None
        self.conflicts_btn = QPushButton("Sync conflicts")
        self.conflicts_btn.setProperty("state", "warn")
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
        if sub.key in ("finance.payment_invoices", "finance.payment_approval"):
            return PaymentInvoicesPage(
                conn, session, store=self.attachments, gateway=gateway, approval=sub.key.endswith("approval")
            )
        if sub.key == "masters.parties":
            return PartiesPage(conn, session)
        if sub.key == "masters.process_types":  # one menu, three masters (§8.4)
            tabs = (
                ("Process Types", masters.PROCESS_TYPE),
                ("Designs", masters.DESIGN),
                ("Packing Specs", masters.PACKING_SPEC),
            )
            return StockTabs(*((t, MasterPage(conn, session, m, store=self.attachments)) for t, m in tabs))
        for master in masters.MASTERS.values():
            if sub.key == master.perm:
                return MasterPage(conn, session, master, store=self.attachments)
        if sub.key == "sales.gatepass_register":
            return GateRegisterPage(conn, session)
        if sub.key in PAGES:
            return PAGES[sub.key](conn, session, store=self.attachments)
        if sub.key == "operations.sizing_output":
            return SizingOutputTabs(conn, session, store=self.attachments)
        if sub.key == "operations.daily_production":
            return ProductionPage(conn, session)
        if sub.key == "processing.processor_stock":
            return ProcessorStockPage(conn, session)
        if sub.key == "payroll.earnings":
            return EarningsPage(conn, session, store=self.attachments)
        if sub.key == "payroll.attendance":
            return AttendancePage(conn, session)
        if sub.key == "payroll.contract_sheet":
            return ContractSheetPage(conn, session)
        if sub.key == "payroll.salary_sheet":
            return SalarySheetPage(conn, session)
        if sub.key == "payroll.worker_ledger":
            return WorkerLedgerPage(conn, session)
        if sub.key == "payroll.pay_worker":
            return PayWorkerPage(conn, session)
        if sub.key == "payroll.advances":
            return AdvancesPage(conn, session, store=self.attachments)
        if sub.key == "operations.loom_status":
            return LoomStatusTabs(conn, session)
        finance = finance_page(sub.key, conn, session, self.attachments)
        if finance is not None:
            if isinstance(finance, PayablesTabs):
                finance.pay_requested.connect(self._pay_bill)
            elif isinstance(finance, ReceivablesTabs):
                finance.receive_requested.connect(self._receive_bill)
            return finance
        inventory = self._inventory_page(sub.key, conn, session)
        if inventory is not None:
            return inventory
        if sub.key.startswith("reports."):
            return ReportsPage(conn, session, sub.key.partition(".")[2])
        if sub.key == "admin.settings":
            settings = SettingsPage(conn, session)
            settings.saved.connect(self._reload_masters)
            return settings
        if sub.key == "admin.audit_log":
            return AuditLogPage(conn, session, gateway=gateway)
        if sub.key == "admin.feature_control":
            return FeatureControlPage(conn, session)
        if sub.key == "admin.field_visibility":
            return FieldVisibilityPage(conn, session, roles=RoleAdminService(gateway), users=UserAdminService(gateway))
        if sub.key == "admin.field_help":
            return FieldHelpPage(conn, session)
        if sub.key == "admin.integrity_check":
            return IntegrityCheckPage(conn, session, gateway=gateway)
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
            grey = (stock_page.CLOTH_BY_QUALITY, stock_page.CLOTH_BY_THAN)
            stages = [("Grey", grey)]
            if is_on(conn, "processing"):
                stages += [("Printed", stock_page.PRINTED_VIEWS), ("Packed", stock_page.PACKED_VIEWS),
                           ("Fents", stock_page.FENT_VIEWS)]  # fmt: skip
            cloth_tabs: list[tuple[str, QWidget]] = [
                (title, StockTabs(("By Quality", StockPage(conn, session, a)),
                                  ("By Item", StockPage(conn, session, b))))
                for title, (a, b) in stages
            ]  # fmt: skip
            cloth_tabs.append(("Where-Is", StockPage(conn, session, stock_page.WHERE_IS)))
            page = StockTabs(*cloth_tabs)
        elif key == "inventory.waste":
            tabs: list[tuple[str, QWidget]] = [("Waste Stock", StockPage(conn, session, stock_page.WASTE))]
            tabs.append(("Disposal", WasteDisposalPage(conn, session, store=self.attachments)))
            saved = conn.execute("SELECT 1 FROM document WHERE doc_type='waste_sale' LIMIT 1").fetchone()
            if is_on(conn, "legacy_waste_sale") or saved:  # legacy (ADR-0004): saved sales stay readable
                tabs.append(("Waste Sale", WasteSalePage(conn, session, store=self.attachments)))
            page = StockTabs(*tabs)
        else:
            view = {
                "inventory.yarn_stock": stock_page.YARN,
                "inventory.beam_stock": stock_page.BEAMS,
                "inventory.movement_history": stock_page.MOVEMENTS,
            }.get(key)
            if view is None:
                return None
            page = StockPage(conn, session, view)
            if key == "inventory.yarn_stock" and min_stock.offered(conn, session):
                page.add_action("Minimum Bags", self.open_min_stock)
        page.drill_requested.connect(self._show_movements)  # type: ignore[attr-defined]
        if hasattr(page, "source_requested"):
            page.source_requested.connect(self._open_source)
        return page

    @Slot(object)
    def _show_movements(self, wanted: object) -> None:
        page = self._page_if_listed("inventory.movement_history")
        if isinstance(page, StockPage) and isinstance(wanted, StockFilter):
            self.open_page("inventory.movement_history")
            page.apply(wanted)

    @Slot(str)
    def _open_source(self, source_id: str) -> None:
        """Stock Movement History: the Reference opens the Detail View of the entry that made it (§3.7, INV-09)."""
        page = self._page_if_listed("inventory.movement_history")
        if not isinstance(page, StockPage):
            return

        def ref(row: dict) -> Ref | None:
            found = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (row["source_id"],)).fetchone()
            if found is None or not self.session.permissions.can(TYPES[found[0]].menu):
                return None  # a movement of a screen this role may not open, or one without a document
            return Ref(DOCUMENT, row["source_id"])

        show_detail(
            page,
            self.conn,
            self.session,
            rows_of(page.model, ref),
            page.table.currentIndex().row(),
            edit=self._edit_entry,
            can_edit=lambda ref: self._page_of(ref) is not None,
            changed=self._reload_masters,
        )

    def _page_of(self, ref: Ref) -> tuple[str, Callable[[str], None]] | None:
        row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (ref.id,)).fetchone()
        kind = TYPES.get(row[0]) if row else None
        if kind is None or kind.menu not in self._items:
            return None
        opener = getattr(self.page(kind.menu), "load", None)
        return (kind.menu, opener) if callable(opener) else None

    def _edit_entry(self, ref: Ref) -> None:
        found = self._page_of(ref)
        if found:
            self.open_page(found[0])
            found[1](ref.id)

    def _add_page(self, key: str, item: QTreeWidgetItem, build: Callable[..., QWidget]) -> None:
        item.setData(0, _KEY, key)
        self._items[key], self._builders[key] = item, build

    def page(self, key: str) -> QWidget:
        """The page of a menu key, built the first time it is wanted. Building all 70 took half a minute at start."""
        page = self._pages.get(key)
        if page is not None:
            return page
        build = self._builders[key]
        ours = getattr(build, "func", None) is MainWindow._make_page
        page = build(self) if ours else build()
        for entries in [page, *page.findChildren(DocumentPage)]:  # lists inside tabs too
            if isinstance(entries, DocumentPage):
                entries.pay_requested.connect(self._pay_bill)  # a signal: no reference cycle
        self._pages[key] = page
        self.pages.addWidget(page)
        return page

    def _show_item(self, item: QTreeWidgetItem | None, _previous: QTreeWidgetItem | None = None) -> None:
        if item is None:
            return
        key = item.data(0, _KEY)
        if key is None:  # a module heading: show its first sub-menu
            child = item.child(0)
            if child is not None:
                self.nav.setCurrentItem(child)
            return
        self.pages.setCurrentWidget(self.page(key))

    def _page_if_listed(self, key: str) -> QWidget | None:
        return self.page(key) if key in self._items else None

    def open_page(self, key: str) -> None:
        self.nav.setCurrentItem(self._items[key])

    def current_key(self) -> str:
        item = self.nav.currentItem()
        return str(item.data(0, _KEY)) if item is not None else ""

    def collect_now(self, sale_id: str) -> None:
        """The buyer takes the goods at once: a gatepass with everything of this sale, ready for the vehicle."""
        holder = self._page_if_listed("sales.dispatch_gatepass")
        if not isinstance(holder, DispatchPage):
            return
        page = holder.widget(0)
        if isinstance(page, DocumentPage) and page.grid:
            self.open_page("sales.dispatch_gatepass")
            holder.setCurrentIndex(0)
            page.reload()
            page.new()
            page.grid.add_line({"item": f"{sale_id}|*"})

    def open_than_tool(self, than_id: str) -> None:
        page = self._page_if_listed("inventory.than_tools")
        if isinstance(page, DocumentPage):
            self.open_page("inventory.than_tools")
            page.reload()
            page.new()
            page.form.field("than_id").set_value(than_id)

    @Slot(str, str)
    def _pay_bill(self, party_id: str, bill_id: str) -> None:
        page = self._page_if_listed("finance.make_payment")
        if not isinstance(page, PaymentPage):
            return
        self.open_page("finance.make_payment")
        page.reload()
        page.open_for(party_id, bill_id)

    @Slot(str, str)
    def _receive_bill(self, party_id: str, bill_id: str) -> None:
        page = self._page_if_listed("finance.receive_payment")
        if not isinstance(page, ReceiptPage):
            return
        self.open_page("finance.receive_payment")
        page.reload()
        page.open_for(party_id, bill_id)

    def _update_conflicts(self) -> None:
        """The link is for the signed-in Owner, and only while there is something to resolve."""
        owner = self.session.role == "owner" and self.session.user_id is not None
        count = len(ConflictService(self.conn, self.session).list_open()) if owner else 0
        self.conflicts_btn.setText(f"Sync conflicts ({count})")
        self.conflicts_btn.setVisible(count > 0)

    def _update_approvals(self) -> None:
        """The queue is the signed-in Owner's (PERM-17), and shown only while something waits."""
        owner = self.session.role == "owner" and self.session.user_id is not None
        count = len(DocumentService(self.conn, self.session).requests()) if owner else 0
        self.approvals_btn.setText(f"Approvals ({count})")
        self.approvals_btn.setVisible(count > 0)

    def _update_low_stock(self) -> None:
        """Worked out again only when the database has changed since the last look."""
        changed = (self.conn.total_changes, self.conn.execute("PRAGMA data_version").fetchone()[0])
        if changed == self._seen:
            return
        self._seen = changed
        found = min_stock.report(self.conn, self.session)
        self.low_stock_btn.setText(f"Low bag stock ({len(found.alerts)})")
        self.low_stock_btn.setToolTip(min_stock.summary(found))
        self.low_stock_btn.setVisible(bool(found.alerts))

    def open_min_stock(self) -> None:
        self.min_stock_dialog = MinStockDialog(self.conn, self.session, self)
        self.min_stock_dialog.finished.connect(lambda _=0: self._update_low_stock())
        self.min_stock_dialog.open()

    def open_approvals(self) -> None:
        self.approvals_dialog = ApprovalsDialog(self.conn, self.session, self)
        self.approvals_dialog.page.decided.connect(self._request_decided)
        self.approvals_dialog.open()

    def _request_decided(self) -> None:
        self._update_approvals()
        self._reload_masters()

    def open_conflicts(self) -> None:
        self.conflicts_dialog = ConflictsDialog(self.conn, self.session, self)
        self.conflicts_dialog.resolved.connect(self._conflict_resolved)
        self.conflicts_dialog.open()

    def _conflict_resolved(self) -> None:
        self._update_conflicts()
        self._reload_masters()

    def _reload_masters(self) -> None:
        kinds = (
            MasterPage, DocumentPage, SizingOutputTabs, ProductionPage, LoomStatusTabs, PayablesPage, FinanceTabs,
            ReportList, CostSheetPage, DashboardPage,
            StockPage, StockTabs, SummaryPage, FeatureControlPage, AdvancesPage,
            FieldVisibilityPage, FieldHelpPage, IntegrityCheckPage, ReportsPage, AuditLogPage, SettingsPage,
        )  # fmt: skip
        for page in self._pages.values():
            if isinstance(page, kinds):
                page.reload()

    def on_sync_status(self, s: dict) -> None:
        if s.get("pulled"):
            money.set_places(read(self.conn, "rounding"))
        self._update_conflicts()
        self._update_approvals()
        self._update_low_stock()
        if s.get("pulled"):
            self._reload_masters()  # show what other PCs saved
        elif s.get("pending", 0) != self._pending:  # sent: show what the server issued, keep the form as typed
            for page in self._pages.values():
                if isinstance(page, MasterPage):
                    page.model.reload()
        self._pending = s.get("pending", 0)
        state = {True: "Online", False: "Offline", None: "Local only"}[s.get("online")]
        text = f"{state} | Not yet synced: {s.get('pending', 0)}"
        if s.get("rejected") or s.get("conflict"):
            text += f" | Needs attention: {s.get('rejected', 0)} rejected, {s.get('conflict', 0)} conflicts"
        self.sync_label.setText(" | ".join(part for part in (text, s.get("message", "")) if part))
        pill = {True: "online", False: "offline", None: ""}[s.get("online")]
        if self.sync_label.property("state") != pill:  # repolish only on a change
            self.sync_label.setProperty("state", pill)
            self.sync_label.style().polish(self.sync_label)
