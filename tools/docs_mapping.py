"""Write docs/manual/Technical_Mapping.md from the source code. Names and line numbers are read from source; section 2a's chain descriptions are written here by hand.

    uv run python tools/docs_mapping.py

What a static read cannot prove is listed as Needs Verification.
"""

# ruff: noqa: E501  (long generated table rows)
from __future__ import annotations

import inspect
import re
import tempfile
from pathlib import Path

from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.ops.service import TYPES
from stockflow.ui.pages.operations import SPECS

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "stockflow"
NV = "Needs Verification"
MODULES = ("operations", "processing", "inventory")


def rel(path: Path | str) -> str:
    return Path(path).resolve().relative_to(ROOT).as_posix()


def server_functions() -> dict[str, tuple[str, int, str]]:
    """Latest definition of every private.doc_* function: (file, line, body)."""
    found: dict[str, tuple[str, int, str]] = {}
    pattern = re.compile(r"create (?:or replace )?function private\.doc_(\w+)\s*\(", re.I)
    for path in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            opening = re.compile(r"\$\w*\$").search(text, match.end())
            if not opening:
                continue
            end = text.find(opening.group(0), opening.end())
            found[match.group(1)] = (rel(path), text.count("\n", 0, match.start()) + 1, text[opening.end() : end])
    return found


def all_server_functions() -> dict[str, str]:
    """Latest body of every private.* and public.* function."""
    found: dict[str, str] = {}
    pattern = re.compile(r"create (?:or replace )?function\s+(?:private|public)\.(\w+)\s*\(", re.I)
    for path in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            opening = re.compile(r"\$\w*\$").search(text, match.end())
            if opening:
                found[match.group(1)] = text[opening.end() : text.find(opening.group(0), opening.end())]
    return found


def inserts_of(body: str, functions: dict[str, str], seen: set[str]) -> dict[str, set[str]]:
    """table -> the helper functions that insert into it ('' = the body itself), following private.* calls."""
    found: dict[str, set[str]] = {}
    for table in re.findall(r"insert into\s+(?:public\.|private\.)?(\w+)", body, re.I):
        found.setdefault(table, set()).add("")
    for name in re.findall(r"private\.(\w+)\s*\(", body):
        if name in functions and name not in seen:
            seen.add(name)
            for table, via in inserts_of(functions[name], functions, seen).items():
                found.setdefault(table, set()).update(v or name for v in via)
    return found


def view_columns() -> dict[tuple[str, str], list[str]]:
    """(doc_type, JSON key) -> local view columns that read it, from the migrated SQLite schema."""
    conn = connect(Path(tempfile.mkdtemp()) / "map.db")
    migrate(conn)
    found: dict[tuple[str, str], list[str]] = {}
    for name, sql in conn.execute("SELECT name, sql FROM sqlite_master WHERE type='view'"):
        types = set()
        for one, many in re.findall(r"doc_type\s*(?:=\s*'(\w+)'|IN\s*\(([^)]*)\))", sql, re.I):
            types |= {one} if one else set(re.findall(r"'(\w+)'", many))
        for key, column in re.findall(r"(?:data|value)\s*->>\s*'(\w+)'[^,\n]*?\s+AS\s+(\w+)", sql, re.I):
            for kind in types:
                found.setdefault((kind, key), []).append(f"{name}.{column}")
    return found


