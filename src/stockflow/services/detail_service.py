"""The read-only Detail View of one entry or master (PRD Part 4 §4.1; BR-15, PERM-18, INV-09).

Everything comes from the local database, so it works offline. Field Visibility applies to every tab: a hidden
field is left out of the Summary, the Lines and the History, and a money or quantity column that would give it away
is left out of the Effects (PERM-13, PERM-15). A book is listed only for a role that may open that book.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, cast

from stockflow.domain.errors import ValidationError
from stockflow.domain.fields import FIELDS
from stockflow.domain.money import display, places_of, unit_label
from stockflow.domain.pay import PAY_CASH
from stockflow.domain.session import Session
from stockflow.services import approvals, masters
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.inventory import StockFilter, stock
from stockflow.services.inventory.stock import PLACES, SOURCES
from stockflow.services.ops import TYPES, DocumentService
from stockflow.services.party_service import PARTY
from stockflow.services.settings_service import read

DOCUMENT = "document"
BLANK = "—"
LAST_SYNCED = "last_synced_at"  # app_setting key, written by the sync worker
NOT_HERE = "not on this PC; it may not have been downloaded yet"  # SYNC-09

_MONEY = {
    "amount",
    "rate",
    "bill",
    "total",
    "bill_total",
    "claim_amount",
    "expected_bill",
    "paid_now",
    "expected_low",
    "cost_sent",
}
_QUANTITY = {"meters", "counted", "weight", "bags", "total_lbs", "meters_left", "returned", "quantity"}
_INTERNAL = {
    "id",
    "item_id",
    "allocations",
    "lines",
    "beams_in",
    "beams",
    "split_rows",
    "recoveries",
    "written_off",
    "pay_event",
    "pay_meters",
}
MASTERS = {PARTY.entity: PARTY, **masters.MASTERS}


@dataclass(frozen=True)
class Item:
    """A stock row that has a Detail View of its own: the lot, beam or than."""

    title: str
    screen: str  # Field Visibility screen, and the menu "inventory.<menu>"
    menu: str
    column: str  # its column in stock_movement
    number: str  # the row's number field
    load: Callable[[sqlite3.Connection, Session, StockFilter], list[dict[str, Any]]]
    hides: frozenset[str]  # hidden row fields that the movement quantities would add up to


ITEMS = {
    "yarn_lot": Item(
        "Yarn Lot", "yarn_stock", "yarn_stock", "lot_id", "lot_no", stock.yarn_stock,
        frozenset({"balance", "received", "sent", "returned", "issued", "adjusted"}),
    ),
    "beam": Item(
        "Beam", "beam_stock", "beam_stock", "beam_id", "beam_no", stock.beam_stock,
        frozenset({"length", "meters_left"}),
    ),
    "than": Item(
        "Than", "grey_cloth_stock", "grey_cloth_stock", "than_id", "than_no", stock.grey_cloth_by_than,
        frozenset({"meters", "in_stock"}),
    ),
}  # fmt: skip
# master columns calculated from the books or from other records
_WORKED_OUT = ("balance", "credit", "held", "pay_history", "default_looms")
_TRANSIENT = {"employee.effective_date", "employee.opening_reason"}  # asked on a change, never a value of the record
_SYSTEM = (("doc_no", "Entry No"), ("date", "Date"), ("status", "Status"), ("created_by", "Created By"))
# what a stored id may stand for, and the column that names it
_NAMED = (
    ("party", "id", "party_name"),
    ("quality", "id", "quality_name"),
    ("employee", "id", "name"),
    ("loom", "id", "loom_no"),
    ("account", "id", "name"),
    ("expense_head", "id", "name"),
    ("process_type", "id", "name"),
    ("design", "id", "design_no"),
    ("packing_spec", "id", "name"),
    ("yarn_lot", "id", "lot_no"),
    ("beam", "id", "beam_no"),
    ("than", "id", "than_no"),
    ("processed_lot", "id", "lot_no"),
    ("bill", "id", "bill_no"),
    ("document", "id", "doc_no"),
    ("session_profile", "user_id", "full_name"),
)


@dataclass(frozen=True)
class Ref:
    kind: str  # "document", a master entity, or a stock item (ITEMS)
    id: str


@dataclass(frozen=True)
class Layout:
    """The entry form's order and words, so the Summary reads like the form (the screen knows them)."""

    title: str = ""
    fields: tuple[tuple[str, str], ...] = ()  # (data key, label) in form order, then the calculated ones
    columns: tuple[tuple[str, str], ...] = ()  # line columns
    numbers: frozenset[str] = frozenset()  # keys shown as amounts
    choices: Mapping[str, Mapping[str, str]] = field(default_factory=dict)


