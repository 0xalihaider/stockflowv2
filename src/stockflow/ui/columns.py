"""Grid columns that only some roles may see (PERM-01, PERM-09).

A column is (key, title) or (key, title, tag). Hiding here is the screen's part only: the server must not
send a hidden column in the first place (PERM-E3).
"""

from __future__ import annotations

from collections.abc import Sequence

from stockflow.domain.permissions import Permissions

TAG_FLAGS = {"cost": "view_costs_profit", "salary": "view_salaries", "pay_rate": "view_salaries"}


def visible_columns(columns: Sequence[tuple[str, ...]], permissions: Permissions) -> list[tuple[str, str]]:
    return [(c[0], c[1]) for c in columns if len(c) == 2 or permissions.has_flag(TAG_FLAGS[c[2]])]
