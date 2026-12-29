"""Generate the website pages from docs/manual/. Safe to run again and again.

    uv run python sync.py        (from docs-site/)

Reads docs/manual/ only; writes build/docs-site/ only. Never edit anything there by hand.

Text changes made to the website copy: the manuals are split into one page per screen, heading levels are moved
up so each page starts with a level-1 heading, a blank line is added before a list or table that needs one, image
and Technical_Mapping.md links are re-pointed, and a "Related screens" box is added after section 10.
split_manual() stops the build if the pages no longer add up to the original manual.
"""

from __future__ import annotations

import posixpath
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANUAL = HERE.parent / "docs" / "manual"
# generated files live under the ignored build/ folder, which the project's own checks skip
GUIDES = MANUAL / "guides"
BUILD = HERE.parent / "build" / "docs-site"
OUT = BUILD / "content"

LANGS = {"en": ("English", "Complete_Software_Documentation_English.md", ""),
         "hi": ("Hinglish", "Complete_Software_Documentation_Hinglish.md", "_Hinglish")}

# module number in the manual -> folder
MODULES = {"3": "dashboard", "4": "operations", "5": "processing", "6": "inventory", "7": "sales", "8": "finance",
           "9": "payroll", "10": "masters", "11": "reports", "12": "admin"}

# file stem, slug, menu title; the Hinglish file is used where one exists
REGISTERS = (
    ("Client_Business_Decisions", "client-decisions", "Client Business Decisions"),
    ("Business_Decision_Register", "decision-register", "Business Decision Register"),
    ("Known_Defects_Summary", "known-defects", "Known Defects"),
    ("Technical_Mapping", "technical-mapping", "Technical Mapping"),
    ("Developer_Verification_Checklist", "developer-checklist", "Developer Verification Checklist"),
    ("Documentation_QA_Report", "qa-report", "Documentation QA Report"),
    ("Screenshot_Coverage", "screenshot-coverage", "Screenshot Coverage"),
)

HEADING = re.compile(r"(#{1,6}) (.*)")
LIST_ITEM = re.compile(r"\s*([-*+]|\d+\.) ")
FENCE = "```"


@dataclass
class Page:
    path: str  # relative to content/
    title: str
    lines: list[str]
    number: str = ""  # "4.1" for a screen chapter


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def headings(lines: list[str]):
    fence = False
    for i, line in enumerate(lines):
        if line.startswith(FENCE):
            fence = not fence
        elif not fence and (m := HEADING.match(line)):
            yield i, len(m[1]), m[2].strip()


def cut(lines: list[str], level: int) -> list[list[str]]:
    """Split before every heading of exactly this level; the first piece is the text above the first one."""
    at = [0] + [i for i, lv, _ in headings(lines) if lv == level] + [len(lines)]
    return [lines[a:b] for a, b in zip(at, at[1:])]


def split_manual(lang: str, english_slugs: dict[str, str]) -> list[Page]:
    text = (MANUAL / LANGS[lang][1]).read_text(encoding="utf-8")
    source = text.split("\n")
    pages: list[Page] = []

    def add(path: str, title: str, lines: list[str], number: str = "") -> None:
        pages.append(Page(f"{lang}/{path}", title, lines, number))

    head, *parts = cut(source, 2)
    front = list(head)
    for part in parts:
        title = part[0][3:].strip()
        key = title.split(".", 1)[0]
        if key in MODULES:
            intro, *chapters = cut(part, 3)
            folder, name = MODULES[key], title.split(". ", 1)[1]
            if not chapters:
                add(f"{folder}/index.md", name, intro)
                continue
            add(f"{folder}/index.md", name, intro)
            for chapter in chapters:
                label = chapter[0][4:].strip()
                m = re.match(r"(\d+\.\d+) (.*)", label)
                number = m[1] if m else ""
                slug_key = number or f"{key}.story"
                if lang == "en":
                    english_slugs[slug_key] = slugify(label)
                add(f"{folder}/{english_slugs[slug_key]}.md", label, chapter, number)
        elif re.fullmatch(r"[A-O]", key):
            name = title.split(". ", 1)[1]
            slug_key = f"appendix.{key}"
            if lang == "en":
                english_slugs[slug_key] = f"{key.lower()}-{slugify(name.split('(')[0])}"
            add(f"appendices/{english_slugs[slug_key]}.md", title, part)
        else:
            front += part  # title, table of contents, sections 1 and 2
    pages.insert(0, Page(f"{lang}/overview.md", "Software Overview", front))

    # nothing lost: the pages, put back together in order, must be the manual
    if "\n".join(line for p in pages for line in p.lines) != text:
        sys.exit(f"sync: {LANGS[lang][1]}: the split pages do not add up to the source file")
    return pages


