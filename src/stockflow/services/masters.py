"""The masters (PRD Part 10): one save pattern, driven by a description of each master.

validate -> permission -> ONE local transaction (row + effects + outbox + audit). The server function
(private.upsert_master) repeats the checks. Derived values are calculated when read, never stored.
Masters are never deleted, only made inactive (BR-07).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import books
from stockflow.services.settings_service import read
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

YARN_TYPES = ("Cotton", "PC", "Polyester", "Other")  # PRD §2.1
WEAVES = ("Plain", "Twill", "Satin")
LOOM_TYPES = ("Normal Power Loom", "Automatic Loom", "Air Jet")
JOBS = ("Weaver", "Fitter", "Supervisor", "Guard", "Store Keeper", "Manager", "Accountant", "Helper", "Other")
PAY_TYPES = ("Monthly salary", "Per pick", "Per meter", "Daily")
ACCOUNT_TYPES = ("Cash", "Bank", "Mobile wallet")


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    kind: str = "text"  # text, int, number, choice, multi, date, ref, bool
    required: bool = False
    positive: bool = False  # number must be above 0 (all numbers must be at least 0)
    choices: tuple[Any, ...] = ()  # values, or (value, label) pairs
    ref: str = ""  # the master a "ref" points at
    default: Any = None  # a value, or a function of the connection
    column: bool = True  # False = kept somewhere else (pay rate)
    flag: str = ""  # only roles with this permission flag see it
    blank: Any = None  # what an empty value is stored as


@dataclass(frozen=True)
class Master:
    entity: str  # table and outbox entity
    title: str
    perm: str
    stream: str
    fields: tuple[Field, ...]
    order: str
    columns: tuple[tuple[str, ...], ...]  # list screen: (key, title[, "ledger" | permission flag])
    name_field: str  # what a dropdown shows
    code: str = ""  # column the server issues
    unique: str = ""  # a name that may not repeat (case ignored)
    finish: Callable[[sqlite3.Connection, dict[str, Any]], None] | None = None  # cross-field checks and fills
    decorate: Callable[[sqlite3.Connection, Session, dict[str, Any]], None] | None = None  # derived values
    before: Callable[..., None] | None = None  # extra permission checks
    after: Callable[..., None] | None = None  # effects in the same transaction
    extra_streams: tuple[str, ...] = ()  # also downloaded again when a change is cancelled

    @property
    def rpc(self) -> str:
        return f"sf_upsert_{self.entity}"


def _convert(f: Field, value: Any) -> Any:
    if f.kind == "multi":
        chosen = sorted(set(value or ()))
        if set(chosen) - set(f.choices) or (f.required and not chosen):
            raise ValidationError(f.name, f"choose at least one of {f.choices}")
        return chosen
    if isinstance(value, str):
        value = value.strip()
    if value is None or value == "":
        if f.required:
            raise ValidationError(f.name, "required")
        return f.blank
    if f.kind in ("number", "int"):
        number = to_decimal(value, f.name)
        if number < 0 or (f.positive and number == 0):
            raise ValidationError(f.name, "must be above 0" if f.positive else "cannot be negative")
        if f.kind == "int":
            if number != int(number):
                raise ValidationError(f.name, "must be a whole number")
            return int(number)
        return number
    if f.kind == "date":
        try:
            return (value if isinstance(value, date) else date.fromisoformat(str(value))).isoformat()
        except ValueError:
            raise ValidationError(f.name, "not a date") from None
    if f.kind == "bool":
        return int(bool(value))
    if f.kind == "choice":
        allowed = [c[0] if isinstance(c, tuple) else c for c in f.choices]
        if allowed and value not in allowed:  # no list = checked by the server (app users)
            raise ValidationError(f.name, f"must be one of {tuple(allowed)}")
    return str(value)


def default_of(conn: sqlite3.Connection, f: Field) -> Any:
    return f.default(conn) if callable(f.default) else f.default


class MasterService:
    def __init__(self, conn: sqlite3.Connection, session: Session, master: Master) -> None:
        self.conn, self.session, self.master = conn, session, master

    def visible(self, f: Field) -> bool:
        return not f.flag or self.session.permissions.has_flag(f.flag)

    def _clean(self, data: dict[str, Any]) -> dict[str, Any]:
        known = {f.name for f in self.master.fields}
        if set(data) - known:
            raise ValidationError(sorted(set(data) - known)[0], "no such field")
        row: dict[str, Any] = {}
        for f in self.master.fields:
            if not self.visible(f):
                if data.get(f.name) not in (None, ""):
                    self.session.permissions.require(self.master.perm, "edit", "Your role cannot set pay")
                    raise ValidationError(f.name, "your role cannot set this")
                continue
            value = data.get(f.name)
            if value is None or value == "":
                value = default_of(self.conn, f)
            row[f.name] = _convert(f, value)
        if self.master.finish:
            self.master.finish(self.conn, row)
        return row

    def _check_unique(self, row: dict[str, Any], record_id: str) -> None:
        name = self.master.unique
        if not name:
            return
        others = self.conn.execute(f"SELECT id, {name} FROM {self.master.entity} WHERE active=1")  # noqa: S608
        if any(r[0] != record_id and r[1].casefold() == row[name].casefold() for r in others):
            raise ValidationError(name, f"{row[name]} already exists")

    def _write(self, record_id: str, row: dict[str, Any], base_version: int, current: dict[str, Any] | None) -> None:
        """Inside the caller's transaction."""
        m = self.master
        doc_id = str(uuid.uuid4())
        self._check_unique(row, record_id)
        if m.before:
            m.before(self, row, current)
        stored = {f.name: row[f.name] for f in m.fields if f.column and f.name in row}
        values = {k: json.dumps(v) if isinstance(v, list) else v for k, v in stored.items()}
        columns = {r[1] for r in self.conn.execute(f"PRAGMA table_info({m.entity})")}
        now = utc_now()
        values |= {"sync_state": "pending"} | ({"updated_at": now} if "updated_at" in columns else {})
        if current is None:
            values |= {"id": record_id} | ({"created_at": now} if "created_at" in columns else {})
            self.conn.execute(
                f"INSERT INTO {m.entity} ({', '.join(values)}) VALUES ({', '.join('?' * len(values))})",  # noqa: S608
                list(values.values()),
            )
        else:
            self.conn.execute(
                f"UPDATE {m.entity} SET {', '.join(f'{k}=?' for k in values)} WHERE id=?",  # noqa: S608
                [*values.values(), record_id],
            )
        if m.after:
            m.after(self, record_id, row, current, doc_id)
        depends = []
        for f in m.fields:  # a new weaver must reach the server before the loom that names them
            if f.ref and row.get(f.name):
                waiting = self.conn.execute(
                    "SELECT client_doc_id FROM outbox WHERE entity=? AND entity_id=? "
                    "AND status NOT IN ('done', 'cancelled') ORDER BY seq DESC LIMIT 1",
                    (f.ref, row[f.name]),
                ).fetchone()
                depends += [waiting[0]] if waiting else []
        payload = {f.name: bool(row[f.name]) if f.kind == "bool" else row[f.name] for f in m.fields if f.name in row}
        enqueue(
            self.conn,
            rpc=m.rpc,
            entity=m.entity,
            entity_id=record_id,
            payload={"id": record_id, "base_version": base_version, **payload},
            author_id=self.session.user_id,
            depends_on=depends,
            client_doc_id=doc_id,
        )
        audit(
            self.conn,
            user_id=self.session.user_id,
            action="create" if current is None else "update",
            entity=m.entity,
            entity_id=record_id,
            detail=payload,
        )

    def create(self, data: dict[str, Any]) -> str:
        self.session.permissions.require(self.master.perm, "add", f"Your role cannot add {self.master.title}")
        row = self._clean(data)
        record_id = str(uuid.uuid4())
        with transaction(self.conn):
            self._write(record_id, row, 0, None)
        return record_id

    def update(self, record_id: str, data: dict[str, Any]) -> None:
        """Fields left out of `data` keep their value."""
        self.session.permissions.require(self.master.perm, "edit", f"Your role cannot edit saved {self.master.title}")
        with transaction(self.conn):
            current = self._raw(record_id)
            kept = {f.name: current.get(f.name) for f in self.master.fields if self.visible(f)}
            self._write(record_id, self._clean(kept | data), current["version"], current)

    def set_active(self, record_id: str, active: bool) -> None:
        self.update(record_id, {"active": active})

    def _expand(self, row: sqlite3.Row) -> dict[str, Any]:
        out = dict(row)
        for f in self.master.fields:
            if f.kind == "multi" and f.name in out:
                out[f.name] = json.loads(out[f.name])
            elif not f.column and self.visible(f):
                pay = self.conn.execute("SELECT rate FROM employee_pay WHERE id=?", (out["id"],)).fetchone()
                out[f.name] = pay["rate"] if pay else None
        return out

    def _raw(self, record_id: str) -> dict[str, Any]:
        row = self.conn.execute(f"SELECT * FROM {self.master.entity} WHERE id=?", (record_id,)).fetchone()  # noqa: S608
        if row is None:
            raise ValidationError("id", f"{self.master.title} not found")
        return self._expand(row)

    def _decorated(self, row: dict[str, Any]) -> dict[str, Any]:
        if self.master.decorate:
            self.master.decorate(self.conn, self.session, row)
        return row

    def get(self, record_id: str) -> dict[str, Any]:
        self.session.permissions.require(self.master.perm, "view")
        return self._decorated(self._raw(record_id))

    def list_page(self, offset: int = 0, limit: int = 200, active_only: bool = True) -> list[dict[str, Any]]:
        self.session.permissions.require(self.master.perm, "view")
        where = "WHERE active = 1" if active_only else ""
        rows = self.conn.execute(
            f"SELECT * FROM {self.master.entity} {where} ORDER BY {self.master.order}, id LIMIT ? OFFSET ?",  # noqa: S608
            (limit, offset),
        ).fetchall()
        return [self._decorated(self._expand(r)) for r in rows]