@dataclass
class Table:
    title: str
    headers: list[str]
    rows: list[list[str]] = field(default_factory=list)
    links: list[Ref | None] = field(default_factory=list)  # per row: what opening it shows
    note: str = ""
    keys: list[str] = field(default_factory=list)  # per column: the field key, for its help


@dataclass(frozen=True)
class Link:
    direction: str  # Before, After, Made with or Uses
    text: str
    ref: Ref


@dataclass(frozen=True)
class Attachment:
    name: str
    path: str
    size_kb: int
    status: str
    remote: str = ""  # its path on the server, once uploaded


@dataclass
class Detail:
    ref: Ref
    title: str
    summary: list[tuple[str, str]]
    lines: list[Table] = field(default_factory=list)
    effects: list[Table] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    attachments: list[Attachment] = field(default_factory=list)
    history: list[tuple[str, str, str, str, str, str, str]] = field(default_factory=list)
    cancelled: str = ""  # the band's text; "" = not cancelled
    last_synced: str = ""
    bill: tuple[str, str] | None = None  # (party id, bill id) still to be paid
    keys: list[str] = field(default_factory=list)  # per summary row: the field key, for its help


def detail(conn: sqlite3.Connection, session: Session, ref: Ref, layout: Layout | None = None) -> Detail:
    """Read only: nothing is written, not even an audit row (PERM-18); the window logs "viewed by" (view_log)."""
    build = _document if ref.kind == DOCUMENT else _item if ref.kind in ITEMS else _master
    found = build(conn, session, ref, layout or Layout())
    found.attachments = _attachments(conn, ref.id)
    found.last_synced = _last_synced(conn)
    return found


def ref_of(conn: sqlite3.Connection, record_id: str) -> Ref | None:
    """The entry or master an id belongs to."""
    if conn.execute("SELECT 1 FROM document WHERE id=?", (record_id,)).fetchone():
        return Ref(DOCUMENT, record_id)
    for entity in MASTERS:
        if conn.execute(f"SELECT 1 FROM {entity} WHERE id=?", (record_id,)).fetchone():  # noqa: S608
            return Ref(entity, record_id)
    return None


# -- values -------------------------------------------------------------------------------------------------------
def _label(key: str) -> str:
    return key.removesuffix("_id").replace("_", " ").capitalize()


def _when(value: str | None) -> str:
    return f"{datetime.fromisoformat(value).astimezone():%d-%m-%Y %H:%M}" if value else BLANK


def _name(conn: sqlite3.Connection, value: str) -> str:
    for table, key, name in _NAMED:
        row = conn.execute(f"SELECT {name} FROM {table} WHERE {key}=?", (value,)).fetchone()  # noqa: S608
        if row and row[0]:
            return str(row[0])
    # a cancelled entry's lots and beams leave the live views; their number is still in the entry (BUG-05)
    for lines, number in (("lines", "lot_no"), ("beams_in", "beam_no"), ("lots", "lot_no"), ("pieces", "than_no")):
        row = conn.execute(
            f"SELECT json_extract(l.value, '$.{number}') FROM document d, json_each(d.data, '$.{lines}') l "  # noqa: S608
            "WHERE json_extract(l.value, '$.id')=?",
            (value,),
        ).fetchone()
        if row and row[0]:
            return str(row[0])
    return value


