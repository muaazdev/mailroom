import json
from datetime import date
from pathlib import Path

import pytest

from mailroom.cli import main
from mailroom.plan import read_plan

RUN = ["--run-date", "2026-12-07"]


def run(*argv: str) -> int:
    with pytest.raises(SystemExit) as stop:
        main(list(argv))
    return int(stop.value.code or 0)


def test_dry_run_writes_24_entries_and_the_first_greets_ayesha(tmp_path: Path) -> None:
    out = tmp_path / "plan.json"
    assert run("send", "issues/issue-01.md", "--dry-run", "--plan", str(out), *RUN) == 0
    plan = read_plan(out)
    assert len(plan.entries) == 24
    assert plan.entries[0].to == "ayesha.khan@example.com"
    assert "Hi Ayesha," in plan.entries[0].text
    assert plan.run_date == date(2026, 12, 7)


def test_every_placeholder_is_filled(tmp_path: Path) -> None:
    out = tmp_path / "plan.json"
    run("send", "issues/issue-01.md", "--dry-run", "--plan", str(out), *RUN)
    text = out.read_text(encoding="utf-8")
    assert "{{" not in text
    assert "12 Leaf Lane, Portland, OR 97201" in text
    assert "https://kettlebird.example/unsubscribe" in text


def test_an_issue_that_fails_the_check_writes_no_plan(tmp_path: Path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text("Subject: \nPreview: x\n", encoding="utf-8")
    out = tmp_path / "plan.json"
    assert run("send", str(bad), "--dry-run", "--plan", str(out), *RUN) == 1
    assert not out.exists()


def test_a_plan_edited_by_hand_is_checked_again_when_read(tmp_path: Path) -> None:
    out = tmp_path / "plan.json"
    run("send", "issues/issue-01.md", "--dry-run", "--plan", str(out), *RUN)
    data = json.loads(out.read_text(encoding="utf-8"))
    data["entries"][0]["subject"] = "x" * 60
    out.write_text(json.dumps(data), encoding="utf-8")
    assert run("send", "--from-plan", str(out), "--dry-run") == 2
