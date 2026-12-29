"""Master forms: required fields in view, the rest closed but still saved; layout names only real fields."""

from PySide6.QtWidgets import QLabel
from test_master_pages import cells, fill, open_page  # the same helpers as the master screens' tests

from stockflow.services import masters
from stockflow.services.party_service import PARTY
from stockflow.ui.pages.master_layout import LAYOUTS

PREFILLED = {"tana_crimp_pct", "bana_crimp_pct", "wastage_pct", "bill_on"}  # required, filled by Settings or default


def test_every_layout_names_real_fields_and_no_required_field_is_tucked_away():
    all_masters = {**masters.MASTERS, "party": PARTY}
    assert set(all_masters) <= set(LAYOUTS)
    for entity, master in all_masters.items():
        layout = LAYOUTS[entity]
        known = {f.name for f in master.fields}
        named = [n for _, names in layout.sections for n in names] + list(layout.advanced)
        assert len(named) == len(set(named)), entity
        assert not {n for n in layout.advanced if n not in known}, entity
        assert {f.name for f in master.fields if f.required} & set(layout.advanced) <= PREFILLED, entity


def test_a_value_in_a_closed_group_is_saved_and_shown_again(qtbot, conn):
    page = open_page(qtbot, conn, "masters.looms")
    assert page.form.isRowVisible("rpm") and not page.form._layout.isRowVisible(page.form.field("rpm"))
    fill(page, loom_no="L-01", loom_type="Normal Power Loom", width_in="72", rpm="150")
    page.save()
    assert cells(page)["RPM"] == "150"
    page.load(page.model.row(0)["id"])
    assert page.form.field("rpm").value() == 150 and not page.form._layout.isRowVisible(page.form.field("rpm"))


def test_every_missing_required_field_is_marked_at_once(qtbot, conn):
    page = open_page(qtbot, conn, "masters.looms")
    page.save()
    errors = [page.form.field(n).error.text() for n in ("loom_no", "loom_type", "width_in", "hall")]
    assert errors == ["required", "required", "required", ""]
    assert page.missing.text() == "Fill in: Loom No, Loom Type, Loom Width (in)"
    page.new()
    assert page.missing.isHidden()


def test_an_error_opens_its_group_and_required_fields_have_a_red_mark(qtbot, conn):
    page = open_page(qtbot, conn, "masters.qualities")
    fill(page, tana_count="30", bana_count="30", epi="76", ppi="68", width_in="63", tana_crimp_pct="")
    page.form.field("tana_yarn_type").editor.setCurrentIndex(0)
    page.form.field("bana_yarn_type").editor.setCurrentIndex(0)
    page.form.field("weave").editor.setCurrentIndex(0)
    page.save()
    assert page.form._layout.isRowVisible(page.form.field("tana_crimp_pct"))
    label = page.form._layout.labelForField(page.form.field("tana_count"))
    assert "*" in [w.text() for w in label.findChildren(QLabel)]
