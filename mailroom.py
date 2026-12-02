"""Mailroom: reads the Steep Club subscribers, checks an issue, and sends it."""
import argparse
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


def first_monday(year, month):
    day = date(year, month, 1)
    while day.weekday() != 0:  # Monday is 0
        day += timedelta(days=1)
    return day


def next_send(run_date):
    """The first Monday of the month after the run date."""
    if run_date.month == 12:
        return first_monday(run_date.year + 1, 1)
    return first_monday(run_date.year, run_date.month + 1)


SUBJECT_LIMIT = 50


def find_line(issue_text, label):
    """The text after `label:` on the first line that starts with it, or None."""
    for line in issue_text.splitlines():
        if line.startswith(label + ":"):
            return line[len(label) + 1:].strip()
    return None


def check_subject(issue_text):
    """Problems with the subject line. An empty list means it is fine."""
    subject = find_line(issue_text, "Subject")
    if subject is None:
        return ["Subject: missing. The issue must start with a Subject: line."]
    if subject == "":
        return ["Subject: empty."]
    if len(subject) > SUBJECT_LIMIT:
        return [f"Subject: too long, {len(subject)} characters (limit {SUBJECT_LIMIT})."]
    return []


def show_subscribers(path, run_date, since_days, since):
    subscribers = read_subscribers(path)
    if since is not None:
        subscribers = joined_on_or_after(subscribers, since, run_date)
        print(f"Joined since {since}: {len(subscribers)}")
    elif since_days is not None:
        subscribers = joined_since(subscribers, run_date, since_days)
        print(f"Joined in the last {since_days} days: {len(subscribers)}")
    else:
        print(f"Subscribers: {len(subscribers)}")
    for group, count in count_by_group(subscribers).items():
        print(f"  {group}: {count}")
    print(f"Gave consent: {count_consented(subscribers)}")


def main():
    parser = argparse.ArgumentParser(prog="mailroom")
    commands = parser.add_subparsers(dest="command", required=True)
    subs = commands.add_parser("subscribers", help="count the subscribers")
    subs.add_argument("--since-days", type=int)
    subs.add_argument("--since", type=date.fromisoformat)
    subs.add_argument("--run-date", type=date.fromisoformat)
    send = commands.add_parser("next-send", help="the next send date")
    send.add_argument("--run-date", type=date.fromisoformat)
    args = parser.parse_args()

    # The only place that reads today's date.
    run_date = args.run_date or date.today()

    if args.command == "subscribers":
        show_subscribers("data/subscribers.csv", run_date, args.since_days, args.since)
    elif args.command == "next-send":
        print(next_send(run_date))


if __name__ == "__main__":
    main()
