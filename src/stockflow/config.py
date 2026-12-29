"""Configuration and per-user paths.

Rules (CLAUDE.md, ADR-0001):
- Data, logs and backups live in per-user folders (platformdirs), never in the install folder.
- Only the Supabase *publishable* key may be configured. A secret / service_role key is refused.
"""

from __future__ import annotations

import base64
import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from platformdirs import PlatformDirs

from stockflow import APP_NAME


class ConfigError(Exception):
    """Configuration is missing or unsafe."""


@dataclass(frozen=True)
class AppPaths:
    data_dir: Path
    config_dir: Path
    log_dir: Path

    @classmethod
    def default(cls) -> AppPaths:
        override = os.environ.get("STOCKFLOW_HOME")  # tests and portable installs
        if override:
            root = Path(override)
            return cls(root / "data", root / "config", root / "logs")
        d = PlatformDirs(APP_NAME, appauthor=False)
        return cls(Path(d.user_data_dir), Path(d.user_config_dir), Path(d.user_log_dir))

    @property
    def db_path(self) -> Path:
        return self.data_dir / "stockflow.sqlite3"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def attachments_dir(self) -> Path:
        return self.data_dir / "attachments"

    @property
    def config_file(self) -> Path:
        return self.config_dir / "config.toml"

    def ensure(self) -> None:
        for p in (self.data_dir, self.config_dir, self.log_dir, self.backup_dir, self.attachments_dir):
            p.mkdir(parents=True, exist_ok=True)
        # Only this OS user may read the data (P14-10, SYNC-20). Windows per-user folders already do that. The file
        # itself is not encrypted (EQ-07); an encrypting connect() in infrastructure/db/connection.py is the switch.
        if os.name == "posix":
            for p in (self.data_dir, self.config_dir, self.log_dir):
                p.chmod(0o700)

    def as_dict(self) -> dict[str, Path]:
        return {
            "data": self.data_dir,
            "database": self.db_path,
            "backups": self.backup_dir,
            "attachments": self.attachments_dir,
            "config": self.config_file,
            "logs": self.log_dir,
        }


RELEASE_FILE = Path(__file__).with_name("release.toml")


def _jwt_role(key: str) -> str | None:
    """Return the `role` claim of a legacy JWT-style key, or None if the key is not a JWT."""
    parts = key.split(".")
    if len(parts) != 3:
        return None
    try:
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(payload)).get("role")
    except ValueError, json.JSONDecodeError:
        return None


def assert_client_safe_key(key: str) -> None:
    """Refuse keys that bypass Row Level Security (secret / service_role)."""
    if key.startswith("sb_secret_") or _jwt_role(key) == "service_role":
        raise ConfigError(
            "A Supabase secret/service_role key was configured. It bypasses Row Level Security and "
            "must never ship in the desktop app. Use the publishable (anon) key."
        )


def _seconds(value: object) -> int:
    try:
        seconds = int(str(value))
    except ValueError as exc:
        raise ConfigError(f"sync_interval_seconds must be a whole number, not {value!r}") from exc
    return max(seconds, 1)  # 0 would make the sync timer run without a pause


@dataclass(frozen=True)
class AppConfig:
    environment: str = "dev"
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    sync_interval_seconds: int = 30

    @property
    def online_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_publishable_key)

    @classmethod
    def load(cls, paths: AppPaths) -> AppConfig:
        values: dict[str, object] = {}
        # the first is shipped by a release build (tools/release_config.py); the user's file wins
        for source in (RELEASE_FILE, paths.config_file):
            if source.exists():
                try:
                    with source.open("rb") as fh:
                        values.update(tomllib.load(fh))
                except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
                    raise ConfigError(f"The settings file cannot be read: {source}\n{exc}") from exc
        for field in ("environment", "supabase_url", "supabase_publishable_key", "sync_interval_seconds"):
            env = os.environ.get(f"STOCKFLOW_{field.upper()}")
            if env is not None:
                values[field] = env
        cfg = cls(
            environment=str(values.get("environment", "dev")),
            supabase_url=str(values.get("supabase_url", "")).rstrip("/"),
            supabase_publishable_key=str(values.get("supabase_publishable_key", "")),
            sync_interval_seconds=_seconds(values.get("sync_interval_seconds", 30)),
        )
        if cfg.supabase_publishable_key:
            assert_client_safe_key(cfg.supabase_publishable_key)
        return cfg
