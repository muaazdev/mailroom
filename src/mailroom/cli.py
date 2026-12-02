"""The command line. The only module that prints, or reads today's date."""
import argparse
import asyncio
import json
import sys
import time
from datetime import date

from mailroom.checks import check_issue
from mailroom.client import MailClient
from mailroom.errors import MailroomError, Problem
from mailroom.guard import guard_problems
from mailroom.issue import Issue
from mailroom.plan import Plan, build_plan, read_plan, write_plan
from mailroom.report import read_sent, summarize, write_sent
from mailroom.schedule import next_send
from mailroom.sender import send_plan
from mailroom.settings import api_settings
from mailroom.subscribers import (
    Subscriber,
    count_by_group,
    count_consented,
    joined_on_or_after,
    joined_since,
    load_subscribers,
)

SUBSCRIBERS = "data/subscribers.csv"
PLAN = "outbox/plan.json"
SENT = "outbox/sent.json"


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
    issue = read_issue(args.issue)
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


def read_issue(path: str) -> Issue:
    try:
        return Issue.from_file(path)
    except FileNotFoundError:
        raise MailroomError(f"No such file: {path}") from None


def build_plan_for(issue_path: str, subscribers_path: str, run_date: str) -> Plan:
    """A plan for a checked issue and a clean subscribers file, or MailroomError."""
    when = date.fromisoformat(run_date)
    issue = read_issue(issue_path)
    problems = check_issue(issue)
    if problems:
        raise MailroomError(f"{issue_path} fails the check: {problems[0]}")
    loaded = load_subscribers(subscribers_path, when)
    if loaded.problems:
        raise MailroomError(f"{subscribers_path} has problems: {loaded.problems[0]}")
    return build_plan(issue_path, issue, loaded.good, when)


def make_plan(args: argparse.Namespace, run_date: date) -> Plan | None:
    """The plan to send: read back from --from-plan, or built from a checked issue."""
    if args.from_plan:
        return read_plan(args.from_plan)
    if not args.issue:
        raise MailroomError("Give an issue file, or --from-plan with a plan file.")
    issue = read_issue(args.issue)
    problems = check_issue(issue)
    if problems:
        print("The issue fails the check, so nothing was planned or sent:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return None
    loaded = load_subscribers(args.subscribers, run_date)
    if loaded.problems:
        print_problems(loaded.problems)
        return None
    plan = build_plan(args.issue, issue, loaded.good, run_date)
    write_plan(plan, args.plan)
    print(f"Plan: {len(plan.entries)} emails for {plan.run_date}, written to {args.plan}")
    return plan


def cmd_send(args: argparse.Namespace, run_date: date) -> int:
    plan = make_plan(args, run_date)
    if plan is None:
        return 1
    if args.dry_run:
        if args.from_plan:
            print(f"Plan OK: {len(plan.entries)} emails for {plan.run_date}")
        return 0
    started = time.perf_counter()
    def on_retry(to: str, attempt: int, wait: float, why: str) -> None:
        print(f"  retry: {to}: try {attempt} of 3 in {wait:.1f} s ({why})", file=sys.stderr)

    results = asyncio.run(
        send_plan(plan, api_settings(), args.at_once, args.latency, on_retry=on_retry)
    )
    seconds = time.perf_counter() - started
    write_sent(plan, results, args.sent)
    failed = [r for r in results if not r.ok]
    print(f"Sent {len(results) - len(failed)} of {len(results)} in {seconds:.1f} s ({args.at_once} at a time)")
    for result in failed:
        print(f"  failed: {result.to}: {result.error}", file=sys.stderr)
    print(f"Send log written to {args.sent}. See it with: uv run mailroom report")
    return 1 if failed else 0


def cmd_report(args: argparse.Namespace, run_date: date) -> int:
    log = read_sent(args.sent)
    report = summarize(log)
    print(f"Issue {log.issue}, sent for {log.run_date}:")
    for group, count in report.by_group.items():
        print(f"  {group}: {count}")
    if report.failures:
        print(f"Failures: {len(report.failures)}")
        for failure in report.failures:
            print(f"  {failure.to}: {failure.error}")
        return 1
    print("Failures: none")
    return 0


def cmd_send_one(args: argparse.Namespace, run_date: date) -> int:
    issue = read_issue(args.issue)
    problems = check_issue(issue)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    client = MailClient(api_settings())
    text = issue.personalize("Friend")
    subject: str = (issue.subject or "") if args.subject is None else args.subject
    sent = client.send(args.to, subject, text, args.key)
    print(f"Sent: status {sent.status_code}, id {sent.id}")
    email = client.get(sent.id)
    print(f"Server says: {email.get('last_event') or email.get('status')}, created at {email.get('created_at')}")
    return 0


def cmd_get(args: argparse.Namespace, run_date: date) -> int:
    email = MailClient(api_settings()).get(args.id)
    print(f"{email.get('id')}: to {', '.join(email.get('to', []))}, {email.get('last_event')}")
    return 0


def cmd_guard(args: argparse.Namespace, run_date: date) -> int:
    """For a Claude Code hook: exit 2 blocks the tool call, and Claude reads standard error."""
    try:
        call = json.loads(sys.stdin.read())
    except json.JSONDecodeError:
        print("Blocked by mailroom guard: could not read the tool call, so it was stopped to be safe.", file=sys.stderr)
        return 2
    problems = guard_problems(call)
    for problem in problems:
        print(f"Blocked by mailroom guard: {problem}", file=sys.stderr)
    return 2 if problems else 0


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

    send = command("send", "check the issue, plan every email, and send")
    send.add_argument("issue", nargs="?")
    send.add_argument("--from-plan", help="read a plan back, check it again, and use it")
    send.add_argument("--dry-run", action="store_true", help="write the plan, send nothing")
    send.add_argument("--plan", default=PLAN, help="where to write the plan")
    send.add_argument("--subscribers", default=SUBSCRIBERS)
    send.add_argument("--latency", type=float, default=0.0, help="seconds to wait before each request")
    send.add_argument("--at-once", type=int, default=1, help="how many requests may run at the same time")
    send.add_argument("--sent", default=SENT, help="where to write the send log")
    send.set_defaults(run=cmd_send)

    rep = command("report", "how many emails each group got, and any failures")
    rep.add_argument("--sent", default=SENT)
    rep.set_defaults(run=cmd_report)

    one = command("send-one", "send one email to the practice server")
    one.add_argument("issue")
    one.add_argument("--to", required=True)
    one.add_argument("--subject", help="send with this subject instead of the issue's (for testing)")
    one.add_argument("--key", help="an Idempotency-Key for this send")
    one.set_defaults(run=cmd_send_one)

    get = command("get", "fetch one email from the server by its id")
    get.add_argument("id")
    get.set_defaults(run=cmd_get)

    command("guard", "check a Claude Code hook's tool call (JSON on stdin)").set_defaults(run=cmd_guard)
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
