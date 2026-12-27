"""Build both manuals and run the structure checks. Stops at the first step that fails.

    uv run python tools/docs_support/build.py

On Windows the screenshots need a real display: QT_QPA_PLATFORM is removed for that step.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "docs/manual/base_chapters"

# the factory name, logo and colours come from here; without it the manuals build with an empty name
if not (ROOT / "public" / "branding.json").is_file():
    sys.exit("BUILD FAILED: public/branding.json is missing")

env = os.environ | {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTHONPATH": str(ROOT / "src"), "STOCKFLOW_DEV_ROLE": "owner"}  # fmt: skip
if sys.platform == "win32":  # offscreen has no fonts on Windows: every letter is drawn as a box
    env.pop("QT_QPA_PLATFORM", None)

steps = (
    ("tools/docs_mapping.py",),  # first: the composer reads Technical_Mapping.md
    ("tools/docs_compose.py", BASE, "docs/manual/additions"),
    ("tools/docs_support/make_modules.py", "docs/manual/chapters"),
    ("tools/gen_docs.py",),
    ("tools/docs_support/verify2.py",),
    ("tools/docs_support/verify.py", BASE),
    ("tools/docs_support/pairs.py", tempfile.mkdtemp()),
)
for step in steps:
    print("==", step[0], flush=True)
    done = subprocess.run([sys.executable, *step], cwd=ROOT, env=env)  # noqa: S603
    if done.returncode:
        sys.exit(f"BUILD FAILED at {step[0]} (exit {done.returncode})")
print("BUILD OK")
