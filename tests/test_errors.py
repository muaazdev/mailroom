from datetime import date
from pathlib import Path

import pytest

from mailroom.errors import MailroomError
from mailroom.subscribers import load_subscribers

RUN_DATE = date(2026, 11, 20)


def test_new_signups_gives_2_good_subscribers_and_6_problems() -> None:
    loaded = load_subscribers("data/new-signups.csv", RUN_DATE)
    assert [s.first_name for s in loaded.good] == ["Maria", "Ines"]
    assert len(loaded.problems) == 6


def test_every_problem_names_its_line_and_field() -> None:
    loaded = load_subscribers("data/new-signups.csv", RUN_DATE)
    assert [(p.line, p.field) for p in loaded.problems] == [
        (3, "email"), (4, "consent"), (5, "group"), (6, "joined_on"), (7, "email"), (8, "joined_on"),
    ]


def test_a_missing_file_stops_everything_with_one_sentence() -> None:
    with pytest.raises(MailroomError, match="No such file"):
        load_subscribers("data/nope.csv", RUN_DATE)


def test_wrong_columns_stop_everything(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("first_name,last_name,email,group,joined,consent\n", encoding="utf-8")
    with pytest.raises(MailroomError, match="columns"):
        load_subscribers(str(bad), RUN_DATE)


def test_our_own_file_has_no_problems() -> None:
    loaded = load_subscribers("data/subscribers.csv", RUN_DATE)
    assert len(loaded.good) == 24 and loaded.problems == []
