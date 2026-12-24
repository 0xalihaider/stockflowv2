"""Document number series (BR-08, SYNC-13, EQ-02)."""

import json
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
        "cheque_status": "CS-001",
        "ledger_entry": "LE-001",
        "month_lock": "ML-001",  # Phase 8
        "opening_stock": "OPN-001",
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
        "yarn_return": "YR-001",
        "direct_beam": "DB-001",
        "process_issue": "PI-0001",
        "process_receipt": "PR-P-0001",
        "packing": "IP-0001",
        "dispatch_gatepass": "GP-0001",
        "other_sale": "OS-001",
        "waste_disposal": "WD-001",
        "contract_sheet": "CPS-0001",
        "pay_worker": "PW-0001",
        "rate_card": "RC-0001",
        "printed_lot": "PL-0001",
        "packed_lot": "PK-0001",
        "beam_transfer": "BT-001",
        "loom_status": "LS-0001",
        "bana_issue": "BI-0001",
        "yarn_use_change": "YU-001",
        "than_tool": "TT-001",
        "repack": "UR-001",
        "client_yarn_return": "CYR-001",
        "earning_adjustment": "EA-001",
        "debit_note": "DN-001",
        "account_transfer": "AT-001",
        "cash_closing": "DCC-001",
        "final_settlement": "FS-001",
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


def test_production_and_process_receipt_numbers_are_never_confused(conn):
    seen(conn, "production", "PR-P-0011")  # PD-49: a process receipt, not production by a PC coded P
    seen(conn, "process_receipt", "PR-2201")
    seen(conn, "dispatch_gatepass", "GP-IN-007")
    assert take(conn, "production") == "PR-0001"
    assert take(conn, "process_receipt") == "PR-P-0001"
    seen(conn, "production", "PR-2201")
    seen(conn, "process_receipt", "PR-P-0011")
    assert take(conn, "production") == "PR-2202"
    assert take(conn, "process_receipt") == "PR-P-0012"


@pytest.mark.parametrize("code", ["P", "IN", "OUT"])
def test_a_pc_code_that_reads_as_another_series_is_refused(conn, code):
    with pytest.raises(ValidationError):
        set_device_code(conn, OWNER, code)
    assert device_code(conn) == ""


def test_a_prefix_changed_into_the_pc_code_stops_the_number(conn):
    set_device_code(conn, OWNER, "X")
    SettingsService(conn, OWNER).set("number_prefixes", PREFIXES | {"debit_note": "BE-X-"})
    with pytest.raises(ValidationError):
        take(conn, "bora_entry")


def test_saved_numbers_of_retired_series_still_parse(conn):
    seen(conn, "waste_sale", "WS-014")
    seen(conn, "gatepass_in", "GP-IN-031")
    seen(conn, "gatepass_out", "GP-OUT-002")
    seen(conn, "wage_sheet", "WG-2026-12-C")
    assert [take(conn, d) for d in ("waste_sale", "gatepass_in", "gatepass_out", "wage_sheet")] == [
        "WS-015",
        "GP-IN-032",
        "GP-OUT-003",
        "WG-2026-12-D",
    ]


@pytest.mark.parametrize("retired", ["WG-", "GP-IN-", "GP-OUT-", "WS-"])
def test_a_new_document_never_takes_a_retired_prefix(conn, retired):
    owner = SettingsService(conn, OWNER)
    with pytest.raises(ValidationError):
        owner.set("number_prefixes", PREFIXES | {"other_sale": retired})
    [kind] = [k for k, v in PREFIXES.items() if v == retired]
    with pytest.raises(ValidationError):  # nor can the retired series move and free its prefix
        owner.set("number_prefixes", PREFIXES | {kind: "ZZ-", "other_sale": retired})


def test_prefixes_saved_before_v3_still_number_the_new_documents(conn):
    old = {k: PREFIXES[k] for k in ("bora_entry", "than")} | {"bora_entry": "BORA-"}
    with transaction(conn):
        conn.execute(
            "INSERT INTO setting (key, value, version, sync_state, updated_at) VALUES (?,?,2,'synced','x')",
            ("number_prefixes", json.dumps(old)),
        )
    assert take(conn, "bora_entry") == "BORA-0001"
    assert take(conn, "yarn_return") == "YR-001"
