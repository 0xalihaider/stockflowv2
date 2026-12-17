"""Sign-in screen (PRD Part 12 §9.1): background sign-in, a UI that stays responsive, and sign-out."""

import threading

from PySide6.QtCore import Qt, QTimer
from test_auth_service import FakeAuth, profile

from stockflow.domain.errors import SignInError
from stockflow.domain.session import Session
from stockflow.services import permission_service
from stockflow.services.auth_service import AuthService
from stockflow.ui.controller import Controller
from stockflow.ui.main_window import MainWindow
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


class Flagged(FakeAuth):
    """A user whose password the Owner just set."""

    def __init__(self):
        super().__init__({"new@x.pk": ("temp", profile("manager", must_change_password=True))})
        self.new_password = None

    def update_password(self, password):
        if password == "weak":
            raise SignInError("Password is too weak")
        self.new_password = password

    def call_rpc(self, rpc, params, *, as_user=None):
        if rpc == "sf_password_changed":
            return {"status": "ok"}
        return super().call_rpc(rpc, params, as_user=as_user)


def sign_in_flagged(qtbot, conn, db_path):
    gateway = Flagged()
    controller = Controller(conn, AuthService(db_path, gateway), sync=None)
    controller.start()
    qtbot.addWidget(controller.dialog)
    fill(controller.dialog, "new@x.pk", "temp")
    qtbot.waitUntil(lambda: controller.change_dialog is not None, timeout=3000)
    qtbot.addWidget(controller.change_dialog)
    return gateway, controller


def change(dialog, new, again):
    dialog.new_password.setText(new)
    dialog.confirm.setText(again)
    dialog.save_btn.click()


def test_no_main_window_before_the_password_is_changed(qtbot, db_path, conn):
    gateway, controller = sign_in_flagged(qtbot, conn, db_path)
    assert controller.window is None
    for new, again, reason in (("abcd1234", "other", "same"), ("weak", "weak", "too weak")):
        change(controller.change_dialog, new, again)
        qtbot.waitUntil(lambda reason=reason: reason in controller.change_dialog.message.text(), timeout=3000)
        assert controller.window is None and gateway.new_password is None
    change(controller.change_dialog, "abcd1234", "abcd1234")
    qtbot.waitUntil(lambda: controller.window is not None, timeout=3000)
    qtbot.addWidget(controller.window)
    assert gateway.new_password == "abcd1234"
    assert not permission_service.load_session(conn, "u1").must_change_password


def test_cancelling_the_password_change_signs_out(qtbot, db_path, conn):
    gateway, controller = sign_in_flagged(qtbot, conn, db_path)
    controller.change_dialog.reject()
    qtbot.waitUntil(lambda: gateway.signed_out == 1 and controller.dialog.isVisible(), timeout=3000)
    assert controller.window is None


def test_a_deactivated_user_is_signed_out_at_the_next_sync(qtbot, db_path, conn):
    gateway = FakeAuth()
    controller = Controller(conn, AuthService(db_path, gateway), sync=None)
    controller.start()
    qtbot.addWidget(controller.dialog)
    fill(controller.dialog, "owner@x.pk", "pw")
    qtbot.waitUntil(lambda: controller.window is not None, timeout=3000)
    qtbot.addWidget(controller.window)
    controller._on_sync_status({"online": True, "message": "", "deactivated": True})
    qtbot.waitUntil(lambda: controller.window is None, timeout=3000)
    assert gateway.signed_out == 1 and "no longer active" in controller.dialog.message.text()


def test_restarted_without_network_the_user_signs_in_and_saves_a_record(qtbot, db_path, conn):
    accounts = {"owner@x.pk": ("pw", profile())}

    class Server(FakeAuth):
        def use_user(self, user_id):
            pass

    AuthService(db_path, Server(accounts)).sign_in("owner@x.pk", "pw")  # yesterday, online

    controller = Controller(conn, AuthService(db_path, Server(accounts, offline=True)), sync=None)
    controller.start()
    qtbot.addWidget(controller.dialog)
    fill(controller.dialog, "owner@x.pk", "pw")
    qtbot.waitUntil(lambda: controller.window is not None, timeout=3000)
    window = controller.window
    qtbot.addWidget(window)
    assert window.offline_label.isVisible() and controller.setup_dialog is None
    window.open_page("masters.parties")
    page = window.page("masters.parties")
    page.name.setText("Saved Offline")
    page.roles.item(1).setCheckState(Qt.CheckState.Checked)
    page.save()
    assert conn.execute("SELECT sync_state FROM party WHERE party_name='Saved Offline'").fetchone()[0] == "pending"


def test_an_online_session_shows_no_offline_indicator(qtbot, db_path, conn):
    window = MainWindow(conn, Session.builtin("owner", "u1"))
    qtbot.addWidget(window)
    window.show()
    assert not window.offline_label.isVisible()