def options(conn: sqlite3.Connection, entity: str, *, where: str = "") -> list[tuple[str, str]]:
    """(id, label) of the active records, for dropdowns. `where` is a constant from this code, never input."""
    name = MASTERS_NAME[entity]
    rows = conn.execute(f"SELECT id, {name} FROM {entity} WHERE active=1 {where} ORDER BY {name}")  # noqa: S608
    return [(r[0], r[1]) for r in rows]


# -- sync --------------------------------------------------------------------------------------------------------
def apply_result(master: Master) -> Callable[[sqlite3.Connection, str, str, dict[str, Any]], None]:
    def apply(conn: sqlite3.Connection, entity_id: str, outcome: str, result: dict[str, Any]) -> None:
        table = master.entity
        if outcome not in ("applied", "duplicate"):
            conn.execute(f"UPDATE {table} SET sync_state=? WHERE id=?", (outcome, entity_id))  # noqa: S608
            return
        version = int(result.get("version", 0))
        rebase_pending(conn, table, entity_id, version)  # later offline edits were made on top of this one
        waiting = conn.execute(
            "SELECT 1 FROM outbox WHERE entity=? AND entity_id=? AND status NOT IN ('done', 'cancelled')",
            (table, entity_id),
        ).fetchone()
        conn.execute(
            f"UPDATE {table} SET version=?, sync_state=? WHERE id=?",  # noqa: S608
            (version, "pending" if waiting else "synced", entity_id),
        )
        if master.code and result.get(master.code):
            conn.execute(
                f"UPDATE {table} SET {master.code}=? WHERE id=?",  # noqa: S608
                (result[master.code], entity_id),
            )

    return apply


