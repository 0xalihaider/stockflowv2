"""What the Windows uninstaller removes when, and only when, the person asks for it.

`StockFlow.exe --unsent-count` and `StockFlow.exe --purge-data --confirmed [--with-backups]` are called by
packaging/windows/StockFlow.iss. Without `--confirmed` nothing is deleted; backups stay without `--with-backups`.
Only names StockFlow itself creates are removed, only in the per-user data folder (never STOCKFLOW_HOME, never a
backup folder chosen in Settings), and only saved sign-ins of this installation's servers and users. Nothing here
talks to Supabase.
"""

from __future__ import annotations

import ctypes
import re
import shutil
import sqlite3
import sys
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path

from platformdirs import PlatformDirs

from stockflow import APP_NAME
from stockflow.config import AppConfig, AppPaths

SERVICE = "StockFlow"  # keyring service of supabase_gateway and offline_login
UNKNOWN = 30001  # exit code of --unsent-count when a database cannot be read
_DATABASE = "stockflow.sqlite3"
_SIGN_IN = re.compile(r"(?P<url>.*?):(?P<kind>refresh_token|offline|offline_name):(?P<rest>.*)")


def data_root() -> Path:
    """The installed app's folder. STOCKFLOW_HOME is ignored on purpose: it can point anywhere."""
    return Path(PlatformDirs(APP_NAME, appauthor=False).user_data_dir)


def _is_link(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def _scopes(root: Path) -> list[Path]:
    """The data folder itself and one folder per other server (services/server_scope.py)."""
    projects = root / "projects"
    others = projects.iterdir() if projects.is_dir() and not _is_link(projects) else []
    return [root, *(p for p in others if p.is_dir() and not _is_link(p))]


def _query(database: Path, sql: str) -> list[tuple]:
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
        try:
            return conn.execute(sql).fetchall()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc):
                raise
            return []


def _databases(root: Path) -> list[Path]:
    return [d for d in (scope / _DATABASE for scope in _scopes(root)) if d.is_file()]


def unsent_count(root: Path) -> int:
    """Entries and photos the server does not have yet, in every database. Refused entries count too."""
    total = 0
    for database in _databases(root):
        for sql in (
            "SELECT count(*) FROM outbox WHERE status NOT IN ('done', 'cancelled')",
            "SELECT count(*) FROM attachment WHERE status != 'uploaded'",
        ):
            found = _query(database, sql)
            total += found[0][0] if found else 0
    return total


def known_servers_and_users(root: Path, release_url: str) -> tuple[set[str], set[str]]:
    urls = {release_url} - {""}
    users: set[str] = set()
    for database in _databases(root):
        try:
            sql = "SELECT value FROM app_setting WHERE key IN ('bound_server', 'server_url')"
            urls.update(row[0] for row in _query(database, sql))
            users.update(row[0] for row in _query(database, "SELECT user_id FROM session_profile"))
        except sqlite3.Error:
            continue  # a damaged database is still deleted; its sign-ins go by server address
    return urls, users


def is_our_sign_in(key: str, urls: set[str], users: set[str]) -> bool:
    if key.endswith(":last_user"):
        return key.removesuffix(":last_user") in urls
    found = _SIGN_IN.fullmatch(key)
    if not found:
        return False
    return found["url"] in urls or (found["kind"] != "offline_name" and found["rest"] in users)


def stored_credentials() -> list[tuple[str, str]]:
    """(target, user name) of every generic credential of this Windows user. Secrets are never read."""
    if sys.platform != "win32":
        return []
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.c_void_p),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    api = ctypes.WinDLL("advapi32", use_last_error=True)
    count, items = wintypes.DWORD(), ctypes.POINTER(ctypes.POINTER(Credential))()
    if not api.CredEnumerateW(None, 0, ctypes.byref(count), ctypes.byref(items)):
        return []
    try:
        found = (items[i].contents for i in range(count.value))
        return [(c.TargetName, c.UserName or "") for c in found if c.Type == 1]  # 1 = generic
    finally:
        api.CredFree(items)


def delete_credential(target: str) -> bool:
    return bool(ctypes.WinDLL("advapi32", use_last_error=True).CredDeleteW(target, 1, 0))


def our_targets(credentials: Iterable[tuple[str, str]], urls: set[str], users: set[str]) -> list[str]:
    """keyring stores a sign-in under the target "StockFlow" or "<key>@StockFlow", with the key as user name."""
    return [
        target
        for target, key in credentials
        if target in (SERVICE, f"{key}@{SERVICE}") and is_our_sign_in(key, urls, users)
    ]


def _purge_scope(scope: Path, backups: bool) -> None:
    for name in (_DATABASE, f"{_DATABASE}-wal", f"{_DATABASE}-shm", f"{_DATABASE}-journal", "config.toml"):
        (scope / name).unlink(missing_ok=True)
    removable: list[tuple[Path, tuple[str, ...]]] = [(scope / "Logs", ("stockflow.log*",))]
    if backups:
        removable.append((scope / "backups", ("stockflow-*.sqlite3*", "stockflow-full-*.zip", "stockflow-full-*.part")))
    for folder, patterns in removable:
        if folder.is_dir() and not _is_link(folder):
            for pattern in patterns:
                for path in folder.glob(pattern):
                    path.unlink(missing_ok=True)
    attachments = scope / "attachments"
    if attachments.is_dir() and not _is_link(attachments):
        shutil.rmtree(attachments)


def _remove_if_empty(folder: Path) -> None:
    if folder.is_dir() and not _is_link(folder) and not any(folder.iterdir()):
        folder.rmdir()


def purge_files(root: Path, *, backups: bool = False) -> bool:
    """Delete StockFlow's files under `root`. Anything else stays. False if something of ours could not go."""
    if not root.is_dir():
        return True
    if root.name != APP_NAME or _is_link(root):
        return False
    complete = True
    for scope in reversed(_scopes(root)):  # other servers first, the data folder last
        try:
            _purge_scope(scope, backups)
            for name in ("backups", "Logs"):
                _remove_if_empty(scope / name)
            if scope != root:
                _remove_if_empty(scope)
        except OSError:
            complete = False
    _remove_if_empty(root / "projects")
    _remove_if_empty(root)
    return complete


def command(argv: list[str]) -> int:
    root = data_root()
    if "--unsent-count" in argv:
        try:
            return min(unsent_count(root), UNKNOWN - 1)
        except sqlite3.Error, OSError:
            return UNKNOWN
    if "--confirmed" not in argv:  # typed or double-clicked by mistake: the questions are in the uninstaller
        return 2
    try:
        release_url = AppConfig.load(AppPaths(root, root, root / "Logs")).supabase_url
    except Exception:  # a broken config file must not stop the removal
        release_url = ""
    urls, users = known_servers_and_users(root, release_url)  # read before the databases go
    complete = purge_files(root, backups="--with-backups" in argv)
    for target in our_targets(stored_credentials(), urls, users):
        complete = delete_credential(target) and complete
    return 0 if complete else 1
