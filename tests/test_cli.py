import pytest

from mailroom.cli import main


def exit_code(*argv: str) -> int:
    with pytest.raises(SystemExit) as stop:
        main(list(argv))
    return int(stop.value.code or 0)


def test_import_with_problems_exits_1() -> None:
    assert exit_code("import", "data/new-signups.csv", "--run-date", "2026-11-20") == 1


def test_a_missing_file_exits_2_with_one_sentence_and_no_traceback(capsys: pytest.CaptureFixture[str]) -> None:
    assert exit_code("import", "data/nope.csv") == 2
    err = capsys.readouterr().err
    assert err.strip() == "mailroom: No such file: data/nope.csv"


def test_a_good_issue_exits_0() -> None:
    assert exit_code("check", "issues/issue-01.md") == 0


def test_our_subscribers_exit_0() -> None:
    assert exit_code("subscribers", "--run-date", "2026-11-20") == 0
