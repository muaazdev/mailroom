"""Reading and counting the subscribers."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


def read_subscribers(path: str) -> list[Subscriber]:
    """Read the subscribers file. The only code that knows the column names."""
    with open(path, encoding="utf-8", newline="") as file:
        return [
            Subscriber(
                first_name=row["first_name"],
                last_name=row["last_name"],
                email=row["email"],
                group=row["group"],
                joined_on=date.fromisoformat(row["joined_on"]),
                consent=row["consent"],
            )
            for row in csv.DictReader(file)
        ]


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    """Count how many subscribers are in each group."""
    counts: dict[str, int] = {}
    for subscriber in subscribers:
        counts[subscriber.group] = counts.get(subscriber.group, 0) + 1
    return counts


def count_consented(subscribers: list[Subscriber]) -> int:
    """Count the subscribers whose consent is not empty."""
    return len([s for s in subscribers if s.consent.strip()])


def joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> list[Subscriber]:
    """Subscribers who joined in the last `days` days, counting the first day."""
    return joined_on_or_after(subscribers, run_date - timedelta(days=days), run_date)


def joined_on_or_after(subscribers: list[Subscriber], start: date, run_date: date) -> list[Subscriber]:
    """Subscribers who joined from `start` to `run_date`, both included."""
    return [s for s in subscribers if start <= s.joined_on <= run_date]
