"""Shared form widgets for the PRD field types (PRD "How to read the field tables")."""

from datetime import date
from decimal import Decimal

from PySide6.QtCore import Qt

from stockflow.domain.errors import ValidationError
from stockflow.ui.forms import CalcField, DateField, DropdownField, Form, LinkedField, NumberField, TextField
from stockflow.ui.line_grid import Column, LineGrid


def make_form(qtbot):
    form = Form()
    qtbot.addWidget(form)
    form.add("vehicle", "Vehicle No", TextField())
    form.add("date", "Date", DateField())
    form.add("supplier", "Supplier", DropdownField([("p1", "Mills"), ("p2", "Traders")]))
    form.add("bags", "Bags", NumberField())
    form.add("per_bag", "lbs per Bag", NumberField(default="100"))
    form.add("count", "Count", LinkedField())
    form.add("total", "Total lbs", CalcField(lambda v: v["bags"] * v["per_bag"] if v["bags"] is not None else None))
    return form


def test_input_date_default_and_dropdown(qtbot):
    form = make_form(qtbot)
    assert form.values() == {
        "vehicle": "", "date": date.today(), "supplier": None, "bags": None, "per_bag": Decimal("100"),
        "count": "", "total": None,
    }  # fmt: skip
    qtbot.keyClicks(form.field("vehicle").editor, " LES-4521 ")
    form.field("date").set_value(date(2026, 12, 2))
    form.field("supplier").set_value("p2")
    values = form.values()
    assert (values["vehicle"], values["date"], values["supplier"]) == ("LES-4521", date(2026, 12, 2), "p2")


def test_a_calc_follows_its_inputs_and_cannot_be_typed(qtbot):
    form = make_form(qtbot)
    qtbot.keyClicks(form.field("bags").editor, "5")
    assert form.values()["total"] == Decimal("500") and form.field("total").editor.text() == "500.00"
    assert form.field("total").editor.isReadOnly() and form.field("count").editor.isReadOnly()
    form.field("count").set_value("30s")
    assert form.values()["count"] == "30s"


def test_a_bad_number_is_shown_beside_the_field_and_is_not_a_value(qtbot):
    form = make_form(qtbot)
    qtbot.keyClicks(form.field("bags").editor, "five")
    assert form.values()["bags"] is None and form.values()["total"] is None
    assert "number" in form.field("bags").error.text()
    form.show_error(ValidationError("supplier", "required"))
    assert form.field("supplier").error.text() == "required"
    form.clear_errors()
    assert form.field("supplier").error.text() == ""


def make_grid(qtbot):
    grid = LineGrid(
        [
            Column("use", "Use", "dropdown", options=[("tana", "Tana"), ("bana", "Bana")]),
            Column("lot", "Lot No"),
            Column("lbs", "Total lbs", "number", total=True),
            Column("rate", "Rate per 10 lbs", "number"),
            Column(
                "amount",
                "Amount",
                "calc",
                total=True,
                calc=lambda line: line["lbs"] / 10 * line["rate"] if line["lbs"] and line["rate"] else None,
            ),
        ]
    )
    qtbot.addWidget(grid)
    return grid


def edit(grid, row, column, value):
    model = grid.model
    return model.setData(model.index(row, column), value, Qt.ItemDataRole.EditRole)


def test_lines_calculate_and_total(qtbot):
    grid = make_grid(qtbot)
    for lot in ("T-031", "B-032"):
        grid.add_line()
        row = grid.model.rowCount() - 1
        edit(grid, row, 0, "tana")
        edit(grid, row, 1, lot)
        edit(grid, row, 2, "500")
        edit(grid, row, 3, "3,000")
    assert grid.lines()[0] == {
        "use": "tana", "lot": "T-031", "lbs": Decimal("500"), "rate": Decimal("3000"), "amount": Decimal("150000"),
    }  # fmt: skip
    assert (grid.total("lbs"), grid.total("amount")) == (1000, 300000)
    assert "300,000.00" in grid.totals.text()
    assert grid.model.data(grid.model.index(0, 0)) == "Tana"
    grid.remove_line(0)
    assert grid.total("amount") == 150000


def test_a_grid_refuses_bad_numbers_and_typing_into_a_calc(qtbot):
    grid = make_grid(qtbot)
    grid.add_line()
    assert not edit(grid, 0, 2, "lots") and grid.lines()[0]["lbs"] is None
    assert not edit(grid, 0, 4, "1")
    assert not grid.model.flags(grid.model.index(0, 4)) & Qt.ItemFlag.ItemIsEditable
