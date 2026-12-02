"""The rules an issue must follow, from docs/email-rules.md."""
from mailroom.issue import find_line, find_links

SUBJECT_LIMIT = 50
PREVIEW_LIMIT = 90


def check_subject(issue_text: str) -> list[str]:
    """Problems with the subject line. An empty list means it is fine."""
    subject = find_line(issue_text, "Subject")
    if subject is None:
        return ["Subject: missing. The issue must start with a Subject: line."]
    if subject == "":
        return ["Subject: empty."]
    if len(subject) > SUBJECT_LIMIT:
        return [f"Subject: too long, {len(subject)} characters (limit {SUBJECT_LIMIT})."]
    return []


def check_preview(issue_text: str) -> list[str]:
    preview = find_line(issue_text, "Preview")
    if preview is None:
        return ["Preview: missing. The second line must be a Preview: line."]
    if preview == "":
        return ["Preview: empty."]
    if len(preview) > PREVIEW_LIMIT:
        return [f"Preview: too long, {len(preview)} characters (limit {PREVIEW_LIMIT})."]
    return []


def check_greeting(issue_text: str) -> list[str]:
    if "{{first_name}}" not in issue_text:
        return ["Greeting: the reader is never greeted with {{first_name}}."]
    return []


def check_links(issue_text: str) -> list[str]:
    links = find_links(issue_text)
    if len(links) != 1:
        return [f"Links: found {len(links)} links, an issue needs exactly one."]
    return []


def check_footer(issue_text: str) -> list[str]:
    lines = [line.strip() for line in issue_text.strip().splitlines()]
    has_why = any(line.startswith("You're getting this because") for line in lines)
    has_unsubscribe = any("Unsubscribe: {{unsubscribe_url}}" in line for line in lines)
    if not (has_why and has_unsubscribe):
        return ["Footer: missing the two-line footer (why you get this, and Unsubscribe: {{unsubscribe_url}})."]
    return []


def check_issue(issue_text: str) -> list[str]:
    """Every problem with an issue, in the order of the rules."""
    return (
        check_subject(issue_text)
        + check_preview(issue_text)
        + check_greeting(issue_text)
        + check_links(issue_text)
        + check_footer(issue_text)
    )
