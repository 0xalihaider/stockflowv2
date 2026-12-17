"""Sign-in screen (PRD Part 12 §9.1): background sign-in, a UI that stays responsive, and sign-out."""

import threading

from PySide6.QtCore import QTimer
from test_auth_service import FakeAuth, profile

from stockflow.services.auth_service import AuthService
from stockflow.ui.controller import Controller
from stockflow.ui.sign_in import SignInDialog


def fill(dialog, identifier, password):
    dialog.identifier.setText(identifier)
    dialog.password.setText(password)
    dialog.sign_in_btn.click()


def test_failed_sign_in_shows_the_reason_and_allows_another_try(qtbot, db_path, conn):
    dialog = SignInDialog(AuthService(db_path, FakeAuth()))
    qtbot.addWidget(dialog)
    fill(dialog, "owner@x.pk", "nope")
    qtbot.waitUntil(lambda: "Wrong user name or password" in dialog.message.text())
    assert dialog.sign_in_btn.isEnabled() and dialog.password.text() == ""


def test_successful_sign_in(qtbot, db_path, conn):
    dialog = SignInDialog(AuthService(db_path, FakeAuth()))
    qtbot.addWidget(dialog)
    with qtbot.waitSignal(dialog.signed_in, timeout=3000) as got:
        fill(dialog, "owner@x.pk", "pw")
    assert got.args[0].role == "owner"


def test_the_screen_stays_responsive_while_the_server_is_slow(qtbot, db_path, conn):
    release = threading.Event()

    class Slow(FakeAuth):
        def sign_in(self, identifier, password):
            assert release.wait(5)
            return super().sign_in(identifier, password)

    dialog = SignInDialog(AuthService(db_path, Slow()))
    qtbot.addWidget(dialog)
    fill(dialog, "owner@x.pk", "pw")
    ticked = []
    QTimer.singleShot(0, lambda: ticked.append(True))
    qtbot.waitUntil(lambda: bool(ticked), timeout=1000)
    assert not dialog.sign_in_btn.isEnabled()
    with qtbot.waitSignal(dialog.signed_in, timeout=3000):
        release.set()


def test_controller_opens_the_window_and_sign_out_returns_to_sign_in(qtbot, db_path, conn):
    gateway = FakeAuth({"m@x.pk": ("pw", profile("manager"))})
    controller = Controller(conn, AuthService(db_path, gateway), sync=None)
    controller.start()
    qtbot.addWidget(controller.dialog)
    assert controller.window is None
    fill(controller.dialog, "m@x.pk", "pw")
    qtbot.waitUntil(lambda: controller.window is not None, timeout=3000)
    window = controller.window
    qtbot.addWidget(window)
    assert window.isVisible() and "manager" in window.role_label.text()
    window.sign_out_btn.click()
    qtbot.waitUntil(lambda: controller.window is None, timeout=3000)
    assert gateway.signed_out == 1 and controller.dialog.isVisible()


def test_without_a_server_the_screen_says_so(qtbot, db_path, conn):
    dialog = SignInDialog(AuthService(db_path, None))
    qtbot.addWidget(dialog)
    assert "No server" in dialog.message.text() and not dialog.sign_in_btn.isEnabled()
