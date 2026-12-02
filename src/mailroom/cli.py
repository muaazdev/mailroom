"""The command line. The only module that prints, or reads today's date."""
import argparse
import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.errors import MailroomError, Problem
from mailroom.issue import Issue
from mailroom.schedule import next_send
from mailroom.subscribers import (
    Subscriber,
    count_by_group,
    count_consented,
    joined_on_or_after,
    joined_since,
    load_subscribers,
)

SUBSCRIBERS = "data/subscribers.csv"


def print_problems(problems: list[Problem]) -> None:
    print(f"{len(problems)} problem(s):", file=sys.stderr)
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)


def cmd_subscribers(args: argparse.Namespace, run_date: date) -> int:
    loaded = load_subscribers(args.subscribers, run_date, args.strict)
    subscribers: list[Subscriber] = loaded.good
    if args.since is not None:
        subscribers = joined_on_or_after(subscribers, args.since, run_date)
        print(f"Joined since {args.since}: {len(subscribers)}")
    elif args.since_days is not None:
        subscribers = joined_since(subscribers, run_date, args.since_days)
        print(f"Joined in the last {args.since_days} days: {len(subscribers)}")
    else:
        print(f"Subscribers: {len(subscribers)}")
    for group, count in count_by_group(subscribers).items():
        print(f"  {group}: {count}")
    print(f"Gave consent: {count_consented(subscribers)}")
    if loaded.problems:
        print_problems(loaded.problems)
        return 1
    return 0


def cmd_next_send(args: argparse.Namespace, run_date: date) -> int:
    print(next_send(run_date))
    return 0


def cmd_check(args: argparse.Namespace, run_date: date) -> int:
    path: str = args.issue
    try:
        issue = Issue.from_file(path)
    except FileNotFoundError:
        raise MailroomError(f"No such file: {path}") from None
    problems = check_issue(issue)
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print("OK")
    return 0


def cmd_import(args: argparse.Namespace, run_date: date) -> int:
    loaded = load_subscribers(args.file, run_date, args.strict)
    for subscriber in loaded.good:
        print(f"accepted  {subscriber.full_name} <{subscriber.email}>")
    for problem in loaded.problems:
        print(f"rejected  {problem}")
    print(f"{len(loaded.good)} accepted, {len(loaded.problems)} problem(s)")
    return 1 if loaded.problems else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mailroom", description="Mailroom for Kettlebird Tea's Steep Club newsletter."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, help: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help)
        sub.add_argument("--run-date", type=date.fromisoformat, help="YYYY-MM-DD, default today")
        return sub

    subs = command("subscribers", "count the subscribers")
    subs.add_argument("--since-days", type=int)
    subs.add_argument("--since", type=date.fromisoformat)
    subs.add_argument("--subscribers", default=SUBSCRIBERS, help="subscribers CSV file")
    subs.add_argument("--strict", action="store_true", help="stop at the first problem")
    subs.set_defaults(run=cmd_subscribers)

    command("next-send", "the next send date").set_defaults(run=cmd_next_send)

    check = command("check", "check an issue against the rules")
    check.add_argument("issue")
    check.set_defaults(run=cmd_check)

    imp = command("import", "check a file of new sign-ups")
    imp.add_argument("file")
    imp.add_argument("--strict", action="store_true", help="stop at the first problem")
    imp.set_defaults(run=cmd_import)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    # The only place that reads today's date.
    run_date: date = args.run_date or date.today()
    try:
        code: int = args.run(args, run_date)
    except MailroomError as error:
        print(f"mailroom: {error}", file=sys.stderr)
        code = 2
    sys.exit(code)
