"""Problems Mailroom knows about."""
from dataclasses import dataclass


class MailroomError(Exception):
    """A mistake that stops everything. The message is one plain sentence for the user."""


@dataclass(frozen=True)
class Problem:
    """One bad value in one row. Reported with the others; it does not stop the program."""

    line: int | None
    name: str
    field: str
    reason: str

    def __str__(self) -> str:
        where = f"line {self.line}: " if self.line is not None else ""
        return f"{where}{self.name}: {self.field}: {self.reason}"
