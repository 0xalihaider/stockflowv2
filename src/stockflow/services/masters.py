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

from stockflow.domain import formulas, pay
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import Prepared
from stockflow.services import books
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import Locks, hidden, same, states, without
from stockflow.services.month_lock import check_month_open
from stockflow.services.posting import Posting
from stockflow.services.rates import quality_rates
from stockflow.services.settings_service import read
from stockflow.sync import uploads
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

WEAVES = ("Plain", "Twill", "Satin", "Dobby", "Other")
# PRD Part 12 §8.2 "Checks": outside these a quality is saved with a warning
NORMAL_RANGES = (("epi", "EPI", 20, 200), ("ppi", "PPI", 20, 200), ("tana_count", "Tana Count", 6, 120),
                 ("bana_count", "Bana Count", 6, 120))  # fmt: skip
QUALITY_RATES = ("sale_rate", "rate_printed", "rate_packed", "conversion_rate")  # Owner-edit by default (PD-52)
LOOM_TYPES = ("Normal Power Loom", "Automatic Loom", "Air Jet")
# the jobs the Lists master starts with
JOBS = ("Weaver", "Fitter", "Supervisor", "Guard", "Store Keeper", "Manager", "Accountant", "Helper", "Other",
        "Packer", "Driver")  # fmt: skip
ACCOUNT_TYPES = ("Cash", "Bank", "Mobile wallet")
INPUT_STAGES = ("Grey", "Printed")  # Part 12 §8.4
OUTPUT_UNITS = ("m", "pcs", "pack", "carton", "bale")  # the unit codes of the Lists seed
CHARGE_BASES = ("Per meter received", "Per meter sent", "Per piece", "Lump sum")  # Part 7 §3.1
BILL_ON = ("Receipt", "Issue")


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    kind: str = "text"  # text, int, number, signed, choice, list, multi, lines, date, ref, bool, weavers
    required: bool = False
    positive: bool = False  # number must be above 0 (all numbers must be at least 0)
    choices: tuple[Any, ...] = ()  # values, or (value, label) pairs
    ref: str = ""  # the master a "ref" points at
    default: Any = None  # a value, or a function of the connection
    column: bool = True  # False = kept somewhere else (pay rate)
    flag: str = ""  # only roles with this permission flag see it
    blank: Any = None  # what an empty value is stored as
    pay: bool = False  # kept in employee_pay, apart from the record (PERM-09)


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
    photo: bool = False  # the form offers a picture (SYNC-14)

    @property
    def rpc(self) -> str:
        return f"sf_upsert_{self.entity}"


def _convert(f: Field, value: Any) -> Any:
    if f.kind == "multi":
        chosen = sorted(set(value or ()))
        if set(chosen) - set(f.choices) or (f.required and not chosen):
            raise ValidationError(f.name, f"choose at least one of {f.choices}")
        return chosen
    if f.kind == "lines":  # several texts, one per line; repeats and blanks dropped
        items = value.splitlines() if isinstance(value, str) else value or ()
        return list(dict.fromkeys(t for t in (str(v).strip() for v in items) if t))
    if f.kind == "weavers":  # {shift code: [employee id, ...]}; a shift with nobody is left out
        by_shift = value or {}
        if not isinstance(by_shift, dict):
            raise ValidationError(f.name, "choose weavers for each shift")
        out = {k: list(dict.fromkeys([v] if isinstance(v, str) else v or [])) for k, v in by_shift.items()}
        return {k: v for k, v in out.items() if v}
    if isinstance(value, str):
        value = value.strip()
    if value is None or value == "":
        if f.required:
            raise ValidationError(f.name, "required")
        return f.blank
    if f.kind in ("number", "int", "signed"):
        number = to_decimal(value, f.name)
        if (number < 0 and f.kind != "signed") or (f.positive and number == 0):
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


# a new record needs these even when hidden: the app derives them and the server's table insists on them (PF-06)
_DERIVED = frozenset({"opening_date", "rpm", "code", "quality_name"})


def default_of(conn: sqlite3.Connection, f: Field) -> Any:
    return f.default(conn) if callable(f.default) else f.default