def promote(lines: list[str]) -> list[str]:
    """Move headings up so that the page's own heading is level 1. Levels stay at 2 or below after it."""
    found = list(headings(lines))
    if not found or found[0][1] == 1:
        return list(lines)
    shift = found[0][1] - 1
    out = list(lines)
    for n, (i, level, title) in enumerate(found):
        out[i] = "#" * (1 if n == 0 else max(2, level - shift)) + " " + title
    return out


def spaced(lines: list[str]) -> list[str]:
    """The website's Markdown needs a blank line before a list or table; the manuals do not always have one."""
    out: list[str] = []
    fence = False
    for line in lines:
        previous = out[-1] if out else ""
        if line.startswith(FENCE):
            fence = not fence
        elif not fence and previous.strip():
            table = line.startswith("|") and not previous.startswith("|")
            item = LIST_ITEM.match(line) and not LIST_ITEM.match(previous) and not previous.startswith((" ", "#"))
            if table or item:
                out.append("")
        out.append(line)
    return out


def relink(lines: list[str], page: str) -> list[str]:
    here = posixpath.dirname(page) or "."
    lang = page.split("/")[0]
    shots = posixpath.relpath("screenshots", here)
    mapping = posixpath.relpath(f"{lang}/registers/technical-mapping.md", here)
    return [line.replace("](screenshots/", f"]({shots}/").replace("](Technical_Mapping.md)", f"]({mapping})")
            for line in lines]


def related(page: Page, chapters: list[Page]) -> list[str]:
    """After section 10, link the screens that section names."""
    found = list(headings(page.lines))
    start = next((i for i, lv, t in found if lv == 4 and t.startswith("10. ")), None)
    if start is None:
        return page.lines
    end = next((i for i, lv, _ in found if i > start and lv <= 4), len(page.lines))
    body = "\n".join(page.lines[start + 1 : end])
    links = []
    for other in chapters:
        name = other.title.split(" ", 1)[1]
        if other is not page and re.search(rf"\b{re.escape(name)}\b", body):
            target = posixpath.relpath(other.path, posixpath.dirname(page.path))
            links.append(f"[{other.title}]({target})")
    if not links:
        return page.lines
    box = ["", '!!! abstract "Related screens (website links to the screens named in section 10)"', "",
           "    " + " · ".join(links), ""]
    return page.lines[:end] + box + page.lines[end:]


def guide_pages() -> list[Page]:
    """docs/manual/guides/<NN-slug>/*.md: hand-written and generated guides, English only."""
    pages = []
    for source in sorted(GUIDES.glob("*/*.md"), key=lambda f: (f.parent.name, f.name != "index.md", f.name)):
        lines = source.read_text(encoding="utf-8").split("\n")
        title = next((t for _, level, t in headings(lines) if level == 1), None)
        if not title:
            sys.exit(f"sync: {source}: needs a level-1 heading")
        pages.append(Page(f"en/guides/{source.parent.name[3:]}/{source.name}", title, lines, source.parent.name[:2]))
    return pages


