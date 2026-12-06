class LibraryError(Exception):
    """Base exception for all library domain and application errors."""


class DuplicateEmailError(LibraryError):
    pass


class DuplicateIsbnError(LibraryError):
    pass


class DuplicateBarcodeError(LibraryError):
    pass


class NotFoundError(LibraryError):
    pass


class InvalidStateError(LibraryError):
    pass


class RuleViolationError(LibraryError):
    def __init__(self, rule_id: str, message: str) -> None:
        self.rule_id = rule_id
        super().__init__(f"[{rule_id}] {message}")
