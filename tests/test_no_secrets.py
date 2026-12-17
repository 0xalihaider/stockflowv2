"""No secret or service_role key in the repository, and none anywhere near the app (PERM-E4)."""

import re
import subprocess
from pathlib import Path

from stockflow.config import _jwt_role

ROOT = Path(__file__).resolve().parents[1]
# long enough to skip the deliberately fake keys in tests
SECRET = re.compile(r"sb_secret_[A-Za-z0-9_-]{20,}")
JWT = re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")


def tracked_files() -> list[Path]:
    names = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout.decode()
    return [ROOT / n for n in names.split("\0") if n and (ROOT / n).is_file()]


def test_no_secret_key_is_committed():
    found = []
    for path in tracked_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        keys = SECRET.findall(text) + [k for k in JWT.findall(text) if _jwt_role(k) == "service_role"]
        if keys:
            found.append(str(path.relative_to(ROOT)))
    assert found == []


def test_the_app_and_installer_never_ask_for_the_server_key():
    shipped = [p for p in tracked_files() if p.relative_to(ROOT).parts[0] in ("src", "packaging")]
    assert shipped
    wanted = ("SERVICE_ROLE_KEY", "SERVICE_KEY", "SECRET_KEY")
    named = [str(p) for p in shipped if any(w in p.read_text(encoding="utf-8", errors="ignore") for w in wanted)]
    assert named == []
