"""Run the training course (docs/manual/guides/07-training) through the real screens on a throw-away database.

    uv run python tools/docs_demo.py            run, check every number, take screenshots, fill the course pages
    uv run python tools/docs_demo.py --check    run and check; fail if a course page is out of date; write nothing

Every form is filled through its own widgets and saved with its own button. The field tables, the "what the program
recorded" lists and the "how to verify" tables of the course are written from this run, between
`<!-- demo:NAME -->` and `<!-- /demo -->`. The rest of each page is written by hand.

All names are invented DEMO DATA. The script never opens the real data folder and never connects to a server.
"""

# ruff: noqa: E501  (long lines keep one form field on one line)
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from itertools import groupby, pairwise
from pathlib import Path
from typing import Any

for _name in [n for n in os.environ if n.startswith("STOCKFLOW_")]:
    del os.environ[_name]  # no server, no real data folder
HOME = Path(tempfile.mkdtemp(prefix="stockflow-demo-"))
os.environ["STOCKFLOW_HOME"] = str(HOME)
if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)
else:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QTabWidget, QToolButton, QWidget  # noqa: E402

from stockflow import branding  # noqa: E402
from stockflow.config import AppPaths  # noqa: E402
from stockflow.domain import field_help  # noqa: E402
from stockflow.domain.money import display  # noqa: E402
from stockflow.domain.session import Session  # noqa: E402
from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services import books, dashboard  # noqa: E402
from stockflow.services.detail_service import Ref  # noqa: E402
from stockflow.services.ops.service import TYPES  # noqa: E402
from stockflow.services.reconciliation import run_checks  # noqa: E402
from stockflow.ui import responsive, theme  # noqa: E402
from stockflow.ui.forms import CheckField, DateField, DropdownField, Field, MultiField, ShiftWeaversField  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402
from stockflow.ui.pages.detail_view import DetailView  # noqa: E402
from stockflow.ui.pages.document_page import DocumentPage  # noqa: E402
from stockflow.ui.pages.master_page import MasterPage  # noqa: E402
from stockflow.ui.pages.operations import BeamEndDialog  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "docs" / "manual" / "guides" / "07-training"
SHOTS = ROOT / "docs" / "manual" / "screenshots" / "demo"
CHECK = "--check" in sys.argv
FACTORY = "Demo Loom House"
D = Decimal

PLACES = {
    "tana_store": "Tana store", "bana_store": "Bana store", "at_sizing": "At sizing", "beams_ready": "Beams ready",
    "on_loom": "On loom (tana, meters)", "on_loom_bana": "On loom (bana)", "grey_cloth": "Grey cloth",
    "at_processor": "At processor", "printed": "Printed cloth", "packed": "Packed goods", "fents": "Fents",
    "waste": "Waste stock", "sold_awaiting_dispatch": "Sold, awaiting dispatch", "dispatched": "Dispatched",
}  # fmt: skip
UNITS = {"lbs": "Pounds"}
EXTRA = {  # fields the program itself has no help text for
    "loom.max_m_hour": "The fastest this loom can weave this cloth",
    "loom.expected_m_day": "At the efficiency target, over all shifts of a day",
}


def day(text: str) -> date:
    d, m = text.split("-")
    return date(2026, int(m), int(d))


def n(value: Any, places: int = 2) -> str:
    return display(D(str(value)), places)