def guide_nav(guides: list[Page], indent: str) -> tuple[list[str], list[str]]:
    """Menu groups of the guides, split into those before and after the module documentation (section 04)."""
    before: list[str] = []
    after: list[str] = []
    folders: dict[str, list[Page]] = {}
    for page in guides:
        folders.setdefault(posixpath.dirname(page.path), []).append(page)
    for pages in folders.values():
        items = [indent + "  " + quote(p.path) if p.path.endswith("/index.md")
                 else entry(p.title, quote(p.path), indent + "  ") for p in pages]
        (before if pages[0].number < "04" else after).append(group(pages[0].title, items, indent))
    return before, after


def quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def entry(title: str, value: str, indent: str) -> str:
    return f"{indent}{{ {quote(title)} = {value} }}"


def group(title: str, items: list[str], indent: str) -> str:
    return entry(title, "[\n" + ",\n".join(items) + f",\n{indent}]", indent)


def nav(pages: list[Page], registers: list[tuple[str, str]], lang: str, guides: list[Page]) -> str:
    mine = {p.path: p for p in pages if p.path.startswith(lang + "/")}
    deep = "      "
    items = [deep + quote(f"{lang}/index.md"), entry("Software Overview", quote(f"{lang}/overview.md"), deep)]
    before, after = guide_nav(guides, deep) if lang == "en" else ([], [])
    items += before
    for folder in MODULES.values():
        index = mine.get(f"{lang}/{folder}/index.md")
        if not index:
            continue
        children = [p for p in mine.values() if p.path.startswith(f"{lang}/{folder}/") and p is not index]
        if not children:
            items.append(entry(index.title, quote(index.path), deep))
            continue
        subs = [deep + "  " + quote(index.path)] + [entry(p.title, quote(p.path), deep + "  ") for p in children]
        items.append(group(index.title, subs, deep))
    items += after
    items.append(group("Decisions, defects, checks",
                       [entry(t, quote(f"{lang}/registers/{s}.md"), deep + "  ") for s, t in registers], deep))
    appendices = [entry(p.title, quote(p.path), deep + "  ") for p in mine.values()
                  if p.path.startswith(f"{lang}/appendices/")]
    items.append(group("Appendices", appendices, deep))
    return group(LANGS[lang][0], items, "  ")


def home_pages(pages: list[Page]) -> dict[str, str]:
    def cards(lang: str, prefix: str) -> str:
        out = ['<div class="grid cards" markdown>', ""]
        for folder in MODULES.values():
            index = next(p for p in pages if p.path == f"{lang}/{folder}/index.md")
            screens = [p for p in pages if p.path.startswith(f"{lang}/{folder}/") and p.number]
            out.append(f"- **[{index.title}]({prefix}{folder}/index.md)**")
            if len(screens) > 1:
                out += ["", "    ---", "",
                        "    " + " · ".join(f"[{p.title}]({prefix}{folder}/{p.path.rsplit('/', 1)[1]})"
                                            for p in screens)]
            out.append("")
        return "\n".join(out + ["</div>", ""])

    intro = {"en": "Complete software documentation in English. Open a module, or press **Ctrl+K** to search.",
             "hi": "Mukammal software documentation Hinglish mein. Module kholen, ya search ke liye **Ctrl+K** dabayen."}
    home = ["---", "hide:", "  - navigation", "  - toc", "---", "",
            "# StockFlow documentation", "",
            "ERP for a power-loom weaving factory. This site is a local copy of `docs/manual/`.", "",
            '<div class="grid cards sf-lang" markdown>', "",
            "- **English**", "", "    ---", "", "    Software overview, every module and screen.", "",
            "    [Read in English](en/index.md){ .md-button .md-button--primary }", "",
            "- **Hinglish**", "", "    ---", "", "    Software ka taaruf, har module aur screen.", "",
            "    [Hinglish mein parhen](hi/index.md){ .md-button .md-button--primary }", "",
            "</div>", "",
            "!!! warning \"Verification status\"", "",
            "    The software behaviour is not fully verified, and open defects are recorded. "
            "Read [Known Defects](en/registers/known-defects.md) and the "
            "[Documentation QA Report](en/registers/qa-report.md).", ""]
    out = {"index.md": "\n".join(home)}
    for lang, (label, _, _) in LANGS.items():
        out[f"{lang}/index.md"] = "\n".join(
            [f"# {label} Documentation", "", intro[lang], "",
             "[Software Overview](overview.md){ .md-button }", "", cards(lang, "")])
    return out


