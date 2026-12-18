"""Document number series (BR-08, SYNC-13, EQ-02)."""

from datetime import date

import pytest

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.settings import PREFIXES
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.services.number_series import FORMATS, LocalSeries, device_code, set_device_code
from stockflow.services.settings_service import SettingsService

OWNER = Session.builtin("owner", "u1")
DAY = date(2026, 12, 18)


def take(conn, doc_type, on=DAY):
    with transaction(conn):
        return LocalSeries().next(conn, doc_type, on)


def seen(conn, doc_type, number):
    with transaction(conn):
        LocalSeries().seen(conn, doc_type, number)


def test_every_document_type_has_its_prd_prefix_and_width(conn):
    assert set(FORMATS) == set(PREFIXES)
    assert {doc: take(conn, doc) for doc in PREFIXES} == {
        "bora_entry": "BE-0001",
        "sizing_input": "SI-001",
        "sizing_output": "SO-001",
        "beam_loading": "BL-0001",
        "production": "PR-0001",
        "than": "TH-0001",
        "sales_invoice": "SA-0001",
        "sales_return": "SR-001",
        "job_work_order": "JW-001",
        "job_work_delivery": "JD-001",
        "purchase_bill": "PB-0001",
        "payment": "PAY-0001",
        "receipt": "RCV-0001",
        "expense": "EX-0001",
        "salary_sheet": "SAL-2026-12",
        "wage_sheet": "WG-2026-12-A",
        "advance": "ADV-001",
        "gatepass_in": "GP-IN-001",
        "gatepass_out": "GP-OUT-001",
        "waste_sale": "WS-001",
        "stock_adjustment": "ADJ-001",
    }


def test_numbers_are_never_reused_after_a_restart(conn, db_path):
    assert [take(conn, "bora_entry"), take(conn, "bora_entry")] == ["BE-0001", "BE-0002"]
    conn.close()  # cancelling an entry never touches the counter, so only a restart could lose it
    again = connect(db_path)
    assert take(again, "bora_entry") == "BE-0003"
    again.close()


def test_a_failed_save_uses_no_number(conn):
    with pytest.raises(RuntimeError), transaction(conn):
        LocalSeries().next(conn, "bora_entry", DAY)
        raise RuntimeError("save failed")
    assert take(conn, "bora_entry") == "BE-0001"


def test_a_number_is_only_taken_inside_the_save_transaction(conn):
    with pytest.raises(RuntimeError, match="transaction"):
        LocalSeries().next(conn, "bora_entry", DAY)


def test_two_device_codes_never_collide(conn):
    numbers = []
    for code in ("", "A", "B"):
        set_device_code(conn, OWNER, code)
        numbers += [take(conn, doc) for doc in PREFIXES for _ in range(2)]
    assert len(set(numbers)) == len(numbers)
    set_device_code(conn, OWNER, "a")
    assert device_code(conn) == "A"
    assert take(conn, "bora_entry") == "BE-A-0003"  # going back to a code continues it
    assert take(conn, "salary_sheet") == "SAL-A-2026-12-C"


def test_a_second_sheet_of_a_month_gets_a_letter(conn):
    assert [take(conn, "salary_sheet") for _ in range(2)] == ["SAL-2026-12", "SAL-2026-12-B"]
    assert [take(conn, "wage_sheet") for _ in range(2)] == ["WG-2026-12-A", "WG-2026-12-B"]
    assert take(conn, "salary_sheet", date(2027, 1, 1)) == "SAL-2027-01"
    for _ in range(24):
        take(conn, "wage_sheet")
    assert take(conn, "wage_sheet") == "WG-2026-12-AA"


def test_numbers_already_in_downloaded_documents_are_skipped(conn):
    seen(conn, "bora_entry", "BE-0045")
    seen(conn, "bora_entry", "BE-0012")  # older: the counter never goes back
    seen(conn, "bora_entry", "BE-A-0900")  # another PC's series
    seen(conn, "bora_entry", "INV-7781")  # not of this series
    seen(conn, "salary_sheet", "SAL-2026-12")
    seen(conn, "wage_sheet", "WG-2026-12-C")
    assert take(conn, "bora_entry") == "BE-0046"
    assert take(conn, "salary_sheet") == "SAL-2026-12-B"
    assert take(conn, "wage_sheet") == "WG-2026-12-D"
    set_device_code(conn, OWNER, "A")  # even when the code is set after the download
    assert take(conn, "bora_entry") == "BE-A-0901"


def test_a_new_prefix_applies_to_new_documents_and_keeps_counting(conn):
    take(conn, "bora_entry")
    SettingsService(conn, OWNER).set("number_prefixes", PREFIXES | {"bora_entry": "BORA-"})
    assert take(conn, "bora_entry") == "BORA-0002"


@pytest.mark.parametrize("code", ["1", "ABCDE", "A-B", "A B"])
def test_a_bad_device_code_is_refused(conn, code):
    with pytest.raises(ValidationError):
        set_device_code(conn, OWNER, code)
    assert device_code(conn) == ""


def test_only_the_owner_sets_the_device_code_and_it_stays_on_this_pc(conn):
    with pytest.raises(PermissionDenied):
        set_device_code(conn, Session.builtin("manager", "u2"), "A")
    set_device_code(conn, OWNER, "A")
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM audit_log WHERE entity='device_code'").fetchone()[0] == 1
