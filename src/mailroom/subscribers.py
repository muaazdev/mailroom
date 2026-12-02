"""The subscribers: the model every row must pass, our own rules, reading, and counting."""
import csv
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, ValidationError

from mailroom.errors import MailroomError, Problem

Group = Literal["tea-curious", "gift-buyers", "daily-drinkers"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
COLUMNS = ["first_name", "last_name", "email", "group", "joined_on", "consent"]
OUR_DOMAIN = "@example.com"

Rejected = Problem  # the name used in steps 11 and 12


class Subscriber(BaseModel):
    """One subscriber. Data from outside becomes a Subscriber only through this model."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    first_name: Text
    last_name: Text
    email: EmailStr
    group: Group
    joined_on: date
    consent: Text

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


@dataclass
class Loaded:
    """What reading a file gives back: the good subscribers and every problem."""

    good: list[Subscriber] = field(default_factory=lambda: list[Subscriber]())
    problems: list[Problem] = field(default_factory=lambda: list[Problem]())


def _rows(path: str) -> list[tuple[int, dict[str, str]]]:
    """The rows with their line numbers. Stops everything if the file or its columns are wrong."""
    try:
        with open(path, encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != COLUMNS:
                raise MailroomError(
                    f"{path} has the wrong columns: expected {', '.join(COLUMNS)}, "
                    f"found {', '.join(reader.fieldnames or [])}."
                )
            return [(line, row) for line, row in enumerate(reader, start=2)]
    except FileNotFoundError:
        raise MailroomError(f"No such file: {path}") from None


def _name(row: dict[str, str]) -> str:
    return f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()


def our_problems(subscriber: Subscriber, run_date: date) -> list[tuple[str, str]]:
    """Our own rules, about meaning. The model already checked the shape."""
    problems: list[tuple[str, str]] = []
    if not subscriber.email.lower().endswith(OUR_DOMAIN):
        problems.append(("email", f"not at {OUR_DOMAIN}, so not one of our practice addresses"))
    if subscriber.joined_on > run_date:
        problems.append(("joined_on", f"{subscriber.joined_on} is after the run date {run_date}"))
    return problems


def load_subscribers(path: str, run_date: date, strict: bool = False) -> Loaded:
    """Every row through the model, then through our own rules. Every problem is kept."""
    loaded = Loaded()
    for line, row in _rows(path):
        try:
            subscriber = Subscriber.model_validate(row)
        except ValidationError as error:
            for e in error.errors():
                loaded.problems.append(Problem(line, _name(row), str(e["loc"][0]), e["msg"]))
        else:
            ours = our_problems(subscriber, run_date)
            for name, reason in ours:
                loaded.problems.append(Problem(line, subscriber.full_name, name, reason))
            if not ours:
                loaded.good.append(subscriber)
        if strict and loaded.problems:
            break
    return loaded


def validate_rows(path: str) -> tuple[list[Subscriber], list[Problem]]:
    """The model only: the rows it accepts, and the rows it rejects (first problem each)."""
    accepted: list[Subscriber] = []
    rejected: list[Problem] = []
    for line, row in _rows(path):
        try:
            accepted.append(Subscriber.model_validate(row))
        except ValidationError as error:
            first = error.errors()[0]
            rejected.append(Problem(line, _name(row), str(first["loc"][0]), first["msg"]))
    return accepted, rejected


def apply_our_rules(subscribers: list[Subscriber], run_date: date) -> tuple[list[Subscriber], list[Problem]]:
    """Keep the subscribers that pass our own rules; refuse the rest, with the reason."""
    kept: list[Subscriber] = []
    refused: list[Problem] = []
    for subscriber in subscribers:
        problems = our_problems(subscriber, run_date)
        if problems:
            name, reason = problems[0]
            refused.append(Problem(None, subscriber.full_name, name, reason))
        else:
            kept.append(subscriber)
    return kept, refused


def read_subscribers(path: str) -> list[Subscriber]:
    """Our own file, model only. Any bad row stops everything."""
    accepted, rejected = validate_rows(path)
    if rejected:
        raise MailroomError(f"{path}: {rejected[0]}")
    return accepted


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    """Count how many subscribers are in each group."""
    counts: dict[str, int] = {}
    for subscriber in subscribers:
        counts[subscriber.group] = counts.get(subscriber.group, 0) + 1
    return counts


def count_consented(subscribers: list[Subscriber]) -> int:
    """Count the subscribers whose consent is not empty."""
    return len([s for s in subscribers if s.consent])


def joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> list[Subscriber]:
    """Subscribers who joined in the last `days` days, counting the first day."""
    return joined_on_or_after(subscribers, run_date - timedelta(days=days), run_date)


def joined_on_or_after(subscribers: list[Subscriber], start: date, run_date: date) -> list[Subscriber]:
    """Subscribers who joined from `start` to `run_date`, both included."""
    return [s for s in subscribers if start <= s.joined_on <= run_date]
