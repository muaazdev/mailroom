"""The subscribers: the model every row must pass, reading, and counting."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, ValidationError

Group = Literal["tea-curious", "gift-buyers", "daily-drinkers"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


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
class Rejected:
    """A row the model refused, and why."""

    line: int | None
    name: str
    field: str
    reason: str


def validate_rows(path: str) -> tuple[list[Subscriber], list[Rejected]]:
    """Every row through the model: the accepted subscribers and the rejected rows."""
    accepted: list[Subscriber] = []
    rejected: list[Rejected] = []
    with open(path, encoding="utf-8", newline="") as file:
        for line, row in enumerate(csv.DictReader(file), start=2):
            try:
                accepted.append(Subscriber.model_validate(row))
            except ValidationError as error:
                first = error.errors()[0]
                name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()
                rejected.append(Rejected(line, name, str(first["loc"][0]), first["msg"]))
    return accepted, rejected


OUR_DOMAIN = "@example.com"


def our_problems(subscriber: Subscriber, run_date: date) -> list[tuple[str, str]]:
    """Our own rules, about meaning. The model already checked the shape."""
    problems: list[tuple[str, str]] = []
    if not subscriber.email.lower().endswith(OUR_DOMAIN):
        problems.append(("email", f"not at {OUR_DOMAIN}, so not one of our practice addresses"))
    if subscriber.joined_on > run_date:
        problems.append(("joined_on", f"{subscriber.joined_on} is after the run date {run_date}"))
    return problems


def apply_our_rules(
    subscribers: list[Subscriber], run_date: date
) -> tuple[list[Subscriber], list[Rejected]]:
    """Keep the subscribers that pass our own rules; refuse the rest, with the reason."""
    kept: list[Subscriber] = []
    refused: list[Rejected] = []
    for subscriber in subscribers:
        problems = our_problems(subscriber, run_date)
        if problems:
            field, reason = problems[0]
            refused.append(Rejected(None, subscriber.full_name, field, reason))
        else:
            kept.append(subscriber)
    return kept, refused


def read_subscribers(path: str) -> list[Subscriber]:
    """Read our own subscribers file, where every row must be good."""
    accepted, rejected = validate_rows(path)
    if rejected:
        bad = rejected[0]
        raise ValueError(f"{path} line {bad.line}: {bad.field}: {bad.reason}")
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
