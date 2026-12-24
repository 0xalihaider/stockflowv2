"""Who is signed in on this PC and what they may do."""

from __future__ import annotations

from dataclasses import dataclass

from stockflow.domain.permissions import Permissions, builtin


@dataclass(frozen=True)
class Session:
    user_id: str | None
    full_name: str
    role: str
    permissions: Permissions
    must_change_password: bool = False
    offline: bool = False  # signed in without the server (EQ-06)
    label_language: str = "en"  # en, ur or both (BR-18)
    help_order: str = "en_first"  # or ur_first

    @classmethod
    def builtin(cls, role: str, user_id: str | None = None) -> Session:
        """A built-in role with its PRD defaults."""
        return cls(user_id, role.title(), role, builtin(role))
