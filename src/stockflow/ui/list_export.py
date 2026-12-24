"""A list as an Excel file or printed pages (PDF or printer), and a sheet read back. No database: safe off the UI
thread."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from PySide6.QtCore import QByteArray, QMarginsF, QRectF, Qt
from PySide6.QtGui import QFont, QImage, QPagedPaintDevice, QPageLayout, QPageSize, QPainter

_EXCEL_DIGITS = 15  # a longer number would be rounded by Excel: kept as text


def write_excel(
    path: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    total: Sequence[Any],
    above: Sequence[str] = (),  # report header lines; a list to be imported again has none
) -> str:
    book = Workbook(write_only=True)
    sheet = book.create_sheet("List")

    def cell(value: Any) -> WriteOnlyCell:
        if isinstance(value, Decimal) and len(value.as_tuple().digits) > _EXCEL_DIGITS:
            value = str(value)
        if isinstance(value, str):
            out = WriteOnlyCell(sheet, ILLEGAL_CHARACTERS_RE.sub("", value))
            out.data_type = "s"  # typed text is never a formula
            return out
        out = WriteOnlyCell(sheet, value)
        if isinstance(value, Decimal):
            places = max(-int(value.as_tuple().exponent), 0)
            out.number_format = "#,##0" + ("." + "0" * places if places else "")
        elif isinstance(value, date):
            out.number_format = "dd-mm-yyyy"
        return out

    for text in above:
        sheet.append([cell(text)])
    for line in (headers, *rows, *([total] if total else [])):
        sheet.append([cell(v) for v in line])
    book.save(path)
    return path


def read_excel(path: str) -> list[dict[str, str]]:
    """The first sheet as one dict per row, keyed by the headings of its first row; every value as text."""
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        lines = book.worksheets[0].iter_rows(values_only=True)
        headers = [str(v or "").strip() for v in next(lines, ())]
        return [{h: "" if v is None else str(v) for h, v in zip(headers, line, strict=False)} for line in lines]
    finally:
        book.close()


def paint_pages(
    device: QPagedPaintDevice,
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    total: Sequence[str],
    above: Sequence[str] = (),  # factory name, address and NTN, on every page
    logo: str = "",  # a data: URL
) -> None:
    """A4 landscape, the headings repeated on every page; a text too wide for its column is cut with "…"."""
    device.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Landscape,
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Unit.Millimeter,
        )
    )
    painter = QPainter()
    if not painter.begin(device):
        raise OSError("cannot write the pages (is the file open elsewhere?)")
    try:
        font = QFont()
        font.setPointSizeF(8)
        bold = QFont(font)
        bold.setBold(True)
        painter.setFont(font)
        width, height = painter.viewport().width(), painter.viewport().height()
        line = painter.fontMetrics().height() * 1.4
        column = width / max(len(headers), 1)
        y = 0.0

        def write(values: Sequence[str], used: QFont) -> None:
            nonlocal y
            painter.setFont(used)
            for n, value in enumerate(values):
                box = QRectF(n * column, y, column * 0.97, line)
                text = painter.fontMetrics().elidedText(value, Qt.TextElideMode.ElideRight, int(box.width()))
                painter.drawText(box, Qt.AlignmentFlag.AlignVCenter, text)
            y += line

        image = QImage()
        if logo.startswith("data:") and "," in logo:
            image.loadFromData(QByteArray.fromBase64(logo.split(",", 1)[1].encode("ascii")))

        def head() -> None:
            nonlocal y
            y = 0.0
            painter.setFont(bold)
            if not image.isNull():  # top right, beside the header lines
                high = line * 3
                wide = high * image.width() / image.height()
                painter.drawImage(QRectF(width - wide, 0, wide, high), image)
            for text in (*above, title):
                painter.drawText(QRectF(0, y, width, line), Qt.AlignmentFlag.AlignVCenter, text)
                y += line
            write(headers, bold)

        head()
        for row in [*rows, *([total] if total else [])]:
            if y + line > height:
                device.newPage()
                head()
            write(row, bold if row is total else font)
    finally:
        painter.end()
