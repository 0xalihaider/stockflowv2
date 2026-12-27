"""Per-client branding read from `public/branding.json`: company name, logo, colours, help language.

`current` stays neutral until `load()` runs at app start. A bad file or value is logged and ignored, never fatal.
"""

from __future__ import annotations

import base64
import json
import logging
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)
_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass(frozen=True)
class Branding:
    company_name: str = ""
    logo: Path | None = None
    help_urdu: bool = True
    colors: Mapping[str, str] = field(default_factory=dict)

    def logo_data_url(self) -> str:
        if self.logo is None:
            return ""
        kind = self.logo.suffix.lstrip(".").lower().replace("jpg", "jpeg")
        return f"data:image/{kind};base64,{base64.b64encode(self.logo.read_bytes()).decode('ascii')}"


current = Branding()


def public_dirs() -> list[Path]:
    """An installed PC may override the built-in folder with one beside the program."""
    if getattr(sys, "frozen", False):
        bundle = Path(getattr(sys, "_MEIPASS", ""))
        return [Path(sys.executable).parent / "public", bundle / "public"]
    return [Path(__file__).resolve().parents[2] / "public"]


def read(folder: Path) -> Branding:
    try:
        data = json.loads((folder / "branding.json").read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("the file must hold one object")
    except (OSError, ValueError) as exc:
        log.warning("branding not loaded from %s: %s", folder, exc)
        return Branding()
    logo = data.get("logo")
    path = (folder / logo) if isinstance(logo, str) and logo else None
    if path is not None and not path.is_file():
        log.warning("branding logo not found: %s", path)
        path = None
    colors = data.get("colors")
    return Branding(
        company_name=str(data.get("company_name") or "").strip(),
        logo=path,
        help_urdu=data.get("help_urdu") is not False,
        colors={
            key: value
            for key, value in (colors if isinstance(colors, dict) else {}).items()
            if isinstance(value, str) and _COLOUR.fullmatch(value)
        },
    )


def load() -> Branding:
    global current
    for folder in public_dirs():
        if (folder / "branding.json").is_file():
            current = read(folder)
            break
    return current
