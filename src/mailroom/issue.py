"""An issue of the newsletter, and its parts."""
import re
from pathlib import Path

LINK = re.compile(r"\[[^\]]+\]\((https?://[^)\s]+)\)")


class Issue:
    """One newsletter issue: a Subject line, a Preview line, then the body."""

    def __init__(self, text: str) -> None:
        self.text = text

    @classmethod
    def from_file(cls, path: str | Path) -> "Issue":
        return cls(Path(path).read_text(encoding="utf-8"))

    def _line(self, label: str) -> str | None:
        """The text after `label:` on the first line that starts with it, or None."""
        for line in self.text.splitlines():
            if line.startswith(label + ":"):
                return line[len(label) + 1:].strip()
        return None

    @property
    def subject(self) -> str | None:
        return self._line("Subject")

    @property
    def preview(self) -> str | None:
        return self._line("Preview")

    @property
    def body(self) -> str:
        """Everything except the Subject and Preview lines."""
        lines = [
            line for line in self.text.splitlines()
            if not line.startswith(("Subject:", "Preview:"))
        ]
        return "\n".join(lines).strip() + "\n"

    @property
    def links(self) -> list[str]:
        """Every link written as [text](http...) or [text](https...)."""
        return LINK.findall(self.text)

    def personalize(self, first_name: str) -> str:
        """The body with {{first_name}} filled in. Other placeholders stay."""
        return self.body.replace("{{first_name}}", first_name)
