"""Fail when a guide's "Source and verification" section names a file or function that no longer exists.

    uv run python -I tools/docs_check_refs.py                check every guide
    uv run python -I tools/docs_check_refs.py 11-offline-sync 13-architecture    only these folders

Standard library only. Reads text files, changes nothing, never opens a settings or .env file.

What is checked, inside backticks only:
  `src/stockflow/sync/engine.py`     the file exists (also relative to src/stockflow/, or by name alone); * is allowed
  `name()`, `Class.method`, `x.py:name`   the name is still defined, in the files named in the same list item if any
Other words in backticks are not checked. A sentence about the code can be wrong while every name in it exists.
"""

from __future__ import annotations

import os
import re
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ROOT / "docs" / "manual" / "guides"
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", "build", "dist", "Output", ".devdata", ".temp"}
CODE = {".py", ".sql", ".ts", ".sh", ".ps1", ".iss", ".spec"}
KNOWN = CODE | {".md", ".toml", ".lock", ".yml", ".cmd", ".js", ".css", ".json", ".pdf", ".example"}
# made while running, building or by the user: they are not in the repository
MADE = {"config.toml", "release.toml", "zensical.toml", "search.json"}
MADE_UNDER = ("build/", "dist/", "packaging/windows/Output/")

SECTION = re.compile(r"^## Source and verification\s*$(.*?)(?=^## |\Z)", re.M | re.S)
ITEM = re.compile(r"\n(?=\s*(?:[-*+]|\d+\.) |\s*\||\s*\n)")  # a list item, a table row or a paragraph
TICKS = re.compile(r"`([^`\n]+)`")
NAME = r"[A-Za-z_][A-Za-z0-9_]*"
CALL = re.compile(rf"({NAME}(?:\.{NAME})*)\(\)")
MEMBER = re.compile(rf"([A-Z][A-Za-z0-9_]*)\.({NAME})(?:\(\))?")


@cache
def files() -> dict[str, Path]:
    found = {}
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = Path(folder, name)
            found[path.relative_to(ROOT).as_posix()] = path
    return found


@cache
def text_of(name: str) -> str:
    return files()[name].read_text(encoding="utf-8", errors="replace")


def resolve(cited: str) -> list[str] | None:
    """The repository files a cited path means; [] when there are none; None when it is not to be checked."""
    cited = cited.removeprefix("./").replace("\\", "/").rstrip("/")
    if cited.rsplit("/", 1)[-1] in MADE or cited.startswith(MADE_UNDER) or re.search(r"[<>]|NNNN|\.\.\.", cited):
        return None
    pattern = re.compile(r"(?:.*/)?" + ".*".join(re.escape(part) for part in cited.split("*")) + r"(?:/.*)?")
    exact = [cited, f"src/stockflow/{cited}", f"src/{cited}", f"docs/manual/{cited}"]
    if "*" not in cited and (hit := next((name for name in exact if name in files()), None)):
        return [hit]
    return [name for name in files() if pattern.fullmatch(name)]


def is_path(token: str) -> bool:
    if (
        token.startswith((".env", "~", "/", "%", "$", "http"))
        or ":" in token[:3]
        or not re.fullmatch(r"[\w./*\\-]+", token)
    ):
        return False
    return Path(token).suffix in KNOWN or (token.endswith("/") and "/" in token[:-1])


def defined(name: str, where: list[str]) -> bool:
    word = re.escape(name)
    python = re.compile(rf"^\s*(?:async def|def|class) {word}\b|^\s*{word}\b\s*(?::[^=\n]+)?=|^\s+{word}:", re.M)
    for file in where:
        text = text_of(file)
        if (python if file.endswith(".py") else re.compile(rf"(?<!\w){word}(?!\w)")).search(text):
            return True
    return False


def check(item: str) -> list[str]:
    problems: list[str] = []
    cited: list[str] = []
    names: list[tuple[str, str]] = []  # (as written, the name to look for)
    for token in TICKS.findall(item):
        path, _, symbol = token.partition(".py:")
        words = [path + ".py", symbol.lstrip(":")] if symbol else token.split()
        if symbol:
            names += [(token, part.removesuffix("()")) for part in words.pop().split(".")]
        for word in words:
            if is_path(word):
                found = resolve(word)
                if found == []:
                    problems.append(f"no such file: {word}")
                cited += found or []
        if len(words) == 1 and not symbol and not is_path(token):
            if member := MEMBER.fullmatch(token):
                names += [(token, member[1]), (token, member[2])]
            elif call := CALL.fullmatch(token):
                names.append((token, call[1].rsplit(".", 1)[-1]))
    code = [name for name in cited if Path(name).suffix in CODE]
    every = [name for name in files() if Path(name).suffix in CODE]
    for shown, name in names:
        if not defined(name, code or every):
            problems.append(f"no such function or class: {shown}" + (" in the files named beside it" if code else ""))
    return problems


def main() -> int:
    wanted = sys.argv[1:]
    pages = [p for p in sorted(GUIDES.glob("*/*.md")) if not wanted or p.parent.name in wanted]
    if not pages:
        print("docs_check_refs: no guides found")
        return 1
    bad, checked, without = 0, 0, []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        name = page.relative_to(GUIDES).as_posix()
        section = SECTION.search(text)
        if section is None:
            if '"Generated page"' not in text:
                without.append(name)
            continue
        checked += 1
        for problem in (p for item in ITEM.split(section[1]) for p in check(item)):
            bad += 1
            print(f"{name}: {problem}")
    for name in without:
        print(f'{name}: WARNING: no "## Source and verification" section')
    print(f"docs_check_refs: {checked} pages checked, {bad} problem(s), {len(without)} without the section")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