def buttons() -> list[tuple[str, str, str, str]]:
    """(file:line, class, button variable and label, handler) for every clicked.connect in the UI."""
    out = []
    for path in sorted((SRC / "ui").rglob("*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        labels: dict[str, str] = {}
        owner = ""
        for number, line in enumerate(lines, 1):
            if made := re.match(r"class (\w+)", line):
                owner, labels = made.group(1), {}
            if made := re.search(r"([\w.]+) = QPushButton\(\"([^\"]*)\"", line):
                labels[made.group(1)] = made.group(2)
            if hit := re.search(r"([\w.]+)\.clicked\.connect\((.*)\)\s*$", line):
                name = hit.group(1)
                out.append((f"{rel(path)}:{number}", owner, labels.get(name, name), hit.group(2)))
    return out


RUNTIME = "UI and local DB: runtime-confirmed. Server: source only, not run"

# Line fields a static read cannot follow (the key is read by a shared helper). Traced by hand, then checked by
# tools/docs_probe_mapping.py. (entry type, key) -> what reads or stores the value.
_BEAM_VIEW = ["beam_no", "ends", "length", "weight"]
TRACED: dict[tuple[str, str], str] = {
    **{("opening_beams", k): f"`beam.{k}` (view)" for k in _BEAM_VIEW},
    **{("direct_beam", k): f"`beam.{k}` (view)" for k in _BEAM_VIEW},
    ("direct_beam", "yarn_lbs"): "`beam.yarn_lbs` (view); calculated, not typed",
    ("direct_beam", "pickup_pct"): "`document.data` only; calculated, not typed",
    ("doffing", "employee_id"): "`worker_line.employee_id`",
    ("doffing", "pct"): "`document.data` only; sets `worker_line.quantity` and `amount`",
    ("unpack", "employee_id"): "`worker_line.employee_id`",
}


def at(path: str, pattern: str) -> str:
    """`path:line` of the first line matching `pattern`; fails loudly if the source moved."""
    for number, text in enumerate((ROOT / path).read_text(encoding="utf-8").split("\n"), start=1):
        if re.search(pattern, text):
            return f"`{path}:{number}`"
    raise SystemExit(f"{path}: {pattern!r} not found")


def traced_section() -> list[str]:
    grid, page = "src/stockflow/ui/line_grid.py", "src/stockflow/ui/pages/document_page.py"
    spec, sql = "src/stockflow/ui/pages/operations.py", "supabase/migrations/"
    service = "src/stockflow/services/ops/"
    rows = [
        ("Opening Beams: Beam No, Ends, Meters Left (`length`), Weight",
         f"Tab \"2. Beams\", `DocumentPage` with `SPECS[\"opening_beams\"]` {at(spec, chr(34) + 'opening_beams' + chr(34) + ': Spec')}",
         "`beams_in[]`",
         f"`OpeningBeams.rows` {at(service + 'opening.py', 'class OpeningBeams')} then `beam_rows` {at(service + 'sizing.py', '^def beam_rows')}",
         f"`private.doc_opening(..., 'beams')` {at(sql + '20270170000000_opening_stock.sql', 'elsif p_section = .beams. then')}, `private.beam_rows` {at(sql + '20270111000000_documents.sql', 'function private.beam_rows')}",
         "`document.data.beams_in[]`; local view `beam`; server view `private.beam` (has no `ends` or `weight` column); one `stock_movement` per beam at `beams_ready`, source `opening`"),
        ("Direct Beam Receipt: Beam No, Ends, Length, Weight, Yarn in Beam, Pick-up %",
         f"`DirectBeamPage`, `SPECS[\"direct_beam\"]` {at(spec, chr(34) + 'direct_beam' + chr(34) + ': Spec')}",
         "`beams_in[]` (the last two are sent empty and calculated by the service)",
         f"`DirectBeam.build` {at(service + 'direct_beam.py', 'class DirectBeam')} then `beam_rows` {at(service + 'sizing.py', '^def beam_rows')}",
         f"`private.doc_direct_beam` {at(sql + '20270157000000_direct_beam.sql', 'function private.doc_direct_beam')}, `private.beam_rows` {at(sql + '20270111000000_documents.sql', 'function private.beam_rows')}",
         "`document.data.beams_in[]`; same views; `stock_movement` source `beam_receipt`"),
        ("Doffing: Worker (`employee_id`), Share % (`pct`)",
         f"`DoffingPage`, `SPECS[\"doffing\"]` {at(spec, 'lines_key=.shares.')}",
         "`shares[]`",
         f"`earnings.split` / `_typed_split` {at(service + 'earnings.py', '^def _typed_split')}, `share_lines` {at(service + 'earnings.py', '^def share_lines')}; `earnings.settle` {at(service + 'earnings.py', '^def settle')}",
         f"`private.doc_doffing` {at(sql + '20270150000000_contract_earnings.sql', 'd -> .shares.')}, `private.settle_earnings` {at(sql + '20270150000000_contract_earnings.sql', 'function private.settle_earnings')}",
         "`document.data.shares[]`; `worker_line` (only with `contract_pay` on). The share is used only when `split_method` is `manual`; other methods replace it with calculated shares"),
        ("Unpack: Packer, repack only (`employee_id`)",
         f"`UnpackPage`, `SPECS[\"unpack\"]` {at(spec, 'lines_key=.packers.')}",
         "`packers[]`",
         f"`packing._packers` {at(service + 'packing.py', 'def _packers')}; `earnings.settle` in {at(service + 'unpack.py', 'earnings.settle')}",
         f"`private.doc_unpack` {at(sql + '20270163000000_unpack.sql', 'd -> .packers.')}",
         "`document.data.packers[]`; `worker_line.employee_id` (only on repack with `contract_pay` on)"),
    ]
    head = ["\n## 2a. Traced line fields\n",
            "Path of every value: the cell editor writes `LineModel.rows[i][key]` "
            f"({at(grid, 'def setData')}). Save runs `DocumentPage.save` ({at(page, 'def save')}); `DocumentPage.data` "
            f"({at(page, 'def data')}) puts `LineGrid.lines()` ({at(grid, 'def lines')}) under the line key; "
            "`DocumentService.save` runs the type's local rules and inserts the `document` row "
            f"({at(service + 'service.py', 'INSERT INTO document')}). Upload: `sf_save_document` runs the server function and "
            f"stores `public.document` ({at(sql + '20270111000000_documents.sql', 'insert into public.document ')}).\n",
            "Evidence: `tools/docs_probe_mapping.py` (27-12-2026) filled the header through the form's fields, set the grid "
            "cells through the grid model (`setData`, not keystrokes), clicked the real Save button and read the "
            "throwaway database. The server functions were read, never run.\n",
            "| Fields | UI component | Screen state key | Local handler | Server function and mapping | Stored in (local) "
            "| UI behaviour | Local persistence | Server mapping | Server behaviour |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    levels = ["Runtime-confirmed", "Runtime-confirmed", "Source-confirmed", "**Not runtime-verified**"]
    return head + ["| " + " | ".join([*r, *levels]) + " |" for r in rows]


def main() -> None:
    server = server_functions()
    functions = all_server_functions()
    views = view_columns()
    out = [
        "# StockFlow technical mapping (generated)\n",
        "Generated by `tools/docs_mapping.py`. Names, paths and line numbers are read from source. This file is shared "
        "by the English and Hinglish documentation.\n",
        "## Evidence levels used here\n",
        "| Level | Meaning |",
        "|---|---|",
        "| Runtime-confirmed UI behaviour | Value entered in the real widget and saved with the real Save button, offscreen |",
        "| Runtime-confirmed local persistence | Value read back from the local SQLite database |",
        "| Source-confirmed server mapping | Read in the server SQL migrations |",
        "| Not runtime-verified | No server function was run. This is true of **every** server statement in this file |",
        "| UI-observed | Control seen on screen (screenshots in the manuals); proves it exists, not what it saves. Not recorded row by row here |",
        "| Server-runtime-confirmed | Seen working on a running server. **No row in this file has this level** |",
        "| Needs Verification | Cannot be proved from what was read or run |",
        "",
        "Outside section 2a, \"Confirmed from source\" means only that the key appears in the local service's source file. "
        "It is not a runtime check and not a server check.\n",
        "## 1. Entry types\n",
        "All saves go through `DocumentService.save` (`src/stockflow/services/ops/service.py`), which queues the RPC "
        "`sf_save_document`. Every type also writes its `document` row (done by `sf_save_document`).\n",
        "| Entry type | Menu key | Local rules | Server function | Tables the server function inserts into |",
        "|---|---|---|---|---|",
    ]
    chosen = {k: v for k, v in TYPES.items() if v.menu.partition(".")[0] in MODULES}
    for name, kind in sorted(chosen.items(), key=lambda item: item[1].menu):
        where = f"`{rel(inspect.getsourcefile(type(kind)))}:{inspect.getsourcelines(type(kind))[1]}`"
        key = "opening" if name.startswith("opening_") else name  # one server function for every opening type
        if key in server:
            file, line, body = server[key]
            tables = inserts_of(body, functions, {f"doc_{key}"})
            function = f"`private.doc_{key}` `{file}:{line}`"
            inserts = ", ".join(
                f"`{t}`" + (f" (via `{'`, `'.join(sorted(v - {''}))}`)" if v - {""} else "")
                for t, v in sorted(tables.items())
            ) or "none: stores only the `document` row"
        else:
            function, inserts = NV, NV
        out.append(f"| `{name}` | `{kind.menu}` | {where} | {function} | {inserts} |")

    out += ["\n## 2. Form field to stored value\n",
            "A header field is stored in `document.data` under the same key only if the service writes that key. "
            "\"Confirmed\" means the key appears in the service's source file.\n",
            "| Entry type | Field label | Key | Storage | Local view columns that read it | Status |", "|---|---|---|---|---|---|"]  # fmt: skip
    for name, kind in sorted(chosen.items(), key=lambda item: item[1].menu):
        spec = SPECS.get(name)
        if spec is None:
            continue
        source = Path(inspect.getsourcefile(type(kind))).read_text(encoding="utf-8")
        for field, line in [(f, False) for f in spec.fields] + [(c, True) for c in spec.columns]:
            label = getattr(field, "label", None) or getattr(field, "title", field.name)
            ok = f'"{field.name}"' in source
            status = "Confirmed from source" if ok else NV
            columns = ", ".join(f"`{c}`" for c in views.get((name, field.name), [])) or "-"
            place = f"`document.data` line key `{field.name}`" if line else f"`document.data['{field.name}']`"
            if line and (name, field.name) in TRACED:
                columns, status = TRACED[name, field.name], RUNTIME
            out.append(f"| `{name}` | {label}{' (line)' if line else ''} | `{field.name}` | {place} | {columns} | {status} |")

    out += traced_section()

    keys = sorted(set(re.findall(r"payload\s*->>?\s*'(\w+)'", functions.get("sf_save_document", ""))))
    out += ["\n## 3a. Save, Cancel and the API call\n",
            "Save button: `DocumentPage` handler (section 3) calls `DocumentService.save`, which writes the local rows and "
            "one `outbox` row in one transaction. Cancel calls `DocumentService.cancel`. The sync worker later calls the "
            "RPC `sf_save_document(payload)`, which runs `private.doc_<type>`. There is no REST endpoint of our own.\n",
            "Payload keys read by `sf_save_document`: " + ", ".join(f"`{k}`" for k in keys) + "."]  # fmt: skip

    out += ["\n## 3. Button to handler\n",
            "Every `clicked.connect` in `src/stockflow/ui`. A label that looks like a variable name is set elsewhere.\n",
            "| Source | Class | Button | Handler |", "|---|---|---|---|"]  # fmt: skip
    for where, owner, label, handler in buttons():
        cell = handler.replace("|", "\\|")
        out.append(f"| `{where}` | {owner or '-'} | {label} | `{cell}` |")

    out += [
        "\n## 4. Still missing (Needs Verification)\n",
        "- Server tables are found by following `private.*` calls; a call inside a condition is listed even if a given entry never runs it.",
        "- Calculated summary rows are not mapped. A dash under view columns means no local view reads that key.",
        "- Master screens, reports and admin screens have no field mapping here.",
        "- Buttons connected by other means than `clicked.connect` (menu actions, shortcuts) are not listed.",
        "- No mapping here was proved by running it against the server.",
        "- Only the line fields of section 2a were checked at runtime. All other rows are source-only.",
    ]
    (ROOT / "docs" / "manual" / "Technical_Mapping.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    missing = [line for line in out if line.startswith("| `") and NV in line]
    print(len(chosen), "entry types;", len(buttons()), "buttons;", len(missing), "rows with Needs Verification")


if __name__ == "__main__":
    main()
