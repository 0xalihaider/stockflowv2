"""Document forms: every field still on the form, required fields marked, rare ones closed but never lost."""

from PySide6.QtWidgets import QLabel
from test_operation_pages import D1, bora_form, page_of, put, w, window  # noqa: F401  (w is a fixture)

from stockflow.ui.pages import finance, operations
from stockflow.ui.pages.document_layout import LAYOUTS

SPECS = {**operations.SPECS, **finance.SPECS}


def marks(page, name):
    label = page.form._layout.labelForField(page.form.field(name))
    return [x.text() for x in label.findChildren(QLabel)][1:]


def test_every_document_has_a_layout_that_names_only_its_own_fields():
    assert set(SPECS) == set(LAYOUTS)
    for doc_type, layout in LAYOUTS.items():
        known = {f.name for f in SPECS[doc_type].fields}
        named = [n for _, names in layout.sections for n in names] + list(layout.advanced)
        assert len(named) == len(set(named)), doc_type
        assert set(named) == known, doc_type  # no field lost and none invented
        assert set(layout.required) | set(layout.auto) - {""} | set(layout.when) <= known | {"date"}, doc_type


def test_required_advanced_and_missing(qtbot, w):  # noqa: F811
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    assert marks(page, "party_id") == ["*"] and marks(page, "date") == ["Auto"]
    assert page.form.isRowVisible("driver_phone")  # belongs to the form, though its group is closed
    assert not page.form._layout.isRowVisible(page.form.field("driver_phone"))
    page.save()
    assert page.form.field("party_id").error.text() == "required"
    assert page.missing.text() == "Fill in: Supplier" and not page.missing.isHidden()
    page.new()
    assert page.missing.isHidden()


def test_a_value_in_a_closed_group_is_saved_counted_and_loaded(qtbot, w):  # noqa: F811
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    bora_form(w, page)
    put(page, driver_phone="0300-1234567")
    page.save()
    assert page.message.text().startswith("Saved"), page.message.text()
    page.load(page.model.row(0)["id"])
    assert page.form.field("driver_phone").value() == "0300-1234567"
    texts = [b.text() for b in dict.fromkeys(page.form._collapsed.values())]
    assert len(texts) == 1 and "filled" in texts[0]
    page.form.expand(True)
    assert page.form._layout.isRowVisible(page.form.field("driver_phone"))


def test_a_hidden_field_stays_off_the_form_and_off_the_count(qtbot, w):  # noqa: F811
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.form.lock({"driver_phone": "hidden", "credit_days": "hidden"})
    page.form.expand(True)
    assert not page.form.isRowVisible("driver_phone")
    heading = next(iter(page.form._collapsed.values()))
    assert heading.isHidden()


def test_sales_forms_keep_credit_override_one_click_away(qtbot, w):  # noqa: F811
    page = page_of(window(qtbot, w.conn), "sales.invoice")
    put(page, date=D1)
    assert not page.form._layout.isRowVisible(page.form.field("override_reason"))
    from stockflow.domain.errors import ValidationError

    page.form.show_error(ValidationError("override_reason", "say why you allow it"))
    assert page.form._layout.isRowVisible(page.form.field("override_reason"))
