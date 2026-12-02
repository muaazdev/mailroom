"""Reading the parts of an issue."""
import re

LINK = re.compile(r"\[[^\]]+\]\((https?://[^)\s]+)\)")


def find_line(issue_text: str, label: str) -> str | None:
    """The text after `label:` on the first line that starts with it, or None."""
    for line in issue_text.splitlines():
        if line.startswith(label + ":"):
            return line[len(label) + 1:].strip()
    return None


def find_links(issue_text: str) -> list[str]:
    """Every link written as [text](http...) or [text](https...)."""
    return LINK.findall(issue_text)
