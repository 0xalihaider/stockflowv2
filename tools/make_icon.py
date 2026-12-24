"""Draw the StockFlow icon (a plain woven square) and write the files the installers use (P14-03).

Usage: QT_QPA_PLATFORM=offscreen uv run python tools/make_icon.py
"""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ROOT = Path(__file__).resolve().parents[1]


def draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    paint = QPainter(image)
    paint.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint.setPen(Qt.PenStyle.NoPen)
    paint.setBrush(QColor("#163a5f"))
    paint.drawRoundedRect(0, 0, size, size, size * 0.18, size * 0.18)
    step = size / 8
    for row in range(3):
        for column in range(3):
            warp_on_top = (row + column) % 2 == 0
            x, y = step * (1 + column * 2.2), step * (1 + row * 2.2)
            paint.setBrush(QColor("#f2b134" if warp_on_top else "#f4f1ea"))
            width, height = (step, step * 1.9) if warp_on_top else (step * 1.9, step)
            paint.drawRoundedRect(
                int(x + (step * 1.9 - width) / 2), int(y + (step * 1.9 - height) / 2), int(width), int(height), 2, 2
            )
    paint.end()
    return image


if __name__ == "__main__":
    app = QGuiApplication([])
    for path in (ROOT / "packaging" / "windows" / "stockflow.ico", ROOT / "packaging" / "linux" / "stockflow.png"):
        if not draw(256).save(str(path)):
            raise SystemExit(f"could not write {path}")
        print(path)
