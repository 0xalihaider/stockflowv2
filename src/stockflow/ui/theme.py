"""The look of the app: one Fusion palette and one stylesheet, applied once at start (no effects, no animation).

Table cells are deliberately not styled with `::item`: that would override the row colours the models give.
"""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

CANVAS, SURFACE, BORDER = "#F8FAFC", "#FFFFFF", "#E2E8F0"
TEXT, MUTED = "#0F172A", "#475569"
ACCENT, ACCENT_DARK, ACCENT_SOFT, HOVER = "#2563EB", "#1D4ED8", "#DBEAFE", "#F1F5F9"
_NAMES = frozenset({"CANVAS", "SURFACE", "BORDER", "TEXT", "MUTED", "ACCENT", "ACCENT_DARK", "ACCENT_SOFT", "HOVER"})


def _qss() -> str:
    return f"""
QToolTip {{ background: {TEXT}; color: {SURFACE}; border: 0; padding: 4px 6px; }}

QLineEdit, QPlainTextEdit, QTextEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px; padding: 4px 8px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus {{ border-color: {ACCENT}; }}
QLineEdit:disabled {{ background: {HOVER}; color: {MUTED}; }}

QPushButton {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px; padding: 5px 14px;
}}
QPushButton:hover {{ background: {HOVER}; border-color: #CBD5E1; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: #94A3B8; background: {CANVAS}; }}
QPushButton[primary="true"] {{ background: {ACCENT}; border-color: {ACCENT}; color: {SURFACE}; font-weight: 600; }}
QPushButton[primary="true"]:hover {{ background: {ACCENT_DARK}; }}
QPushButton[primary="true"]:disabled {{ background: {ACCENT_SOFT}; border-color: {ACCENT_SOFT}; color: {MUTED}; }}

QTableView, QListView, QTreeView {{
    background: {SURFACE}; alternate-background-color: {CANVAS}; border: 1px solid {BORDER}; border-radius: 6px;
    gridline-color: {BORDER}; selection-background-color: {ACCENT_SOFT}; selection-color: {TEXT};
}}
QHeaderView::section {{
    background: {HOVER}; color: {MUTED}; font-weight: 600; padding: 6px 8px;
    border: 0; border-bottom: 1px solid {BORDER}; border-right: 1px solid {BORDER};
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle {{ background: #CBD5E1; border-radius: 4px; min-height: 28px; min-width: 28px; margin: 1px; }}
QScrollBar::handle:hover {{ background: #94A3B8; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QTreeWidget#nav {{ outline: 0; border: 0; border-right: 1px solid {BORDER}; border-radius: 0;
    show-decoration-selected: 0; }}
QTreeWidget#nav::item {{ color: {MUTED}; border-left: 3px solid transparent; padding: 0 6px; }}
QTreeWidget#nav::item:hover {{ background: {HOVER}; color: {TEXT}; }}
QTreeWidget#nav::item:selected {{ background: {ACCENT_SOFT}; color: {ACCENT_DARK}; border-left-color: {ACCENT}; }}
QTreeWidget#nav::branch {{ background: {SURFACE}; }}

QPushButton#card {{ text-align: left; border-radius: 8px; }}
QPushButton#card:hover {{ border-color: {ACCENT}; background: {SURFACE}; }}
QLabel#cardTitle {{ color: {MUTED}; font-size: 9pt; }}
QLabel#cardValue {{ color: {TEXT}; font-size: 15pt; font-weight: 700; }}
QLabel#sectionTitle {{ color: {TEXT}; font-size: 11pt; font-weight: 600; padding-top: 8px; }}
QToolButton#disclosure {{ border: 0; background: transparent; color: {TEXT}; font-weight: 600;
    padding: 10px 0 2px 0; }}
QToolButton#disclosure:hover, QToolButton#disclosure:focus {{ color: {ACCENT}; }}
QLabel#marker_required {{ color: #B00020; font-weight: 700; }}
QLabel#marker_muted {{ color: {MUTED}; font-size: 8pt; }}
QLabel#legend {{ color: {MUTED}; font-size: 8pt; }}
QLabel#missing {{ color: #B00020; }}

QTabWidget::pane {{ border: 0; border-top: 1px solid {BORDER}; }}
QTabBar::tab {{ color: {MUTED}; padding: 7px 14px; border: 0; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {ACCENT}; border-bottom-color: {ACCENT}; }}
QTabBar::tab:hover {{ background: {HOVER}; }}

QStatusBar {{ background: {SURFACE}; border-top: 1px solid {BORDER}; padding: 2px 8px; }}
QStatusBar::item {{ border: 0; }}
QStatusBar QLabel, QStatusBar QPushButton {{
    background: {HOVER}; color: {MUTED}; border: 1px solid {BORDER}; border-radius: 10px;
    padding: 2px 10px; margin: 2px 3px;
}}
QStatusBar QPushButton:hover {{ color: {TEXT}; border-color: #CBD5E1; }}
QStatusBar QLabel[state="online"] {{ background: #DCFCE7; border-color: #BBF7D0; color: #166534; }}
QStatusBar QLabel[state="offline"], QStatusBar QPushButton[state="warn"] {{
    background: #FEF3C7; border-color: #FDE68A; color: #92400E;
}}

QSplitter::handle {{ background: {BORDER}; width: 1px; height: 1px; }}
QWidget#brand {{ background: {SURFACE}; border-bottom: 1px solid {BORDER}; }}
QLabel#brandName {{ color: {ACCENT_DARK}; font-size: 12pt; font-weight: 700; }}
"""


def _palette() -> dict[QPalette.ColorRole, str]:
    return {
        QPalette.ColorRole.Window: CANVAS,
        QPalette.ColorRole.Base: SURFACE,
        QPalette.ColorRole.AlternateBase: CANVAS,
        QPalette.ColorRole.Button: SURFACE,
        QPalette.ColorRole.WindowText: TEXT,
        QPalette.ColorRole.Text: TEXT,
        QPalette.ColorRole.ButtonText: TEXT,
        QPalette.ColorRole.PlaceholderText: "#94A3B8",
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: SURFACE,
    }


def apply(app: QApplication, colors: Mapping[str, str] | None = None) -> None:
    """`colors` are `public/branding.json` names (accent, surface, ...); each replaces the constant of that name."""
    for name, value in (colors or {}).items():
        if name.upper() in _NAMES:
            globals()[name.upper()] = value
    app.setStyle("Fusion")
    palette = QPalette()  # also covers a dark desktop theme
    for role, colour in _palette().items():
        palette.setColor(role, QColor(colour))
    app.setPalette(palette)
    app.setStyleSheet(_qss())