def _picked(conn: sqlite3.Connection, value: str) -> str:
    """A picker's stored key, such as grey|<id> or <sale>|packed_lot_id|<lot>, in words (BUG-04)."""
    words = {"grey": "Grey", "printed": "Printed", "packed": "Packed", "fent": "Fent"}
    skip = ("*", "than_id", "processed_lot_id", "packed_lot_id", "lot_id")
    return " · ".join(words.get(p) or _name(conn, p) for p in value.split("|") if p and p not in skip)


def _text(conn: sqlite3.Connection, key: str, value: Any, layout: Layout) -> str:
    if value is None or value == "" or value == [] or value == {}:
        return BLANK
    if isinstance(value, dict):  # weavers by shift
        pairs = ((_text(conn, "shift", k, layout), _text(conn, key, v, layout)) for k, v in value.items())
        return " · ".join(f"{name}: {who}" for name, who in pairs)
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, list):
        return ", ".join(_text(conn, key, v, layout) for v in value)
    text = str(value)
    if key in ("shift", "stop_reason", "grade"):  # entries hold the code; show the item's name today (BR-88)
        row = conn.execute("SELECT name FROM list_item WHERE kind=? AND code=?", (key, text)).fetchone()
        if row:
            return str(row[0])
    if layout.choices.get(key):
        return layout.choices[key].get(text, text)
    if "|" in text and any(len(part) == 36 and part.count("-") == 4 for part in text.split("|")):
        return _picked(conn, text)
    if len(text) == 36 and text.count("-") == 4:
        return _name(conn, text)
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        return f"{date.fromisoformat(text):%d-%m-%Y}"
    if key in layout.numbers or isinstance(value, Decimal):
        try:
            return display(Decimal(text), places_of(key))
        except InvalidOperation:
            return text
    return text


