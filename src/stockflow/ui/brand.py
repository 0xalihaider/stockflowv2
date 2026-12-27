"""The client's logo and name as widgets (`public/branding.json`)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBitmap, QIcon, QPixmap, QRegion
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from stockflow import APP_NAME, branding


def title(rest: str) -> str:
    return f"{branding.current.company_name or APP_NAME}{rest}"


def pixmap() -> QPixmap:
    """The logo without its empty transparent margin; null when there is none."""
    if branding.current.logo is None:
        return QPixmap()
    picture = QPixmap(str(branding.current.logo))
    if picture.isNull() or not picture.hasAlphaChannel():
        return picture
    mask = QBitmap.fromImage(picture.toImage().createAlphaMask())
    return picture.copy(QRegion(mask).boundingRect())


def icon() -> QIcon:
    picture = pixmap()
    return QIcon() if picture.isNull() else QIcon(picture)


def header(logo_height: int) -> QWidget | None:
    """Logo above company name, centred. None when neither is configured."""
    picture, name = pixmap(), branding.current.company_name
    if picture.isNull() and not name:
        return None
    box = QWidget()
    box.setObjectName("brand")
    layout = QVBoxLayout(box)
    layout.setContentsMargins(8, 8, 8, 8)
    if not picture.isNull():
        image = QLabel()
        image.setPixmap(picture.scaledToHeight(logo_height, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(image, 0, Qt.AlignmentFlag.AlignHCenter)
    if name:
        label = QLabel(name)
        label.setObjectName("brandName")
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(label)
    return box
