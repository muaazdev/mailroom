import io
import json
from typing import Any

import pytest

from mailroom.cli import main
from mailroom.guard import guard_problems


def call(tool: str, tool_input: dict[str, Any]) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input})


def run_guard(stdin: str, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    with pytest.raises(SystemExit) as stop:
        main(["guard"])
    return int(stop.value.code or 0)


def test_a_gmail_recipient_exits_2_with_a_reason(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    stdin = call("mcp__resend__send-email", {"to": "sara.ali@gmail.com", "subject": "Hi"})
    assert run_guard(stdin, monkeypatch) == 2
    assert "sara.ali@gmail.com" in capsys.readouterr().err


def test_a_practice_address_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    stdin = call("mcp__resend__send-email", {"to": ["delivered@resend.dev"], "subject": "Hi"})
    assert run_guard(stdin, monkeypatch) == 0


def test_another_tool_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_guard(call("Write", {"file_path": "x.md", "content": "hi"}), monkeypatch) == 0


def test_cc_and_bcc_are_checked_too() -> None:
    problems = guard_problems(
        json.loads(call("send-email", {"to": "a@example.com", "cc": "Boss <boss@gmail.com>", "bcc": ["x@resend.dev"]}))
    )
    assert len(problems) == 1 and "boss@gmail.com" in problems[0]


def test_every_email_in_a_batch_is_checked() -> None:
    batch = {"emails": [{"to": "a@example.com"}, {"to": "b@example.com, c@yahoo.com"}]}
    problems = guard_problems(json.loads(call("mcp__resend__send-batch-emails", batch)))
    assert len(problems) == 1 and "c@yahoo.com" in problems[0]


def test_json_it_cannot_read_exits_2(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_guard("not json", monkeypatch) == 2


def test_subscribers_option_reads_another_file() -> None:
    with pytest.raises(SystemExit) as stop:
        main(["subscribers", "--subscribers", "data/new-signups.csv", "--run-date", "2026-11-20"])
    assert stop.value.code == 1  # 6 problems in that file
