"""Reading and counting the subscribers."""
import csv
from datetime import date, timedelta


def read_subscribers(path):
    """Read the subscribers file and return one dictionary per row."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def count_by_group(subscribers):
    """Count how many subscribers are in each group."""
    counts = {}
    for subscriber in subscribers:
        group = subscriber["group"]
        counts[group] = counts.get(group, 0) + 1
    return counts


def count_consented(subscribers):
    """Count the subscribers whose consent is not empty."""
    return len([s for s in subscribers if s["consent"].strip()])


def joined_since(subscribers, run_date, days):
    """Subscribers who joined in the last `days` days, counting the first day."""
    start = run_date - timedelta(days=days)
    return joined_on_or_after(subscribers, start, run_date)


def joined_on_or_after(subscribers, start, run_date):
    """Subscribers who joined from `start` to `run_date`, both included."""
    found = []
    for subscriber in subscribers:
        joined = date.fromisoformat(subscriber["joined_on"])
        if start <= joined <= run_date:
            found.append(subscriber)
    return found
