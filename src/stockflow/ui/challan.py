"""A4 papers: the Sizing Challan (PRD Part 6 §2.3) and the slip of a saved Waste Sale (legacy, P6R-19)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtGui import QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter

from stockflow.domain.money import display, places_of, unit_label
from stockflow.domain.words import rupees_in_words
from stockflow.services.ops.worker_ledger import TYPES


def printer_for(to_pdf: Path | None = None) -> QPrinter:
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    if to_pdf:
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(to_pdf))
    printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    return printer


def _top(data: dict[str, Any]) -> str:
    """Logo, factory name, address and NTN (Settings)."""
    logo = data.get("factory_logo") or ""
    line = [data.get("factory_address") or ""]
    if data.get("factory_ntn"):
        line.append(f"NTN {data['factory_ntn']}")
    image = f'<img src="{escape(logo)}" height="60"><br>' if logo.startswith("data:image/") else ""
    under = " · ".join(escape(x) for x in line if x)
    return f"{image}<h2>{escape(data['factory'])}</h2>" + (f"<p>{under}</p>" if under else "")


def _row(cells: list[Any], tag: str = "td") -> str:
    return "<tr>" + "".join(f"<{tag}>{escape(str(c))}</{tag}>" for c in cells) + "</tr>"


def _table(rows: list[str]) -> str:
    return '<table width="100%" border="1" cellspacing="0" cellpadding="4">' + "".join(rows) + "</table>"


def html_of(data: dict[str, Any]) -> str:
    head = [
        ("Challan No", data["doc_no"]),
        ("Date", data["date"]),
        ("Sizing Party", data["party"]),
        ("Quality", data["quality"]),
        ("Total Ends", data["ends"]),
        ("Beam Length (m)", data["beam_length"]),
        ("No. of Beams", data["beams"]),
        ("Vehicle No", data["vehicle_no"]),
        ("Driver", data["driver_name"]),
    ]
    lots = [_row(["Lot No", "Yarn Type", "Count", "Bags", "Weight (Pounds)"], "th")]
    for x in data["lots"]:
        cells = [x.get("lot_no", ""), x.get("yarn_type", ""), x.get("count", "")]
        lots.append(
            _row(
                [
                    *cells,
                    display(Decimal(x["bags"]), places_of("bags")),
                    display(Decimal(x["weight"]), places_of("weight_lbs")),
                ]
            )
        )
    total = [
        display(Decimal(data["bags"] or 0), places_of("bags")),
        display(Decimal(data["weight"]), places_of("weight_lbs")),
    ]
    lots.append(_row(["Total", "", "", *total], "th"))
    return (
        f"{_top(data)}<h3>Sizing Challan</h3>"
        + _table([_row(list(pair)) for pair in head])
        + "<br>"
        + _table(lots)
        + "<p><br><br>Sent by: ____________________ &nbsp;&nbsp; Received by: ____________________</p>"
    )


def return_html(data: dict[str, Any]) -> str:
    rows = [
        ("Return No", data["doc_no"]),
        ("Date", data["date"]),
        ("Supplier", data["party"]),
        ("Against Bora Entry", data["entry_no"]),
        ("Lot No", data["lot_no"]),
        ("Bags", display(Decimal(data["bags"] or 0), places_of("bags"))),
        ("Weight (Pounds)", display(Decimal(data["lbs"] or 0), places_of("lbs"))),
        ("Reason", data["return_reason"]),
        ("Vehicle No", data["vehicle_no"]),
        ("Driver", data["driver_name"]),
    ]
    return (
        f"{_top(data)}<h3>Yarn Return Challan</h3>"
        + _table([_row(list(pair)) for pair in rows])
        + "<p><br><br>Sent by: ____________________ &nbsp;&nbsp; Received by: ____________________</p>"
    )


def processing_html(data: dict[str, Any]) -> str:
    """The Processing Challan the processor's receiver signs (Part 7 §3.1). A hidden field prints blank."""
    head = [
        ("Challan No", data["doc_no"]),
        ("Date", data["date"]),
        ("Processor", data["party"]),
        ("Process", data["process"]),
        ("Design", data["design"]),
        ("Colour Way", data["colour_way"]),
        ("Expected Back", data["expected_back"]),
        ("Vehicle No", data["vehicle_no"]),
        ("Driver", data["driver_name"]),
    ]
    items = [_row(["Than / Lot", "Quality", "Grade", "Meters"], "th")]
    for x in data["lots"]:
        meters = display(Decimal(x["meters"]), places_of("meters")) if x.get("meters") else ""
        items.append(_row([x.get("item_no", ""), x.get("quality_id", ""), x.get("grade", ""), meters]))
    total = display(Decimal(data["meters"]), places_of("meters")) if data["meters"] else ""
    items.append(_row([f"Total ({len(data['lots'])})", "", "", total], "th"))
    return (
        f"{_top(data)}<h3>Processing Challan</h3>"
        + _table([_row(list(pair)) for pair in head])
        + "<br>"
        + _table(items)
        + "<p><br><br>Sent by: ____________________ &nbsp;&nbsp; Received by: ____________________</p>"
    )


