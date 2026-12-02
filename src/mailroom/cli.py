"""The command line. The only module that prints, or reads today's date."""
import argparse
import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.issue import Issue
from mailroom.schedule import next_send
from mailroom.subscribers import (
    apply_our_rules,
    count_by_group,
    count_consented,
    joined_on_or_after,
    joined_since,
    read_subscribers,
    validate_rows,
)


def run_check(path: str) -> None:
    problems = check_issue(Issue.from_file(path))
    if problems:
        for problem in problems:
            print(problem)
        sys.exit(1)
    print("OK")


def show_subscribers(path: str, run_date: date, since_days: int | None, since: date | None) -> None:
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


def run_import(path: str, run_date: date) -> None:
    accepted, rejected = validate_rows(path)
    accepted, refused = apply_our_rules(accepted, run_date)
    rejected += refused
    for subscriber in accepted:
        print(f"accepted  {subscriber.full_name} <{subscriber.email}>")
    for row in rejected:
        where = f"line {row.line}  " if row.line else ""
        print(f"rejected  {where}{row.name}: {row.field}: {row.reason}")
    print(f"{len(accepted)} accepted, {len(rejected)} rejected")


def main() -> None:
    parser = argparse.ArgumentParser(prog="mailroom")
    commands = parser.add_subparsers(dest="command", required=True)
    subs = commands.add_parser("subscribers", help="count the subscribers")
    subs.add_argument("--since-days", type=int)
    subs.add_argument("--since", type=date.fromisoformat)
    subs.add_argument("--run-date", type=date.fromisoformat)
    send = commands.add_parser("next-send", help="the next send date")
    send.add_argument("--run-date", type=date.fromisoformat)
    check = commands.add_parser("check", help="check an issue against the rules")
    check.add_argument("issue")
    imp = commands.add_parser("import", help="check a file of new sign-ups")
    imp.add_argument("file")
    imp.add_argument("--run-date", type=date.fromisoformat)
    args = parser.parse_args()

    # The only place that reads today's date.
    run_date: date = getattr(args, "run_date", None) or date.today()

    if args.command == "subscribers":
        show_subscribers("data/subscribers.csv", run_date, args.since_days, args.since)
    elif args.command == "next-send":
        print(next_send(run_date))
    elif args.command == "check":
        run_check(args.issue)
    elif args.command == "import":
        run_import(args.file, run_date)