class MasterService:
    def __init__(self, conn: sqlite3.Connection, session: Session, master: Master) -> None:
        self.conn, self.session, self.master = conn, session, master

    def visible(self, f: Field) -> bool:
        """Pay fields follow their flag unless a rule says otherwise; the rest follow the rules (PD-53)."""
        return f.name not in hidden(self.conn, self.session, self.master.entity)

    def _clean(self, data: dict[str, Any], current: dict[str, Any] | None = None) -> dict[str, Any]:
        known = {f.name for f in self.master.fields}
        if set(data) - known:
            raise ValidationError(sorted(set(data) - known)[0], "no such field")
        row: dict[str, Any] = {}
        found = states(self.conn, self.session, self.master.entity)
        locks = Locks(self.conn, self.session, self.master.entity, current)
        typed, data = data, locks.clean(data)
        for f in self.master.fields:
            state = found.get(f.name)
            if f.flag and state and not state.editable:  # pay is kept apart: left as it is, never sent
                value = typed.get(f.name)
                saved = (current or {}).get(f.name)
                if value not in (None, "") and not (state.visible and saved is not None and same(value, saved)):
                    self.session.permissions.require(self.master.perm, "edit", "Your role cannot set pay")
                    raise ValidationError(f.name, "your role cannot set this")
                continue
            value = data.get(f.name)
            if value is None or value == "":
                value = default_of(self.conn, f)
            row[f.name] = _convert(f, value)
        if self.master.finish:
            self.master.finish(self.conn, row)
        locks.check(typed, row)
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
        values = {k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in stored.items()}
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
        if m.entity == "employee" and current and current["active"] and not row["active"]:
            # the entries that brought the balance to 0 reach the server first, or it refuses (CC-58)
            depends += [
                r[0]
                for r in self.conn.execute(
                    "SELECT client_doc_id FROM outbox WHERE entity='document' AND instr(payload, ?) > 0 "
                    "AND status NOT IN ('done', 'cancelled') ORDER BY seq",
                    (record_id,),
                )
            ]
        for f in m.fields:  # a new weaver must reach the server before the loom that names them
            if f.ref and row.get(f.name):
                waiting = self.conn.execute(
                    "SELECT client_doc_id FROM outbox WHERE entity=? AND entity_id=? "
                    "AND status NOT IN ('done', 'cancelled') ORDER BY seq DESC LIMIT 1",
                    (f.ref, row[f.name]),
                ).fetchone()
                depends += [waiting[0]] if waiting else []
            if f.kind == "weavers":
                for employee_id in dict.fromkeys(e for ids in (row.get(f.name) or {}).values() for e in ids):
                    waiting = self.conn.execute(
                        "SELECT client_doc_id FROM outbox WHERE entity='employee' AND entity_id=? "
                        "AND status NOT IN ('done', 'cancelled') ORDER BY seq DESC LIMIT 1",
                        (employee_id,),
                    ).fetchone()
                    depends += [waiting[0]] if waiting else []
        payload = {f.name: bool(row[f.name]) if f.kind == "bool" else row[f.name] for f in m.fields if f.name in row}
        ruled = hidden(self.conn, self.session, m.entity, ruled_only=True)  # the server keeps or fills these
        payload = without(payload, ruled if current is not None else ruled - _DERIVED)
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

    def _queue(self, photo: Prepared | None, record_id: str) -> None:
        """Inside the caller's transaction; uploaded after the record is on the server."""
        if photo is not None:
            uploads.queue(
                self.conn, photo, entity=self.master.entity, entity_id=record_id, author_id=self.session.user_id
            )

    def create(self, data: dict[str, Any], photo: Prepared | None = None) -> str:
        self.session.permissions.require(self.master.perm, "add", f"Your role cannot add {self.master.title}")
        row = self._clean(data)
        record_id = str(uuid.uuid4())
        with transaction(self.conn):
            self._write(record_id, row, 0, None)
            self._queue(photo, record_id)
        return record_id

    def update(self, record_id: str, data: dict[str, Any], photo: Prepared | None = None) -> None:
        """Fields left out of `data` keep their value."""
        self.session.permissions.require(self.master.perm, "edit", f"Your role cannot edit saved {self.master.title}")
        with transaction(self.conn):
            current = self._raw(record_id)
            kept = {f.name: current.get(f.name) for f in self.master.fields if f.column or self.visible(f)}
            if any(f.flag and not self.visible(f) for f in self.master.fields):
                kept = {k: v for k, v in kept.items() if k not in {f.name for f in self.master.fields if f.flag}}
            self._write(record_id, self._clean(kept | data, current), current["version"], current)
            self._queue(photo, record_id)

    def set_active(self, record_id: str, active: bool) -> None:
        self.update(record_id, {"active": active})

    def _expand(self, row: sqlite3.Row) -> dict[str, Any]:
        out = dict(row)
        for f in self.master.fields:
            if f.kind in ("multi", "lines") and f.name in out:
                out[f.name] = json.loads(out[f.name])
            elif f.kind == "weavers" and f.name in out:
                out[f.name] = loom_weavers(self.conn, out)
        if any(f.pay for f in self.master.fields):
            found = self.conn.execute("SELECT * FROM employee_pay WHERE id=?", (out["id"],)).fetchone()
            out |= {f.name: found[f.name] if found else None for f in self.master.fields if f.pay and self.visible(f)}
        return out

    def _raw(self, record_id: str) -> dict[str, Any]:
        row = self.conn.execute(f"SELECT * FROM {self.master.entity} WHERE id=?", (record_id,)).fetchone()  # noqa: S608
        if row is None:
            raise ValidationError("id", f"{self.master.title} not found")
        return self._expand(row)

    def _decorated(self, row: dict[str, Any]) -> dict[str, Any]:
        if self.master.decorate:
            self.master.decorate(self.conn, self.session, row)
        names = hidden(self.conn, self.session, self.master.entity)
        return {k: v for k, v in row.items() if k not in names}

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


