"""PC duties: each kind of document may belong to one PC (SYNC-23)."""

import pytest

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services.number_series import set_device_code
from stockflow.services.pc_duties import check_pc_duty
from stockflow.services.settings_service import SettingsService, read

OWNER = Session.builtin("owner", "u1")


def assign(conn, mode=None, this_pc="B"):
    service = SettingsService(conn, OWNER)
    service.set("pc_duties", {"sales_invoice": "A"})
    if mode:
        service.set("pc_duties_mode", mode)
    set_device_code(conn, OWNER, this_pc)


def test_the_default_is_while_offline_only_with_nothing_assigned(conn):
    assert read(conn, "pc_duties_mode") == "offline" and read(conn, "pc_duties") == {}
    check_pc_duty(conn, "sales_invoice", online=False)


@pytest.mark.parametrize(
    ("mode", "online", "allowed"),
    [
        ("off", False, True),
        ("off", True, True),
        ("offline", False, False),
        ("offline", True, True),
        ("always", False, False),
        ("always", True, False),
    ],
)
def test_the_three_settings_on_another_pc(conn, mode, online, allowed):
    assign(conn, mode)
    if allowed:
        check_pc_duty(conn, "sales_invoice", online=online)
    else:
        with pytest.raises(PermissionDenied, match="Sales invoice is entered on PC A only. This PC is B"):
            check_pc_duty(conn, "sales_invoice", online=online)


def test_the_assigned_pc_and_unassigned_documents_are_free(conn):
    assign(conn, "always", this_pc="A")
    check_pc_duty(conn, "sales_invoice", online=False)
    set_device_code(conn, OWNER, "")
    check_pc_duty(conn, "bora_entry", online=False)
    with pytest.raises(PermissionDenied, match="no PC code"):
        check_pc_duty(conn, "sales_invoice", online=False)


@pytest.mark.parametrize(
    ("key", "value"), [("pc_duties_mode", "sometimes"), ("pc_duties", {"nothing": "A"}), ("pc_duties", {"than": "1"})]
)
def test_a_bad_assignment_is_refused(conn, key, value):
    with pytest.raises(ValidationError):
        SettingsService(conn, OWNER).set(key, value)
