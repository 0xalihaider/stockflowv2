"""Admin > Users and Roles (PRD Part 12). Online only: the server decides and audits. Run off the UI thread."""

from __future__ import annotations

from typing import Any, Protocol

from stockflow.domain.errors import DomainError
from stockflow.sync.engine import AuthRequired, TransientError


class AdminRefused(DomainError):
    """The server (or the connection) did not let the change happen; the message is for the screen."""


class AdminGateway(Protocol):
    def call_rpc(self, rpc: str, params: dict[str, Any]) -> dict[str, Any]: ...


OFFLINE = "This screen needs internet and a signed-in server session."


class _AdminCalls:
    def __init__(self, gateway: AdminGateway | None) -> None:
        self.gateway = gateway

    def _call(self, rpc: str, **params: Any) -> dict[str, Any]:
        if self.gateway is None:
            raise AdminRefused(OFFLINE)
        try:
            result = self.gateway.call_rpc(rpc, params)
        except (TransientError, AuthRequired) as exc:
            raise AdminRefused(OFFLINE) from exc
        if result.get("status") not in ("ok", "applied"):
            raise AdminRefused(str(result.get("reason") or "refused by the server"))
        return result


class UserAdminService(_AdminCalls):
    def list_users(self) -> dict[str, Any]:
        """{"users": [...], "roles": [{"role", "name"}]}"""
        return self._call("sf_admin_list_users")

    def set_role(self, user_id: str, role: str, reason: str) -> None:
        self._call("sf_admin_set_user_role", p_user_id=user_id, p_role=role, p_reason=reason.strip())

    def set_active(self, user_id: str, active: bool, reason: str) -> None:
        self._call("sf_admin_set_user_active", p_user_id=user_id, p_active=active, p_reason=reason.strip())


class RoleAdminService(_AdminCalls):
    def list_roles(self) -> list[dict[str, Any]]:
        return list(self._call("sf_admin_list_roles")["roles"])

    def copy_role(self, source: str, name: str) -> str:
        return str(self._call("sf_admin_copy_role", p_from=source, p_name=name.strip())["role"])

    def set_permissions(self, role: str, rows: list[dict[str, Any]], flags: dict[str, bool], reason: str) -> None:
        """Only the rows and flags given are changed. Users get them at their next sign-in (PERM-E5)."""
        self._call("sf_admin_set_permissions", p_role=role, p_rows=rows, p_flags=flags, p_reason=reason.strip())

    def setup_done(self) -> bool:
        return bool(self._call("sf_admin_setup_state")["done"])

    def finish_setup(self) -> None:
        self._call("sf_admin_finish_setup")