def on_resend(master: Master) -> Callable[[sqlite3.Connection, str], None]:
    def resend(conn: sqlite3.Connection, entity_id: str) -> None:
        conn.execute(f"UPDATE {master.entity} SET sync_state='pending' WHERE id=?", (entity_id,))  # noqa: S608

    return resend


def on_cancel(master: Master) -> Callable[[sqlite3.Connection, str, bool, bool], None]:
    def cancel(conn: sqlite3.Connection, entity_id: str, never_created: bool, still_open: bool) -> None:
        """Undo a cancelled entry locally. Records are never deleted (BR-06)."""
        table = master.entity
        if never_created:  # the server has no such record: keep it, inactive
            conn.execute(f"UPDATE {table} SET active=0, sync_state='rejected' WHERE id=?", (entity_id,))  # noqa: S608
            return
        state = "pending" if still_open else "synced"
        conn.execute(f"UPDATE {table} SET sync_state=? WHERE id=?", (state, entity_id))  # noqa: S608
        if not still_open:  # download the server's values again: the cursor may already be past this record
            for stream in (master.stream, *master.extra_streams):
                conn.execute("DELETE FROM sync_cursor WHERE stream=?", (stream,))

    return cancel


def _apply_row(table: str) -> Callable[[sqlite3.Connection, dict[str, Any]], None]:
    def apply(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
        """Write one downloaded record. The pull engine calls this in its transaction, never over an unsent edit."""
        local = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        values = {
            k: json.dumps(v) if isinstance(v, list) else int(v) if isinstance(v, bool) else v
            for k, v in row.items()
            if k in local
        }
        if "sync_state" in local:
            values["sync_state"] = "synced"
        updates = ", ".join(f"{k}=excluded.{k}" for k in values if k != "id")
        conn.execute(
            f"INSERT INTO {table} ({', '.join(values)}) VALUES ({', '.join('?' * len(values))}) "  # noqa: S608
            f"ON CONFLICT (id) DO UPDATE SET {updates}",
            list(values.values()),
        )

    return apply


def stream_of(master: Master) -> Stream:
    return Stream(master.stream, f"sf_pull_{master.stream}", master.entity, _apply_row(master.entity))


PAY_STREAM = Stream("employee_pays", "sf_pull_employee_pays", "employee", _apply_row("employee_pay"))


# -- quality (§7.2) -----------------------------------------------------------------------------------------------
def quality_values(row: dict[str, Any]) -> dict[str, Decimal]:
    """F-01 to F-06 from the recipe; empty while an input is missing."""
    needed = ("epi", "ppi", "width_in", "tana_count", "bana_count", "tana_crimp_pct", "bana_crimp_pct", "wastage_pct")
    if any(row.get(k) in (None, "") for k in needed):
        return {}
    v = {k: to_decimal(row[k], k) for k in needed}
    ends = formulas.total_ends(v["epi"], v["width_in"])
    reed = formulas.reed_width(v["width_in"], v["bana_crimp_pct"] / 100)
    tana = formulas.tana_lbs_per_m(ends, v["tana_crimp_pct"] / 100, v["tana_count"])
    bana = formulas.bana_lbs_per_m(v["ppi"], reed, v["bana_count"])
    return {
        "total_ends": ends,
        "reed_width": reed,
        "tana_lbs_m": tana,
        "bana_lbs_m": bana,
        "yarn_lbs_m": formulas.yarn_for_order(tana, bana, 1, v["wastage_pct"] / 100),
        "gsm": formulas.gsm(tana, bana, v["width_in"]),
    }


def quality_name(row: dict[str, Any]) -> str:
    keys = ("tana_count", "bana_count", "epi", "ppi", "width_in")
    if any(row.get(k) in (None, "") for k in keys):
        return ""
    tana, bana, epi, ppi, width = (f"{to_decimal(row[k], k):f}" for k in keys)
    return f'{tana}×{bana} / {epi}×{ppi} / {width}"'


def _finish_quality(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    row["quality_name"] = row.get("quality_name") or quality_name(row)


def _decorate_quality(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    row.update(quality_values(row))


def _setting(key: str) -> Callable[[sqlite3.Connection], Any]:
    return lambda conn: read(conn, key)


QUALITY = Master(
    "quality",
    "qualities",
    "masters.qualities",
    "qualities",
    (
        Field("quality_name", "Quality Name", blank=""),
        Field("tana_count", "Tana Count", "number", required=True, positive=True),
        Field("tana_yarn_type", "Tana Yarn Type", "choice", required=True, choices=YARN_TYPES),
        Field("bana_count", "Bana Count", "number", required=True, positive=True),
        Field("bana_yarn_type", "Bana Yarn Type", "choice", required=True, choices=YARN_TYPES),
        Field("epi", "EPI", "number", required=True, positive=True),
        Field("ppi", "PPI", "number", required=True, positive=True),
        Field("width_in", "Width (in)", "number", required=True, positive=True),
        Field("weave", "Weave", "choice", required=True, choices=WEAVES),
        Field("tana_crimp_pct", "Tana Crimp %", "number", required=True, default=_setting("tana_crimp_pct")),
        Field("bana_crimp_pct", "Bana Crimp %", "number", required=True, default=_setting("bana_crimp_pct")),
        Field("wastage_pct", "Wastage %", "number", required=True, default=_setting("wastage_pct")),
        Field("sale_rate", "Standard Sale Rate", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "quality_name",
    (
        ("quality_code", "Code"),
        ("quality_name", "Quality"),
        ("total_ends", "Total Ends"),
        ("gsm", "GSM"),
        ("yarn_lbs_m", "Yarn lbs/m"),
        ("sale_rate", "Sale Rate"),
    ),
    "quality_name",
    code="quality_code",
    finish=_finish_quality,
    decorate=_decorate_quality,
)


# -- employee (§7.4) ----------------------------------------------------------------------------------------------
def _before_employee(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    if row.get("joining_date") and row.get("leaving_date") and row["leaving_date"] < row["joining_date"]:
        raise ValidationError("leaving_date", "cannot be before the joining date")


def _after_employee(
    service: MasterService, record_id: str, row: dict[str, Any], current: dict[str, Any] | None, doc_id: str
) -> None:
    if row.get("rate") is not None:
        service.conn.execute(
            "INSERT INTO employee_pay (id, rate) VALUES (?,?) ON CONFLICT (id) DO UPDATE SET rate=excluded.rate",
            (record_id, row["rate"]),
        )


def _decorate_employee(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    if session.permissions.has_flag("view_salaries"):
        row["advance_balance"] = Decimal(0)  # advances are recorded from P8 (§5.11)


def known_users(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    return [(r[0], r[1]) for r in conn.execute("SELECT user_id, full_name FROM session_profile ORDER BY full_name")]


EMPLOYEE = Master(
    "employee",
    "employees",
    "masters.employees",
    "employees",
    (
        Field("name", "Name", required=True),
        Field("father_name", "Father's Name"),
        Field("cnic", "CNIC"),
        Field("phone", "Phone"),
        Field("address", "Address"),
        Field("job", "Job", "choice", required=True, choices=JOBS),
        Field("pay_type", "Pay Type", "choice", required=True, choices=PAY_TYPES),
        Field("rate", "Rate or Monthly Salary", "number", column=False, flag="view_salaries"),
        Field("joining_date", "Joining Date", "date"),
        Field("leaving_date", "Leaving Date", "date"),
        Field("linked_user_id", "Linked App User", "choice"),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (
        ("employee_code", "Code"),
        ("name", "Name"),
        ("job", "Job"),
        ("pay_type", "Pay Type"),
        ("rate", "Rate or Salary", "view_salaries"),
        ("advance_balance", "Advance Balance", "view_salaries"),
    ),
    "name",
    code="employee_code",
    before=_before_employee,
    after=_after_employee,
    decorate=_decorate_employee,
    extra_streams=("employee_pays",),
)


# -- loom (§7.3) --------------------------------------------------------------------------------------------------
def loom_defaults(conn: sqlite3.Connection, loom_type: str) -> dict[str, Any]:
    """RPM and efficiency target that follow the loom type (BR-84)."""
    return {
        "rpm": read(conn, "loom_rpm_defaults").get(loom_type),
        "efficiency_target": read(conn, "efficiency_targets").get(loom_type),
    }


def loom_speed(conn: sqlite3.Connection, loom: dict[str, Any], quality_id: str | None) -> dict[str, Decimal]:
    """F-14 and expected meters a day for one quality (PRD §7.3)."""
    row = conn.execute("SELECT ppi FROM quality WHERE id=?", (quality_id,)).fetchone()
    if row is None or not loom.get("rpm"):
        return {}
    per_hour = formulas.max_meters_per_hour(to_decimal(loom["rpm"]), row["ppi"])
    out = {"max_m_hour": per_hour}
    target = loom.get("efficiency_target") or read(conn, "efficiency_targets").get(loom.get("loom_type"))
    if target not in (None, ""):
        hours = sum((Decimal(s["hours"]) for s in read(conn, "shifts")), Decimal(0))
        out["expected_m_day"] = per_hour * hours * to_decimal(target) / 100
    return out


def _finish_loom(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    for key, value in loom_defaults(conn, row["loom_type"]).items():
        if row.get(key) is None and value is not None:
            row[key] = to_decimal(value, key)
    if row.get("rpm") is None:
        raise ValidationError("rpm", "required")


def _decorate_loom(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    weaver = conn.execute("SELECT name FROM employee WHERE id=?", (row.get("default_weaver_id"),)).fetchone()
    row["weaver"] = weaver[0] if weaver else ""
    from stockflow.services.ops.queries import loom_board  # derived from Beam Loading, never stored

    tile = next((t for t in loom_board(conn, date.today()) if t["loom_id"] == row.get("id")), None)
    row.update(
        status=tile["status"] if tile else "Idle",
        current_beam=tile["beam_no"] if tile else "",
        current_quality=tile["quality"] if tile else "",
    )


LOOM = Master(
    "loom",
    "looms",
    "masters.looms",
    "looms",
    (
        Field("loom_no", "Loom No", required=True),
        Field("loom_type", "Loom Type", "choice", required=True, choices=LOOM_TYPES),
        Field("width_in", "Loom Width (in)", "number", required=True, positive=True),
        Field("rpm", "RPM", "number", positive=True),
        Field("hall", "Hall / Shed"),
        Field("default_weaver_id", "Default Weaver", "ref", ref="employee"),
        Field("efficiency_target", "Efficiency Target %", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "loom_no",
    (
        ("loom_no", "Loom No"),
        ("loom_type", "Type"),
        ("rpm", "RPM"),
        ("hall", "Hall"),
        ("weaver", "Default Weaver"),
        ("status", "Status"),
        ("current_beam", "Current Beam"),
        ("current_quality", "Current Quality"),
    ),
    "loom_no",
    unique="loom_no",
    finish=_finish_loom,
    decorate=_decorate_loom,
)


# -- expense heads and accounts (§7.5, §7.6) ----------------------------------------------------------------------
EXPENSE_HEAD = Master(
    "expense_head",
    "expense heads",
    "masters.expense_heads",
    "expense_heads",
    (
        Field("name", "Head Name", required=True),
        Field("cost_group", "Group", "choice", required=True, choices=("Fixed", "Variable")),
        Field("include_in_cost", "Include in Cost per Meter", "bool", default=True, blank=0),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (("name", "Head Name"), ("cost_group", "Group"), ("in_cost", "In Cost per Meter")),
    "name",
    unique="name",
    decorate=lambda conn, session, row: row.update(in_cost="Yes" if row["include_in_cost"] else "No"),
)


def _decorate_account(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    if session.permissions.can("finance.cash_bank_book"):
        row["current_balance"] = books.account_balance(conn, row["id"])


ACCOUNT = Master(
    "account",
    "accounts",
    "masters.accounts",
    "accounts",
    (
        Field("name", "Account Name", required=True),
        Field("type", "Type", "choice", required=True, choices=ACCOUNT_TYPES),
        Field("bank", "Bank"),
        Field("account_no", "Account No"),
        Field("iban", "IBAN"),
        Field("opening_balance", "Opening Balance", "number", default="0"),
        Field("opening_date", "Opening Date", "date", default=lambda conn: date.today()),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (
        ("name", "Account Name"),
        ("type", "Type"),
        ("bank", "Bank"),
        ("opening_balance", "Opening Balance"),
        ("current_balance", "Current Balance", "ledger_book"),
    ),
    "name",
    unique="name",
    decorate=_decorate_account,
)

MASTERS = {m.entity: m for m in (QUALITY, EMPLOYEE, LOOM, EXPENSE_HEAD, ACCOUNT)}
MASTERS_NAME = {m.entity: m.name_field for m in MASTERS.values()} | {"party": "party_name"}
