"""Build the two software manuals from the running app and the code, so nothing is written from memory.

    STOCKFLOW_DEV_ROLE=owner uv run python tools/gen_docs.py

Writes docs/manual/Complete_Software_Documentation_{English,Hinglish}.md and screenshots/. Screens are opened on an
empty throw-away database. What cannot be read from the app or code is printed as "Needs Verification".
"""

from __future__ import annotations

import os  # noqa: E402
import re
import sys  # noqa: E402
import tempfile
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QTabWidget, QToolButton, QWidget

if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    os.environ.pop("QT_QPA_PLATFORM", None)

app = QApplication.instance() or QApplication([])

from stockflow import __version__, branding  # noqa: E402
from stockflow.app import dev_session  # noqa: E402
from stockflow.domain import features, permissions  # noqa: E402
from stockflow.domain.field_help import DEFAULTS  # noqa: E402
from stockflow.domain.fields import FIELDS  # noqa: E402
from stockflow.domain.menu import MENU  # noqa: E402
from stockflow.infrastructure.db.connection import connect, transaction  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402
from stockflow.services import masters  # noqa: E402
from stockflow.ui import responsive, theme  # noqa: E402
from stockflow.ui.main_window import MainWindow  # noqa: E402
from stockflow.ui.pages.operations import SPECS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "manual"
SHOTS = OUT / "screenshots"
# the day the text was last checked against the application; a rebuild is not a check, so never "today"
LAST_VERIFIED = "27-12-2026"
CHAPTERS = OUT / "chapters"  # hand-written, one file per screen and language: <menu key>.<en|hi>.md
NV = "Needs Verification"
# Hinglish for the app's English field help, one "English<TAB>Hinglish" line each
HINGLISH = dict(
    line.split("\t", 1) for line in (ROOT / "tools" / "docs_hinglish.tsv").read_text(encoding="utf-8").splitlines()
)

# Buttons whose behaviour was read in the code (ui/pages/document_page.py, master_page.py, list_view.py, line_grid.py).
# text: (English, Hinglish, changes data)
BUTTONS = {
    "Save": ("Checks the form, then saves the entry. A warning may ask 'Save anyway?'. On failure the message under "
             "the form says why and nothing is saved.",
             "Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke "
             "neeche wajah likhi aati hai aur kuch save nahi hota.", "Creates or changes"),
    "New": ("Clears the form for a new entry. Unsaved typing is lost.",
            "Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai.", "No"),
    "Cancel entry": ("Cancels the saved entry: its effects are reversed and it stays in history. A reason is needed.",
                     "Saved entry cancel karta hai: uska asar ulta (reverse) hota hai, record history mein rehta hai. "
                     "Reason dena zaroori hai.", "Reverses (never deletes)"),
    "Deactivate": ("Marks the selected master record inactive (or active again). Nothing is deleted.",
                   "Selected master record ko inactive (ya dobara active) karta hai. Kuch delete nahi hota.", "Changes"),
    "Add line": ("Adds one empty line to the entry grid. Totals under the grid follow the lines.",
                 "Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain.",
                 "Only on Save"),
    "Remove line": ("Removes the selected line from the form.", "Selected line form se hata deta hai.", "Only on Save"),
    "Columns": ("Chooses which list columns are shown. The choice is not remembered after restart.",
                "List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta.", "No"),
    "Excel": ("Exports the list to an .xlsx file.", "List ko .xlsx file mein export karta hai.", "No"),
    "PDF": ("Exports the list to a PDF file.", "List ko PDF file mein export karta hai.", "No"),
    "Print": ("Prints the list.", "List print karta hai.", "No"),
    "View signed copy": ('Opens the uploaded signed invoice.',
        'Upload ki hui signed invoice kholta hai.', "No"),
    "Attach signed copy": ('Attaches the photo or scan of the signed invoice and submits it.',
        'Signed invoice ki photo ya scan lagata aur submit karta hai.', "Changes"),
    "Cancel invoice": ('Cancels a payment invoice that is not paid. A reason is needed.',
        'Ada na hui invoice cancel karta hai. Reason zaroori hai.', "Changes"),
    "Approve signed invoice": ('Approves after the signed copy was opened (Owner Signature).',
        'Signed copy dekhne ke baad approve (Owner Signature).', "Changes"),
    "Approve Payment": ('Approves without a signed paper (Direct Digital Approval), after a confirmation.',
        'Bina signed kaghaz approve (Direct Digital Approval), confirm ke baad.', "Changes"),
    "Request new copy": ('Sends the invoice back for a clearer signed copy. A reason is needed.',
        'Saaf signed copy ke liye wapas bhejta hai. Reason zaroori hai.', "Changes"),
    "Edit": ('Changes the selected invoice before it is printed or decided.',
        'Print ya faisle se pehle chuni hui invoice badalta hai.', "Changes"),
    "Reject": ('Refuses the request. A reason is needed.',
        'Request na-manzoor karta hai. Reason zaroori hai.', "Changes"),
}  # fmt: skip