def waste_html(data: dict[str, Any]) -> str:
    rows = [
        ("Sale No", data["doc_no"]),
        ("Date", data["date"]),
        ("Buyer", data["party"]),
        ("Weight (Pounds)", display(Decimal(data["weight"]), places_of("weight_lbs"))),
        ("Rate per Pound", display(Decimal(data["rate"]))),
        ("Amount", display(Decimal(data["amount"]))),
        ("Vehicle No", data["vehicle_no"]),
        ("Gatepass", data["gatepass_no"]),
    ]
    return (
        f"{_top(data)}<h3>Waste Sale</h3>"
        + _table([_row(list(pair)) for pair in rows])
        + "<p><br><br>Sent by: ____________________ &nbsp;&nbsp; Received by: ____________________</p>"
    )


# the pay register (PRD Part 11 §7.7): data key, English, Urdu, is money
_CONTRACT = (
    ("worker", "Worker", "کارکن", False),
    ("detail", "Meters / Pieces", "میٹر / پیس", False),
    ("earnings", "Earnings", "کمائی", True),
    ("adjustments", "Adjustments", "درستی", True),
    ("earlier", "Earlier Balance", "پچھلا بقایا", True),
    ("advance_outstanding", "Advances", "ایڈوانس", True),
    ("advance_deduction", "Advance Deduction", "ایڈوانس کٹوتی", True),
    ("other_deduction", "Other Deduction", "دیگر کٹوتی", True),
    ("net", "Net Payable", "قابلِ ادائیگی", True),
    ("pay_now", "Pay Now", "ابھی ادائیگی", True),
    ("carry", "Carry Forward", "آگے بقایا", True),
    ("signature", "Signature / Thumb", "دستخط / انگوٹھا", False),
)


def contract_html(data: dict[str, Any], language: str = "en") -> str:
    """The Contract Pay Sheet with a signature column; in Urdu the columns run right to left."""
    urdu = language == "ur"
    columns = _CONTRACT[::-1] if urdu else _CONTRACT
    rows = [_row([ur if urdu else en for _, en, ur, _ in columns], "th")]
    for line in data["lines"]:
        cells = []
        for key, _, _, money in columns:
            value = line.get(key)
            cells.append("" if value in (None, "") else display(Decimal(value), places_of(key)) if money else value)
        rows.append(_row(cells))
    title, period, to = ("ٹھیکہ تنخواہ شیٹ", "مدت", "تا") if urdu else ("Contract Pay Sheet", "Period", "to")
    first, last = (f"{date.fromisoformat(data[k]):%d-%m-%Y}" for k in ("period_from", "period_to"))
    head = f"{data['doc_no']} &nbsp;&nbsp; {period}: {first} {to} {last}"
    align = "right" if urdu else "left"
    return (
        f'<div align="{align}">{_top(data)}<h3>{title}</h3><p>{head}</p></div>'
        + '<table width="100%" border="1" cellspacing="0" cellpadding="8">'
        + "".join(rows)
        + "</table>"
    )


