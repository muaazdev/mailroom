"""What was sent: outbox/sent.json, and the report made from it."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from mailroom.errors import MailroomError
from mailroom.plan import Plan
from mailroom.sender import Result


class SentRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to: str
    group: str | None
    id: str | None
    status: str  # "sent" or "failed"
    error: str | None = None


class SentLog(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue: str
    run_date: date
    emails: list[SentRecord]


@dataclass
class Report:
    by_group: dict[str, int]
    failures: list[SentRecord]


def write_sent(plan: Plan, results: list[Result], path: str | Path) -> None:
    records = [
        SentRecord(
            to=r.to, group=e.group, id=r.id, status="sent" if r.ok else "failed", error=r.error
        )
        for e, r in zip(plan.entries, results, strict=True)
    ]
    log = SentLog(issue=plan.issue, run_date=plan.run_date, emails=records)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(log.model_dump_json(indent=2), encoding="utf-8")


def read_sent(path: str | Path) -> SentLog:
    """sent.json is outside data once it is on disk: it goes through the model."""
    try:
        return SentLog.model_validate_json(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise MailroomError(f"No such file: {path}. Send first, then ask for the report.") from None
    except ValidationError as error:
        raise MailroomError(f"{path} is not a valid send log: {error.errors()[0]['msg']}") from None


def summarize(log: SentLog) -> Report:
    by_group: dict[str, int] = {}
    for email in log.emails:
        if email.status == "sent":
            group = email.group or "unknown"
            by_group[group] = by_group.get(group, 0) + 1
    return Report(by_group, [e for e in log.emails if e.status != "sent"])