# Words used by the two files: (English, Hinglish)
WORDS = {
    "title": ("Complete Software Documentation", "Mukammal Software Documentation"),
    "toc": ("Table of Contents", "Fehrist (Table of Contents)"),
    "overview": ("Software Overview", "Software ka Taaruf"),
    "overview_text": (
        "StockFlow is a desktop ERP for a power-loom weaving factory. It works offline: each entry is saved on the PC "
        "first and uploaded later.",
        "StockFlow power-loom weaving factory ka desktop ERP hai. Yeh offline bhi chalta hai: har entry pehle PC par "
        "save hoti hai aur baad mein upload hoti hai."),
    "status": ("Verification status", "Verification status"),
    "status_text": (
        "Verified = read from the running app or code. Inferred = concluded from code structure, not exercised. "
        "Needs Verification = not established. No module is 'Fully Verified' yet.",
        "Verified = chalti app ya code se parha gaya. Inferred = code ke structure se andaza, chala kar check nahi "
        "kiya. Needs Verification = abhi pakka nahi. Koi module abhi 'Fully Verified' nahi hai."),
    "nav": ("Navigation path", "Kahan se kholen (Navigation path)"),
    "screen": ("Screen", "Screen"),
    "buttons": ("Buttons and actions", "Buttons aur actions"),
    "fields": ("Fields", "Fields"),
    "none": ("No screenshot control found.", "Is screen par koi control nahi mila."),
    "purpose": ("Purpose", "Maqsad"),
    "type": ("Input type", "Input type"),
    "source": ("Source", "Source"),
    "required": ("Required", "Zaroori?"),
    "default": ("Default", "Default"),
    "editable": ("Editable", "Editable"),
    "options": ("Options", "Options"),
    "formula": ("Formula", "Formula"),
    "used": ("Used in", "Kahan use hota hai"),
    "db": ("Database mapping", "Database mapping"),
    "action": ("Action", "Action"),
    "what": ("What it does", "Kya karta hai"),
    "data": ("Changes data", "Data badalta hai"),
}  # fmt: skip


