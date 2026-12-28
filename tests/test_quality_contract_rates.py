"""Quality Master's Contract Rates: a read-only view of the Contract Rate Card (PRD Part 12 §8.2, FIN-65)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from test_master_pages import OWNER, no_message_boxes, open_page  # noqa: F401
from test_masters import Q01

from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.feature_service import FeatureService
from stockflow.services.masters import MasterService
from stockflow.services.quality_info import quality_info
from stockflow.services.rates import worker_rate

TODAY = date.today()
CONFIGURE = "No rate for today. Add one in Workers and Payroll → Contract Rate Card."


def session(role: str) -> Session:
    return Session.builtin(role, f"00000000-0000-0000-0000-0000000000{len(role):02d}")


def quality(conn) -> str:
    return MasterService(conn, OWNER, masters.QUALITY).create(dict(Q01))


def job(conn, name: str) -> str:
    return conn.execute("SELECT code FROM list_item WHERE kind='job' AND name=?", (name,)).fetchone()[0]


def add(conn, rate: str, name: str = "Weaver", basis: str = "meter", since: date = TODAY, **kw) -> None:
    data = dict(job=job(conn, name), basis=basis, rate=rate, effective_from=since, **kw)
    MasterService(conn, OWNER, masters.RATE_CARD).create(data)


def shown(conn, quality_id: str, who: Session = OWNER) -> str | None:
    return MasterService(conn, who, masters.QUALITY).get(quality_id).get("contract_rate")


def test_no_rate_says_where_to_add_one(conn):
    assert shown(conn, quality(conn)) == CONFIGURE


def test_an_all_qualities_rate_is_shown_and_a_quality_rate_beats_it(conn):
    qid = quality(conn)
    add(conn, "20")
    assert shown(conn, qid) == "Weaver · Per meter of cloth · All grades · All loom types: Rs 20"
    add(conn, "22", quality_id=qid)
    assert shown(conn, qid) == "Weaver · Per meter of cloth · All grades · All loom types: Rs 22"


def test_grades_loom_types_jobs_and_bases_stay_apart(conn):
    qid = quality(conn)
    add(conn, "20", quality_id=qid)
    add(conn, "15", quality_id=qid, grade="B")
    add(conn, "21", quality_id=qid, loom_type="Automatic Loom")
    add(conn, "25", quality_id=qid, loom_type="Air Jet")
    add(conn, "300", name="Fitter", basis="beam")
    add(conn, "900", basis="day")
    assert shown(conn, qid).splitlines() == [
        "Fitter · Per beam fitted · All grades · All loom types: Rs 300",
        "Weaver · Per day · All grades · All loom types: Rs 900",
        "Weaver · Per meter of cloth · Other grades · Other loom types: Rs 20",
        "Weaver · Per meter of cloth · Other grades · Air Jet: Rs 25",
        "Weaver · Per meter of cloth · Other grades · Automatic Loom: Rs 21",
        "Weaver · Per meter of cloth · Grade B · Other loom types: Rs 15",
        "Weaver · Per meter of cloth · Grade B · Air Jet: Rs 15",
        "Weaver · Per meter of cloth · Grade B · Automatic Loom: Rs 15",
    ]
    # each line is the rate that pay uses for it (quality outranks grade, grade outranks loom type)
    weaver = dict(job=job(conn, "Weaver"), basis="meter", on=TODAY, quality_id=qid)
    for grade, loom, rate in (("A", "Normal Power Loom", 20), ("A", "Air Jet", 25), ("B", "Normal Power Loom", 15),
                              ("B", "Air Jet", 15)):  # fmt: skip
        assert worker_rate(conn, "nobody", grade=grade, loom_type=loom, **weaver) == rate


def test_only_rates_valid_today_and_the_latest_of_each(conn):
    qid = quality(conn)
    add(conn, "10", since=TODAY - timedelta(days=30))
    add(conn, "12", since=TODAY - timedelta(days=1))
    add(conn, "99", since=TODAY + timedelta(days=1))
    add(conn, "5", name="Fitter", since=TODAY - timedelta(days=9), effective_to=TODAY - timedelta(days=2))
    assert shown(conn, qid) == "Weaver · Per meter of cloth · All grades · All loom types: Rs 12"


@pytest.mark.parametrize(("role", "sees"), [("owner", True), ("accountant", True), ("manager", False)])
def test_permissions_on_the_form_and_the_panel(qtbot, conn, role, sees):  # PERM-09
    qid = quality(conn)
    add(conn, "20")
    who = OWNER if role == "owner" else session(role)
    panel = {name: text for name, _label, text in quality_info(conn, who, qid)}
    assert panel and ("contract_rate" in panel) is sees
    assert (shown(conn, qid, who) is not None) is sees
    page = open_page(qtbot, conn, "masters.qualities", role)
    page.load(qid)
    field = page.form.field("contract_rate")
    assert page.form.isRowVisible("contract_rate") is sees
    assert ("Rs 20" in field.editor.text()) is sees


def test_contract_pay_off_hides_the_row_and_on_brings_it_back(qtbot, conn):
    qid = quality(conn)
    add(conn, "20")
    switches = FeatureService(conn, OWNER)
    page = open_page(qtbot, conn, "masters.qualities")
    for enabled in (False, True):
        switches.set("contract_pay", enabled)
        page.load(qid)
        assert page.form.isRowVisible("contract_rate") is enabled
        assert (shown(conn, qid) is not None) is enabled
        assert any(name == "contract_rate" for name, _l, _t in quality_info(conn, OWNER, qid)) is enabled
        page.new()
        assert page.form.isRowVisible("contract_rate") is enabled


def test_the_field_cannot_be_typed_in_and_is_not_stored(qtbot, conn):
    from PySide6.QtWidgets import QLabel

    page = open_page(qtbot, conn, "masters.qualities")
    assert isinstance(page.form.field("contract_rate").editor, QLabel)
    assert "contract_rate" not in {r[1] for r in conn.execute("PRAGMA table_info(quality)")}
