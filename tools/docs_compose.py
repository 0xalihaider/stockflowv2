"""Restructure the 12-section chapters into the 16-section standard.

    uv run python tools/docs_compose.py <old chapters dir> <additions dir>

Every old section body is moved verbatim. New text comes from <additions dir>/<menu key>.<en|hi>.add (blocks that
start with a line "=== N"). The mapping tables of sections 8 and 9 are copied from Technical_Mapping.md.
A chapter without an additions file is left alone.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docs_support import defects

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = ROOT / "docs" / "manual" / "chapters"
MAPPING = ROOT / "docs" / "manual" / "Technical_Mapping.md"

TITLES = (
    ("Business Purpose", "Business Purpose (maqsad)"),
    ("UI Overview", "UI Overview (screen ka taaruf)"),
    ("Field-by-Field Explanation", "Field-by-Field Explanation (har field)"),
    ("Buttons and Actions", "Buttons and Actions (buttons aur kaam)"),
    ("Step-by-Step Workflow", "Step-by-Step Workflow (qadam ba qadam)"),
    ("Business Logic", "Business Logic (kaam ke rules)"),
    ("Calculations and Validations", "Calculations and Validations (hisaab aur checks)"),
    ("Data Flow", "Data Flow (data kahan jata hai)"),
    ("Technical Mapping", "Technical Mapping (code se taluq)"),
    ("Module Dependencies", "Module Dependencies (doosre modules se taluq)"),
    ("Error Handling", "Error Handling (errors)"),
    ("Edge Cases", "Edge Cases (khaas halaat)"),
    ("Testing Scenarios", "Testing Scenarios (test ke tareeqe)"),
    ("Known Issues", "Known Issues (maloom masail)"),
    ("Change-Impact Analysis", "Change-Impact Analysis (badlao ka asar)"),
    ("Verification Status", "Verification Status (kya verify hua)"),
)
# old section number -> new section number ("D" is the duplicate-invoice subsection of Bora Entry)
OPERATIONS = {1: 1, 2: 2, 3: 3, 5: 4, 4: 5, 6: 6, 7: 9, 8: 10, 9: 11, "D": 14, 11: 13, 10: 15, 12: 16}
INVENTORY = {1: 1, 2: 2, 4: 3, 5: 4, 3: 5, 6: 6, 9: 9, 7: 10, 8: 11, 10: 13, 11: 14, 12: 16}
TYPES = {
    "operations.bora_entry": ["bora_entry"],
    "operations.purchase_return": ["yarn_return"],
    "operations.sizing_input": ["sizing_input"],
    "operations.sizing_output": ["sizing_output"],
    "operations.direct_beam_receipt": ["direct_beam"],
    "operations.beam_loading": ["beam_loading", "beam_transfer", "bana_issue", "beam_finish"],
    "operations.daily_production": ["production"],
    "operations.doffing": ["doffing"],
    "operations.loom_status": ["loom_state"],
    "operations.job_work_orders": ["job_order", "client_yarn_return"],
    "processing.process_issue": ["process_issue"],
    "processing.process_receipt": ["process_receipt"],
    "processing.inhouse_packing": ["inhouse_packing"],
    "processing.unpack": ["unpack"],
    "inventory.waste": ["waste_disposal"],
    "inventory.than_tools": ["than_tool"],
    "inventory.yarn_use_change": ["use_change"],
    "inventory.stock_adjustment": ["stock_adjustment"],
    "inventory.opening_stock": ["opening_yarn", "opening_beams", "opening_than", "opening_lot", "opening_waste"],
}


def mapping_rows(part: str) -> list[list[str]]:
    text = MAPPING.read_text(encoding="utf-8")
    body = text.split(f"\n## {part}. ", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in body.splitlines() if r.startswith("| ") and not r.startswith("|---")]
    return [[c.strip() for c in re.split(r"(?<!\\)\|", r)[1:-1]] for r in rows[1:]]


def table(head: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(out + ["| " + " | ".join(r) + " |" for r in rows])


def data_flow(key: str, lang: int) -> str:
    types = TYPES.get(key)
    if not types:
        return ""
    steps = (
        "Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and "
        "calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC "
        "`sf_save_document` → `private.doc_<type>` checks everything again on the server.",
        "Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur "
        "hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC "
        "`sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.",
    )[lang]
    head = (
        ["Entry type", "Server function", "Server tables written"],
        ["Entry type", "Server function", "Server par likhi jane wali tables"],
    )[lang]
    rows = [[r[0], r[3], r[4]] for r in mapping_rows("1") if r[0].strip("`") in types]
    return f"{steps}\n\n{table(head, rows)}"


def field_mapping(key: str, lang: int) -> str:
    types = TYPES.get(key)
    if not types:
        return ""
    head = (
        ["Entry type", "Screen field", "Stored key", "Local view columns", "Status"],
        ["Entry type", "Screen field", "Save hone wali key", "Local view columns", "Status"],
    )[lang]
    rows = [[r[0], r[1], r[2], r[4], r[5]] for r in mapping_rows("2") if r[0].strip("`") in types]
    if not rows:
        return ("No form specification of this kind: field mapping is Needs Verification.",
                "Is qism ki form specification nahi: field mapping Needs Verification hai.")[lang]  # fmt: skip
    lead = ("**Field to stored value** (generated from source; a dash means no local view reads the key):",
            "**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi "
            "parhta):")[lang]  # fmt: skip
    if any("runtime-confirmed" in r[4] for r in rows):
        lead = ("Full path from screen cell to table for the line fields: `Technical_Mapping.md` section 2a.",
                "Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.")[lang] + "\n\n" + lead  # fmt: skip  # noqa: E501
    return f"{lead}\n\n{table(head, rows)}"


# The older chapters say this where a later check found a defect: replaced in every chapter that has a defect note.
CLEAN = ("No defect was found. ", "Koi defect nahi mila. ")
PROMPT = "![Cancel entry reason prompt](screenshots/unpack_cancel_prompt.png)"


def notes(key: str, lang: int) -> dict[int, str]:
    """Extra text by section number (never by heading text, which differs between the languages)."""
    out = {14: "\n\n".join(defects.note(code, key, lang) for code, where in defects.ENTRIES if where == key)}
    if key == "processing.unpack":
        out[4] = PROMPT
    return out

# Hinglish prose that the older chapters or the mapping tables left in English.
HI_FIXES = {
    "none: stores only the `document` row": "koi nahi: sirf `document` row save hoti hai",
    "Cancel entry, list tools [U].": "Cancel entry, aur list ke tools [U].",
    "ends, length, weight, count.": "ends, length, weight, count likhein.",
    "UI and local DB: runtime-confirmed. Server: source only, not run": "UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi",  # noqa: E501
    "`document.data` only; calculated, not typed": "sirf `document.data`; calculate hota hai, type nahi hota",
    "calculated, not typed": "calculate hota hai, type nahi hota",
    "(LS-0001). 5. Theek": "(LS-0001).\n5. Theek",
    "`document.data` only; sets `worker_line.quantity` and `amount`": "sirf `document.data`; `worker_line.quantity` aur `amount` tay karta hai",  # noqa: E501
}

# The older "needs verification" lists have no lead-in saying what the list is.
UNCHECKED = (
    "**Needs Verification [NV]. Not yet checked:**",
    "**Needs Verification [NV]. Abhi check nahi hua:**",
)


def split_old(text: str) -> dict:
    parts: dict = {}
    current = None
    # cross references in the old text follow the new numbering (only Inventory chapters have any)
    text = re.sub(r"\b([Ss]ection) (3|11)\b", lambda m: f"{m[1]} {'5' if m[2] == '3' else '14'}", text)
    for line in text.split("\n"):
        if made := re.match(r"^#### (\d+)\. ", line):
            current = int(made.group(1))
            parts[current] = []
        elif line.startswith("##### ") and "invoice" in line.lower():
            current = "D"
            parts[current] = [line]
        else:
            parts.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip("\n") for k, v in parts.items()}


def additions(path: Path) -> dict[int, str]:
    parts: dict[int, list[str]] = {}
    current = 0
    for line in path.read_text(encoding="utf-8").split("\n"):
        if made := re.match(r"^=== (\d+)\s*$", line):
            current = int(made.group(1))
            parts[current] = []
        elif current:
            parts[current].append(line)
    return {k: "\n".join(v).strip("\n") for k, v in parts.items()}


def main() -> None:
    old_dir, add_dir = Path(sys.argv[1]), Path(sys.argv[2])
    texts, used = {}, set()
    for add_path in sorted(add_dir.glob("*.add")):
        key, lang_code = add_path.stem.rsplit(".", 1)
        lang = 0 if lang_code == "en" else 1
        old = split_old((old_dir / f"{key}.{lang_code}.md").read_text(encoding="utf-8"))
        order = INVENTORY if key.startswith("inventory.") else OPERATIONS
        extra = additions(add_path)
        late = notes(key, lang)
        used.add(key)
        out = []
        for number in range(1, 17):
            blocks = [old[o] for o, n in order.items() if n == number and old.get(o)]
            if number == 16 and blocks and not blocks[0].startswith(("Needs", "Not ", "**Needs")):
                gap = "\n\n" if blocks[0].startswith(("-", "|", "#")) else " "
                blocks[0] = UNCHECKED[lang] + gap + blocks[0]
            if number == 8:
                blocks.append(data_flow(key, lang))
            if number == 9:
                blocks.append(field_mapping(key, lang))
            blocks.append(extra.get(number, ""))
            blocks.append(late.get(number, ""))
            body = "\n\n".join(b for b in blocks if b)
            if not body:
                raise SystemExit(f"{add_path.name}: section {number} is empty")
            out.append(f"#### {number}. {TITLES[number - 1][lang]}\n{body}\n")
        if old.get(None):
            out.insert(0, old[None] + "\n")
        text = "\n".join(out)
        codes = sorted({code for code, where in defects.ENTRIES if where == key})
        if codes:
            found = f"Defect {codes[0]} below was found later. ", f"Neeche defect {codes[0]} baad mein mila. "
            text = text.replace(CLEAN[lang], found[lang])
            if any(words.rstrip(". ") in text for words in CLEAN):
                raise SystemExit(f"{key} ({lang_code}): still says that no defect was found")
        if lang:
            for english, hinglish in HI_FIXES.items():
                text = text.replace(english, hinglish)
        texts[f"{key}.{lang_code}.md"] = text
    missing = {where for _, where in defects.ENTRIES} - used
    if missing:
        raise SystemExit(f"defect notes with no chapter: {sorted(missing)}")
    for name, text in texts.items():  # only now: a failure above leaves the chapters as they were
        (CHAPTERS / name).write_text(text, encoding="utf-8", newline="\n")
    print(len(texts), "chapters composed")


if __name__ == "__main__":
    main()
