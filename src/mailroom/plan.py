"""The send plan: exactly what would go out, written as JSON before anything is sent."""
from datetime import date
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, ValidationError, field_validator

from mailroom.checks import SUBJECT_LIMIT
from mailroom.errors import MailroomError
from mailroom.issue import Issue
from mailroom.settings import COMPANY_ADDRESS, UNSUBSCRIBE_URL
from mailroom.subscribers import Subscriber

Subject = Annotated[str, StringConstraints(min_length=1, max_length=SUBJECT_LIMIT)]


class PlanEntry(BaseModel):
    """One email: who gets it, and exactly what it says."""

    model_config = ConfigDict(extra="forbid")

    to: EmailStr
    group: str | None = None
    subject: Subject
    text: Annotated[str, StringConstraints(min_length=1)]

    @field_validator("text")
    @classmethod
    def no_placeholder_left(cls, text: str) -> str:
        if "{{" in text:
            raise ValueError("a {{placeholder}} was left unfilled")
        return text


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue: str
    run_date: date
    entries: list[PlanEntry]


def fill(issue: Issue, subscriber: Subscriber) -> str:
    """The issue's text for one subscriber, with every placeholder filled."""
    return (
        issue.personalize(subscriber.first_name)
        .replace("{{company_address}}", COMPANY_ADDRESS)
        .replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
    )


def build_plan(issue_path: str, issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    subject = issue.subject or ""
    entries = [PlanEntry(to=s.email, group=s.group, subject=subject, text=fill(issue, s)) for s in subscribers]
    return Plan(issue=issue_path, run_date=run_date, entries=entries)


def write_plan(plan: Plan, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")


def read_plan(path: str | Path) -> Plan:
    """A plan read from a file is outside data: it goes through the model again."""
    try:
        return Plan.model_validate_json(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise MailroomError(f"No such file: {path}") from None
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise MailroomError(f"{path} is not a valid plan: {where}: {first['msg']}") from None