def write_if_changed(path: Path, text: str) -> None:
    data = text.encode("utf-8")
    if not path.exists() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def main() -> None:
    slugs: dict[str, str] = {}
    pages = [p for lang in LANGS for p in split_manual(lang, slugs)]  # "en" first: it names the files

    files: dict[str, str] = {}
    for lang in LANGS:
        chapters = [p for p in pages if p.path.startswith(lang + "/") and p.number]
        for page in pages:
            if page.path.startswith(lang + "/"):
                lines = related(page, chapters) if page.number else page.lines
                files[page.path] = "\n".join(relink(spaced(promote(lines)), page.path))

    registers = [(slug, title) for _, slug, title in REGISTERS]
    for lang, (_, _, suffix) in LANGS.items():
        for stem, slug, _ in REGISTERS:
            source = MANUAL / f"{stem}{suffix}.md"
            english_only = not source.exists()
            if english_only:
                source = MANUAL / f"{stem}.md"
            path = f"{lang}/registers/{slug}.md"
            lines = relink(spaced(source.read_text(encoding="utf-8").split("\n")), path)
            if english_only and lang == "hi":
                lines = ['!!! note "Yeh document sirf English mein hai"', ""] + lines
            files[path] = "\n".join(lines)

    known = {stem + suffix for stem, _, _ in REGISTERS for _, _, suffix in LANGS.values()}
    known |= {name[:-3] for _, name, _ in LANGS.values()}
    for extra in sorted(MANUAL.glob("*.md")):
        if extra.stem not in known and not extra.name.startswith("_"):
            print(f"sync: WARNING: {extra.name} is not on the website; add it to REGISTERS in sync.py")

    files.update(home_pages(pages))
    guides = guide_pages()
    for page in guides:
        files[page.path] = "\n".join(relink(spaced(page.lines), page.path))
    if guides:
        links = [f"- [{p.title}]({p.path.removeprefix('en/')})" for p in guides if p.path.endswith("/index.md")]
        files["en/index.md"] += "\n".join(["", "## Learn, operate, deploy", ""] + links + [""])
        files["index.md"] += "\n".join(
            ["", "New here? Start with [Getting Started](en/guides/getting-started/index.md). "
             "These guides are in English only.", ""])

    for path, text in files.items():
        write_if_changed(OUT / path, text)
    for shot in (MANUAL / "screenshots").rglob("*"):
        if shot.is_file():
            target = OUT / "screenshots" / shot.relative_to(MANUAL / "screenshots")
            if not target.exists() or target.read_bytes() != shot.read_bytes():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(shot, target)
    assets = {f"assets/{f.name}": f for folder in ("assets", "vendor") for f in (HERE / folder).iterdir()}
    for path, source in assets.items():
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != source.read_bytes():
            shutil.copyfile(source, target)

    wanted = set(files) | set(assets) | {
        "screenshots/" + s.relative_to(MANUAL / "screenshots").as_posix()
        for s in (MANUAL / "screenshots").rglob("*") if s.is_file()}
    for old in OUT.rglob("*"):
        if old.is_file() and old.relative_to(OUT).as_posix() not in wanted:
            old.unlink()

    tree = ",\n".join(["  " + entry("Home", quote("index.md"), "")] + [nav(pages, registers, lang, guides) for lang in LANGS])
    template = (HERE / "zensical.template.toml").read_text(encoding="utf-8")
    write_if_changed(BUILD / "zensical.toml", template.replace("#NAV#", "nav = [\n" + tree + ",\n]"))
    print(f"sync: {len(files)} pages, {sum(1 for p in pages if p.number)} screen chapters")


if __name__ == "__main__":
    main()
