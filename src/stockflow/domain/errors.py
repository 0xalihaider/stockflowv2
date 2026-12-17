"""Domain errors. Services raise these; the UI turns them into messages."""


class DomainError(Exception):
    """A business rule refused the action."""


class ValidationError(DomainError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(f"{field}: {message}")
        self.field = field
        self.message = message


class PermissionDenied(DomainError):
    """The current role may not do this (PERMISSIONS_REFERENCE.md). The server re-checks (PERM-02)."""


class SignInError(DomainError):
    """Sign-in was refused; the message is safe to show to the person typing."""


class WrongPassword(SignInError):
    """Unknown name or wrong password: one message for both, so names cannot be probed."""

    def __init__(self, message: str = "Wrong user name or password") -> None:
        super().__init__(message)
