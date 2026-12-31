"""Weight is shown as "Pounds"; the stored code stays "lbs"."""

import io
import re
import tokenize
from pathlib import Path

from stockflow.domain.money import places_of, unit_label
from stockflow.ui.rows_model import text_of

SHOWN = re.compile(r"(?<![A-Za-z0-9_.{])(lbs|Lbs|LBS)(?![A-Za-z0-9_}])")


def test_the_stored_code_is_shown_as_pounds():
    assert unit_label("lbs") == text_of("lbs") == "Pounds"
    assert unit_label("m") == "m"
    assert places_of("total_lbs") == 2  # rounding still follows the field name


def test_no_text_in_the_app_says_lbs():
    """Keys, stored codes, SQL and docstrings are not text a person reads."""
    found = []
    for path in (Path(__file__).parents[1] / "src" / "stockflow").rglob("*.py"):
        previous = tokenize.NEWLINE
        for token in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline):
            if token.type in (tokenize.STRING, tokenize.FSTRING_MIDDLE) and SHOWN.search(token.string):
                docstring = previous in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)
                code = re.fullmatch(r"""[a-z]*(["'])[a-z_.]*\1""", token.string)
                if not docstring and not code and "SELECT" not in token.string and "dsum(" not in token.string:
                    found.append(f"{path.name}:{token.start[0]} {token.string}")
            if token.type not in (tokenize.NL, tokenize.COMMENT):
                previous = token.type
    # the client asked for this one unit choice by this name (30 Dec 2026)
    assert [f for f in found if not (f.startswith("units.py:") and f.endswith('"Pounds (lbs)"'))] == []
