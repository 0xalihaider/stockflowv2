"""The common list behaviour (PRD Part 4 §4.5, BR-19) around a table and its RowsModel: search, date range, filters,
column chooser, sort by header click, totals row, Excel, PDF and print. The page keeps its table, so a row still opens
its Detail View and Prev/Next follow the list as shown.

`gone()` names the fields hidden from this user now (PERM-13): such a column is not in the table, the chooser, the
search, the totals, the export or the print.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from typing import Any

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QPdfWriter
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.money import display, places_of, unit_label
from stockflow.ui import freshness
from stockflow.ui.field_help import HelpHeader
from stockflow.ui.forms import OptionalDateField
from stockflow.ui.list_export import paint_pages, write_excel
from stockflow.ui.responsive import FlowLayout
from stockflow.ui.row_hover import polish_table
from stockflow.ui.rows_model import RowsModel, date_of, number_of, text_of
from stockflow.ui.workers import Task, run_in_background

_KINDS = {"excel": "Excel (*.xlsx)", "pdf": "PDF (*.pdf)"}


class ListView(QWidget):
    def __init__(
        self,
        table: QTableView,
        *,
        title: str,
        gone: Callable[[], set[str] | frozenset[str]] = frozenset,
        names: Mapping[str, str] | None = None,  # column key -> field name, where they differ
        date_key: str = "",
        filters: Sequence[str] = (),  # column keys offered as a dropdown
        totals: Sequence[str] = (),  # column keys added up
        numbers: Sequence[str] = (),  # further columns that hold a number as text
        unit_key: str = "",  # quantities are added only when every row has the same unit
        letterhead: Mapping[str, str] | None = None,  # report header (services/letterhead.py)
    ) -> None:
        super().__init__()
        model = table.model()
        assert isinstance(model, RowsModel)
        self.table, self.model, self.title = table, model, title
        self._gone, self._names = gone, dict(names or {})
        head = letterhead or {}
        ntn = f"NTN {head['factory_ntn']}" if head.get("factory_ntn") else ""
        address = ", ".join(head.get("factory_address", "").splitlines())
        self.above = [x for x in (head.get("factory", ""), address, ntn) if x]
        self.logo = head.get("factory_logo", "")
        self.date_key, self.totals, self.unit_key = date_key, tuple(totals), unit_key
        self.numbers = frozenset((*totals, *numbers))
        self._off: set[str] = set()  # unticked in the chooser
        self._excluded: set[str] = set()  # hidden from this user
        self._sums: dict[str, Decimal] = {}
        self._task: Task | None = None
        self._busy = False

        top, tools = FlowLayout(), FlowLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(model.set_search)
        self.search.setMinimumWidth(180)
        top.addWidget(self.search)
        self.date_from, self.date_to = OptionalDateField(), OptionalDateField()
        if date_key:
            for text, field in (("From", self.date_from), ("To", self.date_to)):
                top.addLabelled(QLabel(text), field)
                field.changed.connect(self._dates_changed)
        self.filter_boxes: dict[str, QComboBox] = {}
        titles = dict(model.columns)
        for key in filters:
            if key not in titles:  # not a column for this user
                continue
            box = QComboBox()
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setMinimumContentsLength(14)
            box.addItem(f"{titles[key]}: all", "")
            box.currentIndexChanged.connect(lambda _, k=key, b=box: model.set_pick(k, b.currentData()))
            self.filter_boxes[key] = box
            tools.addWidget(box)
        self.columns_btn = QPushButton("Columns")
        self.menu = QMenu(self)
        self.menu.aboutToShow.connect(self._fill_menu)
        self.columns_btn.setMenu(self.menu)
        self.excel_btn, self.pdf_btn, self.print_btn = QPushButton("Excel"), QPushButton("PDF"), QPushButton("Print")
        self.excel_btn.clicked.connect(lambda: self._export("excel"))
        self.pdf_btn.clicked.connect(lambda: self._export("pdf"))
        self.print_btn.clicked.connect(self._print)
        for button in (self.columns_btn, self.excel_btn, self.pdf_btn, self.print_btn):
            tools.addWidget(button)
        self.totals_label = QLabel()
        self.totals_label.setWordWrap(True)

        polish_table(table)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addLayout(top)
        layout.addLayout(tools)
        layout.addWidget(table, 1)
        layout.addWidget(self.totals_label)

        header = table.horizontalHeader()
        header.setSectionsClickable(True)
        if isinstance(header, HelpHeader):
            header.on_sort = self._sort  # the ⓘ corner still opens the help
        else:
            header.sectionClicked.connect(self._sort)
        model.changed.connect(self._refresh)
        model.drain()
        self._refresh()

    # -- columns -----------------------------------------------------------------------------------------------------
    def _allowed(self) -> list[tuple[int, str, str]]:
        return [(n, k, t) for n, (k, t) in enumerate(self.model.columns) if k not in self._excluded]

    def _visible(self) -> list[tuple[str, str]]:
        return [(k, t) for _, k, t in self._allowed() if k not in self._off]

    def column_titles(self) -> list[str]:
        """What the chooser offers."""
        return [t for _, _, t in self._allowed()]

    def set_column(self, key: str, shown: bool) -> None:
        self._off = self._off - {key} if shown else self._off | {key}
        self._apply_columns()
        self._refresh()

    def _apply_columns(self) -> None:
        for n, (key, _) in enumerate(self.model.columns):
            self.table.setColumnHidden(n, key in self._excluded or key in self._off)

    def _fill_menu(self) -> None:
        self.menu.clear()
        shown = self._visible()
        for _, key, title in self._allowed():
            action = self.menu.addAction(title)
            action.setCheckable(True)
            action.setChecked(key not in self._off)
            action.setEnabled(key in self._off or len(shown) > 1)  # never an empty table
            action.toggled.connect(lambda on, k=key: self.set_column(k, on))

    # -- narrowing -----------------------------------------------------------------------------------------------
    def _sort(self, section: int) -> None:
        key = self.model.columns[section][0]
        order = self.model.order
        descending = bool(order and order[0] == key and not order[1])
        header = self.table.horizontalHeader()
        header.setSortIndicatorShown(True)
        header.setSortIndicator(section, Qt.SortOrder.DescendingOrder if descending else Qt.SortOrder.AscendingOrder)
        self.model.sort_by(key, descending)

    def _dates_changed(self) -> None:
        self.model.set_dates(self.date_key, self.date_from.value(), self.date_to.value())

    # -- totals --------------------------------------------------------------------------------------------------
    def total(self, key: str) -> Decimal | None:
        return self._sums.get(key)

    @Slot()
    def _refresh(self) -> None:
        gone = self._gone()
        excluded = {k for k, _ in self.model.columns if self._names.get(k, k) in gone}
        if excluded != self._excluded:
            self._excluded = excluded
            self.model.excluded = excluded
        self._apply_columns()
        complete = self.model.complete
        for button in (self.excel_btn, self.pdf_btn, self.print_btn):
            button.setEnabled(complete and not self._busy)  # never a part of the list
        for key, box in self.filter_boxes.items():
            box.setVisible(key not in excluded)
        self._sums = {}
        if not complete:
            self.totals_label.setText(f"Loading… {len(self.model.loaded()):,} rows")
            return
        self._fill_filters()
        rows = self.model.shown()
        one_unit = not self.unit_key or len({r.get(self.unit_key) for r in rows}) <= 1
        parts = [f"{len(rows):,} row{'' if len(rows) == 1 else 's'}"]
        for key, title in self._visible():
            if key in self.totals and one_unit:
                self._sums[key] = sum((number_of(r.get(key)) or Decimal(0) for r in rows), Decimal(0))
                parts.append(f"{title}: {display(self._sums[key], places_of(key))}")
        if not rows:  # nothing here, or nothing found: it may only not be downloaded (SYNC-09)
            parts.append(freshness.note())
        self.totals_label.setText("    ".join(filter(None, parts)))

    def _fill_filters(self) -> None:
        for key, box in self.filter_boxes.items():
            values = sorted({text_of(r.get(key)) for r in self.model.loaded()} - {""}, key=str.casefold)
            chosen = box.currentData()
            if chosen and chosen not in values:
                values.append(chosen)  # still picked: kept, so the empty list explains itself
            if values != [box.itemData(n) for n in range(1, box.count())]:
                box.blockSignals(True)
                while box.count() > 1:
                    box.removeItem(1)
                for value in values:
                    box.addItem(value, value)
                box.setCurrentIndex(max(box.findData(chosen), 0))
                box.blockSignals(False)

    # -- export --------------------------------------------------------------------------------------------------
    def _value(self, key: str, value: Any) -> Any:
        if key in self.numbers and (number := number_of(value)) is not None:
            return number
        if isinstance(value, str) and len(value) == 10 and value[2] == "-" and (day := date_of(value)):
            return day
        return unit_label(value) if value == "lbs" else value

    def _table(self) -> tuple[list[str], list[list[Any]], list[list[str]], list[Any], list[str]]:
        """Headings, values and texts of what is shown, and the totals row as values and texts."""
        columns = self._visible()
        rows = self.model.shown()
        values = [[self._value(k, r.get(k)) for k, _ in columns] for r in rows]
        texts = [[text_of(r.get(k), k) for k, _ in columns] for r in rows]
        total: list[Any] = [self._sums.get(k) for k, _ in columns]
        total_text = [text_of(v, k) for v, (k, _) in zip(total, columns, strict=True)]
        if any(v is not None for v in total) and total[0] is None:
            total[0] = total_text[0] = "Total"
        if all(v is None for v in total):
            total, total_text = [], []
        return [t for _, t in columns], values, texts, total, total_text

    def ask_path(self, kind: str) -> str:
        suffix = "xlsx" if kind == "excel" else "pdf"
        path, _ = QFileDialog.getSaveFileName(self, "Export", f"{self.title}.{suffix}", _KINDS[kind])
        return path if not path or path.lower().endswith(f".{suffix}") else f"{path}.{suffix}"

    def choose_printer(self) -> QPrinter | None:
        printer = QPrinter()
        return printer if QPrintDialog(printer, self).exec() else None

    def _export(self, kind: str) -> None:
        self._refresh()  # the field rules as they stand now
        path = self.ask_path(kind)
        if not path:
            return
        headers, values, texts, total, total_text = self._table()
        if kind == "excel":
            above = self.above
            self._run(lambda: write_excel(path, headers, values, total, above))
        else:
            title, above, logo = self.title, self.above, self.logo
            self._run(lambda: paint_pages(QPdfWriter(path), title, headers, texts, total_text, above, logo))

    def _print(self) -> None:
        self._refresh()
        printer = self.choose_printer()
        if printer is None:
            return
        headers, _, texts, _, total_text = self._table()
        title, above, logo = self.title, self.above, self.logo
        self._run(lambda: paint_pages(printer, title, headers, texts, total_text, above, logo))

    def _run(self, work: Callable[[], object]) -> None:
        self._busy = True
        self._refresh()
        self._task = run_in_background(work, on_result=self._done, on_error=self._failed)

    @Slot(object)
    def _done(self, _result: object) -> None:
        self._busy = False
        self._refresh()

    @Slot(str)
    def _failed(self, error: str) -> None:
        self._done(None)
        QMessageBox.warning(self, "Cannot export", error)
