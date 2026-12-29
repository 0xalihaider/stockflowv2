"""Rotating file log in the per-user log folder (no secrets, no tokens in log lines)."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(log_dir: Path, debug: bool = False) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    for name in ("httpx", "httpcore", "hpack", "urllib3"):  # at DEBUG they write request headers, tokens included
        logging.getLogger(name).setLevel(logging.WARNING)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(threadName)s %(name)s: %(message)s")
    file_handler = RotatingFileHandler(log_dir / "stockflow.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)
    if debug and sys.stderr is not None:  # windowed builds have no console
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        root.addHandler(console)
