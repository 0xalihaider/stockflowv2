"""Write the connection settings a release build ships with (P14-02): the URL and the publishable key, nothing else.

Usage: STOCKFLOW_SUPABASE_URL=... STOCKFLOW_SUPABASE_PUBLISHABLE_KEY=... uv run python tools/release_config.py
A secret or service_role key is refused. With neither variable set, the build ships offline-only.
"""

import json
import os
from pathlib import Path

from stockflow.config import assert_client_safe_key

TARGET = Path(__file__).resolve().parents[1] / "src" / "stockflow" / "release.toml"

url = os.environ.get("STOCKFLOW_SUPABASE_URL", "")
key = os.environ.get("STOCKFLOW_SUPABASE_PUBLISHABLE_KEY", "")
if bool(url) != bool(key):
    raise SystemExit("set both the URL and the publishable key, or neither")
TARGET.unlink(missing_ok=True)
if url:
    assert_client_safe_key(key)
    TARGET.write_text(
        f'environment = "production"\nsupabase_url = {json.dumps(url)}\nsupabase_publishable_key = {json.dumps(key)}\n'
    )
    print(f"wrote {TARGET} for {url}")
else:
    print("no connection settings: this build works offline only")
