"""Crash sweep: with the golden scenario saved, each role opens every page, tab and first row without an error."""

import pytest
from golden_support import Golden
from PySide6.QtWidgets import QAbstractItemView, QDialog, QFileDialog, QMessageBox, QTabWidget

from stockflow.domain.menu import MENU
from stockflow.domain.session import Session
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.detail_view import DetailView


def _walk_detail_views(window) -> int:
    """Previous, Next and every tab of each open Detail View, then close it."""
    found = [v for v in window.findChildren(DetailView) if v.isVisible()]
    for view in found:
        for button in (view.next_btn, view.prev_btn):
            if button.isEnabled():
                button.click()
        for tabs in view.findChildren(QTabWidget):
            for index in range(tabs.count()):
                tabs.setCurrentIndex(index)
        view.close()
    return len(found)


@pytest.mark.parametrize("role", ["owner", "manager", "accountant", "viewer"])
def test_every_page_tab_and_first_row_opens(qtbot, conn, monkeypatch, role):
    Golden(conn).weaving().processing().more_thans().sales_and_money()
    opened, shown = [], []
    monkeypatch.setattr(QDialog, "exec", lambda self: opened.append(type(self).__name__) or 0)
    for name in ("critical", "warning", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, **_k: shown.append(a[2]) or QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_a, **_k: ("", ""))

    window = MainWindow(conn, Session.builtin(role, "u1"))
    qtbot.addWidget(window)
    window.show()
    failures, details = [], 0
    for key in [sub.key for module in MENU for sub in module.subs]:
        if key not in window._items:
            continue
        with qtbot.capture_exceptions() as errors:
            window.open_page(key)
            page = window.pages.currentWidget()
            for tabs in page.findChildren(QTabWidget):
                for index in range(tabs.count()):
                    tabs.setCurrentIndex(index)
            qtbot.wait(1)
            for view in page.findChildren(QAbstractItemView):
                model = view.model()
                if view.isVisibleTo(page) and model is not None and model.rowCount():
                    index = model.index(0, 0)
                    view.setCurrentIndex(index)
                    view.activated.emit(index)
                    view.doubleClicked.emit(index)
                    details += _walk_detail_views(window)
            qtbot.wait(1)
        failures += [f"{key}: {kind.__name__}: {error}" for kind, error, _ in errors]
    assert not failures, "\n".join(sorted(set(failures)))
    assert not [m for m in shown if "went wrong" in str(m)]
    assert details > 10, f"only {details} Detail Views opened: the sweep is not reaching the rows"
    print(role, len(window._items), "pages,", details, "detail views")
