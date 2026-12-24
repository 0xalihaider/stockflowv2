"""Admin > Users and Roles (PRD Part 12). Online only: the server decides and audits. Run off the UI thread."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from stockflow.domain.errors import DomainError
from stockflow.sync.engine import AuthRequired, TransientError


class AdminRefused(DomainError):
    """The server (or the connection) did not let the change happen; the message is for the screen."""


class AdminGateway(Protocol):
    def call_rpc(self, rpc: str, params: dict[str, Any]) -> dict[str, Any]: ...
    def call_function(self, name: str, body: dict[str, Any]) -> dict[str, Any]: ...


OFFLINE = "This screen needs internet and a signed-in server session."


class _AdminCalls:
    def __init__(self, gateway: AdminGateway | None) -> None:
        self.gateway = gateway

    def _call(self, rpc: str, **params: Any) -> dict[str, Any]:
        return self._ask(lambda gateway: gateway.call_rpc(rpc, params))

    def _function(self, name: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._ask(lambda gateway: gateway.call_function(name, body))

    def _ask(self, call: Callable[[AdminGateway], dict[str, Any]]) -> dict[str, Any]:
        if self.gateway is None:
            raise AdminRefused(OFFLINE)
        try:
            result = call(self.gateway)
        except (TransientError, AuthRequired) as exc:
            raise AdminRefused(OFFLINE) from exc
        if result.get("status") not in ("ok", "applied"):
            raise AdminRefused(str(result.get("reason") or "refused by the server"))
        return result


class UserAdminService(_AdminCalls):
    def list_users(self) -> dict[str, Any]:
        """{"users": [...], "roles": [{"role", "name"}], "employees": [{"id", "code", "name"}]}"""
        return self._call("sf_admin_list_users")

    def set_role(self, user_id: str, role: str, reason: str) -> None:
        self._call("sf_admin_set_user_role", p_user_id=user_id, p_role=role, p_reason=reason.strip())

    def set_active(self, user_id: str, active: bool, reason: str) -> None:
        self._call("sf_admin_set_user_active", p_user_id=user_id, p_active=active, p_reason=reason.strip())

    def set_profile(
        self, user_id: str, employee_id: str | None, language: str | None, help_order: str | None, reason: str
    ) -> None:
        """Linked Employee and Language. None = no link, or follow the Setting (BR-18)."""
        self._call(
            "sf_admin_set_user_profile",
            p_user_id=user_id, p_linked_employee=employee_id, p_label_language=language, p_help_order=help_order,
            p_reason=reason.strip(),
        )  # fmt: skip

    def add_user(self, *, email: str, password: str, full_name: str, user_name: str, phone: str, role: str) -> None:
        """A new sign-in and StockFlow user. The person changes the password at first login (PERM-04)."""
        fields = self._new_user(email, full_name, user_name)
        if not password:
            raise AdminRefused("Type a temporary password for the new user")
        self._function(
            "admin-users",
            {"action": "create", "email": fields[0], "password": password, "full_name": fields[1],
             "user_name": fields[2], "phone": phone.strip(), "role": role},
        )  # fmt: skip

    def link_user(self, *, email: str, full_name: str, user_name: str, phone: str, role: str) -> None:
        """For a sign-in already created in the Supabase dashboard (EQ-11)."""
        email, full_name, user_name = self._new_user(email, full_name, user_name)
        self._call(
            "sf_admin_link_user",
            p_email=email, p_full_name=full_name, p_user_name=user_name, p_role=role, p_phone=phone.strip(),
        )  # fmt: skip

    def reset_password(self, user_id: str, password: str, reason: str) -> None:
        if not password or not reason.strip():
            raise AdminRefused("Type the temporary password and a reason")
        self._function(
            "admin-users",
            {"action": "reset_password", "user_id": user_id, "password": password, "reason": reason.strip()},
        )

    @staticmethod
    def _new_user(email: str, full_name: str, user_name: str) -> tuple[str, str, str]:
        email, full_name, user_name = email.strip(), full_name.strip(), user_name.strip()
        if "@" not in email or not full_name or not user_name:
            raise AdminRefused("Email, full name and user name are required")
        return email, full_name, user_name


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