def _apply_row(table: str, master: Master | None = None) -> Callable[[sqlite3.Connection, dict[str, Any]], None]:
    def apply(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
        """Write one downloaded record. The pull engine calls this in its transaction, never over an unsent edit."""
        local = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        values = {
            k: json.dumps(v) if isinstance(v, (list, dict)) else int(v) if isinstance(v, bool) else v
            for k, v in row.items()
            if k in local
        }
        if "sync_state" in local:
            values["sync_state"] = "synced"
        updates = ", ".join(f"{k}=excluded.{k}" for k in values if k != "id")
        if master:  # a new row only: these are not in the update set, so a value held here stays
            values |= _stand_ins(conn, master, values)
        conn.execute(
            f"INSERT INTO {table} ({', '.join(values)}) VALUES ({', '.join('?' * len(values))}) "  # noqa: S608
            f"ON CONFLICT (id) DO UPDATE SET {updates}",
            list(values.values()),
        )

    return apply


def _stand_ins(conn: sqlite3.Connection, master: Master, sent: dict[str, Any]) -> dict[str, Any]:
    """The safe default of a required column the server left out because it is hidden here (PF-06)."""
    needed = {r[1] for r in conn.execute(f"PRAGMA table_info({master.entity})") if r[3] and r[4] is None}
    out = {}
    for f in master.fields:
        if f.name in needed and f.name not in sent:
            value = default_of(conn, f)
            out[f.name] = "" if value is None else str(value)
    return out


def stream_of(master: Master) -> Stream:
    return Stream(master.stream, f"sf_pull_{master.stream}", master.entity, _apply_row(master.entity, master))


PAY_STREAM = Stream("employee_pays", "sf_pull_employee_pays", "employee", _apply_row("employee_pay"))


# -- quality (§7.2) -----------------------------------------------------------------------------------------------
def quality_values(row: dict[str, Any]) -> dict[str, Decimal]:
    """F-01 to F-06 from the recipe; empty while an input is missing."""
    needed = ("epi", "ppi", "width_in", "tana_count", "bana_count", "tana_crimp_pct", "bana_crimp_pct", "wastage_pct")
    if any(row.get(k) in (None, "") for k in needed):
        return {}
    v = {k: to_decimal(row[k], k) for k in needed}
    selvedge = to_decimal(row.get("selvedge_ends") or 0, "selvedge_ends")
    ends = formulas.total_ends(v["epi"], v["width_in"], selvedge)
    reed = formulas.reed_width(v["width_in"], v["bana_crimp_pct"] / 100)
    tana = formulas.tana_lbs_per_m(ends, v["tana_crimp_pct"] / 100, v["tana_count"])
    bana = formulas.bana_lbs_per_m(v["ppi"], reed, v["bana_count"])
    return {
        "total_ends": ends,
        "reed_width": reed,
        "tana_lbs_m": tana,
        "bana_lbs_m": bana,
        "yarn_lbs_m": formulas.yarn_for_order(tana, bana, 1, v["wastage_pct"] / 100),
        "picks_per_m": formulas.picks_per_meter(v["ppi"]),
        "gsm": formulas.gsm(tana, bana, v["width_in"]),
    }


def quality_name(row: dict[str, Any]) -> str:
    keys = ("tana_count", "bana_count", "epi", "ppi", "width_in")
    if any(row.get(k) in (None, "") for k in keys):
        return ""
    tana, bana, epi, ppi, width = (f"{to_decimal(row[k], k):f}" for k in keys)
    return f'{tana}×{bana} / {epi}×{ppi} / {width}"'


def quality_warnings(row: dict[str, Any]) -> list[str]:
    """Values outside the normal ranges: allowed, but shown to the person."""
    out = []
    for key, label, low, high in NORMAL_RANGES:
        value = row.get(key)
        if value not in (None, "") and not low <= to_decimal(value, key) <= high:
            out.append(f"{label} {value} is outside the normal {low} to {high}")
    return out


def expected_per_day(conn: sqlite3.Connection, ppi: Any) -> str:
    """RPM × 60 × 24 × target efficiency ÷ picks per meter, one figure per loom type that has both (§8.2)."""
    if ppi in (None, "") or to_decimal(ppi, "ppi") <= 0:
        return ""
    rpms, targets = read(conn, "loom_rpm_defaults"), read(conn, "efficiency_targets")
    out = []
    for loom_type in LOOM_TYPES:
        rpm, target = rpms.get(loom_type), targets.get(loom_type)
        if rpm not in (None, "") and target not in (None, ""):
            per_hour = formulas.max_meters_per_hour(to_decimal(rpm), to_decimal(ppi, "ppi"))
            out.append(f"{loom_type} {per_hour * 24 * to_decimal(target) / 100:,.1f}")  # 24 hours a day
    return " · ".join(out)


def quality_stock(conn: sqlite3.Connection, quality_id: str) -> list[tuple[str, Decimal, str]]:
    """(stage, quantity, unit) of what there is of one quality. Beams are counted from the beam list."""
    out = [
        (str(status), Decimal(number), "beam")
        for status, number in conn.execute(
            "SELECT 'Beams ' || lower(status), count(*) FROM beam WHERE quality_id=? AND status<>'Finished' "
            "GROUP BY status ORDER BY status DESC",
            (quality_id,),
        )
    ]
    rows = conn.execute(
        "SELECT place, unit, dsum(quantity) FROM stock_movement_live WHERE quality_id=? "
        "AND place NOT IN ('beams_ready', 'on_loom') GROUP BY place, unit ORDER BY place",
        (quality_id,),
    )
    for place, unit, total in rows:
        quantity = Decimal(str(total or 0))
        if quantity:
            out.append((place.replace("_", " ").capitalize(), quantity, unit))
    return out


def quality_of(conn: sqlite3.Connection, values: dict[str, Any]) -> str | None:
    """The quality an entry is about: chosen outright, or through its beam, loom, sizing input or job order."""
    if values.get("quality_id"):
        return str(values["quality_id"])
    lookups = (
        ("beam_id", "SELECT quality_id FROM beam WHERE id=?"),
        ("loom_id", "SELECT b.quality_id FROM beam_load AS l JOIN beam AS b ON b.id = l.beam_id "
                    "WHERE l.loom_id=? AND l.finished_on IS NULL"),
        ("input_id", "SELECT data ->> 'quality_id' FROM document WHERE id=?"),
        ("order_id", "SELECT data ->> 'quality_id' FROM document WHERE id=?"),
    )  # fmt: skip
    for key, sql in lookups:
        if values.get(key):
            row = conn.execute(sql, (values[key],)).fetchone()
            if row and row[0]:
                return str(row[0])
    return None


def _guard_rates(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    """Rates are Owner-edit by default (PD-52); a Field Visibility rule "Editable" opens one rate to a role."""
    found = states(service.conn, service.session, service.master.entity)
    for name in RATE_FIELDS[service.master.entity]:
        if name not in row or same(row[name], current.get(name) if current else None):
            continue
        if not (found[name].ruled and found[name].editable):
            service.session.permissions.require("masters.credit_limits", "edit", "Your role cannot set rates")


def _before_quality(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    conn = service.conn
    _guard_rates(service, row, current)
    for key in ("tana_yarn_type", "bana_yarn_type"):
        if row.get(key) and row[key] not in dict(list_options(conn, "yarn_type", (current or {}).get(key))):
            raise ValidationError(key, "choose from the list")
    record_id = current["id"] if current else ""
    if row.get("active", 1):
        wanted = row["quality_name"].strip().casefold()
        others = conn.execute("SELECT id, quality_name FROM quality WHERE active=1")
        if any(r[0] != record_id and r[1].strip().casefold() == wanted for r in others):
            raise ValidationError("quality_name", f"{row['quality_name']} already exists")
    elif current and current["active"] and quality_stock(conn, record_id):
        raise ValidationError("active", "this quality still has stock")


def _finish_quality(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    row["quality_name"] = row.get("quality_name") or quality_name(row)


def _decorate_quality(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    row.update(quality_values(row))
    if "latest_cost" not in hidden(conn, session, "quality"):
        from stockflow.services.ops.finance import latest_cost  # ops imports this module

        row["latest_cost"] = latest_cost(conn, date.today().isoformat())
    if may_see_rates(conn, session):
        row["contract_rate"] = quality_rates(conn, row.get("id"), date.today())


def may_see_rates(conn: sqlite3.Connection, session: Session) -> bool:
    """Contract pay is on, and the user has View Salaries, the Rate Card view right and no rule hiding it (the
    server's own condition on `rate_card`)."""
    return (
        is_on(conn, "contract_pay")
        and session.permissions.has_flag("view_salaries")
        and session.permissions.can("payroll.rate_card")
        and "contract_rate" not in hidden(conn, session, "quality")
    )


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
        Field("tana_yarn_type", "Tana Yarn Type", "list", required=True, ref="yarn_type"),
        Field("bana_count", "Bana Count", "number", required=True, positive=True),
        Field("bana_yarn_type", "Bana Yarn Type", "list", required=True, ref="yarn_type"),
        Field("epi", "EPI", "number", required=True, positive=True),
        Field("ppi", "PPI", "number", required=True, positive=True),
        Field("width_in", "Width (in)", "number", required=True, positive=True),
        Field("weave", "Weave", "choice", required=True, choices=WEAVES),
        Field("tana_crimp_pct", "Tana Crimp %", "number", required=True, default=_setting("tana_crimp_pct")),
        Field("bana_crimp_pct", "Bana Crimp %", "number", required=True, default=_setting("bana_crimp_pct")),
        Field("wastage_pct", "Wastage %", "number", required=True, default=_setting("wastage_pct")),
        Field("reed_count", "Reed Count", "number", positive=True),
        Field("ends_per_dent", "Ends per Dent", "int", positive=True),
        Field("selvedge_ends", "Selvedge Ends", "int"),
        Field("than_length", "Standard Than Length (m)", "number", positive=True),
        Field("sale_rate", "Standard Sale Rate Grey (per m)", "number"),
        Field("rate_printed", "Standard Sale Rate Printed (per m)", "number"),
        Field("rate_packed", "Standard Sale Rate Packed (per pc)", "number"),
        Field("conversion_rate", "Conversion Rate (per pick)", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "quality_name",
    (
        ("quality_code", "Code"),
        ("quality_name", "Quality"),
        ("total_ends", "Total Ends"),
        ("gsm", "GSM"),
        ("yarn_lbs_m", "Yarn Pounds/m"),
        ("sale_rate", "Grey Rate"),
    ),
    "quality_name",
    code="quality_code",
    finish=_finish_quality,
    before=_before_quality,
    decorate=_decorate_quality,
)


# -- employee (Part 11 §7.1) --------------------------------------------------------------------------------------
_SALARY_ONLY = ("rate", "working_days", "ot_factor")
_CONTRACT_ONLY = ("contract_basis", "rate_override")


def _finish_employee(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    """The fields of the other pay type are emptied; a v2 pay type keeps what it had."""
    gone = {"Salary": _CONTRACT_ONLY, "Contract": _SALARY_ONLY}.get(row.get("pay_type") or "", ())
    row.update({name: None for name in gone if name in row})
    if row.get("opening_balance") and not row.get("opening_date"):
        row["opening_date"] = date.today().isoformat()


def _opening(values: dict[str, Any] | None) -> Decimal:
    return to_decimal((values or {}).get("opening_balance") or 0, "opening_balance")


def _opening_changed(row: dict[str, Any], current: dict[str, Any] | None) -> bool:
    if "opening_balance" not in row:
        return False
    if _opening(row) != _opening(current):
        return True
    return _opening(row) != 0 and row.get("opening_date") != (current or {}).get("opening_date")


def _before_employee(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    conn, session = service.conn, service.session
    old = current or {}
    if row.get("joining_date") and row.get("leaving_date") and row["leaving_date"] < row["joining_date"]:
        raise ValidationError("leaving_date", "cannot be before the joining date")
    if row["job"] not in dict(list_options(conn, "job", old.get("job"))):
        raise ValidationError("job", "choose a job from the list")
    pay_type = row["pay_type"]
    if pay_type != old.get("pay_type"):
        if pay_type in pay.OLD_PAY_TYPES:
            raise ValidationError("pay_type", "choose Salary or Contract")
        if pay_type == "Contract" and not is_on(conn, "contract_pay"):
            raise ValidationError("pay_type", "Contract pay is switched off in Feature Control")
        if current and not session.permissions.has_flag("view_salaries"):
            raise ValidationError("pay_type", "your role cannot set this")
    override = row.get("rate_override")
    if override is not None and not same(override, old.get("rate_override")) and session.role != "owner":
        raise ValidationError("rate_override", "only the Owner sets a personal rate")
    if _opening_changed(row, current):
        session.permissions.require("finance.manual_ledger", "add", "Your role cannot set opening balances")
        if _opening(current) != 0 and not row.get("opening_reason"):
            raise ValidationError("opening_reason", "say why the opening balance changes")
        for day in (row.get("opening_date"), old.get("opening_date")):
            if day:
                check_month_open(conn, day)
    if current and current["active"] and not row["active"]:  # CC-58: Final Settlement first
        balance = books.worker_balance(conn, current["id"])
        if _opening_changed(row, current):
            balance += _opening(row) - _opening(current)
        if balance:
            raise ValidationError("active", "this worker's balance is not zero; do the Final Settlement first")


def _after_employee(
    service: MasterService, record_id: str, row: dict[str, Any], current: dict[str, Any] | None, doc_id: str
) -> None:
    conn = service.conn
    saved = conn.execute("SELECT * FROM employee_pay WHERE id=?", (record_id,)).fetchone()
    stored = dict(saved) if saved else {}
    values = {f.name: row[f.name] for f in service.master.fields if f.pay and f.name in row}
    rate = values.get("rate", stored.get("rate"))
    rate = None if rate is None else str(rate)
    history = json.loads(stored.get("pay_history") or "[]")
    today = date.today().isoformat()
    if current is None:
        history = [{"from": row.get("joining_date") or today, "pay_type": row["pay_type"], "rate": rate}]
    elif row["pay_type"] != current["pay_type"] or not (
        rate == stored.get("rate")
        or (rate is not None and stored.get("rate") is not None and same(rate, stored["rate"]))
    ):
        before = history or [
            {"from": current.get("joining_date"), "pay_type": current["pay_type"], "rate": stored.get("rate")}
        ]
        history = pay.changed_history(
            before, pay_type=row["pay_type"], rate=rate, effective=row.get("effective_date"), today=today
        )
        row["effective_date"] = history[-1]["from"]  # the server records the same date
    if values or current is None:
        values |= {"pay_history": json.dumps(history)}
        conn.execute(
            f"INSERT INTO employee_pay (id, {', '.join(values)}) VALUES ({', '.join('?' * (len(values) + 1))}) "  # noqa: S608
            f"ON CONFLICT (id) DO UPDATE SET {', '.join(f'{k}=excluded.{k}' for k in values)}",
            [record_id, *values.values()],
        )
    if _opening_changed(row, current):  # BR-81, FIN-61: one worker line; a change reverses it and posts again
        on = date.fromisoformat(row.get("opening_date") or (current or {}).get("opening_date") or today)
        posting = Posting(conn, doc_id, record_id, "OPENING", on, service.session.user_id)
        if _opening(current) != 0:
            posting.reverse(reason=row.get("opening_reason") or "opening balance changed", required=False)
        if _opening(row) != 0:
            posting.worker("opening", record_id, "opening", _opening(row))


def default_looms(conn: sqlite3.Connection, employee_id: str) -> str:
    """ "L-07, L-08 · Morning": read from the looms (BR-88), so the two can never disagree."""
    shifts = dict(list_options(conn, "shift"))
    found: dict[str, list[str]] = {}
    for loom in conn.execute("SELECT * FROM loom WHERE active=1 ORDER BY loom_no").fetchall():
        for code, ids in loom_weavers(conn, dict(loom)).items():
            if employee_id in ids:
                found.setdefault(code, []).append(loom["loom_no"])
    return "; ".join(f"{', '.join(looms)} · {shifts.get(code, code)}" for code, looms in found.items())


def _decorate_employee(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    row["default_looms"] = default_looms(conn, row["id"])
    if not session.permissions.has_flag("view_salaries"):
        return
    if session.permissions.can("payroll.worker_ledger"):
        row["current_balance"] = books.worker_balance(conn, row["id"])
    found = conn.execute("SELECT pay_history FROM employee_pay WHERE id=?", (row["id"],)).fetchone()
    with_rate = "rate" not in hidden(conn, session, "employee")
    row["pay_history"] = "; ".join(
        " ".join(
            str(part)
            for part in (
                f"{date.fromisoformat(h['from']):%d-%m-%Y}" if h["from"] else "Before",
                h["pay_type"],
                h["rate"] if with_rate else None,
            )
            if part
        )
        for h in json.loads(found[0] if found else "[]")
    )


def known_users(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    return [(r[0], r[1]) for r in conn.execute("SELECT user_id, full_name FROM session_profile ORDER BY full_name")]


def _pay(name: str, label: str, kind: str, **more: Any) -> Field:
    return Field(name, label, kind, column=False, pay=True, flag="view_salaries", **more)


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
        Field("job", "Job", "list", required=True, ref="job"),
        Field("pay_type", "Pay Type", "choice", required=True, choices=pay.PAY_TYPES + pay.OLD_PAY_TYPES),
        _pay("rate", "Monthly Salary", "number"),
        _pay(
            "working_days", "Working Days per Month", "int", positive=True, default=_setting("working_days_per_month")
        ),
        _pay("ot_factor", "Overtime Rate Factor", "number", positive=True, default=_setting("overtime_rate_factor")),
        _pay("contract_basis", "Contract Basis", "choice", choices=pay.BASES),
        _pay("rate_override", "Personal Rate Override", "number"),
        _pay("pay_cycle", "Pay Cycle", "choice", choices=pay.PAY_CYCLES),
        Field("effective_date", "Change Effective From", "date", column=False),
        Field("joining_date", "Joining Date", "date"),
        Field("leaving_date", "Leaving Date", "date"),
        _pay("opening_balance", "Opening Balance (+ payable, - receivable)", "signed"),
        _pay("opening_date", "Opening As Of", "date"),
        Field("opening_reason", "Reason for Change", column=False, blank=""),
        Field("linked_user_id", "Linked App User", "choice"),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (
        ("employee_code", "Code"),
        ("name", "Name"),
        ("job", "Job"),
        ("default_looms", "Looms and Shift"),
        ("pay_type", "Pay Type"),
        ("rate", "Monthly Salary", "view_salaries"),
        ("current_balance", "Current Balance", "view_salaries"),
        ("pay_history", "Pay History", "view_salaries"),
    ),
    "name",
    code="employee_code",
    finish=_finish_employee,
    before=_before_employee,
    after=_after_employee,
    decorate=_decorate_employee,
    extra_streams=("employee_pays",),
    photo=True,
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
        hours = sum(shift_hours(conn).values(), Decimal(0))
        out["expected_m_day"] = per_hour * hours * to_decimal(target) / 100
    return out


def loom_weavers(conn: sqlite3.Connection, loom: dict[str, Any]) -> dict[str, list[str]]:
    """Weavers by shift of a loom row. One saved before MS-05 has its Default Weaver on the first shift."""
    saved = loom.get("weavers")
    if saved is not None:
        return json.loads(saved) if isinstance(saved, str) else saved
    first = next((code for code, _ in list_options(conn, "shift")), None)
    old = loom.get("default_weaver_id")
    return {first: [old]} if first and old else {}


def check_weavers(conn: sqlite3.Connection, by_shift: dict[str, list[str]]) -> None:
    shifts = {r[0] for r in conn.execute("SELECT code FROM list_item WHERE kind='shift'")}
    if set(by_shift) - shifts:
        raise ValidationError("weavers", "no such shift")
    for employee_id in (e for ids in by_shift.values() for e in ids):
        if conn.execute("SELECT 1 FROM employee WHERE id=?", (employee_id,)).fetchone() is None:
            raise ValidationError("weavers", "weaver not found")


def weaver_names(conn: sqlite3.Connection, by_shift: dict[str, list[str]]) -> str:
    """ "Morning: Akram · Night: Nadeem", shifts in list order."""
    shifts = dict(list_options(conn, "shift"))
    names = dict(conn.execute("SELECT id, name FROM employee").fetchall())
    order = [*shifts, *(k for k in by_shift if k not in shifts)]
    return " · ".join(
        f"{shifts.get(code, code)}: {', '.join(names.get(e, '?') for e in by_shift[code])}"
        for code in order
        if by_shift.get(code)
    )


def weaver_choices(
    conn: sqlite3.Connection, keep: dict[str, list[str]]
) -> list[tuple[str, str, list[tuple[str, str]]]]:
    """(shift code, shift name, [(employee id, name)]) for the loom form. `keep` = what is chosen now: it stays
    offered when the shift or the weaver has been deactivated, and keeps its order."""
    names = dict(conn.execute("SELECT code, name FROM list_item WHERE kind='shift'").fetchall())
    shifts = dict(list_options(conn, "shift")) | {k: names.get(k, k) for k in keep}
    everyone = dict(conn.execute("SELECT id, name FROM employee").fetchall())
    active = [r[0] for r in conn.execute("SELECT id FROM employee WHERE active=1 AND job='Weaver' ORDER BY name")]
    return [
        (code, name, [(e, everyone[e]) for e in dict.fromkeys([*keep.get(code, []), *active]) if e in everyone])
        for code, name in shifts.items()
    ]


def _finish_loom(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    check_weavers(conn, row.get("weavers") or {})
    for key, value in loom_defaults(conn, row["loom_type"]).items():
        if row.get(key) is None and value is not None:
            row[key] = to_decimal(value, key)
    if row.get("rpm") is None:
        raise ValidationError("rpm", "required")


def _decorate_loom(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    row["weaver_names"] = weaver_names(conn, row.get("weavers") or {})
    row["double_beam_text"] = "Yes" if row.get("double_beam") else "No"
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
        Field("double_beam", "Double Beam?", "bool", default=False, blank=0),
        Field("rpm", "RPM", "number", positive=True),
        Field("hall", "Hall / Shed"),
        Field("weavers", "Weavers by Shift", "weavers"),
        Field("efficiency_target", "Efficiency Target %", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "loom_no",
    (
        ("loom_no", "Loom No"),
        ("loom_type", "Type"),
        ("double_beam_text", "Double Beam?"),
        ("rpm", "RPM"),
        ("hall", "Hall"),
        ("weaver_names", "Weavers by Shift"),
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


# -- process types, designs and packing specs (§8.4, BR-89) ------------------------------------------------------
def _finish_process_type(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    if row.get("allowed_loss_pct") is not None and row["allowed_loss_pct"] > 100:
        raise ValidationError("allowed_loss_pct", "cannot be above 100")


PROCESS_TYPE = Master(
    "process_type",
    "process types",
    "masters.process_types",
    "process_types",
    (
        Field("name", "Name", required=True),
        Field("input_stages", "Input Stages", "multi", required=True, choices=INPUT_STAGES, default=("Grey",)),
        Field("output_stage", "Output Stage", required=True),  # Printed, Packed or a new stage name
        Field("output_unit", "Output Unit", "choice", required=True, choices=OUTPUT_UNITS, default="m"),
        Field("allowed_loss_pct", "Allowed Loss %", "number"),
        Field("normal_days", "Normal Days", "int"),
        Field("charge_basis", "Charge Basis", "choice", required=True, choices=CHARGE_BASES, default=CHARGE_BASES[0]),
        Field("bill_on", "Bill per", "choice", required=True, choices=BILL_ON, default=BILL_ON[0]),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (
        ("name", "Name"),
        ("input_stages", "Input Stages"),
        ("output_stage", "Output Stage"),
        ("output_unit", "Unit"),
        ("allowed_loss_pct", "Allowed Loss %"),
        ("charge_basis", "Charge Basis"),
        ("bill_on", "Bill per"),
    ),
    "name",
    unique="name",
    finish=_finish_process_type,
    before=_guard_rates,
)


def _finish_design(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    found = conn.execute("SELECT 1 FROM process_type WHERE id=?", (row.get("process_type_id"),)).fetchone()
    if row.get("process_type_id") and found is None:
        raise ValidationError("process_type_id", "process type not found")


DESIGN = Master(
    "design",
    "designs",
    "masters.process_types",
    "designs",
    (
        Field("design_no", "Design No", required=True),
        Field("name", "Name", required=True),
        Field("process_type_id", "Process Type", "ref", required=True, ref="process_type"),
        Field("colour_ways", "Colour Ways (one per line)", "lines"),
        Field("standard_rate", "Standard Rate", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "design_no",
    (
        ("design_no", "Design No"),
        ("name", "Name"),
        ("process_type_id", "Process Type"),
        ("colour_ways", "Colour Ways"),
        ("standard_rate", "Standard Rate"),
    ),
    "design_no",
    unique="design_no",
    finish=_finish_design,
    before=_guard_rates,
    photo=True,
)

PACKING_SPEC = Master(
    "packing_spec",
    "packing specs",
    "masters.process_types",
    "packing_specs",
    (
        Field("name", "Name", required=True),
        Field("piece_length_m", "Piece Length (m)", "number", required=True, positive=True),
        Field("pieces_per_pack", "Pieces per Pack", "int", required=True, positive=True),
        Field("packs_per_carton", "Packs per Carton", "int", positive=True),
        Field("material_cost_per_piece", "Material Cost per Piece", "number"),
        Field("active", "Active", "bool", default=True),
    ),
    "name",
    (
        ("name", "Name"),
        ("piece_length_m", "Piece Length (m)"),
        ("pieces_per_pack", "Pieces per Pack"),
        ("packs_per_carton", "Packs per Carton"),
        ("material_cost_per_piece", "Material Cost per Piece"),
    ),
    "name",
    unique="name",
    before=_guard_rates,
)

RATE_FIELDS = {
    "quality": QUALITY_RATES,
    "process_type": ("allowed_loss_pct",),
    "design": ("standard_rate",),
    "packing_spec": ("material_cost_per_piece",),
}


# -- lists (§8.7, BR-88) ------------------------------------------------------------------------------------------
LIST_KINDS = (
    ("shift", "Shift"),
    ("stop_reason", "Stop Reason"),
    ("grade", "Grade"),
    ("yarn_type", "Yarn Type"),
    ("unit", "Unit"),
    ("waste_type", "Waste Type"),
    ("job", "Job"),
)
DISPOSAL_ACTIONS = ("Sell", "Reuse", "Give away", "Write off", "Return to client")  # Part 8 §4.5


def _finish_list_item(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    kind, hours = row["kind"], row.get("hours")
    for key, owner in (("hours", "shift"), ("sale_rate_pct", "grade"), ("disposal_action", "waste_type")):
        if row.get(key) is not None and kind != owner:
            raise ValidationError(key, "not a field of this list")
    if row.get("lot_no_required") and kind != "yarn_type":
        raise ValidationError("lot_no_required", "not a field of this list")
    if kind == "shift" and (hours is None or not 0 < hours <= 24):
        raise ValidationError("hours", "must be above 0 and at most 24")


def _before_list_item(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    """Entries store `code`, so it never changes; `name` is what people read and may be renamed."""
    if current is None:
        row["code"] = row["name"]
    else:
        for key in ("kind", "code"):
            if row[key] != current[key]:
                raise ValidationError(key, "cannot be changed")
        if current["active"] and not row["active"] and len(list_options(service.conn, row["kind"])) < 2:
            raise ValidationError("active", "is the last active item of its list")
    others = service.conn.execute(  # an item the server never accepted does not hold its name
        "SELECT name, code FROM list_item WHERE kind=? AND id<>? AND NOT (sync_state='rejected' AND version=0)",
        (row["kind"], current["id"] if current else ""),
    )
    wanted = row["name"].casefold()
    if any(wanted in (name.casefold(), code.casefold()) for name, code in others):
        raise ValidationError("name", f"{row['name']} already exists")


LIST_ITEM = Master(
    "list_item",
    "lists",
    "masters.lists",
    "list_items",
    (
        Field("kind", "List", "choice", required=True, choices=LIST_KINDS),
        Field("code", "Code", blank=""),
        Field("name", "Name", required=True),
        Field("hours", "Hours", "number"),
        Field("sale_rate_pct", "Sale Rate % of A", "number"),
        Field("disposal_action", "Default Disposal Action", "choice", choices=DISPOSAL_ACTIONS),
        Field("lot_no_required", "Lot Number Required", "bool", default=False, blank=0),
        Field("active", "Active", "bool", default=True),
    ),
    "kind, sort_no, name",
    (
        ("kind_text", "List"),
        ("name", "Name"),
        ("hours", "Hours"),
        ("sale_rate_pct", "Sale Rate % of A"),
        ("disposal_action", "Disposal Action"),
        ("lot_no_required_text", "Lot Number Required"),
    ),
    "name",
    finish=_finish_list_item,
    before=_before_list_item,
    decorate=lambda conn, session, row: row.update(
        kind_text=dict(LIST_KINDS)[row["kind"]], lot_no_required_text="Yes" if row.get("lot_no_required") else ""
    ),
)


def list_options(conn: sqlite3.Connection, kind: str, keep: str | None = None) -> list[tuple[str, str]]:
    """(code, name) of the active items of one list, for dropdowns: the code is what an entry saves.
    `keep` = the saved value of an entry being edited, offered even when deactivated."""
    rows = conn.execute(
        "SELECT code, name FROM list_item WHERE kind=? AND (active=1 OR code=?) ORDER BY sort_no, name", (kind, keep)
    )
    return [(r[0], r[1]) for r in rows]


def lot_no_required(conn: sqlite3.Connection, yarn_type: str | None) -> bool:
    """Whether this Yarn Type (its code) makes the person type a Lot Number on a Bora Entry line."""
    found = conn.execute(
        "SELECT 1 FROM list_item WHERE kind='yarn_type' AND code=? AND lot_no_required=1", (yarn_type,)
    ).fetchone()
    return found is not None


def shift_hours(conn: sqlite3.Connection, keep: str | None = None) -> dict[str, Decimal]:
    """Shift code -> hours, in list order."""
    hours = dict(conn.execute("SELECT code, hours FROM list_item WHERE kind='shift'").fetchall())
    return {code: Decimal(str(hours[code])) for code, _ in list_options(conn, "shift", keep)}


# -- contract rate card (Part 11 §7.2, FIN-65) ---------------------------------------------------------------------
_RATE_KEY = ("job", "basis", "quality_id", "grade", "loom_type", "effective_from")


def _before_rate(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    conn, old = service.conn, current or {}
    if not is_on(conn, "contract_pay"):
        raise ValidationError("job", "Contract pay is switched off in Feature Control")
    for key, kind in (("job", "job"), ("grade", "grade")):
        if row.get(key) and row[key] not in dict(list_options(conn, kind, old.get(key))):
            raise ValidationError(key, "choose from the list")
    if row.get("effective_to") and row["effective_to"] < row["effective_from"]:
        raise ValidationError("effective_to", "cannot be before Effective From")
    if not row.get("active", 1):
        return
    others = conn.execute(
        "SELECT * FROM rate_card WHERE active=1 AND id<>? AND NOT (sync_state='rejected' AND version=0)",
        (old.get("id", ""),),
    )
    if any(all((r[k] or None) == (row.get(k) or None) for k in _RATE_KEY) for r in others):
        raise ValidationError("effective_from", "there is already a rate for this from that date")


def _decorate_rate(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    jobs, grades = (dict(conn.execute("SELECT code, name FROM list_item WHERE kind=?", (k,))) for k in ("job", "grade"))
    quality = conn.execute("SELECT quality_name FROM quality WHERE id=?", (row.get("quality_id"),)).fetchone()
    row.update(
        job_text=jobs.get(row.get("job") or "", row.get("job")),
        basis_text=dict(pay.BASES).get(row.get("basis") or "", ""),
        quality_text=quality[0] if quality else "All qualities",
        grade_text=grades.get(row.get("grade") or "", row.get("grade")) or "All grades",
        loom_text=row.get("loom_type") or "All",
    )


RATE_CARD = Master(
    "rate_card",
    "contract rates",
    "payroll.rate_card",
    "rate_cards",
    (
        Field("job", "Job", "list", required=True, ref="job"),
        Field("basis", "Basis", "choice", required=True, choices=pay.BASES, default="meter"),
        Field("quality_id", "Quality (blank = all)", "ref", ref="quality"),
        Field("grade", "Grade (blank = all)", "list", ref="grade"),
        Field("loom_type", "Loom Type (blank = all)", "choice", choices=LOOM_TYPES),
        Field("rate", "Rate (Rs)", "number", required=True),
        Field("effective_from", "Effective From", "date", required=True, default=lambda conn: date.today()),
        Field("effective_to", "Effective To", "date"),
        Field("notes", "Notes"),
        Field("active", "Active", "bool", default=True),
    ),
    "job, basis, effective_from",
    (
        ("rate_no", "Rate No"),
        ("job_text", "Job"),
        ("basis_text", "Basis"),
        ("quality_text", "Quality"),
        ("grade_text", "Grade"),
        ("loom_text", "Loom Type"),
        ("rate", "Rate (Rs)"),
        ("effective_from", "From"),
        ("effective_to", "To"),
    ),
    "rate_no",
    code="rate_no",
    before=_before_rate,
    decorate=_decorate_rate,
)


MASTERS = {
    m.entity: m
    for m in (QUALITY, EMPLOYEE, LOOM, PROCESS_TYPE, DESIGN, PACKING_SPEC, EXPENSE_HEAD, ACCOUNT, LIST_ITEM, RATE_CARD)
}
MASTERS_NAME = {m.entity: m.name_field for m in MASTERS.values()} | {"party": "party_name"}
