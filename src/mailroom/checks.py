"""The rules an issue must follow, from docs/email-rules.md."""
from mailroom.issue import Issue

SUBJECT_LIMIT = 50
PREVIEW_LIMIT = 90


def check_length(label: str, value: str | None, limit: int, where: str) -> list[str]:
    if value is None:
        return [f"{label}: missing. {where}"]
    if value == "":
        return [f"{label}: empty."]
    if len(value) > limit:
        return [f"{label}: too long, {len(value)} characters (limit {limit})."]
    return []


def check_subject(issue: Issue) -> list[str]:
    """Problems with the subject line. An empty list means it is fine."""
    return check_length("Subject", issue.subject, SUBJECT_LIMIT, "The issue must start with a Subject: line.")


def check_preview(issue: Issue) -> list[str]:
    problems = check_length("Preview", issue.preview, PREVIEW_LIMIT, "The second line must be a Preview: line.")
    subject, preview = (issue.subject or "").strip().lower(), (issue.preview or "").strip().lower()
    if not problems and subject and preview.startswith(subject):
        problems.append("Preview: repeats the subject. Use the preview to say something new.")
    return problems


def check_greeting(issue: Issue) -> list[str]:
    if "{{first_name}}" not in issue.body:
        return ["Greeting: the reader is never greeted with {{first_name}}."]
    return []


def check_links(issue: Issue) -> list[str]:
    problems: list[str] = []
    if len(issue.links) != 1:
        problems.append(f"Links: found {len(issue.links)} links, an issue needs exactly one.")
    for link in issue.links:
        if not link.startswith("https://"):
            problems.append(f"Links: {link} must use https://.")
    return problems


def check_footer(issue: Issue) -> list[str]:
    lines = [line.strip() for line in issue.body.splitlines()]
    has_why = any(line.startswith("You're getting this because") for line in lines)
    has_unsubscribe = any("Unsubscribe: {{unsubscribe_url}}" in line for line in lines)
    if not (has_why and has_unsubscribe):
        return ["Footer: missing the two-line footer (why you get this, and Unsubscribe: {{unsubscribe_url}})."]
    return []


def check_issue(issue: Issue) -> list[str]:
    """Every problem with an issue, in the order of the rules."""
    return (
        check_subject(issue)
        + check_preview(issue)
        + check_greeting(issue)
        + check_links(issue)
        + check_footer(issue)
    )