def _last_synced(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT value FROM app_setting WHERE key=?", (LAST_SYNCED,)).fetchone()
    return f"Last synced: {_when(row[0]) if row else 'never on this PC'}"


def _attachments(conn: sqlite3.Connection, record_id: str) -> list[Attachment]:
    rows = conn.execute("SELECT * FROM attachment WHERE owner_id=? ORDER BY created_at, id", (record_id,))
    return [
        Attachment(
            r["local_path"].replace("\\", "/").rsplit("/", 1)[-1],
            r["local_path"],
            max(r["byte_size"] // 1024, 1),
            {"pending": "Not yet uploaded", "uploaded": "Uploaded", "failed": "Upload failed"}[r["status"]],
            r["remote_path"] or "",
        )
        for r in rows
    ]


# -- history ------------------------------------------------------------------------------------------------------
def _flat(data: Any, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], Any]:
    """{"lines": [{"bags": "5"}]} -> {("lines", "1", "bags"): "5"}."""
    if isinstance(data, dict):
        items: Any = data.items()
    elif isinstance(data, list) and any(isinstance(x, dict) for x in data):
        items = ((str(n), x) for n, x in enumerate(data, 1))
    else:
        return {path: data}
    out: dict[tuple[str, ...], Any] = {}
    for key, value in items:
        out |= _flat(value, (*path, key))
    return out


def _history(
    conn: sqlite3.Connection, ref: Ref, layout: Layout, gone: Collection[str]
) -> list[tuple[str, str, str, str, str, str, str]]:
    """(when, who, action, field, old, new, reason): one row per changed value, from this PC's audit log."""
    labels = dict(layout.fields) | dict(layout.columns)
    before: dict[tuple[str, ...], Any] = {}
    out = []
    rows = conn.execute("SELECT * FROM audit_log WHERE entity_id=? ORDER BY id", (ref.id,)).fetchall()
    made_with = not rows and ref.kind == DOCUMENT
    if made_with:  # saved inside another entry (Paid Now, Claim): its audit says who and when, the fields are there
        rows = conn.execute(
            "SELECT * FROM audit_log WHERE entity_id=(SELECT parent_id FROM document WHERE id=?) ORDER BY id",
            (ref.id,),
        ).fetchall()
    for row in rows:
        entry = json.loads(row["detail"])
        head = (_when(row["at_local"]), _name(conn, row["user_id"] or "") or BLANK, row["action"])
        reason = str(entry.get("reason") or "")
        if ref.kind == DOCUMENT:
            old, new = _flat(entry.get("old") or {}), _flat(entry.get("new") or {})
        else:  # a master audit holds the record as saved, so the one before it is the old value
            old, new = before, _flat({k: v for k, v in entry.items() if k != "reason"})
            before = new or before
        changes = []
        if row["action"] in ("edit", "update") and not made_with:
            for path in sorted(old.keys() | new.keys()):
                key = path[-1]
                if gone and (key in gone or path[0] in gone) or key in _INTERNAL or path == ("base_version",):
                    continue
                was, now = (_text(conn, key, side.get(path), layout) for side in (old, new))
                if was != now:
                    name = labels.get(key, _label(key))
                    if len(path) > 2:
                        name = f"Line {path[1]} {name}"
                    changes.append((*head, name, was, now, reason))
        out += changes or [(*head, BLANK, BLANK, BLANK, reason)]
    return out


# -- masters ------------------------------------------------------------------------------------------------------
def _master(conn: sqlite3.Connection, session: Session, ref: Ref, layout: Layout) -> Detail:
    master = MASTERS[ref.kind]
    service = masters.MasterService(conn, session, master)
    row = service.get(ref.id)
    gone = hidden(conn, session, ref.kind)
    fields = [
        f for f in master.fields
        if f.name not in gone and service.visible(f) and f"{ref.kind}.{f.name}" not in _TRANSIENT
    ]  # fmt: skip
    layout = Layout(
        master.title,
        tuple((f.name, f.label) for f in master.fields),
        numbers=frozenset(f.name for f in master.fields if f.kind == "number") | layout.numbers,
        choices={f.name: dict(c for c in f.choices if isinstance(c, tuple)) for f in master.fields},
    )
    summary = [
        (f.label, _text(conn, f.name, bool(row.get(f.name)) if f.kind == "bool" else row.get(f.name), layout))
        if f.kind != "lines"
        else (f.label, "\n".join(row.get(f.name) or ()) or BLANK)
        for f in fields
    ]
    for key, label, *_ in master.columns:  # balances worked out from the books, only when the role has them
        if key in row and key not in gone and key not in {f.name for f in master.fields} and key.endswith(
            _WORKED_OUT
        ):  # fmt: skip
            summary.append((label, _text(conn, key, row[key], layout)))
    title = f"{summary[0][1] if summary else ''} · {master.title}"
    if not row.get("active", 1):
        title += " · Not active"
    found = Detail(ref, title, summary)
    names = [f.name for f in fields] + [
        k for k, *_ in master.columns
        if k in row and k not in gone and k not in {f.name for f in master.fields} and k.endswith(_WORKED_OUT)
    ]  # fmt: skip
    found.keys = [f"{ref.kind}.{n}" for n in names]
    found.effects = _effects(conn, session, [ref.id], gone)
    found.history = _history(conn, ref, layout, gone)
    if ref.kind == "loom":
        found.links = _loom_history(conn, session, ref.id)
    return found


def _loom_history(conn: sqlite3.Connection, session: Session, loom_id: str) -> list[Link]:
    """What happened on a loom, newest first (§2.9): its beams, production, doffing and stoppages."""
    rows = conn.execute(
        "SELECT id, doc_no, doc_type, doc_date, status, decided_by, data FROM document "
        "WHERE data ->> 'loom_id' = :loom OR data ->> 'to_loom_id' = :loom "
        "OR data ->> 'load_id' IN (SELECT id FROM beam_load WHERE loom_id = :loom) "
        "ORDER BY doc_date DESC, created_at DESC",
        {"loom": loom_id},
    ).fetchall()
    # the status text says the state, reason and times of a stoppage
    said = not hidden(conn, session, "loom_state") & {"state", "stop_reason", "time"}
    out = []
    for row in rows:
        kind = TYPES[row["doc_type"]]
        if not session.permissions.can(kind.menu):
            continue
        text = f"{row['doc_no']} · {kind.title} · {date.fromisoformat(row['doc_date']):%d-%m-%Y}"
        if said and row["doc_type"] == "loom_state":
            text += f" · {kind.status_text(conn, {'id': row['id'], 'data': json.loads(row['data'])})}"
        if row["status"] != "active":
            text += f" ({approvals.state_text(row).lower()})"
        out.append(Link("History", text, Ref(DOCUMENT, row["id"])))
    return out


# -- stock items ----------------------------------------------------------------------------------------------------
def _item(conn: sqlite3.Connection, session: Session, ref: Ref, layout: Layout) -> Detail:
    """A lot, beam or than: its stock row, every movement of it, and the entries behind them (INV-09)."""
    item = ITEMS[ref.kind]
    found_rows = item.load(conn, session, StockFilter(**{item.column: cast(Any, ref.id)}))  # checks the permission
    record = conn.execute(f"SELECT * FROM {ref.kind} WHERE id=?", (ref.id,)).fetchone()  # noqa: S608
    if record is None or not found_rows:
        raise ValidationError(item.title, NOT_HERE)
    row = found_rows[0]
    gone = hidden(conn, session, item.screen)
    labels = layout.fields or tuple((k, _label(k)) for k in row if not k.endswith("_id") and k != "negative")
    summary = [(label, _text(conn, key, row[key], layout)) for key, label in labels if key in row]
    keys = [f"{item.screen}.{key}" for key, _label_text in labels if key in row]
    number = row.get(item.number)
    found = Detail(ref, f"{number} · {item.title}" if number else item.title, summary, keys=keys)
    lost = gone | (_QUANTITY if gone & item.hides else frozenset())
    sources = [
        r[0]
        for r in conn.execute(
            f"SELECT source_id FROM stock_movement_live WHERE {item.column}=? GROUP BY source_id "  # noqa: S608
            "ORDER BY min(created_at)",
            (ref.id,),
        )
    ]
    found.effects = [_stock_table(conn, session, item.column, [ref.id], lost, None)]
    made = record["id" if ref.kind == "than" else "doc_id"]  # a than is its doffing entry
    for source in dict.fromkeys([made, *sources]):
        link = _entry(conn, session, "Made by" if source == made else "Used by", source)
        if link:
            found.links.append(link)
    record_keys = record.keys()
    for column, entity, shown in (("quality_id", "quality", "quality"), ("loom_id", "loom", "loom_no")):
        master = MASTERS[entity]
        if column in record_keys and record[column] and shown not in gone and session.permissions.can(master.perm):
            found.links.append(
                Link("Uses", f"{_name(conn, record[column])} · {master.title}", Ref(entity, record[column]))
            )
    return found


# -- documents ----------------------------------------------------------------------------------------------------
def _document(conn: sqlite3.Connection, session: Session, ref: Ref, layout: Layout) -> Detail:
    service = DocumentService(conn, session)
    row = conn.execute("SELECT * FROM document WHERE id=?", (ref.id,)).fetchone()
    if row is None:
        raise ValidationError("entry", NOT_HERE)
    doc_type = row["doc_type"]
    kind = TYPES[doc_type]
    session.permissions.require(kind.menu, "view")
    gone = hidden(conn, session, doc_type)
    if doc_type == "doffing" and not is_on(conn, "than_weight_check"):
        gone |= {"weight_kg", "measured_gsm"}
    data: dict[str, Any] = json.loads(row["data"])
    cancelled = row["status"] == "cancelled"
    status = approvals.state_text(row) or kind.status_text(conn, service.get(ref.id))
    sync = {"pending": "Not yet synced", "synced": "Synced", "rejected": "Refused", "conflict": "Conflict"}
    system = {
        "doc_no": row["doc_no"],
        "date": _text(conn, "date", row["doc_date"], layout),
        "status": f"{status} ({sync[row['sync_state']]})",
        "created_by": f"{_name(conn, row['created_by'] or '') or BLANK}, {_when(row['created_at'])}",
    }
    summary = [(label, system[key]) for key, label in _SYSTEM]
    shown = [key for key, _ in _SYSTEM]
    lists = {k for k, v in data.items() if isinstance(v, list) and any(isinstance(x, dict) for x in v)}
    lists -= {"recoveries", "written_off"}  # which advances were closed: the books' business
    labels = dict(layout.fields)
    registered = [k.split(".", 1)[1] for k in FIELDS if k.split(".", 1)[0] == doc_type]
    keys = dict.fromkeys([*labels, *(k for k in registered if k in data), *data])
    for key in keys:
        if key in system or key in gone or key in lists or key in _INTERNAL:
            continue
        if key not in labels and (key.endswith("_id") and key not in registered):
            continue  # a pointer the books keep, not a field
        summary.append((labels.get(key, _label(key)), _text(conn, key, data.get(key), layout)))
        shown.append(key)

    found = Detail(ref, f"{row['doc_no']} · {layout.title or kind.title} · {status}", summary)
    found.keys = [f"{doc_type}.{key}" for key in shown]
    found.lines = [_lines(conn, key, data[key], layout, gone, doc_type) for key in sorted(lists)]
    children = [r[0] for r in conn.execute("SELECT id FROM document WHERE parent_id=? ORDER BY doc_no", (ref.id,))]
    found.effects = _effects(conn, session, [ref.id, *children], gone)
    found.links = _links(conn, session, dict(row), data)
    found.history = _history(conn, ref, layout, gone)
    if cancelled:
        found.cancelled = f"CANCELLED — {row['cancel_reason'] or 'no reason given'} — by {_canceller(conn, ref.id)}"
    bill = conn.execute(
        "SELECT id, party_id FROM bill_live WHERE source_id=? AND direction='payable' "
        "AND id NOT IN (SELECT bill_id FROM bill_void_live)",
        (ref.id,),
    ).fetchone()
    if bill and not cancelled and _open(conn, bill["id"]):
        found.bill = (bill["party_id"], bill["id"])
    return found


def _open(conn: sqlite3.Connection, bill_id: str) -> bool:
    from stockflow.services import books

    return books.bill_state(conn, bill_id, date.today()).balance > 0


def _canceller(conn: sqlite3.Connection, doc_id: str) -> str:
    """From the audit log here; for an entry cancelled on another PC, from the reversal it posted."""
    row = conn.execute(
        "SELECT user_id FROM audit_log WHERE entity_id=? AND action IN ('cancel', 'reject') ORDER BY id DESC LIMIT 1",
        (doc_id,),
    ).fetchone()
    if row is None:
        for table in ("stock_movement", "ledger_line", "cash_line", "worker_line"):
            row = conn.execute(
                f"SELECT created_by FROM {table} WHERE source_id=? AND reverses_id IS NOT NULL LIMIT 1",  # noqa: S608
                (doc_id,),
            ).fetchone()
            if row:
                break
    return _name(conn, row[0]) if row and row[0] else "a user not recorded on this PC"


def _lines(
    conn: sqlite3.Connection,
    key: str,
    lines: list[dict[str, Any]],
    layout: Layout,
    gone: Collection[str],
    screen: str,
) -> Table:
    labels = dict(layout.columns)
    present = dict.fromkeys(k for line in lines for k in line)
    keys = [k for k in dict.fromkeys([*labels, *present]) if k not in gone and k not in _INTERNAL]
    table = Table(_label(key), [labels.get(k, _label(k)) for k in keys])
    table.keys = [f"{screen}.{k}" for k in keys]
    table.rows = [[_text(conn, k, line.get(k), layout) for k in keys] for line in lines]
    table.links = [None] * len(table.rows)
    return table


# -- effects: the four books, gatepass ----------------------------------------------------------------------------
def _posted(conn: sqlite3.Connection, view: str, column: str, ids: list[str]) -> list[sqlite3.Row]:
    marks = ",".join("?" * len(ids))
    return conn.execute(
        f"SELECT * FROM {view} WHERE {column} IN ({marks}) ORDER BY created_at, id",  # noqa: S608
        ids,
    ).fetchall()


def _day(value: str) -> str:
    return f"{date.fromisoformat(value):%d-%m-%Y}"


def _ref_no(r: sqlite3.Row) -> str:
    return f"{r['source_no']}{' (reversal)' if r['reverses_id'] else ''}"


def _source_ref(conn: sqlite3.Connection, session: Session, source: str, own: str | None) -> Ref | None:
    """The other entry that posted a row, if this role may open it."""
    link = _entry(conn, session, "", source) if source != own else None
    return link.ref if link else None


def _item_ref(conn: sqlite3.Connection, session: Session, row: sqlite3.Row) -> Ref | None:
    for kind, item in ITEMS.items():
        if (
            row[item.column]
            and session.permissions.can(f"inventory.{item.menu}")
            and conn.execute(f"SELECT 1 FROM {kind} WHERE id=?", (row[item.column],)).fetchone()  # noqa: S608
        ):
            return Ref(kind, row[item.column])
    return None


def _table(title: str, columns: list[tuple[str, str]], values: list[dict[str, Any]], hide: Collection[str]) -> Table:
    shown = [(k, label) for k, label in columns if k not in hide]
    out = Table(title, [label for _, label in shown])
    out.rows = [[v[k] for k, _ in shown] for v in values]
    out.links = [v["link"] for v in values]
    return out


def _stock_table(
    conn: sqlite3.Connection,
    session: Session,
    column: str,
    ids: list[str],
    gone: Collection[str],
    own: str | None,
) -> Table:
    """A row opens the other entry that posted it; in the entry's own view, the lot, beam or than it moved."""
    stock_rows = [
        {
            "date": _day(r["move_date"]),
            "place": PLACES.get(r["place"], r["place"]),
            "item": _name(conn, r["lot_id"] or r["beam_id"] or r["than_id"] or "") or SOURCES.get(r["source_type"], ""),
            "quantity": f"{Decimal(str(r['quantity'])):+,.2f}",
            "unit": unit_label(r["unit"]),
            "reference": _ref_no(r),
            "link": _source_ref(conn, session, r["source_id"], own) or (_item_ref(conn, session, r) if own else None),
        }
        for r in _posted(conn, "stock_movement_live", column, ids)
    ]
    return _table(
        "Stock movements",
        [
            ("date", "Date"),
            ("place", "Place"),
            ("item", "Item"),
            ("quantity", "Quantity"),
            ("unit", "Unit"),
            ("reference", "Reference"),
        ],
        stock_rows,
        set(hidden(conn, session, "movement_history")) | ({"quantity"} if set(gone) & _QUANTITY else set()),
    )


def _effects(conn: sqlite3.Connection, session: Session, sources: list[str], gone: Collection[str]) -> list[Table]:
    can = session.permissions.can
    money_keys = _MONEY | set(read(conn, "cost_fields"))
    money = not (set(gone) & money_keys)
    quantity = not (set(gone) & _QUANTITY)

    def amount(value: Any) -> str:
        return display(Decimal(str(value)))

    out = [_stock_table(conn, session, "source_id", sources, gone, sources[0])]

    books: tuple[tuple[str, str, str, list[tuple[str, str]]], ...] = (
        ("Party ledger", "ledger_line_live", "finance.party_ledger",
         [("date", "Date"), ("who", "Party"), ("debit", "Debit"), ("credit", "Credit"), ("reference", "Reference")]),
        ("Cash and bank", "cash_line_live", "finance.cash_bank_book",
         [("date", "Date"), ("who", "Account"), ("money_in", "In"), ("money_out", "Out"), ("reference", "Reference")]),
        ("Worker ledger", "worker_line_live", "payroll.worker_ledger",
         [("date", "Date"), ("who", "Worker"), ("kind", "Kind"), ("amount", "Amount"), ("reference", "Reference")]),
    )  # fmt: skip
    for title, view, menu, columns in books:
        values = []
        pay = session.permissions.has_flag("view_salaries")
        allowed = can(menu) and money and (pay or view != "worker_line_live")
        for r in _posted(conn, view, "source_id", sources) if allowed else []:
            if not pay and r["source_type"] in PAY_CASH:
                continue
            keys = r.keys()
            values.append(
                {
                    "date": _day(r["entry_date"]),
                    "who": _name(conn, r[next(k for k in ("party_id", "account_id", "employee_id") if k in keys)]),
                    "reference": _ref_no(r),
                    "link": _source_ref(conn, session, r["source_id"], sources[0]),
                    "kind": r["kind"].replace("_", " ") if "kind" in keys else "",
                }
                | {k: amount(r[k]) for k in ("debit", "credit", "money_in", "money_out", "amount") if k in keys}
            )
        found = _table(title, columns, values, set())
        if not allowed:
            found.note = "Not shown to your role"
        out.append(found)

    passes = [
        {
            "date": _day(r["pass_date"]),
            "number": r["gatepass_no"],
            "direction": r["direction"],
            "quantity": f"{r['quantity']} {unit_label(r['unit'])}".strip() if r["quantity"] else BLANK,
            "status": ", ".join(
                e[0].replace("_", " ")
                for e in conn.execute("SELECT kind FROM gatepass_event_live WHERE gatepass_id=?", (r["id"],))
            )
            or BLANK,
            "link": _source_ref(conn, session, r["source_id"], sources[0]),
        }
        for r in _posted(conn, "gatepass_live", "source_id", sources)
    ]
    out.append(
        _table(
            "Gatepass",
            [
                ("date", "Date"),
                ("number", "Gatepass"),
                ("direction", "Direction"),
                ("quantity", "Quantity"),
                ("status", "Status"),
            ],
            passes,
            set() if quantity else {"quantity"},
        )  # fmt: skip
    )
    return out


# -- linked entries -----------------------------------------------------------------------------------------------
def _entry(conn: sqlite3.Connection, session: Session, direction: str, doc_id: str) -> Link | None:
    """A link to an entry, when there is one and this role may open its screen."""
    row = conn.execute("SELECT doc_no, doc_type, status, decided_by FROM document WHERE id=?", (doc_id,)).fetchone()
    if row is None or not session.permissions.can(TYPES[row["doc_type"]].menu):
        return None
    text = approvals.state_text(row)
    state = f" ({text.lower()})" if text else ""
    return Link(direction, f"{row['doc_no']} · {TYPES[row['doc_type']].title}{state}", Ref(DOCUMENT, doc_id))


def _links(conn: sqlite3.Connection, session: Session, doc: dict[str, Any], data: dict[str, Any]) -> list[Link]:
    """The chain before and after (who made what this entry uses, who uses what it made), then its masters."""

    def step(doc_id: str, mine: str, theirs: str) -> list[str]:
        found = conn.execute(
            f"SELECT DISTINCT d.id FROM document AS me, json_each(me.{mine}) AS a, document AS d, "  # noqa: S608
            f"json_each(d.{theirs}) AS b WHERE me.id=? AND b.value = a.value AND d.id <> me.id ORDER BY d.doc_no",
            (doc_id,),
        )
        return [r[0] for r in found]

    def walk(mine: str, theirs: str) -> list[str]:
        seen: list[str] = []
        todo = [doc["id"]]
        while todo:
            for other in step(todo.pop(0), mine, theirs):
                if other not in seen and other != doc["id"]:
                    seen.append(other)
                    todo.append(other)
        return seen

    children = [r[0] for r in conn.execute("SELECT id FROM document WHERE parent_id=?", (doc["id"],))]
    groups = [("Before", walk("uses", "creates")), ("After", walk("creates", "uses")), ("Made with", children)]
    if doc["parent_id"]:
        groups.append(("Made with", [doc["parent_id"]]))
    out = [link for direction, ids in groups for doc_id in ids if (link := _entry(conn, session, direction, doc_id))]

    gone = hidden(conn, session, doc["doc_type"])
    for key, value in data.items():
        if key in gone or not isinstance(value, str) or len(value) != 36:
            continue
        ref = ref_of(conn, value)
        if ref is None:
            continue
        if ref.kind == DOCUMENT:
            link = _entry(conn, session, "Uses", value)
            if link and all(x.ref != ref for x in out):
                out.append(link)
        elif session.permissions.can(MASTERS[ref.kind].perm):
            master = MASTERS[ref.kind]
            out.append(Link("Uses", f"{_name(conn, value)} · {master.title}", ref))
    return out
