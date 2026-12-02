"""A guard for Claude Code hooks: the same recipient rule Mailroom sends with, in one place."""
import re
from typing import cast

from mailroom.client import is_practice_address
from mailroom.settings import PRACTICE_DOMAINS

CHECKED_TOOLS = {"send-email", "send-batch-emails"}
ANGLE = re.compile(r"<([^>]*)>")

JsonObject = dict[str, object]


def as_object(value: object) -> JsonObject | None:
    """A JSON object (dict) from the hook, or None if it is anything else."""
    return cast(JsonObject, value) if isinstance(value, dict) else None


def short_tool_name(tool_name: str) -> str:
    """mcp__resend__send-email -> send-email"""
    return tool_name.split("__")[-1]


def addresses_from(value: object) -> list[str]:
    """A to/cc/bcc value as bare addresses: a list, a string, a comma list, or "Name <a@b.com>"."""
    if value is None:
        return []
    items = cast(list[object], value) if isinstance(value, list) else [value]
    found: list[str] = []
    for item in items:
        for part in re.split(r"[,;]", str(item)):
            part = part.strip()
            if part:
                angle = ANGLE.search(part)
                found.append((angle.group(1) if angle else part).strip())
    return found


def email_problems(value: object, label: str) -> list[str]:
    email = as_object(value)
    if email is None:
        return [f"{label} is not an email object, so it was stopped to be safe."]
    problems: list[str] = []
    for field in ("to", "cc", "bcc"):
        for address in addresses_from(email.get(field)):
            if not is_practice_address(address):
                problems.append(
                    f"{label}: {field} {address} is not allowed. "
                    f"Only {' and '.join(PRACTICE_DOMAINS)} addresses may get practice mail."
                )
    return problems


def guard_problems(value: object) -> list[str]:
    """Every reason to stop this tool call. An empty list means let it through."""
    call = as_object(value)
    if call is None:
        return ["The tool call is not a JSON object, so it was stopped to be safe."]
    tool = short_tool_name(str(call.get("tool_name", "")))
    if tool not in CHECKED_TOOLS:
        return []
    tool_input = as_object(call.get("tool_input")) or {}
    if tool == "send-email":
        return email_problems(tool_input, "The email")
    emails = tool_input.get("emails")
    if not isinstance(emails, list) or not emails:
        return ["send-batch-emails needs a list of emails to check."]
    problems: list[str] = []
    for number, email in enumerate(cast(list[object], emails), start=1):
        problems += email_problems(email, f"Email {number}")
    return problems
