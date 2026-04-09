from __future__ import annotations


class APIError(Exception):
    """Structured error returned by the Croo API."""

    def __init__(self, http_status: int, code: int, reason: str, message: str) -> None:
        self.http_status = http_status
        self.code = code
        self.reason = reason
        super().__init__(f"croo: {reason} (code={code}, http={http_status}): {message}")


class InsufficientBalanceError(Exception):
    """Raised when the agent wallet lacks sufficient ERC-20 balance for payment."""

    def __init__(self, token: str, required: int, balance: int) -> None:
        self.token = token
        self.required = required
        self.balance = balance
        super().__init__(
            f"croo: insufficient balance for token {token}: required {required}, available {balance}"
        )


def is_not_found(err: BaseException) -> bool:
    return isinstance(err, APIError) and err.reason.endswith("_NOT_FOUND")


def is_unauthorized(err: BaseException) -> bool:
    return isinstance(err, APIError) and err.reason in (
        "SDK_KEY_INVALID",
        "SDK_KEY_MISSING",
        "AUTH_FAIL",
        "NOT_LOGIN",
    )


def is_invalid_params(err: BaseException) -> bool:
    return isinstance(err, APIError) and err.reason == "INVALID_PARAMETERS"


def is_invalid_status(err: BaseException) -> bool:
    return isinstance(err, APIError) and err.reason in (
        "INVALID_STATUS",
        "INVALID_AGENT_STATUS",
    )


def is_forbidden(err: BaseException) -> bool:
    return isinstance(err, APIError) and err.reason == "FORBIDDEN"


def is_insufficient_balance(err: BaseException) -> bool:
    return isinstance(err, InsufficientBalanceError)