# the pay slip (PRD Part 11 §7.8): data key, English, Urdu
_SLIP = (
    ("unpaid", "Unpaid Earnings", "واجب کمائی"),
    ("advance_outstanding", "Advances Outstanding", "بقایا ایڈوانس"),
    ("advance_recovered", "Advance Recovered", "وصول شدہ ایڈوانس"),
    ("other_deduction", "Other Deduction", "دیگر کٹوتی"),
    ("net_payable", "Net Payable", "قابلِ ادائیگی"),
    ("amount", "Paid", "ادا کی گئی رقم"),
    ("new_advance", "New Advance", "نیا ایڈوانس"),
    ("balance_after", "Balance after payment", "ادائیگی کے بعد حساب"),
)


def pay_slip_html(data: dict[str, Any], language: str = "en") -> str:
    urdu = language == "ur"

    def row(label: str, value: object) -> str:
        cells = [label, value]
        return _row(cells[::-1] if urdu else cells)

    head = [
        ("Payment No", "ادائیگی نمبر", data["doc_no"]),
        ("Date", "تاریخ", f"{date.fromisoformat(data['date']):%d-%m-%Y}"),
        ("Worker", "کارکن", f"{data['worker']} ({data['code']})" if data.get("code") else data["worker"]),
        ("From Account", "کھاتہ", data.get("account", "")),
    ]
    rows = [row(ur if urdu else en, value) for en, ur, value in head]
    rows += [
        row(ur if urdu else en, display(Decimal(data[key]), places_of(key)))
        for key, en, ur in _SLIP
        if data.get(key) not in (None, "")
    ]
    title, sign = ("ادائیگی پرچی", "دستخط / انگوٹھا") if urdu else ("Pay Slip", "Signature / Thumb")
    align = "right" if urdu else "left"
    return (
        f'<div align="{align}">{_top(data)}<h3>{title}</h3></div>'
        + _table(rows)
        + f'<p align="{align}"><br><br>{sign}: ____________________</p>'
    )


def worker_ledger_html(data: dict[str, Any], language: str = "en") -> str:
    """The khata for the worker to sign (Part 11 §7.9)."""
    urdu = language == "ur"

    def row(cells: list[Any], tag: str = "td") -> str:
        return _row(cells[::-1] if urdu else cells, tag)

    head = (
        ["تاریخ", "قسم", "حوالہ", "تفصیل", "کمائی (+)", "دیا گیا (−)", "بقایا", "کس کا"]
        if urdu
        else ["Date", "Type", "Reference", "Description", "Earned (+)", "Given / Paid (−)", "Balance", "Dr / Cr"]
    )
    rows = [row(head, "th")]
    for x in data["lines"]:
        owes = x["balance"] is not None and x["balance"] < 0
        dr_cr = ("کاریگر ہمارا دیندار" if owes else "ہم دیندار") if urdu and x["dr_cr"] else x["dr_cr"]
        rows.append(
            row(
                [
                    x["date"],
                    TYPES[x["kind"]][1] if urdu and x["kind"] else x["type"],
                    x["reference"],
                    x["description_ur"] if urdu else x["description"],
                    *("" if x[k] is None else display(x[k], places_of(k)) for k in ("earned", "paid", "balance")),
                    dr_cr,
                ]
            )
        )
    title, sign = ("کھاتہ", "دستخط / انگوٹھا") if urdu else ("Worker Ledger", "Signature / Thumb")
    align = "right" if urdu else "left"
    return (
        f'<div align="{align}">{_top(data)}<h3>{title}: {escape(data["worker"])}</h3></div>'
        + _table(rows)
        + f'<p align="{align}"><br><br>{sign}: ____________________</p>'
    )


def draw(printer: QPrinter, data: dict[str, Any], html: Callable[[dict[str, Any]], str] = html_of) -> None:
    document = QTextDocument()
    document.setHtml(html(data))
    document.print_(printer)


_STATEMENT = (
    ("doc_no", "Issue"), ("doc_date", "Date"), ("sent", "Sent (m)"), ("good_m", "Good"), ("rejected_m", "Rejected"),
    ("returned", "Returned"), ("fents", "Fents"), ("loss", "Loss"), ("still", "Still with you"),
)  # fmt: skip


