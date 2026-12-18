"""The generated server test must match what the app saves today (ADR-0003 point 7)."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_generated_server_parity_test_is_current():
    spec = importlib.util.spec_from_file_location("gen_parity_test", ROOT / "tools" / "gen_parity_test.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert tool.TARGET.read_text() == tool.render(), "run: uv run python tools/gen_parity_test.py"
