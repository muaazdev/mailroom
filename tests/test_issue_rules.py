from pathlib import Path

from mailroom.checks import check_issue
from mailroom.issue import Issue

ISSUE = Path("issues/issue-01.md").read_text(encoding="utf-8")
PREVIEW_91 = "Preview: " + "a" * 91


def test_issue_01_follows_every_rule() -> None:
    assert check_issue(Issue(ISSUE)) == []


def test_a_preview_of_91_characters_is_one_problem() -> None:
    text = ISSUE.replace(ISSUE.splitlines()[1], PREVIEW_91)
    problems = check_issue(Issue(text))
    assert len(problems) == 1
    assert "Preview" in problems[0]


def test_no_first_name_greeting_is_one_problem() -> None:
    problems = check_issue(Issue(ISSUE.replace("Hi {{first_name}},", "Hi there,")))
    assert len(problems) == 1
    assert "first_name" in problems[0]


def test_two_links_one_of_them_http_is_two_problems() -> None:
    # Changed on purpose in step 24 (my decision): an http:// link is a problem of its own,
    # so two links, one of them http://, is two problems. It used to be one.
    text = ISSUE.replace(
        "[Join The Steep Club](https://kettlebird.example/steep-club)",
        "[Join The Steep Club](https://kettlebird.example/steep-club)\n[Our teas](http://kettlebird.example/teas)",
    )
    problems = check_issue(Issue(text))
    assert len(problems) == 2
    assert any("found 2 links" in p for p in problems)
    assert any("https" in p for p in problems)


def test_an_http_link_is_a_problem() -> None:
    text = ISSUE.replace("(https://kettlebird.example/steep-club)", "(http://kettlebird.example/steep-club)")
    problems = check_issue(Issue(text))
    assert len(problems) == 1
    assert "https" in problems[0]


def test_no_footer_and_no_greeting_are_two_problems() -> None:
    text = ISSUE.replace("Hi {{first_name}},", "Hello,")
    text = text.split("You're getting this because")[0]
    assert len(check_issue(Issue(text))) == 2


def test_a_preview_that_repeats_the_subject_is_a_problem() -> None:
    text = ISSUE.replace(ISSUE.splitlines()[1], "Preview: The Steep Club opens Monday")
    problems = check_issue(Issue(text))
    assert len(problems) == 1
    assert "repeats the subject" in problems[0]


def test_a_preview_that_starts_with_the_subject_is_a_problem_whatever_the_case() -> None:
    text = ISSUE.replace(ISSUE.splitlines()[1], "Preview: the steep club opens monday. Founding members get a free box.")
    assert any("repeats the subject" in p for p in check_issue(Issue(text)))