def statement_html(data: dict[str, Any]) -> str:
    """The monthly statement a processor agrees the balances on (Part 7 §3.5)."""

    def cell(key: str, value: Any) -> str:
        if isinstance(value, date):
            return f"{value:%d-%m-%Y}"
        return display(value, places_of(key)) if isinstance(value, Decimal) else str(value or "")

    rows = [_row([label for _, label in _STATEMENT], "th")]
    rows += [_row([cell(k, line[k]) for k, _ in _STATEMENT]) for line in data["lines"]]
    totals = data["totals"]
    rows.append(_row(["Total", "", *(display(totals[k], places_of(k)) for k, _ in _STATEMENT[2:])], "th"))
    return (
        f"{_top(data)}<h3>Processor Statement</h3>"
        f"<p>{escape(data['party'])} &nbsp;&nbsp; {data['date']:%d-%m-%Y}</p>"
        '<table width="100%" border="1" cellspacing="0" cellpadding="6">' + "".join(rows) + "</table>"
    )


def sale_html(data: dict[str, Any]) -> str:
    """Sales Invoice, Other Sale or Dispatch Gatepass (BR-51, BR-74). No cost or profit."""
    gate, d = data["gatepass"], data["data"]
    title = "Dispatch Gatepass" if gate else "Invoice"
    keep = (0, 1, 2, 3) if gate else (0, 2, 3, 4, 5)
    head = ("Item", "Party", "Quantity", "Unit", "Rate", "Amount")
    rows = [_row([head[i] for i in keep], "th")]
    rows += [
        _row(["" if line[i] is None else unit_label(line[i]) if i == 3 else line[i] for i in keep])
        for line in data["lines"]
    ]
    names = (
        ("vehicle_no", "Vehicle"), ("driver_name", "Driver"), ("driver_phone", "Phone"), ("driver_cnic", "CNIC"),
        ("transporter", "Transporter"), ("bilty_no", "Bilty / LR"), ("packages", "Packages"),
        ("loaded_by", "Loaded by"), ("checked_by", "Checked by"), ("delivery_address", "Deliver to"),
    )  # fmt: skip
    money = (("subtotal", "Amount"), ("discount", "Discount"), ("freight", "Freight"),
             ("other_charges", "Other"), ("tax", "Sales tax"), ("total", "Total"))  # fmt: skip
    shown = names + (() if gate else money)
    info = "".join(
        f"<p>{escape(label)}: {escape(str(d[k]))}</p>" for k, label in shown if d.get(k) not in (None, "", "0")
    )
    top = f"<h2>{title} {escape(data['doc_no'])}</h2><p>Date: {escape(data['date'])}</p>"
    if data["party"]:
        top += f"<p>Party: {escape(data['party'])}</p>"
    return top + _table(rows) + info


def invoice_html(data: dict[str, Any]) -> str:
    """The payment invoice the owner signs. Printing it approves nothing."""
    amount = Decimal(data["amount"])
    rows = [
        ("Invoice No", data["invoice_no"]),
        ("Date", f"{date.fromisoformat(data['invoice_date']):%d-%m-%Y}"),
        ("Recipient", f"{data['recipient_name']} ({data['recipient_type']})"),
        ("Amount", f"Rs {display(amount)}"),
        ("Amount in words", rupees_in_words(amount)),
        ("Purpose", data["purpose"]),
        ("Category", data["category"]),
        ("Payment method", data["method"]),
        ("Reference", data["reference"]),
        ("Remarks", data["remarks"]),
    ]
    signatures = [
        ("Prepared by", data["prepared_by_name"]),
        ("Authorized by (Owner)", data["authorizer_name"]),
        ("Approved in StockFlow by", data.get("decided_by_name") if data["status"] in ("approved", "paid") else ""),
    ]
    return (
        f"{_top(data)}<h3>Payment Authorization Invoice</h3>"
        + _table([_row(list(pair)) for pair in rows])
        + "<br>"
        + _table([_row([label, name or "", "Signature: ______________________"]) for label, name in signatures])
        + "<p>This paper is not a payment. It needs the owner's signature and approval in StockFlow.</p>"
    )
