"""Release check (PRD Part 4 §4.4 rule 1, BR-18, CC-73): every field key has English and Urdu help text.

Usage: uv run python -I tools/check_help_text.py  (exit 1 lists what is missing)
"""

import sys

from stockflow.domain.field_help import missing
from stockflow.domain.fields import FIELDS

lacking = missing()
for key, languages in lacking.items():
    print(f"{key}: no {' or '.join(languages)} help text")
print(f"{len(FIELDS) - len(lacking)}/{len(FIELDS)} field keys have English and Urdu help text")
sys.exit(1 if lacking else 0)
