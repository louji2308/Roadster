"""The one error type workspace code raises. The API maps its code to a job error or an HTTP status."""

from __future__ import annotations


class WorkspaceError(Exception):
    """A refusal or failure with a stable code and an officer-facing message."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
