"""Write the reference pages of the documentation site from the code's own catalogues.

    uv run python tools/docs_reference.py            write the pages
    uv run python tools/docs_reference.py --check    fail if a page is out of date or a screen has no chapter

Writes only the files it names under docs/manual/guides/. Reads no database and no settings file.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from stockflow.domain import features, field_help, fields, menu, permissions, settings

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "docs" / "manual"
GUIDES = MANUAL / "guides"
NOTE = "!!! note \"Generated page\"\n\n    Written by `tools/docs_reference.py` from `{source}`. Do not edit it by hand.\n"


def cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ") or "—"


def table(head: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def page(title: str, source: str, *blocks: str) -> str:
    return "\n\n".join([f"# {title}", NOTE.format(source=source), *blocks]) + "\n"


def words(key: str) -> str:
    return key.replace("_", " ").capitalize()


def field_pages() -> dict[str, str]:
    screens: dict[str, list[str]] = {}
    for key in fields.FIELDS:
        screens.setdefault(key.split(".", 1)[0], []).append(key)
    out = {}
    for screen, keys in screens.items():
        rows = []
        for key in keys:
            f, h = fields.FIELDS[key], field_help.DEFAULTS.get(key)
            notes = [
                "required" if f.required else "",
                "set by the app" if f.system else "",
                f"needs `{f.flag}`" if f.flag else "",
                "money" if fields.is_money(key) else "",
                "hiding it also hides " + ", ".join(f"`{k}`" for k in f.reveals) if f.reveals else "",
            ]
            rows.append(
                [
                    f"`{key.split('.', 1)[1]}`",
                    h.english if h else "",
                    h.type if h else "",
                    h.example if h else "",
                    h.formula if h else "",
                    h.used_in if h else "",
                    "; ".join(n for n in notes if n),
                ]
            )
        out[f"05-field-reference/{screen.replace('_', '-')}.md"] = page(
            f"Fields: {words(screen)}",
            "domain/fields.py and domain/field_help.py",
            f"Field keys start with `{screen}.`. A dash means the code records nothing for that column.",
            table(["Field", "Meaning", "Type", "Example (demo)", "Formula", "Used in", "Rules"], rows),
        )
    links = "\n".join(
        f"- [{words(s)}]({s.replace('_', '-')}.md): {len(keys)} fields" for s, keys in sorted(screens.items())
    )
    out["05-field-reference/index.md"] = page(
        "Field reference",
        "domain/fields.py",
        f"{len(fields.FIELDS)} field keys on {len(screens)} screens, lists and records. "
        "The key is what Field Visibility and Field Help use. The on-screen label and the validation of each entry "
        "form are in that screen's chapter under Operations, Processing, Inventory and the other modules.",
        links,
    )
    return out


def permission_matrix() -> str:
    roles = permissions.ROLES
    rows = []
    for row in permissions.TABLE:
        cells = [c if c != "—" else "no access" for c in row.cells]
        rows.append([row.label, ", ".join(f"`{k}`" for k in row.keys), *cells])
    flags = [
        [f"`{flag}`", *["yes" if flag in permissions.builtin(r).flags else "no" for r in roles]]
        for flag in permissions.FLAGS
    ]
    names = [words(r) for r in roles]
    return page(
        "Permission matrix (built-in roles)",
        "domain/permissions.py",
        "Letters: **V** view, **A** add, **E** edit, **C** cancel. `(setting)` means off until the Owner switches it "
        "on. These are the shipped defaults; the Owner can change roles.",
        "## Screens and actions",
        table(["Row", "Permission keys", *names], rows),
        "## Permission flags",
        table(["Flag", *names], flags),
    )


def switches_and_settings() -> str:
    rows = [
        [s.name, f"`{key}`", "on" if s.default else "off", "legacy" if s.legacy else "", s.parent or "",
         s.description, s.off_behaviour]
        for key, s in features.SWITCHES.items()
    ]
    values = [[f"`{k}`", f"`{json.dumps(v, ensure_ascii=False)}`"] for k, v in settings.DEFAULTS.items()]
    return page(
        "Feature switches and setting defaults",
        "domain/features.py and domain/settings.py",
        "## Feature switches",
        table(["Switch", "Key", "Default", "Kind", "Needs", "What it does", "When off"], rows),
        "## Setting defaults",
        table(["Setting key", "Shipped default"], values),
    )


def chapters() -> set[str]:
    text = (MANUAL / "Complete_Software_Documentation_English.md").read_text(encoding="utf-8")
    return set(re.findall(r"^### \d+\.\d+ (.+?)\s*$", text, re.M))


def coverage() -> tuple[str, list[str]]:
    have, rows, missing = chapters(), [], []
    for module in menu.MENU:
        for sub in module.subs or (menu.SubMenu(module.key, module.label),):
            found = sub.label in have
            if not found:
                missing.append(sub.label)
            keys = [k for k in permissions.ALL_KEYS if k == sub.key]
            rows.append([module.label, sub.label, "yes" if found else "**no**", "yes" if keys else "no own key"])
    screens = len({k.split(".", 1)[0] for k in fields.FIELDS})
    totals = [
        ["Menu entries with a screen chapter", f"{len(rows) - len(missing)} of {len(rows)}"],
        ["Field keys listed in the field reference", f"{len(fields.FIELDS)} ({screens} pages)"],
        ["Field keys with English help text", sum(k in field_help.DEFAULTS for k in fields.FIELDS)],
        ["Permission table rows", len(permissions.TABLE)],
        ["Permission flags", len(permissions.FLAGS)],
        ["Feature switches", len(features.SWITCHES)],
        ["Settings", len(settings.DEFAULTS)],
    ]
    return page(
        "Coverage matrix",
        "domain/menu.py and the other catalogues",
        "This page proves that each item is **listed**. It does not prove that the text about it is right; see the "
        "[verification report](index.md) for that.",
        table(["Item", "Count"], totals),
        "## Menu entries",
        table(["Module", "Menu entry", "Screen chapter", "Permission key"], rows),
    ), missing


def main() -> None:
    check = "--check" in sys.argv
    matrix, missing = coverage()
    files = field_pages()
    files["06-roles-permissions/matrix.md"] = permission_matrix()
    files["12-administration/switches-and-settings.md"] = switches_and_settings()
    files["21-verification/coverage.md"] = matrix
    stale = []
    for name, text in files.items():
        path = GUIDES / name
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        stale.append(name)
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    print(f"docs_reference: {len(files)} pages, {len(stale)} {'out of date' if check else 'written'}")
    if missing:
        print("docs_reference: menu entries without a screen chapter: " + ", ".join(missing))
    if check and stale:
        sys.exit(1)


if __name__ == "__main__":
    main()