def cell(value: object) -> str:
    return str(value if value not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def table(head: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def settle() -> None:
    for _ in range(8):
        app.processEvents()


def annotate(window: QWidget, page: QWidget, path: Path) -> list[tuple[int, str]]:
    """Screenshot with a numbered marker on every visible button and form field of the page."""
    targets: list[tuple[QWidget, str]] = []
    for button in page.findChildren(QAbstractButton):
        text = button.text().replace("&", "").strip()
        if button.isVisibleTo(window) and text and text != "ⓘ" and not isinstance(button, QToolButton):
            targets.append((button, text))
    form = getattr(page, "form", None)
    if form is not None:
        for name in form.values():
            field = form.field(name)
            if field.isVisibleTo(window):
                targets.append((field, name))
    picture = window.grab()
    painter = QPainter(picture)
    painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
    legend: list[tuple[int, str]] = []
    for widget, name in targets:
        at = widget.mapTo(window, QPoint(0, 0))
        if not window.rect().contains(at):
            continue  # scrolled out of view: listed in the field table, not on the picture
        number = len(legend) + 1
        spot = QRect(max(at.x() - 9, 0), max(at.y() - 9, 0), 18, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#D00000"))
        painter.drawEllipse(spot)
        painter.setPen(QColor("white"))
        painter.drawText(spot, Qt.AlignmentFlag.AlignCenter, str(number))
        legend.append((number, name))
    painter.end()
    picture.save(str(path))
    return legend


def screens(page: QWidget) -> list[tuple[str, QWidget, QTabWidget | None, int]]:
    """A page, or one entry per tab of it."""
    tabs = page if isinstance(page, QTabWidget) else page.findChild(QTabWidget)
    if tabs is None or not tabs.count():
        return [("", page, None, 0)]
    return [(tabs.tabText(i), tabs.widget(i), tabs, i) for i in range(tabs.count())]


def screen_info(page: QWidget) -> dict:
    spec, master = getattr(page, "spec", None), getattr(page, "master", None)
    info: dict = {"prefix": "", "kinds": {}, "options": {}, "lines": [], "doc": "", "entity": ""}
    if spec is not None:
        info["prefix"] = info["doc"] = spec.doc_type
        info["kinds"] = {f.name: (f.kind, f.source) for f in spec.fields}
        info["lines"] = [c.name for c in spec.columns]
    elif master is not None:
        info["prefix"] = info["entity"] = master.entity
        info["kinds"] = {f.name: (f.kind, f.ref) for f in master.fields}
    form = getattr(page, "form", None)
    if form is not None:
        for name in form.values():
            editor = getattr(form.field(name), "editor", None)
            if isinstance(editor, QComboBox):
                info["options"][name] = [editor.itemText(i) for i in range(editor.count()) if editor.itemText(i)]
    return info


def field_rows(prefix: str, info: dict, columns: dict[str, set[str]], lang: int) -> list[str]:
    out = []
    for key, definition in FIELDS.items():
        screen, _, name = key.partition(".")
        if screen != prefix:
            continue
        help_ = DEFAULTS.get(key)
        kind, source = info.get("kinds", {}).get(name, ("", ""))
        kind_of = help_.type if help_ else ""
        if definition.system:
            origin = ("System-generated", "System khud banata hai")[lang]
        elif kind_of == "Calc":
            origin = ("Calculated", "Calculate hota hai")[lang]
        elif kind_of == "Input":
            origin = ("Manual", "Haath se")[lang]
        else:
            origin = NV
        if info.get("entity") and name in columns.get(info["entity"], set()):
            mapping = f"`{info['entity']}.{name}`"
        elif info.get("doc") and name in info.get("kinds", {}):
            mapping = f"`document.data['{name}']`, doc_type `{info['doc']}` (Inferred)"
        elif info.get("doc") and name in info.get("lines", []):
            mapping = f"`document.data` lines `{name}` (Inferred)"
        else:
            mapping = NV
        options = info.get("options", {}).get(name)
        text = (lambda v: v) if lang == 0 else (lambda v: HINGLISH.get(v, v))
        rows = [
            [WORDS["purpose"][lang], text(help_.english) if help_ else NV],
            [WORDS["type"][lang], kind or kind_of or NV],
            [WORDS["source"][lang], origin + (f" (list: {source})" if source else "")],
            [WORDS["required"][lang], ("Yes" if definition.required else "No") if info.get("kinds") else NV],
            [WORDS["default"][lang], definition.default or "—"],
            [WORDS["editable"][lang], "No" if definition.system or kind_of == "Calc" else NV],
            [WORDS["options"][lang], ", ".join(options) if options else ("—" if info.get("kinds") else NV)],
            [WORDS["formula"][lang], text(help_.formula) if help_ else "—"],
            [WORDS["used"][lang], text(help_.used_in) if help_ else NV],
            [WORDS["db"][lang], mapping],
        ]
        out.append(f"##### `{key}`\n")
        if lang == 1 and help_:
            out.append(f"Urdu help (app se): {help_.urdu}\n")
        out.append(table(["", ""], rows))
    return out


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    theme.apply(app, branding.load().colors)
    fitter = responsive.FitToScreen(app)
    app.installEventFilter(fitter)
    session = dev_session()
    if session is None:
        raise SystemExit("set STOCKFLOW_DEV_ROLE=owner")
    conn = connect(Path(tempfile.mkdtemp()) / "docs.db")
    migrate(conn)
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    columns = {t: {r[1] for r in conn.execute(f"PRAGMA table_info({t})")} for t in names}
    with transaction(conn):  # off by default: switched on so the manual can show its two screens
        conn.execute(
            "INSERT INTO feature_switch (key, enabled, version, updated_at) "
            "VALUES ('payment_authorization', 1, 1, 'docs')"
        )
    window = MainWindow(conn, session)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    window.setWindowState(Qt.WindowState.WindowNoState)
    window.resize(1366, 850)

    captured = []  # (module label, sub label, sub key, [(tab, info, picture, legend, buttons)])
    for module in MENU:
        for sub in module.subs or (module,):
            if sub.key not in window._items:
                captured.append((module.label, sub.label, sub.key, []))
                continue
            window.open_page(sub.key)
            settle()
            views = []
            for n, (tab, page, tabs, index) in enumerate(screens(window.pages.currentWidget())):
                if tabs is not None:
                    tabs.setCurrentIndex(index)
                    settle()
                picture = f"{sub.key.replace('.', '_')}_{n}.png"
                legend = annotate(window, page, SHOTS / picture)
                buttons = sorted(
                    {b.text().replace("&", "").strip() for b in page.findChildren(QAbstractButton)
                     if not isinstance(b, QToolButton) and b.text().strip() and b.isVisibleTo(window)}
                )  # fmt: skip
                views.append((tab, screen_info(page), picture, legend, buttons))
            captured.append((module.label, sub.label, sub.key, views))

    prefixes = sorted({k.partition(".")[0] for k in FIELDS})
    for lang, language in enumerate(("English", "Hinglish")):
        text = document(lang, captured, columns, prefixes, conn)
        (OUT / f"Complete_Software_Documentation_{language}.md").write_text(text, encoding="utf-8", newline="\n")
    print(len(captured), "screens;", len(list(SHOTS.glob("*.png"))), "screenshots;", len(FIELDS), "fields")


def document(lang: int, captured: list, columns: dict, prefixes: list[str], conn) -> str:
    def w(key: str) -> str:
        return WORDS[key][lang]

    hand = (ROOT / "docs" / "manual" / f"_handwritten_{('en', 'hi')[lang]}.md").read_text(encoding="utf-8")
    out = [
        f"# StockFlow — {w('title')}\n",
        f"**{branding.current.company_name}** · Version {__version__} · Last Verified Date {LAST_VERIFIED}\n",
        f"## {w('toc')}\n",
    ]
    chapters = list(dict.fromkeys(module for module, *_ in captured))
    out += [f"{n}. {name}" for n, name in enumerate(chapters, 3)]
    out += [f"\n## 1. {w('overview')}\n", w("overview_text") + "\n",
            f"## 2. {w('status')}\n", w("status_text") + "\n"]  # fmt: skip
    used: set[str] = set()
    previous, number, sub_number = "", 2, 0
    for module, label, key, views in captured:
        if module != previous:
            number, sub_number, previous = number + 1, 0, module
            out.append(f"\n## {number}. {module}\n")
            intro = CHAPTERS / f"module_{key.partition('.')[0]}.{('en', 'hi')[lang]}.md"
            if intro.is_file():
                out.append(intro.read_text(encoding="utf-8"))
        sub_number += 1
        out.append(f"### {number}.{sub_number} {label}\n")
        chapter = CHAPTERS / f"{key}.{('en', 'hi')[lang]}.md"
        state = "In Progress" if chapter.is_file() else "Technical Verification Pending"
        out.append(f"**{w('nav')}:** {module} → {label} · **Status:** {state}\n")
        if chapter.is_file():
            out.append(chapter.read_text(encoding="utf-8"))
        if not views:
            out.append(f"{NV}: not in the menu with default switches.\n")
        for tab, info, picture, legend, buttons in views:
            if tab:
                out.append(f"#### Tab: {tab}\n")
            out.append(f"![{label} {tab}](screenshots/{picture})\n")
            if legend:
                out.append(table(["No", w("screen")], [[n, name] for n, name in legend]))
            if buttons:
                rows = [[b, *((BUTTONS[b][lang], BUTTONS[b][2]) if b in BUTTONS else (NV, NV))] for b in buttons]
                out.append(f"#### {w('buttons')}\n")
                out.append(table([w("action"), w("what"), w("data")], rows))
            prefix = info["prefix"] or key.partition(".")[2]
            if prefix in prefixes and prefix not in used:
                used.add(prefix)
                out.append(f"#### {w('fields')}\n")
                out += field_rows(prefix, info, columns, lang)
    out.append(f"\n## A. {w('fields')}: other screens, views and reports\n")
    for prefix in prefixes:
        if prefix in used:
            continue
        master = next((m for m in masters.MASTERS.values() if m.entity == prefix), None)
        spec = next((s for s in SPECS.values() if s.doc_type == prefix), None)
        info: dict = {}
        if master:
            info = {"entity": prefix, "kinds": {f.name: (f.kind, f.ref) for f in master.fields}}
        elif spec:
            info = {"doc": prefix, "kinds": {f.name: (f.kind, f.source) for f in spec.fields},
                    "lines": [c.name for c in spec.columns]}  # fmt: skip
        out.append(f"#### {prefix}\n")
        out += field_rows(prefix, info, columns, lang)

    out.append("\n## B. Roles and Permissions\n")
    rows = []
    for role in permissions.ROLES:
        granted = permissions.builtin(role)
        for row in permissions.TABLE:
            for key in row.keys:
                allowed = ", ".join(a for a in permissions.ACTIONS if granted.can(key, a))
                rows.append([role, key, allowed or "none"])
    out.append(table(["Role", "Key", "Actions"], rows))
    out.append("\n## C. Feature switches\n")
    out.append(table(["Switch", "Name", "Description", "When off"],
                     [[k, s.name, s.description, s.off_behaviour] for k, s in features.SWITCHES.items()]))  # fmt: skip
    out.append("\n## D. Database (local SQLite)\n")
    for name, cols in columns.items():
        info_rows = conn.execute(f"PRAGMA table_info({name})").fetchall()
        links = {r[3]: f"{r[2]}.{r[4]}" for r in conn.execute(f"PRAGMA foreign_key_list({name})")}
        out.append(f"### {name}\n")
        out.append(table(["Column", "Type", "Not null", "Primary Key", "Foreign Key"],
                         [[r[1], r[2], "yes" if r[3] else "", "yes" if r[5] else "", links.get(r[1], "")]
                          for r in info_rows]))  # fmt: skip
    out.append("\n## E. API (server functions)\n")
    functions: dict[str, str] = {}
    for path in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
        for match in re.finditer(
            r"(?im)^create (?:or replace )?function\s+public\.(\w+)\s*\(([^)]*)\)", path.read_text(encoding="utf-8")
        ):
            functions[match[1]] = f"{' '.join(match[2].split())} — `{path.name}`"
    out.append(table(["Function", "Parameters — latest migration"], [[f, d] for f, d in sorted(functions.items())]))
    out.append(hand)
    return "\n".join(out)


if __name__ == "__main__":
    main()
