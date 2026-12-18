"""The than label (PRD §2.6, BR-28). Size from Settings (PD-23)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import QFont, QPageSize, QPainter
from PySide6.QtPrintSupport import QPrinter


def printer_for(width_mm: float, height_mm: float, to_pdf: Path | None = None) -> QPrinter:
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    if to_pdf:
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(to_pdf))
    size = QPageSize(QSizeF(width_mm, height_mm), QPageSize.Unit.Millimeter)
    printer.setPageSize(size)
    printer.setPageMargins(QMarginsF(1, 1, 1, 1))
    return printer


def lines(than: dict[str, Any]) -> list[str]:
    return [
        than["than_no"],
        than["quality"],
        f"{than['meters']} m   Grade {than['grade']}",
        f"Loom {than['loom_no']}   Beam {than['beam_no']}",
        than["date"],
    ]


def draw(printer: QPrinter, than: dict[str, Any]) -> None:
    painter = QPainter()
    if not painter.begin(printer):
        raise OSError("the printer could not be opened")
    try:
        area = painter.viewport()
        text = lines(than)
        step = area.height() / len(text)
        for number, line in enumerate(text):
            font = QFont()
            font.setPixelSize(max(int(step * (0.75 if number == 0 else 0.55)), 1))
            font.setBold(number == 0)
            painter.setFont(font)
            painter.drawText(QRectF(0, number * step, area.width(), step), Qt.AlignmentFlag.AlignCenter, line)
    finally:
        painter.end()