def esc(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def table(head: list[str], rows: list[list[object]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return "\n".join(out + ["| " + " | ".join(esc(c) for c in row) + " |" for row in rows])


class Demo:
    """The course: fills the screens and remembers what each block of the pages must say."""

    def __init__(self) -> None:
        self.app = QApplication.instance() or QApplication([])
        paths = AppPaths.default()
        assert HOME in paths.db_path.parents, "refusing to run outside the throw-away folder"
        paths.ensure()
        self.conn = connect(paths.db_path)
        migrate(self.conn, paths.backup_dir)
        # the demo factory's name in place of the real client's name and logo
        branding.current = branding.Branding(company_name=FACTORY, colors=branding.load().colors)
        theme.apply(self.app, branding.current.colors)
        self.fitter = responsive.FitToScreen(self.app)
        self.app.installEventFilter(self.fitter)
        self.session = Session.builtin("owner")  # exactly what STOCKFLOW_DEV_ROLE=owner gives
        self.window = MainWindow(self.conn, self.session, attachments=paths.attachments_dir)
        self.window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.window.show()
        self.window.setWindowState(Qt.WindowState.WindowNoState)
        self.window.resize(1366, 850)
        self.ids: dict[str, str] = {}
        self.blocks: dict[str, str] = {}
        self.checked = 0
        self.wrong: list[str] = []
        self.shots: list[str] = []
        self.asked: list[str] = []

    # -- small helpers --------------------------------------------------------------------------------------------
    def settle(self) -> None:
        for _ in range(8):
            self.app.processEvents()

    def one(self, sql: str, *args: Any) -> Any:
        row = self.conn.execute(sql, args).fetchone()
        return row[0] if row else None

    def shot(self, widget: QWidget, name: str) -> None:
        self.settle()
        if CHECK:
            return
        SHOTS.mkdir(parents=True, exist_ok=True)
        picture = widget.grab()
        if widget is not self.window:  # a part of the window has a see-through background
            page = QPixmap(picture.size())
            page.setDevicePixelRatio(picture.devicePixelRatio())
            page.fill(QColor("white"))
            with QPainter(page) as painter:
                painter.drawPixmap(0, 0, picture)
            picture = page
        picture.save(str(SHOTS / f"{name}.png"))
        self.shots.append(name)

    def page(self, key: str, doc_type: str = "") -> Any:
        """Open a menu entry; inside tabs, the tab with this entry form."""
        self.window.open_page(key)
        self.settle()
        top = self.window.pages.currentWidget()
        if not doc_type:
            return top
        found = [p for p in [top, *top.findChildren(DocumentPage)]
                 if isinstance(p, DocumentPage) and p.spec.doc_type == doc_type]  # fmt: skip
        self.show_tab(found[0])
        return found[0]

    def show_tab(self, widget: QWidget) -> None:
        at: Any = widget
        while at is not None:
            parent = at.parentWidget()
            if isinstance(parent, QWidget) and isinstance(parent.parentWidget(), QTabWidget):
                parent.parentWidget().setCurrentWidget(at)
            at = parent
        self.settle()

    # -- what a form shows ----------------------------------------------------------------------------------------
    @staticmethod
    def label_of(form: Any, name: str) -> tuple[str, str]:
        """(label, marker) exactly as they are drawn."""
        box = form._layout.labelForField(form.field(name))
        words = [box.text()] if isinstance(box, QLabel) else [x.text() for x in box.findChildren(QLabel)]
        words = [w for w in words if w]
        return words[0], " ".join(words[1:])

    @staticmethod
    def said(widget: Field) -> str:
        """What the person sees in the field; "" when it is empty."""
        if isinstance(widget, CheckField):
            return "ticked" if widget.value() else ""
        if isinstance(widget, DropdownField):
            return widget.editor.currentText().strip() if widget.value() not in (None, "") else ""
        if isinstance(widget, DateField):
            value = widget.value()
            return f"{value:%d-%m-%Y}" if value else ""
        if isinstance(widget, MultiField):
            return ", ".join(widget.value())
        if isinstance(widget, ShiftWeaversField):
            return "; ".join(
                f"{code}: {', '.join(b.item(i).text() for i in range(b.count()) if b.item(i).checkState() == Qt.CheckState.Checked)}"
                for code, b in widget._lists.items() if code in widget.value()
            )  # fmt: skip
        value = widget.value()
        if isinstance(value, list):
            return ", ".join(value)
        return str(widget.editor.text()).strip() if hasattr(widget.editor, "text") else str(value or "")

    def form_table(self, form: Any, screen: str, why: dict[str, str]) -> str:
        rows: list[list[object]] = []
        for heading, names in form._groups or [(None, tuple(form._fields))]:
            shown = [x for x in names if form._applicable(x)]
            if not shown:
                continue
            if isinstance(heading, QToolButton):
                rows.append([f"**{heading.property('title')}** (closed group: click it to open)", "", ""])
            elif heading is not None:
                rows.append([f"**{heading.text()}**", "", ""])
            for name in shown:
                label, mark = self.label_of(form, name)
                widget = form.field(name)
                help_ = field_help.DEFAULTS.get(f"{screen}.{name}")
                meaning = help_.english if help_ else EXTRA.get(f"{screen}.{name}", "")
                text = self.said(widget)
                if name in why:
                    what, reason = (
                        (f"`{text}`" if text and text != "ticked" else "tick the box" if text else "clear it"),
                        why[name],
                    )
                elif mark == "Auto" and text:
                    what, reason = f"nothing: the program fills `{text}`", meaning
                elif text:
                    what, reason = f"leave `{text}`" if text != "ticked" else "leave ticked", meaning
                elif mark == "Auto":
                    what, reason = "leave empty: the program fills it", meaning
                else:
                    what, reason = "leave empty" if not isinstance(widget, CheckField) else "leave unticked", meaning
                rows.append([label + (f" ({'required' if mark == '*' else mark})" if mark else ""), what, reason])
        return table(["Field", "What to type or select", "Why"], rows)

    def grid_table(self, grid: Any, screen: str, why: dict[str, str], lines: list[dict[str, Any]] | None = None) -> str:
        model = grid.model
        count = model.rowCount()
        rows = []
        for number, column in enumerate(model.columns):
            if grid.view.isColumnHidden(number):
                continue
            cells = [str(model.data(model.index(r, number)) or "") for r in range(count)]
            typed = column.kind in ("text", "number", "dropdown")
            for r, line in enumerate((lines or [])[:count]):  # as it was typed: 30, not 30.00
                if column.kind == "number" and line.get(column.name):
                    cells[r] = str(line[column.name])
            help_ = field_help.DEFAULTS.get(f"{screen}.{column.name}")
            reason = why.get(column.name) or (help_.english if help_ else "")
            if not typed:
                reason = f"Calculated or copied by the program. {reason}".strip()
            by_hand = (
                [typed and column.name in (lines or [{}] * count)[r] for r in range(count)]
                if len(lines or []) >= count
                else [False] * count
            )
            shown = [
                f"`{x}`" if hand and x else x if x and not typed else f"leave {x}" if x else "empty"
                for x, hand in zip(cells, by_hand, strict=True)
            ]
            rows.append([column.label, *shown, reason])
        return table(["Column", *[f"Line {i + 1}" for i in range(count)], "Why"], rows)

    @staticmethod
    def summary_table(page: DocumentPage) -> str:
        rows = [[label, " · ".join(sorted(page.summary_text(key).split(" · ")))] for key, label in page.spec.summary
                if page.summary_shown(key) and page.summary_text(key)]  # fmt: skip
        return table(["Calculated (automatic)", "You must see"], rows) if rows else ""

    # -- filling and saving -----------------------------------------------------------------------------------------
    def fill(self, form: Any, values: dict[str, tuple[Any, str]]) -> dict[str, str]:
        for name, (value, _) in values.items():
            assert form._applicable(name), f"{name} is not on the form"
            widget = form.field(name)
            if isinstance(widget, DropdownField) and widget.editor.findData(value) < 0:
                at = widget.editor.findText(value)  # given as the person reads it
                assert at >= 0, f"{name} does not offer {value!r}"
                value = widget.editor.itemData(at)
            widget.set_value(value)
            got = form.field(name).value()
            assert got not in (None, "") or value in (None, "", False), f"{name} did not take {value!r}"
        return {name: why for name, (_, why) in values.items()}

    def cells(self, grid: Any, number: int, values: dict[str, Any]) -> None:
        names = [c.name for c in grid.model.columns]
        for name, value in values.items():
            index = grid.model.index(number, names.index(name))
            assert grid.model.setData(index, value, Qt.ItemDataRole.EditRole), f"{name} did not take {value!r}"

    def master(
        self, name: str, key: str, values: dict[str, tuple[Any, str]], *, tab: str = "", show: bool = True
    ) -> str:
        top = self.page(key)
        pages = [top] if isinstance(top, MasterPage) else top.findChildren(MasterPage)
        page = next(p for p in pages if not tab or p.master.entity == tab)
        self.show_tab(page)
        page.new()
        why = self.fill(page.form, values)
        self.settle()
        entity = page.master.entity
        text = self.form_table(page.form, entity, why)
        if show:
            page.form.expand(True)
            self.shot(page.box, name)
        self._last_master = page
        made: list[str] = []
        create = page.service.create
        page.service.create = lambda data, **kw: made.append(create(data, **kw)) or made[-1]
        page.save_btn.click()
        page.service.create = create
        self.settle()
        assert made, f"{name}: not saved; {page.missing.text()}"
        self.blocks[name] = text
        self.ids[name] = made[0]
        return made[0]

    def batch(self, name: str, key: str, records: dict[str, dict[str, Any]], *, tab: str = "") -> None:
        """More records of a master the course has already explained: one row each, only the fields to fill."""
        rows, head = [], []
        for record, values in records.items():
            self.master(record, key, {k: (v, "") for k, v in values.items()}, tab=tab, show=False)
            page = self._last_master
            page.load(self.ids[record])
            fields = list(dict.fromkeys([*head, *values]))
            head = fields
            rows.append({k: self.said(page.form.field(k)) for k in values})
            labels = {k: self.label_of(page.form, k)[0] for k in fields}
            page.new()
            del self.blocks[record]
        self.blocks[name] = table(
            [labels[k] for k in head], [[f"`{r[k]}`" if r.get(k) else "leave as it is" for k in head] for r in rows]
        )

    def doc(
        self, name: str, key: str, doc_type: str, header: dict[str, tuple[Any, str]], lines: list[dict[str, Any]] | None = None,
        *, line_why: dict[str, str] | None = None, before: Callable[[Any], None] | None = None, keep_grid: bool = False,
        photo: Path | None = None, picture: bool = True, second: tuple[str, list[dict[str, Any]], dict[str, str]] | None = None,
        window: bool = False, info: bool = False, on: Any = None,
    ) -> str:  # fmt: skip
        """One entry: fill the header, then the lines, look at it, press the save button."""
        page = on or self.page(key, doc_type)  # `on`: a form that opens from another entry
        if on is None:
            page.new()
        why = self.fill(page.form, header)
        if before:
            before(page)
        if lines is not None and not keep_grid:
            for _ in lines:
                page.grid.add_line()
        for number, line in enumerate(lines or []):
            self.cells(page.grid, number, line)
        if second:  # the packers of In-house Packing
            for number, line in enumerate(second[1]):
                getattr(page, second[0]).add_line()
                self.cells(getattr(page, second[0]), number, line)
        if photo:
            page.photo.attach(photo)
            for _ in range(500):
                self.settle()
                if not page.photo.busy:
                    break
                self.app.thread().msleep(10)
            assert page.photo.file, page.photo.preview.text()
        self.settle()
        parts = [self.form_table(page.form, doc_type, why)]
        if page.grid and page.grid.isVisibleTo(page) and page.grid.model.rowCount():
            typed = any(c.kind in ("text", "number", "dropdown") for c in page.grid.model.columns)
            said = (
                "The lines (press **Add line** for each one, then type in the cells):"
                if not (keep_grid or page.spec.fixed_lines)
                else "The lines (the program fills them; check them and type only what the table shows):"
            )
            if typed:
                parts += [said, self.grid_table(page.grid, doc_type, line_why or {}, lines)]
        if second:
            parts += [
                "The second list, the workers who did it:",
                self.grid_table(getattr(page, second[0]), doc_type, second[2], second[1]),
            ]
        summary = self.summary_table(page)
        if summary:
            parts += ["Before you save, the form shows:", summary]
        if info and page.extra_info.text().strip():
            parts += [
                "Under the form: "
                + "; ".join(f"`{x}`" for x in sorted(page.extra_info.text().splitlines()) if x.strip())
            ]
        if picture:
            page.form.expand(True)
            self.shot(self.window if window else page.box, name)
        parts += self.save(page, name)
        self.blocks[name] = "\n\n".join(parts)
        return self.ids[name]

    def save(self, page: DocumentPage, name: str) -> list[str]:
        asked: list[str] = []
        page.confirm = lambda warnings: asked.extend(warnings) or True  # type: ignore[method-assign]
        page.last_saved, before = "", self.sources()
        page.save_btn.click()
        self.settle()
        assert page.last_saved, f"{name}: not saved: {page.message.text()}"
        self.ids[name] = page.last_saved
        out = []
        if asked:
            self.asked.append(f"{name}: {asked}")
            out.append(
                "The program asks **Save anyway?** with this text; choose **Yes**: "
                + "; ".join(f"`{x}`" for x in asked)
            )
        out.append(
            f"After you press **{page.save_btn.text()}** the message is `{page.message.text()}`. The program recorded:"
        )
        out.append(self.recorded(page.last_saved, self.sources() - before))
        return out

    # -- the four books -------------------------------------------------------------------------------------------
    def item_name(self, row: Any) -> str:
        for column, table_, field in (
            ("than_id", "than", "than_no"), ("beam_id", "beam", "beam_no"), ("printed_lot_id", "processed_lot", "lot_no"),
            ("packed_lot_id", "processed_lot", "lot_no"), ("fent_lot_id", "processed_lot", "lot_no"), ("lot_id", "yarn_lot", "lot_no"),
        ):  # fmt: skip
            if row[column]:
                return str(self.one(f"SELECT {field} FROM {table_} WHERE id=?", row[column]) or "")  # noqa: S608
        return f"{row['waste_source']} waste".replace("_", " ") if row["waste_source"] else ""

    def sources(self) -> set[str]:
        """Every entry that has a line in one of the four books."""
        books_ = ("stock_movement_live", "ledger_line_live", "cash_line_live", "worker_line_live")
        return {r[0] for b in books_ for r in self.conn.execute(f"SELECT DISTINCT source_id FROM {b}") if r[0]}  # noqa: S608

    def recorded(self, doc_id: str, also: set[str] | None = None) -> str:
        """What one entry, and the entries it made by itself (such as the payment of Paid Now), wrote in the books."""
        rows: list[list[object]] = []
        for source in {doc_id, *(also or ())}:
            rows += self.lines_from(source)
        order = ["Stock", "Party Ledger", "Cash and Bank Book", "Worker Ledger"]
        rows.sort(key=lambda r: (order.index(str(r[0])), str(r[1]), str(r[2])))
        return (
            table(["Book", "Item", "Change"], rows)
            if rows
            else "Nothing in the stock or money books; only the entry itself."
        )

    def lines_from(self, doc_id: str) -> list[list[object]]:
        rows: list[list[object]] = []
        for m in self.conn.execute("SELECT * FROM stock_movement_live WHERE source_id=?", (doc_id,)):
            q = D(m["quantity"])
            rows.append(["Stock", f"{PLACES.get(m['place'], m['place'])}: {self.item_name(m)}",
                         f"{'+' if q > 0 else '-'}{n(abs(q))} {UNITS.get(m['unit'], m['unit'])}"])  # fmt: skip
        for m in self.conn.execute("SELECT * FROM ledger_line_live WHERE source_id=?", (doc_id,)):
            who = self.one("SELECT party_name FROM party WHERE id=?", m["party_id"])
            side = "Debit" if D(str(m["debit"])) else "Credit"
            rows.append(["Party Ledger", who, f"{side} {n(D(str(m['debit'])) or D(str(m['credit'])))}"])
        for m in self.conn.execute("SELECT * FROM cash_line_live WHERE source_id=?", (doc_id,)):
            into = D(str(m["money_in"]))
            rows.append(["Cash and Bank Book", self.one("SELECT name FROM account WHERE id=?", m["account_id"]),
                         f"In {n(into)}" if into else f"Out {n(m['money_out'])}"])  # fmt: skip
        for m in self.conn.execute("SELECT * FROM worker_line_live WHERE source_id=?", (doc_id,)):
            rate = f" = {n(m['quantity'])} × {n(m['rate'])}" if m["quantity"] and m["rate"] else ""
            rows.append(["Worker Ledger", self.one("SELECT name FROM employee WHERE id=?", m["employee_id"]),
                         f"{str(m['kind']).replace('_', ' ').capitalize()} {n(m['amount'])}{rate}"])  # fmt: skip
        return rows

    def party(self, name: str) -> Decimal:
        return books.party_balance(self.conn, self.ids[name])

    def account(self, name: str) -> Decimal:
        return books.account_balance(self.conn, self.ids[name])

    def worker(self, name: str) -> Decimal:
        return books.worker_balance(self.conn, self.ids[name])

    def stock(self, place: str, **keys: str) -> Decimal:
        return books.stock_balance(self.conn, place, **keys)

    def verify(self, name: str, rows: list[tuple[str, str, Any, str]]) -> None:
        """(where to look, what, the program's figure, the figure the course prints). A difference fails the run."""
        shown = []
        for where, what, actual, expected in rows:
            got = n(actual) if isinstance(actual, Decimal | int) else str(actual)
            self.checked += 1
            if got != expected:
                self.wrong.append(f"{name}: {what}: the program says {got}, the course says {expected}")
            shown.append([where, what, f"**{got}**"])
        self.blocks[f"{name}.verify"] = table(["Open", "Look for", "You must see"], shown)

    # -- the pages --------------------------------------------------------------------------------------------------
    def write(self) -> None:
        used, stale = set(), []
        for path in sorted(COURSE.glob("*.md")):
            old = path.read_text(encoding="utf-8")

            def put(match: re.Match[str], path: Path = path) -> str:
                name = match.group(1)
                if name not in self.blocks:
                    self.wrong.append(f"{path.name}: there is no block {name}")
                    return match.group(0)
                used.add(name)
                return f"<!-- demo:{name} -->\n\n{self.blocks[name]}\n\n<!-- /demo -->"

            new = re.sub(r"<!-- demo:([\w.]+) -->.*?<!-- /demo -->", put, old, flags=re.S)
            if new != old:
                stale.append(path.name)
                if not CHECK:
                    path.write_text(new, encoding="utf-8", newline="\n")
        if dump := os.environ.get("DOCS_DEMO_DUMP"):
            Path(dump).write_text("\n\n".join(f"=== {k}\n{v}" for k, v in self.blocks.items()), encoding="utf-8")
        unused = sorted(set(self.blocks) - used)
        print(f"docs_demo: {self.checked} figures checked, {len(self.wrong)} wrong; {len(self.shots)} screenshots")
        print(f"docs_demo: pages {'out of date' if CHECK else 'written'}: {', '.join(stale) or 'none'}")
        if unused:
            print("docs_demo: blocks on no page: " + ", ".join(unused))
        for line in self.wrong:
            print("  WRONG " + line)
        if self.wrong or (CHECK and stale):
            sys.exit(1)


# -- the scenario ---------------------------------------------------------------------------------------------------
def opening(c: Demo) -> None:
    """Page 02: Settings and every master."""
    settings = c.page("admin.settings")
    settings.tabs.setCurrentIndex(0)
    settings.service.set("factory_name", FACTORY)
    settings.reload()
    c.shot(c.window, "settings_factory")
    since = day("01-11")

    c.master("cash", "masters.accounts", {
        "name": ("Demo Cash", "The cash box of the factory."),
        "type": ("Cash", "Cash accounts can be counted with Daily Cash Closing."),
        "opening_balance": ("100000", "The money in the box on the day the books start."),
        "opening_date": (since, "The course starts on 1 November 2026."),
    })  # fmt: skip
    c.batch("accounts", "masters.accounts", {
        "bank": {"name": "Demo Bank", "type": "Bank", "opening_balance": "1000000", "opening_date": since},
    })  # fmt: skip
    c.master("supplier", "masters.parties", {
        "party_name": ("Demo Yarn Traders", "The business you buy yarn from."),
        "party_type": ("Company", "Company or person; it is information only."),
        "roles": (["Supplier"], "The role decides on which screens the party can be chosen."),
        "phone": ("0300-0000001", "An invented number."),
        "city": ("Demo City", "An invented city."),
        "credit_days": ("30", "Their bills are due 30 days after the bill date."),
    })  # fmt: skip
    c.batch("parties", "masters.parties", {
        "sizer": {"party_name": "Demo Sizing Works", "roles": ["Sizing Unit"], "credit_days": "15", "default_rate": "6000"},
        "printer": {"party_name": "Demo Print House", "roles": ["Printer"], "credit_days": "30"},
        "buyer": {"party_name": "Demo Cloth Buyer", "roles": ["Buyer"], "credit_days": "30", "credit_limit": "200000"},
        "client": {"party_name": "Demo Job Client", "roles": ["Job Work Client"], "credit_days": "15"},
        "spares": {"party_name": "Demo Spares Store", "roles": ["Supplier"], "credit_days": "30"},
        "scrap": {"party_name": "Demo Scrap Buyer", "roles": ["Waste Buyer"]},
    })  # fmt: skip
    c.master("quality", "masters.qualities", {
        "tana_count": ("30", "Warp yarn thickness. 30 is finer than 20."),
        "tana_yarn_type": ("Cotton", "The warp material."),
        "bana_count": ("30", "Weft yarn thickness."),
        "bana_yarn_type": ("Cotton", "The weft material."),
        "epi": ("76", "Warp threads in one inch of width."),
        "ppi": ("68", "Weft threads in one inch of length."),
        "width_in": ("63", "Finished width in inches."),
        "weave": ("Plain", "The simplest weave."),
        "sale_rate": ("260", "Copied to a sale of grey cloth when you leave the rate empty."),
        "rate_packed": ("900", "Copied to a sale of packed pieces."),
        "conversion_rate": ("0.45", "For job work; not used for this quality in the course."),
    })  # fmt: skip
    c.batch("qualities", "masters.qualities", {
        "quality2": {"tana_count": "20", "tana_yarn_type": "Cotton", "bana_count": "20", "bana_yarn_type": "Cotton",
                     "epi": "60", "ppi": "60", "width_in": "63", "weave": "Plain"},
    })  # fmt: skip
    c.master("bashir", "masters.employees", {
        "name": ("Bashir Demo", "The name on lists, slips and the Worker Ledger."),
        "job": ("Weaver", "The job picks the rate on the Contract Rate Card."),
        "pay_type": ("Contract", "Paid for the work done, not by the month."),
        "contract_basis": ("Per meter of cloth", "A weaver is paid per meter doffed."),
        "joining_date": (since, "Information; a salary worker's pay starts here."),
    })  # fmt: skip
    meter = {"job": "Weaver", "pay_type": "Contract", "contract_basis": "Per meter of cloth", "joining_date": since}
    c.batch("contract_workers", "masters.employees", {
        "imran": {"name": "Imran Demo"} | meter,
        "tariq": {"name": "Tariq Demo"} | meter,
        "yusuf": {"name": "Yusuf Demo", "job": "Fitter", "pay_type": "Contract", "contract_basis": "Per beam fitted", "joining_date": since},
        "kamal": {"name": "Kamal Demo", "job": "Packer", "pay_type": "Contract", "contract_basis": "Per piece packed", "joining_date": since},
    })  # fmt: skip
    c.master("hamid", "masters.employees", {
        "name": ("Hamid Demo", "A worker paid by the month."),
        "job": ("Supervisor", "The work this person does."),
        "pay_type": ("Salary", "Paid by the month, on the Salary Sheet."),
        "rate": ("45000", "The salary for a full month."),
        "joining_date": (since, "Days before this date are not paid."),
    })  # fmt: skip
    c.batch("salary_workers", "masters.employees", {
        "naveed": {"name": "Naveed Demo", "job": "Guard", "pay_type": "Salary", "rate": "42000", "joining_date": since},
    })  # fmt: skip
    c.master("rate_a", "payroll.rate_card", {
        "job": ("Weaver", "The rate is for this job."),
        "basis": ("Per meter of cloth", "Pay = meters × rate."),
        "rate": ("20", "Rupees for one meter."),
        "effective_from": (since, "Used for work done from this date."),
        "quality_id": (c.ids["quality"], "Only for this cloth. Another cloth has its own rate."),
    })  # fmt: skip
    c.batch("rates", "payroll.rate_card", {
        "rate_b": {"job": "Weaver", "basis": "Per meter of cloth", "rate": "15", "effective_from": since,
                   "quality_id": c.ids["quality"], "grade": "B"},
        "rate_2": {"job": "Weaver", "basis": "Per meter of cloth", "rate": "12", "effective_from": since,
                   "quality_id": c.ids["quality2"]},
        "rate_fit": {"job": "Fitter", "basis": "Per beam fitted", "rate": "500", "effective_from": since},
        "rate_pack": {"job": "Packer", "basis": "Per piece packed", "rate": "15", "effective_from": since},
    })  # fmt: skip
    c.master("loom1", "masters.looms", {
        "loom_no": ("L-01", "The number painted on the loom."),
        "loom_type": ("Air Jet", "The type sets the speed and can choose the pay rate."),
        "width_in": ("75", "Must be at least the reed width of the cloth (66.15 in)."),
        "hall": ("Hall 1", "Where it stands."),
        "weavers": ({"Morning": [c.ids["bashir"]], "Night": [c.ids["imran"]]}, "Filled in for you on Beam Loading and Daily Production."),
        "rpm": ("600", "Picks per minute. The program does not know a speed for Air Jet, so type it."),
        "efficiency_target": ("85", "What you expect from this loom. It gives the expected meters per day."),
        "preview_quality": (c.ids["quality"], "Only to look at the speed below. It is not saved."),
    })  # fmt: skip
    c.batch("looms", "masters.looms", {
        "loom2": {"loom_no": "L-02", "loom_type": "Normal Power Loom", "width_in": "72", "hall": "Hall 1",
                  "weavers": {"Morning": [c.ids["tariq"]]}},
    })  # fmt: skip
    printing = c.one("SELECT id FROM process_type WHERE name='Printing'")
    c.master("design", "masters.process_types", {
        "design_no": ("D-101", "The number on the screen or the artwork."),
        "name": ("Blue Leaf", "Its name."),
        "process_type_id": (printing, "This design is for printing."),
        "standard_rate": ("30", "Copied as the printing rate per meter."),
    }, tab="design")  # fmt: skip
    c.master("spec", "masters.process_types", {
        "name": ("Suit 2.5 m", "What you call this packing."),
        "piece_length_m": ("2.5", "Cloth in one piece."),
        "pieces_per_pack": ("1", "Pieces in one pack."),
        "material_cost_per_piece": ("5", "Bag and label. Added to the cost of each piece."),
    }, tab="packing_spec")  # fmt: skip
    c.master("electric", "masters.expense_heads", {
        "name": ("Demo Electricity", "The kind of cost."),
        "cost_group": ("Variable", "It rises when you weave more. Fixed costs do not."),
    })  # fmt: skip
    c.batch("heads", "masters.expense_heads", {
        "tea": {"name": "Demo Tea and Food", "cost_group": "Fixed"},
        "repair": {"name": "Demo Loom Spares", "cost_group": "Variable"},
    })  # fmt: skip


def purchase(c: Demo) -> None:
    """Page 03: Bora Entry and Yarn Purchase Return."""
    c.doc("bora", "operations.bora_entry", "bora_entry", {
        "date": (day("02-11"), "The day the yarn came. New forms start with today, so change it."),
        "party_id": (c.ids["supplier"], "Who sent the yarn. The bill goes on this ledger."),
        "invoice_no": ("DYT-501", "The number on the supplier's paper."),
        "paid_now": ("35000", "Money given to the supplier today."),
        "paid_from": (c.ids["bank"], "The account the money leaves."),
        "vehicle_no": ("DEMO-101", "Information for the gate."),
    }, [
        {"yarn_type": "Cotton", "count": "30", "use": "Tana", "lot_no": "T-01", "bags": "5", "lbs_per_bag": "100", "rate_per_10": "3500"},
        {"yarn_type": "Cotton", "count": "30", "use": "Bana", "lot_no": "B-01", "bags": "5", "lbs_per_bag": "100", "rate_per_10": "3200"},
    ], line_why={
        "use": "Tana goes to the Tana store, Bana to the Bana store.",
        "lot_no": "Your name for this batch. It must be new.",
        "weighed_lbs": "Leave it empty when your scale agrees with the bill.",
        "rate_per_10": "Yarn is priced per 10 Pounds. Rate per Bag and Amount follow.",
    })  # fmt: skip
    c.ids["T-01"] = c.one("SELECT id FROM yarn_lot WHERE lot_no='T-01'")
    c.ids["B-01"] = c.one("SELECT id FROM yarn_lot WHERE lot_no='B-01'")
    c.doc("yarn_return", "operations.purchase_return", "yarn_return", {
        "date": (day("03-11"), "The day the yarn goes back."),
        "party_id": (c.ids["supplier"], "Choose the supplier first; the next list then shows only their entries."),
        "entry_id": (c.ids["bora"], "The purchase you are returning from."),
        "lot_id": (c.ids["B-01"], "Only lots of that entry with yarn left are listed."),
        "lbs": ("50", "Half a bag goes back, so type Pounds, not bags."),
        "return_reason": ("Weak yarn", "Printed on the return challan."),
    })  # fmt: skip
    c.verify("purchase", [
        ("Inventory > Yarn Stock", "T-01, Tana store", c.stock("tana_store", lot_id=c.ids["T-01"]), "500.00"),
        ("Inventory > Yarn Stock", "B-01, Bana store", c.stock("bana_store", lot_id=c.ids["B-01"]), "450.00"),
        ("Finance > Party Ledger", "Demo Yarn Traders, closing balance (minus = you owe them)", c.party("supplier"), "-284,000.00"),
        ("Finance > Cash and Bank Book", "Demo Bank, closing balance", c.account("bank"), "965,000.00"),
    ])  # fmt: skip


def sizing(c: Demo) -> None:
    """Page 04: Sizing Input, Sizing Output, Direct Beam Receipt."""
    c.doc("sizing_input", "operations.sizing_input", "sizing_input", {
        "date": (day("04-11"), "The day the yarn leaves."),
        "party_id": (c.ids["sizer"], "The sizing unit. Its rate per beam is copied."),
        "quality_id": (c.ids["quality"], "The cloth the beams are for. It gives the number of ends."),
        "beam_length": ("540", "Tana meters on one beam."),
        "beams": ("3", "How many beams you ordered."),
    }, [{"lot_id": c.ids["T-01"], "bags": "4"}], line_why={"lot_id": "The tana lot you send.", "bags": "4 bags of 100 Pounds."})  # fmt: skip
    c.doc("sizing_output", "operations.sizing_output", "sizing_output", {
        "date": (day("06-11"), "The day the beams came back."),
        "input_id": (c.ids["sizing_input"], "Which sizing order this belongs to."),
        "returned": ("55", "Yarn the sizing unit did not use and gave back."),
    }, [{"beam_no": f"BM-0{i}", "ends": "4788", "length": "540", "weight": "125"} for i in (1, 2, 3)],
        line_why={"beam_no": "The number chalked on the beam. It must be new.", "weight": "Weight with size on it, so more than the yarn in it."})  # fmt: skip
    c.doc("direct_beam", "operations.direct_beam_receipt", "direct_beam", {
        "date": (day("07-11"), "The day the beam came."),
        "party_id": (c.ids["sizer"], "Who sold you the ready beam."),
        "owner": ("own", "You bought it, so it is yours."),
        "quality_id": (c.ids["quality"], "The cloth it is for."),
        "rate": ("15000", "Price of one beam."),
    }, [{"beam_no": "DB-01", "ends": "4788", "length": "216", "count": "30", "weight": "50"}])  # fmt: skip
    for beam in ("BM-01", "BM-02", "BM-03", "DB-01"):
        c.ids[beam] = c.one("SELECT id FROM beam WHERE beam_no=?", beam)
    c.verify("sizing", [
        ("Inventory > Yarn Stock", "T-01, Tana store", c.stock("tana_store", lot_id=c.ids["T-01"]), "155.00"),
        ("Inventory > Waste Stock and Waste Disposal", "Sizing waste, Pounds", c.stock("waste", waste_source="sizing"), "8.39"),
        ("Inventory > Beam Stock", "Beams with status Ready", c.one("SELECT count(*) FROM beam WHERE status='Ready'"), "4.00"),
        ("Finance > Party Ledger", "Demo Sizing Works, closing balance", c.party("sizer"), "-33,000.00"),
    ])  # fmt: skip


def weave_shift(
    c: Demo,
    when: str,
    shift: str,
    meters: str,
    bana: str,
    loom: str = "L-01",
    lot: str = "B-01",
    stop: tuple[str, str] | None = None,
) -> list[str]:
    """One shift on the Shift grid."""
    page = c.page("operations.daily_production")
    page.findChild(QTabWidget).setCurrentIndex(0)
    page.date.set_value(day(when))
    page.shift.set_value(shift)
    row = next(i for i, x in enumerate(page.grid.model.rows) if x["loom_no"] == loom)
    c.cells(
        page.grid,
        row,
        {"meters": meters, "bana_lot_id": c.ids[lot], "bana_lbs": bana}
        | (dict(zip(("stop_min", "stop_reason"), stop, strict=True)) if stop else {}),
    )
    c.settle()
    model = page.grid.model
    shown = [str(model.data(model.index(row, i)) or "") for i in range(model.columnCount())]
    c._grid_page = page
    if when == "10-11":
        c.shot(c.window, "shift_grid")
    page.confirm = lambda warnings: c.asked.append(f"{when} {shift}: {warnings}") or True
    page.save_btn.click()
    c.settle()
    assert page.message.text() == "1 saved", page.message.text()
    return [when + "-2026", shift, *shown]


def shift_table(c: Demo, name: str, rows: list[list[str]]) -> None:
    heads = [x.label for x in c._grid_page.grid.model.columns]
    keep = [i for i in range(len(heads)) if any(r[i + 2] for r in rows)]
    c.blocks[name] = table(
        ["Date", "Shift", *[heads[i] for i in keep]],
        [[r[0], r[1], *[r[i + 2] or "leave empty" for i in keep]] for r in rows],
    )


def than(c: Demo, name: str, when: str, loom: str, meters: str = "100", grade: str = "A", picture: bool = False) -> str:
    return c.doc(name, "operations.doffing", "doffing", {
        "date": (day(when), "The day the roll was cut off the loom."),
        "loom_id": (c.ids[loom], "Only looms with a beam are listed."),
        "meters": (meters, "Length of the roll."),
        "grade": (grade, "A is good cloth. The grade can change the pay rate and the sale rate."),
    } | ({"fault_notes": ("Weft bars", "Why it is grade B.")} if grade == "B" else {}), picture=picture, info=True)  # fmt: skip


def load(c: Demo, name: str, when: str, loom: str, beam: str, picture: bool = False) -> None:
    c.doc(name, "operations.beam_loading", "beam_loading", {
        "date": (day(when), "The day the beam was put on the loom."),
        "loom_id": (c.ids[loom], "Only looms with room for a beam are listed."),
        "beam_id": (c.ids[beam], "Only Ready beams are listed."),
        "fitter_id": (c.ids["yusuf"], "The fitter earns the rate for one beam."),
    }, picture=picture)  # fmt: skip


def finish(c: Demo, name: str, load_name: str) -> None:
    page = c.page("operations.beam_loading", "beam_loading")
    page.load(c.ids[load_name])
    c.settle()
    dialog = BeamEndDialog(page)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    dialog.show()
    if name == "finish1":
        c.shot(dialog, "beam_finished")
    dialog.close()
    asked: list[str] = []
    page.ask_beam_end = lambda: ("waste", False)
    page.confirm = lambda warnings: asked.extend(warnings) or True
    page.finish_btn.click()
    c.settle()
    assert page.message.text() == "Beam finished", page.message.text()
    doc_id = c.one(
        "SELECT id FROM document_live WHERE doc_type='beam_finish' AND data ->> 'load_id'=?", c.ids[load_name]
    )
    c.ids[name] = doc_id
    ask = (
        "The program asks **Save anyway?** with this text; choose **Yes**: "
        + "; ".join(f"`{x}`" for x in asked)
        + "\n\n"
        if asked
        else ""
    )
    c.blocks[name] = f"{ask}The message is `{page.message.text()}`. The program recorded:\n\n{c.recorded(doc_id)}"


def weaving(c: Demo) -> None:
    """Page 05: Beam Loading, Daily Production, Doffing, Beam Finished, Loom Status."""
    load(c, "load1", "09-11", "loom1", "BM-01", picture=True)
    c.doc("production1", "operations.daily_production", "production", {
        "date": (day("10-11"), "The day of the shift."),
        "shift": ("Morning", "One entry for each loom, date and shift."),
        "loom_id": (c.ids["loom1"], "The running loom."),
        "weaver_id": (c.ids["bashir"], "Who wove. It decides the share of the pay."),
        "meters": ("125", "Meters woven in the shift."),
        "bana_lot_id": (c.ids["B-01"], "Only bana lots that fit the beam's cloth and owner are listed."),
        "bana_lbs": ("25", "Weft given to the loom in this shift."),
        "stop_min": ("60", "Minutes the loom stood still."),
        "stop_reason": ("Power cut", "Needed when there are stop minutes."),
    })  # fmt: skip
    shift_table(c, "shifts1", [weave_shift(c, "10-11", "Night", "125", "25")])
    than(c, "than1", "10-11", "loom1", picture=True)
    than(c, "than2", "10-11", "loom1")
    shift_table(
        c, "shifts1b", [weave_shift(c, "11-11", "Morning", "150", "30"), weave_shift(c, "11-11", "Night", "100", "21")]
    )
    than(c, "than3", "11-11", "loom1")
    than(c, "than4", "11-11", "loom1")
    than(c, "than5", "11-11", "loom1", grade="B")
    for name in ("than2", "than4"):  # the same as the one before
        del c.blocks[name]
    finish(c, "finish1", "load1")
    load(c, "load2", "12-11", "loom1", "BM-02")
    shift_table(
        c, "shifts2", [weave_shift(c, "12-11", "Morning", "150", "30"), weave_shift(c, "12-11", "Night", "150", "30")]
    )
    than(c, "than6", "12-11", "loom1")
    than(c, "than7", "12-11", "loom1")
    del c.blocks["than7"]
    c.doc("loom_state", "operations.loom_status", "loom_state", {
        "date": (day("12-11"), "The day it happened."),
        "time": ("22:30", "The time it happened, in 24 hours."),
        "loom_id": (c.ids["loom2"], "Which loom."),
        "state": ("Stopped", "Stopped, Repair or Running."),
        "stop_reason": ("Power cut", "Needed unless the state is Running."),
    })  # fmt: skip
    c.verify("weaving", [
        ("Inventory > Cloth Stock > Grey", "Grey cloth in stock, meters", c.stock("grey_cloth"), "700.00"),
        ("Inventory > Yarn Stock", "B-01, Bana store", c.stock("bana_store", lot_id=c.ids["B-01"]), "289.00"),
        ("Inventory > Waste Stock and Waste Disposal", "Bana waste, Pounds", c.stock("waste", waste_source="bana"), "3.40"),
        ("Inventory > Stock Summary", "Tana on the loom, meters", c.stock("on_loom"), "216.00"),
        ("Workers and Payroll > Worker Ledger", "Bashir Demo", c.worker("bashir"), "7,300.00"),
        ("Workers and Payroll > Worker Ledger", "Imran Demo", c.worker("imran"), "6,200.00"),
        ("Workers and Payroll > Worker Ledger", "Yusuf Demo", c.worker("yusuf"), "1,000.00"),
    ])  # fmt: skip


def job_work(c: Demo) -> None:
    """Page 06: a client's beam and yarn woven for a fee."""
    c.doc("job_order", "operations.job_work_orders", "job_order", {
        "date": (day("08-11"), "The day the client gave the order."),
        "party_id": (c.ids["client"], "Only parties with the role Job Work Client are listed."),
        "quality_id": (c.ids["quality2"], "The cloth the client wants."),
        "meters": ("100", "How much cloth."),
        "rate": ("0.45", "Your fee for one pick in one meter."),
    })  # fmt: skip
    c.doc("client_yarn", "operations.bora_entry", "bora_entry", {
        "date": (day("08-11"), "The day the client's yarn came."),
        "party_id": (c.ids["client"], "The client, not a supplier."),
        "owner": ("client", "The yarn stays theirs. It gets no bill and no value in your books."),
        "order_id": (c.ids["job_order"], "The order it is for."),
    }, [{"yarn_type": "Cotton", "count": "20", "use": "Bana", "lot_no": "C-B1", "bags": "1", "lbs_per_bag": "100"}],
        line_why={"rate_per_10": "Leave it empty: you do not buy this yarn."}, picture=False)  # fmt: skip
    c.ids["C-B1"] = c.one("SELECT id FROM yarn_lot WHERE lot_no='C-B1'")
    c.doc("client_beam", "operations.direct_beam_receipt", "direct_beam", {
        "date": (day("08-11"), "The day the client's beam came."),
        "party_id": (c.ids["client"], "The client who sent it."),
        "owner": ("client", "The beam stays theirs."),
        "order_id": (c.ids["job_order"], "The order it is for."),
        "quality_id": (c.ids["quality2"], "The cloth of the order."),
    }, [{"beam_no": "C-01", "ends": "3780", "length": "108", "count": "20", "weight": "30"}], picture=False)  # fmt: skip
    c.ids["C-01"] = c.one("SELECT id FROM beam WHERE beam_no='C-01'")
    c.doc("loom_running", "operations.loom_status", "loom_state", {
        "date": (day("13-11"), "The day the loom was ready again."),
        "time": ("06:00", "The time."),
        "loom_id": (c.ids["loom2"], "The loom that stopped on 12 November."),
        "state": ("Running", "It works again. A Running loom needs no reason."),
    }, picture=False)  # fmt: skip
    load(c, "load3", "13-11", "loom2", "C-01")
    shift_table(c, "shifts3", [weave_shift(c, d, "Morning", m, b, "L-02", "C-B1") for d, m, b in
                              (("13-11", "34", "9"), ("14-11", "33", "9"), ("15-11", "33", "8.5"))])  # fmt: skip
    than(c, "than8", "15-11", "loom2")
    finish(c, "finish3", "load3")
    c.ids["than_c"] = c.one("SELECT id FROM than WHERE owner='client'")
    c.doc("job_delivery", "sales.job_work_delivery", "job_work_delivery", {
        "date": (day("16-11"), "The day the client's cloth leaves."),
        "order_id": (c.ids["job_order"], "The order you are finishing."),
        "vehicle_no": ("DEMO-202", "The vehicle that takes it."),
    }, [{"than_id": c.ids["than_c"]}], line_why={"than_id": "Only the client's cloth is listed."})  # fmt: skip
    c.doc("gatepass_job", "sales.dispatch_gatepass", "dispatch_gatepass", {
        "date": (day("16-11"), "The day the cloth leaves."),
        "vehicle_no": ("DEMO-202", "The client's vehicle."),
    }, [{"item": f"{c.ids['job_delivery']}|*"}], line_why={"item": "Everything of this delivery."}, picture=False)  # fmt: skip
    order = c.page("operations.job_work_orders", "job_order")
    order.load(c.ids["job_order"])
    returned = order.return_page(c.ids["job_order"])  # what "Return yarn to client" puts in its window
    c.doc("client_return", "", "client_yarn_return", {
        "date": (day("17-11"), "The day the client takes the yarn back."),
        "order_id": (c.ids["job_order"], "The order the yarn came for."),
        "lot_id": (c.ids["C-B1"], "The client's lot."),
        "lbs": ("73.5", "All that is left in the store."),
        "return_reason": ("Order finished", "Why it goes back."),
    }, picture=False, on=returned)  # fmt: skip
    order.load(c.ids["job_order"])
    c.settle()
    c.blocks["job_reconciliation"] = f"`{order.extra_info.text()}`"
    c.verify("job", [
        ("Finance > Party Ledger", "Demo Job Client, closing balance (plus = they owe you)", c.party("client"), "2,700.00"),
        ("Inventory > Yarn Stock", "C-B1, Bana store", c.stock("bana_store", lot_id=c.ids["C-B1"]), "0.00"),
        ("Workers and Payroll > Worker Ledger", "Tariq Demo", c.worker("tariq"), "1,200.00"),
    ])  # fmt: skip


def processing(c: Demo) -> None:
    """Page 07: Send for Processing, Receive from Processing, In-house Packing, Unpack."""
    printing = c.one("SELECT id FROM process_type WHERE name='Printing'")
    thans = [r[0] for r in c.conn.execute("SELECT id FROM than WHERE owner='own' ORDER BY than_no")]
    c.doc("issue", "processing.process_issue", "process_issue", {
        "date": (day("13-11"), "The day the cloth goes."),
        "process_type_id": (printing, "What is done to the cloth."),
        "party_id": (c.ids["printer"], "Who does it."),
        "expected_back": (day("20-11"), "After this date the cloth is shown as late."),
        "design_id": (c.ids["design"], "The design to print. Its standard rate is copied."),
        "vehicle_no": ("DEMO-303", "The vehicle that takes it."),
    }, [{"item_id": x} for x in thans[:3]], line_why={"item_id": "Three grey rolls of 100 m. **Pick cloth...** adds many at once."})  # fmt: skip
    c.doc("process_receipt", "processing.process_receipt", "process_receipt", {
        "date": (day("17-11"), "The day it came back."),
        "issue_id": (c.ids["issue"], "Which lot of cloth this is."),
        "good": ("285", "Good printed meters."),
        "rejected": ("5", "Printed, but with faults."),
        "fents": ("4", "Short cut pieces."),
        "close": (True, "Nothing more will come. The missing meters become the loss."),
        "bill_no": ("DPH-77", "The number on the printer's bill."),
    })  # fmt: skip
    c.ids["printed"] = c.one("SELECT id FROM processed_lot WHERE kind='printed' AND CAST(quantity AS REAL)=285")
    c.doc("packing", "processing.inhouse_packing", "inhouse_packing", {
        "date": (day("18-11"), "The day of packing."),
        "packing_spec_id": (c.ids["spec"], "It fills the piece length and the pieces per pack."),
        "piece_length_m": ("2.5", "The length of the spec."),
        "pieces": ("78", "Finished pieces."),
        "fents": ("3", "Cut ends that are kept."),
        "material_cost": ("390", "78 pieces × Rs 5 for bags and labels."),
    }, [{"item_id": c.ids["printed"], "meters": "200"}], line_why={"item_id": "The good printed lot.", "meters": "You take only part of the lot."},
        second=("packers", [{"employee_id": c.ids["kamal"], "pieces": "78"}], {"employee_id": "The packer earns the rate for each piece.", "pieces": "Must not be more than the pieces packed."}))  # fmt: skip
    c.ids["packed"] = c.one("SELECT id FROM processed_lot WHERE kind='packed'")
    c.doc("unpack", "processing.unpack", "unpack", {
        "date": (day("19-11"), "The day the pieces were opened."),
        "lot_id": (c.ids["packed"], "The packed lot."),
        "units": ("2", "How many pieces you open."),
        "unpack_reason": ("Torn bags", "Kept in the history."),
    })  # fmt: skip
    c.verify("processing", [
        ("Inventory > Cloth Stock > Grey", "Grey cloth in stock, meters", c.stock("grey_cloth"), "400.00"),
        ("Inventory > Cloth Stock > Printed", "Printed cloth in stock, meters", c.stock("printed"), "95.00"),
        ("Inventory > Cloth Stock > Packed", "Packed pieces in stock", c.stock("packed"), "76.00"),
        ("Inventory > Cloth Stock > Fents", "Fents in stock, meters", c.stock("fents"), "7.00"),
        ("Finance > Party Ledger", "Demo Print House, closing balance", c.party("printer"), "-8,700.00"),
        ("Workers and Payroll > Worker Ledger", "Kamal Demo", c.worker("kamal"), "1,170.00"),
    ])  # fmt: skip


def sales(c: Demo) -> None:
    """Page 08: Sales Invoice, Dispatch Gatepass, Left Gate, Sales Return, Other Sales."""
    grey = [r[0] for r in c.conn.execute("SELECT id FROM than WHERE owner='own' AND grade='A' ORDER BY than_no")][3:5]
    c.doc("sale", "sales.invoice", "sales_invoice", {
        "date": (day("20-11"), "The day of the sale."),
        "party_id": (c.ids["buyer"], "Who buys. The credit limit of Rs 200,000 is checked."),
        "delivery_address": ("Demo City", "Printed on the invoice."),
        "freight": ("1000", "Transport you charge to the buyer."),
        "vehicle_no": ("DEMO-404", "The buyer's vehicle."),
    }, [{"item": f"grey|{grey[0]}"}, {"item": f"grey|{grey[1]}", "rate": "260"}, {"item": f"packed|{c.ids['packed']}", "quantity": "70", "rate": "900"}],
        line_why={"item": "Everything in stock that is yours is listed.", "quantity": "Empty sells the whole roll.", "rate": "Line 1 is left empty to show that the standard rate of the quality is used."})  # fmt: skip
    c.doc("gatepass", "sales.dispatch_gatepass", "dispatch_gatepass", {
        "date": (day("20-11"), "The day the goods leave."),
        "vehicle_no": ("DEMO-404", "The guard checks this number."),
        "driver_name": ("Demo Driver", "Printed on the gatepass."),
    }, [{"item": f"{c.ids['sale']}|*"}], line_why={"item": "The whole invoice. Single items of it are listed too."})  # fmt: skip
    c.doc("left", "sales.dispatch_gatepass", "gate_left", {
        "date": (day("20-11"), "The day the vehicle left."),
        "gatepass_id": (c.ids["gatepass"], "The gatepass in the driver's hand."),
        "left_time": ("15:30", "The time at the gate."),
    }, picture=False)  # fmt: skip
    item = c.page("sales.return", "sales_return").grid.model.columns[0].options
    packed = next(k for k, words in item if "PK-" in words)
    c.doc("sale_return", "sales.return", "sales_return", {
        "date": (day("22-11"), "The day the goods came back."),
        "return_reason": ("Print fault", "Why they came back."),
    }, [{"item": packed, "quantity": "5"}], line_why={"item": "Only goods that were sold and dispatched are listed.", "quantity": "5 of the 70 pieces."})  # fmt: skip
    c.doc("other_sale", "sales.other_sales", "other_sale", {
        "date": (day("23-11"), "The day of the sale."),
        "party_id": (c.ids["scrap"], "Who buys the waste."),
        "received_now": ("320", "This buyer has no credit, so take the whole amount now."),
        "received_into": (c.ids["cash"], "The money goes in the cash box."),
    }, [{"item": "waste|sizing", "quantity": "8", "rate": "40"}], line_why={"item": "Waste, yarn and fents are sold here.", "quantity": "Pounds."})  # fmt: skip
    c.verify("sales", [
        ("Finance > Party Ledger", "Demo Cloth Buyer, closing balance (plus = they owe you)", c.party("buyer"), "111,500.00"),
        ("Inventory > Cloth Stock > Grey", "Your own grey cloth in stock, meters", c.stock("grey_cloth"), "200.00"),
        ("Inventory > Cloth Stock > Packed", "Packed pieces in stock", c.stock("packed"), "11.00"),
        ("Inventory > Waste Stock and Waste Disposal", "Sizing waste, Pounds", c.stock("waste", waste_source="sizing"), "0.39"),
        ("Finance > Cash and Bank Book", "Demo Cash, closing balance", c.account("cash"), "100,320.00"),
    ])  # fmt: skip


def inventory(c: Demo) -> None:
    """Page 09: the small corrections of stock."""
    c.doc("tool", "inventory.than_tools", "than_tool", {
        "date": (day("24-11"), "The day you cut the roll."),
        "tool": ("Split", "Cut one roll into smaller rolls."),
        "than_id": (c.one("SELECT id FROM than WHERE than_no='TH-0007'"), "The roll. Only rolls in stock are listed."),
        "cut_loss": ("1", "One meter was lost in cutting."),
        "tool_reason": ("Buyer wants 60 m", "Kept in the history."),
    }, [{"meters": "60"}, {"meters": "39"}], line_why={"meters": "Pieces plus cut loss must add up to the roll: 60 + 39 + 1 = 100."})  # fmt: skip
    c.doc("use_change", "inventory.yarn_use_change", "use_change", {
        "date": (day("24-11"), "The day you moved the yarn."),
        "lot_id": (c.ids["T-01"], "The tana lot."),
        "to_use": ("Bana store", "It will be used as weft."),
        "lbs": ("20", "How much you move."),
        "change_reason": ("Too little bana yarn", "Kept in the history."),
    })  # fmt: skip
    c.doc("adjust", "inventory.stock_adjustment", "stock_adjustment", {
        "date": (day("24-11"), "The day you counted."),
        "place": ("Bana store", "Where you counted."),
        "lot_id": (c.ids["B-01"], "What you counted."),
        "counted": ("287", "What is really there. The program works out the difference."),
        "adjust_reason": ("Monthly count", "Kept in the history."),
    })  # fmt: skip
    c.doc("disposal", "inventory.waste", "waste_disposal", {
        "date": (day("24-11"), "The day it left."),
        "waste_source": ("Bana", "Which waste."),
        "owner": ("own", "Your own waste, not the client's."),
        "lbs": ("3", "How much."),
        "action": ("Write off", "It has no value and is thrown away."),
        "disposal_reason": ("Dirty yarn", "Needed for a write off."),
    })  # fmt: skip
    c.verify("inventory", [
        ("Inventory > Cloth Stock > Grey", "Your own grey cloth in stock, meters", c.stock("grey_cloth"), "199.00"),
        ("Inventory > Yarn Stock", "T-01, Tana store", c.stock("tana_store", lot_id=c.ids["T-01"]), "135.00"),
        ("Inventory > Yarn Stock", "T-01, Bana store", c.stock("bana_store", lot_id=c.ids["T-01"]), "20.00"),
        ("Inventory > Yarn Stock", "B-01, Bana store", c.stock("bana_store", lot_id=c.ids["B-01"]), "287.00"),
        ("Inventory > Waste Stock and Waste Disposal", "Bana waste, your own and the client's, Pounds", c.stock("waste", waste_source="bana"), "1.06"),
    ])  # fmt: skip


def receipt_photo() -> Path:
    """An invented electricity bill, drawn here so that no real paper is ever used."""
    picture = QPixmap(900, 600)
    picture.fill(QColor("white"))
    with QPainter(picture) as painter:
        font = painter.font()
        font.setPixelSize(40)
        painter.setFont(font)
        painter.drawText(60, 100, "DEMO ELECTRICITY COMPANY")
        painter.drawText(60, 200, "Bill for November 2026")
        painter.drawText(60, 300, "Amount: Rs 12,000")
        painter.drawText(60, 400, "DEMO DATA - not a real bill")
    path = HOME / "demo-electricity-bill.png"
    picture.save(str(path))
    return path


def money(c: Demo) -> None:
    """Page 09: receipts, payments, cheques, expenses, transfer."""
    c.doc("receipt1", "finance.receive_payment", "receipt", {
        "date": (day("24-11"), "The day you got the cheque."),
        "party_id": (c.ids["buyer"], "Who pays. Their open invoices appear in the list."),
        "amount": ("50000", "Less than the invoice: a partial payment."),
        "account_id": (c.ids["bank"], "The account the cheque goes into."),
        "mode": ("Cheque", "A cheque is followed in the Cheque Register."),
        "cheque_no": ("0051", "The number on the cheque."),
        "cheque_date": (day("26-11"), "The date written on the cheque."),
        "cheque_bank": ("Demo Buyer Bank", "The bank on the cheque."),
    }, [], keep_grid=True, info=True)  # fmt: skip
    c.doc("cleared", "finance.cheque_register", "cheque_status", {
        "date": (day("26-11"), "The day the bank paid it."),
        "cheque_id": (c.ids["receipt1"], "Cheques that are still open are listed."),
        "status": ("Cleared", "The money has really come."),
    })  # fmt: skip
    c.doc("receipt2", "finance.receive_payment", "receipt", {
        "date": (day("25-11"), "The day of the money."),
        "party_id": (c.ids["buyer"], "The same buyer pays again."),
        "amount": ("20000", "Another part of the same invoice."),
        "account_id": (c.ids["cash"], "Cash goes in the cash box."),
    }, [], keep_grid=True, info=True, picture=False)  # fmt: skip
    c.doc("receipt3", "finance.receive_payment", "receipt", {
        "date": (day("25-11"), "The day of the money."),
        "party_id": (c.ids["client"], "The job work client."),
        "amount": ("5000", "More than the bill of 2,700. The rest is kept as an advance."),
        "account_id": (c.ids["cash"], "Cash."),
    }, [], keep_grid=True, info=True, picture=False)  # fmt: skip
    c.doc("receipt4", "finance.receive_payment", "receipt", {
        "date": (day("27-11"), "The day you got the cheque."),
        "party_id": (c.ids["buyer"], "The buyer."),
        "amount": ("10000", "A second cheque. It will bounce."),
        "account_id": (c.ids["bank"], "The bank."),
        "mode": ("Cheque", "A cheque."),
        "cheque_no": ("0052", "Its number."),
        "cheque_date": (day("28-11"), "Its date."),
    }, [], keep_grid=True, info=True, picture=False)  # fmt: skip
    c.doc("bounced", "finance.cheque_register", "cheque_status", {
        "date": (day("30-11"), "The day the bank refused it."),
        "cheque_id": (c.ids["receipt4"], "Cheque 0052."),
        "status": ("Bounced", "The bank did not pay. The invoice is open again."),
        "bounce_charge": ("500", "Added to what the buyer owes you. What your own bank takes is a separate expense."),
    }, picture=False)  # fmt: skip
    c.doc("payment1", "finance.make_payment", "payment", {
        "date": (day("25-11"), "The day you paid."),
        "party_id": (c.ids["supplier"], "Who you pay. Their open bills appear in the list."),
        "amount": ("100000", "Part of what you owe."),
        "account_id": (c.ids["bank"], "The money leaves this account."),
    }, [], keep_grid=True, info=True)  # fmt: skip
    c.doc("payment2", "finance.make_payment", "payment", {
        "date": (day("26-11"), "The day you gave the cheque."),
        "party_id": (c.ids["sizer"], "The sizing unit."),
        "amount": ("18000", "The first bill, in full."),
        "account_id": (c.ids["bank"], "Your bank account."),
        "mode": ("Cheque", "You pay with your own cheque."),
        "cheque_no": ("000101", "The number on your cheque."),
        "cheque_date": (day("30-11"), "They can cash it from this date."),
    }, [], keep_grid=True, info=True, picture=False)  # fmt: skip
    c.doc("cleared2", "finance.cheque_register", "cheque_status", {
        "date": (day("30-11"), "The day the bank paid your cheque."),
        "cheque_id": (c.ids["payment2"], "Your own cheque 000101."),
        "status": ("Cleared", "Only now does the money leave your bank account."),
    }, picture=False)  # fmt: skip
    c.doc("payment3", "finance.make_payment", "payment", {
        "date": (day("26-11"), "The day you paid."),
        "party_id": (c.ids["printer"], "The printer."),
        "amount": ("5000", "Part of the bill of 8,700."),
        "account_id": (c.ids["cash"], "Cash."),
    }, [], keep_grid=True, info=True, picture=False)  # fmt: skip
    c.doc("purchase_bill", "finance.payables", "purchase_bill", {
        "date": (day("25-11"), "The date on the bill."),
        "party_id": (c.ids["spares"], "Who you bought from on credit."),
        "supplier_invoice_no": ("DSS-9", "The number on their bill."),
        "head_id": (c.ids["repair"], "The kind of cost."),
        "description": ("Shuttle parts", "What you bought."),
        "amount": ("6000", "The bill total."),
    })  # fmt: skip
    c.doc("expense1", "finance.daily_expenses", "expense", {
        "date": (day("26-11"), "The day you paid."),
        "head_id": (c.ids["electric"], "The kind of cost."),
        "amount": ("12000", "What you paid."),
        "paid_from": (c.ids["bank"], "The account the money left."),
        "description": ("November bill", "A short note."),
        "paid_to": ("Demo Electricity Company", "Who got the money."),
    }, photo=receipt_photo())  # fmt: skip
    c.doc("expense2", "finance.daily_expenses", "expense", {
        "date": (day("26-11"), "The day you paid."),
        "head_id": (c.ids["tea"], "The kind of cost."),
        "amount": ("500", "What you paid."),
        "paid_from": (c.ids["cash"], "The cash box."),
        "paid_to": ("Demo Canteen", "Who got the money."),
    }, picture=False)  # fmt: skip
    c.doc("transfer", "finance.cash_bank_book", "account_transfer", {
        "date": (day("28-11"), "The day you took the cash from the bank."),
        "account_id": (c.ids["bank"], "The money leaves here."),
        "to_account_id": (c.ids["cash"], "The money comes here."),
        "amount": ("50000", "For the wages."),
    }, picture=False)  # fmt: skip
    c.verify("money", [
        ("Finance > Party Ledger", "Demo Cloth Buyer", c.party("buyer"), "42,000.00"),
        ("Finance > Party Ledger", "Demo Job Client (minus = you hold their advance)", c.party("client"), "-2,300.00"),
        ("Finance > Party Ledger", "Demo Yarn Traders", c.party("supplier"), "-184,000.00"),
        ("Finance > Party Ledger", "Demo Sizing Works", c.party("sizer"), "-15,000.00"),
        ("Finance > Party Ledger", "Demo Print House", c.party("printer"), "-3,700.00"),
        ("Finance > Party Ledger", "Demo Spares Store", c.party("spares"), "-6,000.00"),
        ("Finance > Cash and Bank Book", "Demo Bank", c.account("bank"), "835,000.00"),
        ("Finance > Cash and Bank Book", "Demo Cash", c.account("cash"), "169,820.00"),
    ])  # fmt: skip


def sheet(
    c: Demo,
    name: str,
    key: str,
    header: dict[str, tuple[Any, str]],
    edits: list[dict[str, Any]],
    line_why: dict[str, str],
) -> None:
    def create(page: Any) -> None:
        page.create_btn.click()
        c.settle()
        assert page.grid.model.rowCount(), page.message.text()
        c.blocks[f"{name}.first"] = c.grid_table(page.grid, page.spec.doc_type, {})

    c.doc(name, key, name, header, edits, keep_grid=True, before=create, line_why=line_why)


def payroll(c: Demo) -> None:
    """Page 10: attendance, advances, both pay sheets, Pay Worker."""
    c.doc("attendance", "payroll.attendance", "attendance", {
        "date": (day("10-11"), "The day you are marking."),
    }, [{"in_time": "08:00", "out_time": "18:00", "ot_hours": "2"}, {}], keep_grid=True,
        line_why={"attendance_status": "Every salary worker starts as Present.", "ot_hours": "Extra hours that are paid."})  # fmt: skip
    c.doc("attendance2", "payroll.attendance", "attendance", {
        "date": (day("11-11"), "The next day."),
    }, [{}, {"attendance_status": "Half day"}], keep_grid=True, picture=False)  # fmt: skip
    c.doc("advance1", "payroll.advances", "advance", {
        "date": (day("15-11"), "The day the worker got the money."),
        "employee_id": (c.ids["bashir"], "Who got it."),
        "amount": ("2000", "How much."),
        "paid_from": (c.ids["cash"], "The cash box."),
        "recovery_plan": ("full", "Take all of it back from the next pay."),
    })  # fmt: skip
    c.doc("advance2", "payroll.advances", "advance", {
        "date": (day("15-11"), "The day the worker got the money."),
        "employee_id": (c.ids["naveed"], "Who got it."),
        "advance_type": ("Loan", "A bigger amount, paid back in parts."),
        "amount": ("6000", "How much."),
        "paid_from": (c.ids["cash"], "The cash box."),
        "instalment": ("2000", "Taken back every month."),
    }, picture=False)  # fmt: skip
    c.doc("earning_adjustment", "payroll.earnings", "earning_adjustment", {
        "date": (day("16-11"), "The day you decide it."),
        "employee_id": (c.ids["tariq"], "The worker."),
        "amount": ("300", "Plus pays more, minus pays less."),
        "adjust_reason": ("Cleaned the hall", "It is shown on the Worker Ledger."),
    }, picture=False)  # fmt: skip
    sheet(c, "contract_sheet", "payroll.contract_sheet", {
        "date": (day("30-11"), "The day of the sheet."),
        "period_from": (day("01-11"), "First day of work to pay."),
        "period_to": (day("30-11"), "Last day of work to pay."),
    }, [], {})  # fmt: skip
    sheet(c, "salary_sheet", "payroll.salary_sheet", {
        "month": ("2026-11", "The month to pay."),
    }, [{"days_present": "30"}, {"days_present": "28"}], {"days_present": "Type the real days, because the course marked only two days in Attendance."})  # fmt: skip
    for worker in ("bashir", "imran", "hamid"):
        c.doc(f"pay_{worker}", "payroll.pay_worker", "pay_worker", {
            "date": (day("30-11"), "The day of the pay."),
            "employee_id": (c.ids[worker], "Who is paid."),
            "paid_from": (c.ids["bank" if worker == "hamid" else "cash"], "Where the money comes from."),
        } | ({"amount": ("3000", "Less than the net payable: a part payment.")} if worker == "imran" else {}), picture=worker == "bashir", info=True)  # fmt: skip
    c.verify("payroll", [
        *[("Workers and Payroll > Worker Ledger", f"{w.title()} Demo", c.worker(w), v) for w, v in (
            ("bashir", "0.00"), ("imran", "3,200.00"), ("tariq", "1,500.00"), ("yusuf", "1,500.00"),
            ("kamal", "1,170.00"), ("hamid", "0.00"), ("naveed", "33,200.00"))],
        ("Finance > Cash and Bank Book", "Demo Cash", c.account("cash"), "153,520.00"),
        ("Finance > Cash and Bank Book", "Demo Bank", c.account("bank"), "789,625.00"),
    ])  # fmt: skip


def corrections(c: Demo) -> None:
    """Page 11: an entry with a mistake is edited, then cancelled; the cash is counted."""
    c.doc("mistake", "finance.daily_expenses", "expense", {
        "date": (day("30-11"), "The day."),
        "head_id": (c.ids["tea"], "The kind of cost."),
        "amount": ("900", "A mistake: it should be 90."),
        "paid_from": (c.ids["cash"], "The cash box."),
    }, picture=False)  # fmt: skip
    before = c.account("cash")
    page = c.page("finance.daily_expenses", "expense")
    page.load(c.ids["mistake"])
    c.settle()
    page.form.field("amount").set_value("90")
    page.form.field("reason").set_value("Typed 900 in place of 90")
    c.shot(page.box, "edit_entry")
    page.save_btn.click()
    c.settle()
    edited, said = c.account("cash"), page.message.text()
    page.load(c.ids["mistake"])
    c.settle()
    page.form.field("reason").set_value("Entered twice")
    page.cancel_btn.click()
    c.settle()
    cancelled, words = c.account("cash"), page.message.text()
    c.blocks["edit_message"], c.blocks["cancel_message"] = f"`{said}`", f"`{words}`"
    c.verify("corrections", [
        ("Finance > Cash and Bank Book", "Demo Cash after the wrong entry", before, "152,620.00"),
        ("Finance > Cash and Bank Book", "Demo Cash after the edit", edited, "153,430.00"),
        ("Finance > Cash and Bank Book", "Demo Cash after the cancel", cancelled, "153,520.00"),
    ])  # fmt: skip
    c.doc("closing", "finance.cash_bank_book", "cash_closing", {
        "date": (day("30-11"), "The day you counted."),
        "account_id": (c.ids["cash"], "The cash box."),
        "counted": ("153500", "What you really counted. It is Rs 20 short."),
        "notes": ("Rs 20 short", "Say what you think happened."),
    })  # fmt: skip


def report(c: Demo, name: str, key: str, title: str, picture: bool = False) -> None:
    page = c.page(key)
    page.pick.setCurrentIndex(page.pick.findText(title))
    c.settle()
    assert page.pick.currentText() == title, title
    page.date_from.set_value(day("01-11"))
    page.date_to.set_value(day("30-11"))
    page.show_btn.click()
    for _ in range(500):
        c.settle()
        if page.list_view is not None:
            break
        c.app.thread().msleep(10)
    assert page.list_view is not None, f"{title}: {page.message.text()}"
    c.settle()
    if picture:
        c.shot(c.window, name)
    model = page.list_view.table.model()
    heads = [str(model.headerData(i, Qt.Orientation.Horizontal) or "") for i in range(model.columnCount())]
    rows = [[str(model.data(model.index(r, i)) or "") for i in range(len(heads))] for r in range(model.rowCount())]
    # an age is counted to the day you look at it, so it cannot stand in the course
    keep = [i for i in range(len(heads)) if any(row[i] for row in rows) and not heads[i].startswith("Age")]
    c.blocks[name] = (
        table([heads[i] for i in keep], [[row[i] for i in keep] for row in rows]) if rows else "The report is empty."
    )


REPORTS = {
    "reports.production": ("Daily Production", "Loom Efficiency", "Weaver Performance", "Stop Analysis", "Beam Report"),
    "reports.stock": (
        "Yarn Stock and Ageing",
        "Beam Stock",
        "Cloth Stock by Stage",
        "Stock Value (Own)",
        "Where-Is",
        "Gate: Daily Dispatch Register",
        "Gate: Awaiting Dispatch",
    ),
    "reports.wastage": ("Sizing Wastage", "Bana Wastage per Beam", "Job Work Reconciliation"),
    "reports.processing": ("Issue vs Receipt", "Processing Cost per Meter"),
    "reports.finance": (
        "Party Balances",
        "Receivable Aging",
        "Payable Aging",
        "Cheques",
        "Cash and Bank",
        "Expenses by Head",
    ),
    "reports.payroll": (
        "Worker Balances",
        "Contract Earnings by Worker, Quality, Grade",
        "Salary Register",
        "Pay Register",
    ),
    "reports.cost_profit": (
        "Monthly Cost Sheet",
        "Cost per Meter by Quality",
        "Sales by Type, Buyer, Quality",
        "Profit by Month",
        "Profit by Sale Type",
    ),
}


def in_order(heads: list[str], rows: list[list[str]]) -> list[list[str]]:
    """The lines of one entry have no fixed order in a book (they are sorted by a random id), so put the larger amount
    first, the wrong line before its reversal, and run the balance again. The text of the course says so."""
    plus = next(i for i, h in enumerate(heads) if h in ("Debit", "Money In", "Earned (+)"))
    minus, balance, ref = plus + 1, heads.index("Balance"), heads.index("Reference")

    def number(text: str) -> Decimal:
        return D(text.replace(",", "") or 0)

    if not any(a[ref] == b[ref] for a, b in pairwise(rows)):
        return rows
    signed = number(rows[0][plus]) - number(rows[0][minus])
    opening_ = number(rows[0][balance]) - signed
    end = number(rows[-1][balance])
    out = []
    for _, group in groupby(rows, key=lambda x: x[ref]):
        out += sorted(group, key=lambda x: (-max(number(x[plus]), number(x[minus])), number(x[plus])))
    running = opening_
    for row in out:
        running += number(row[plus]) - number(row[minus])
        row[balance] = n(running)
    assert running == end, f"the balance runs to {running}, the program says {end}"
    return out


def book(c: Demo, name: str, key: str, title: str, chosen: str, box: str = "") -> None:
    """A ledger or a book for one party, account or worker."""
    top = c.page(key)
    if isinstance(top, QTabWidget):
        top.setCurrentIndex(next(i for i in range(top.count()) if top.tabText(i) == title))
        top = top.currentWidget()
    combo = top.worker if box else top.findChildren(DropdownField)[0].editor
    at = combo.findText(chosen, Qt.MatchFlag.MatchStartsWith)
    assert at >= 0, f"{key} does not offer {chosen}"
    combo.setCurrentIndex(at)
    c.settle()
    c.shot(c.window, name)
    model = top.model
    heads = [str(model.headerData(i, Qt.Orientation.Horizontal) or "") for i in range(model.columnCount())]
    rows = [[str(model.data(model.index(r, i)) or "") for i in range(len(heads))] for r in range(model.rowCount())]
    c.blocks[name] = table(heads, in_order(heads, rows))


def entries(c: Demo) -> None:
    """Every entry of the course, in the order of the dates."""
    rows = []
    for d in c.conn.execute("SELECT * FROM document ORDER BY doc_date, created_at"):
        data = json.loads(d["data"])
        party = data.get("party_id") or data.get("employee_id") or ""
        who = (
            c.one("SELECT party_name FROM party WHERE id=?", party)
            or c.one("SELECT name FROM employee WHERE id=?", party)
            or ""
        )
        when = date.fromisoformat(d["doc_date"])
        amount = data.get("total") or data.get("amount") or data.get("bill_amount") or ""
        rows.append([f"{when:%d-%m-%Y}" if when <= day("30-11") else "the day you do it", d["doc_no"],
                     TYPES[d["doc_type"]].title, who, n(amount) if amount else "", "" if d["status"] == "active" else str(d["status"])])  # fmt: skip
    c.blocks["entries"] = table(["Date", "No", "Entry", "Party or worker", "Amount Rs", "Status"], rows)


def results(c: Demo) -> None:
    """Page 12: the month is locked; then the dashboard, the books, the reports and the Integrity Check."""
    sheet_page = c.page("finance.cost_sheet")
    sheet_page.month.setCurrentIndex(sheet_page.month.findData("2026-11"))
    c.settle()
    c.blocks["cost_before"] = "\n".join(
        f"> {x}<br>" for x in (sheet_page.head.text() + "\n" + sheet_page.foot.text()).splitlines()
    )
    sheet_page.lock_btn.click()
    c.settle()
    assert "LOCKED" in sheet_page.head.text(), sheet_page.foot.text()
    c.blocks["cost_after"] = "\n".join(
        f"> {x}<br>" for x in (sheet_page.head.text() + "\n" + sheet_page.foot.text()).splitlines()
    )
    c.shot(c.window, "cost_sheet")

    entries(c)

    book(c, "ledger_buyer", "finance.party_ledger", "Statement", "Demo Cloth Buyer")
    book(c, "ledger_supplier", "finance.party_ledger", "Statement", "Demo Yarn Traders")
    book(c, "book_cash", "finance.cash_bank_book", "Book", "Demo Cash")
    book(c, "book_bank", "finance.cash_bank_book", "Book", "Demo Bank")
    book(c, "khata_bashir", "payroll.worker_ledger", "", "Bashir Demo", box="worker")
    book(c, "khata_naveed", "payroll.worker_ledger", "", "Naveed Demo", box="worker")

    for key, titles in REPORTS.items():
        for title in titles:
            report(c, "report_" + re.sub(r"\W+", "_", title.lower()).strip("_"), key, title, picture=title == titles[0])

    # only the cards that do not depend on the day you look at them
    steady = {
        "they_owe": "Rs 42,000.00", "we_owe": "Rs 211,000.00", "cash_in_hand": "Rs 153,520.00", "bank_balance": "Rs 789,625.00",
        "pending_cheques": "Rs 0.00", "over_limit": "0", "owed_workers": "Rs 40,570.00", "advances_out": "Rs 0.00",
        "looms": "Running: 1 / Stopped: 0 / Idle: 0 / Beam change: 1",
        "where_is": "Grey in factory: 199.00 m / Printed in factory: 95.00 m / Packed: 11.00 pcs / Sold awaiting dispatch: 8.00 Pounds",
    }  # fmt: skip
    cards = {x.key: x for x in dashboard.cards(c.conn, c.session, date.today())}
    c.verify(
        "dashboard", [("Dashboard", cards[k].title, cards[k].value.replace("\n", " / "), v) for k, v in steady.items()]
    )
    c.page("dashboard")
    c.shot(c.window, "dashboard")
    c.page("operations.loom_status").setCurrentIndex(0)
    c.shot(c.window, "loom_board")
    c.page("inventory.stock_summary")
    c.shot(c.window, "stock_summary")
    detail = DetailView(c.conn, c.session, lambda i: Ref("document", c.ids["sale"]) if i == 0 else None)
    detail.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    detail.resize(1100, 760)
    detail.show()
    c.shot(detail, "sale_detail")
    detail.close()

    found = run_checks(c.conn, c.session)
    c.blocks["integrity"] = table(
        ["Check", "Result"],
        [[x.title, "OK" if not x.findings else f"{len(x.findings)} differences"] for x in found.results],
    )
    c.verify(
        "integrity",
        [("Admin > Integrity Check", "Checks with a difference", sum(1 for x in found.results if x.findings), "0.00")],
    )
    page = c.page("admin.integrity_check")
    page.local_btn.click()
    for _ in range(500):
        c.settle()
        if page._local:
            break
        c.app.thread().msleep(10)
    c.shot(c.window, "integrity")
    c.blocks["integrity_said"] = f"`{page.status.text()}`"


def main() -> None:
    demo = Demo()
    try:
        for part in PARTS:
            part(demo)
            if demo.wrong:
                print(part.__name__, *demo.wrong, sep="\n  ")
    finally:
        demo.window.close()
    for line in demo.asked:
        print("asked", line)
    demo.write()


PARTS = (
    opening,
    purchase,
    sizing,
    weaving,
    job_work,
    processing,
    sales,
    inventory,
    money,
    payroll,
    corrections,
    results,
)

if __name__ == "__main__":
    main()
